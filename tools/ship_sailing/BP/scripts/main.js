// 航海船隻（原型）：停泊時是真正的方塊船，起錨後變成可駕駛的實體，拋錨時再變回方塊。
// 目標 @minecraft/server 2.0.0 / @minecraft/server-ui 2.0.0（遊戲 1.21.90 以上）。
// 座標約定見 work/航海船隻/build_plan.md；船體資料由 tools/ship_sailing/convert.py 產生（ships_data.js）。
import { world, system, BlockVolume, ItemStack, StructureRotation, StructureSaveMode } from '@minecraft/server';
import { ActionFormData, MessageFormData } from '@minecraft/server-ui';
import { SHIPS } from './ships_data.js';

const WHEEL = 'eason:ship_wheel';
const FAMILY = 'eason_ship';
const ANCHOR_PREFIX = 'ship_anchor:';     // 世界動態屬性：停泊中的船
const NEXT_ID = 'ship_next_id';
const ROT_SWAP = 'ship_rot_swap';         // 結構旋轉方向的自動校正結果
const STATE = 'ship_state';               // 實體動態屬性：航行狀態

const ROT_ENUM = [StructureRotation.None, StructureRotation.Rotate90, StructureRotation.Rotate180, StructureRotation.Rotate270];
const YAW_OF = [180, -90, 0, 90];          // r=0 船首北、1 東、2 南、3 西
const MAX_SPEED = 0.35;                    // 格／tick（約每秒 7 格）
const MAX_REVERSE = -0.08;
const ACCEL = 0.005;
const PASSABLE = new Set([
  'minecraft:air', 'minecraft:water', 'minecraft:flowing_water', 'minecraft:seagrass', 'minecraft:tall_seagrass',
  'minecraft:kelp', 'minecraft:bubble_column', 'minecraft:structure_void',
]);
const DIR_NAMES = ['南', '西南', '西', '西北', '北', '東北', '東', '東南'];

const sleep = (ticks) => new Promise((r) => system.runTimeout(r, Math.max(1, ticks)));
const runJob = (gen) => new Promise((resolve, reject) => {
  system.runJob((function* () {
    try { yield* gen; resolve(); } catch (e) { reject(e); }
  })());
});
const busy = new Set();

// ───────────── 幾何 ─────────────

function dims(ship, r) {
  const [X, Y, Z] = ship.size;
  return r % 2 ? [Z, Y, X] : [X, Y, Z];
}

function rotXZ(ship, r, lx, lz) {
  const [X, , Z] = ship.size;
  switch (((r % 4) + 4) % 4) {
    case 0: return [lx, lz];
    case 1: return [Z - 1 - lz, lx];
    case 2: return [X - 1 - lx, Z - 1 - lz];
    default: return [lz, X - 1 - lx];
  }
}

function toWorld(ship, a, lx, ly, lz) {
  const [rx, rz] = rotXZ(ship, a.r, lx, lz);
  return { x: a.ox + rx, y: a.oy + ly, z: a.oz + rz };
}

function headingOf(yaw) {
  return ((Math.round((yaw + 180) / 90) % 4) + 4) % 4;
}

function wrapYaw(y) {
  let v = ((y + 180) % 360 + 360) % 360 - 180;
  return v === -180 ? 180 : v;
}

function forward(yaw) {
  const t = (yaw * Math.PI) / 180;
  return { x: -Math.sin(t), z: Math.cos(t) };
}

function originFor(ship, r, pivotBlock, seaY) {
  const [prx, prz] = rotXZ(ship, r, ship.pivot[0], ship.pivot[1]);
  return { ox: pivotBlock.x - prx, oy: seaY - ship.waterY, oz: pivotBlock.z - prz };
}

function insideBox(ship, a, p, margin = 1) {
  const [dx, dy, dz] = dims(ship, a.r);
  return p.x >= a.ox - margin && p.x < a.ox + dx + margin && p.y >= a.oy - margin && p.y < a.oy + dy + margin &&
    p.z >= a.oz - margin && p.z < a.oz + dz + margin;
}

let maskCache = {};
function maskOf(ship) {
  if (maskCache[ship.structure]) return maskCache[ship.structure];
  const [X, Y, Z] = ship.size;
  const m = new Uint8Array(X * Y * Z);
  const R = ship.runs;
  for (let i = 0; i < R.length; i += 4) {
    for (let z = R[i + 2]; z <= R[i + 3]; z++) m[(R[i] * Y + R[i + 1]) * Z + z] = 1;
  }
  maskCache[ship.structure] = m;
  return m;
}

// ───────────── 紀錄 ─────────────

function loadAnchors() {
  const out = [];
  for (const id of world.getDynamicPropertyIds()) {
    if (!id.startsWith(ANCHOR_PREFIX)) continue;
    try { out.push(JSON.parse(world.getDynamicProperty(id))); } catch { world.setDynamicProperty(id, undefined); }
  }
  return out;
}

function saveAnchor(a) { world.setDynamicProperty(ANCHOR_PREFIX + a.id, JSON.stringify(a)); }
function dropAnchorRecord(id) { world.setDynamicProperty(ANCHOR_PREFIX + id, undefined); }

function newId() {
  const n = (world.getDynamicProperty(NEXT_ID) ?? 1);
  world.setDynamicProperty(NEXT_ID, n + 1);
  return n;
}

const states = new Map();   // entity.id → 航行狀態
function stateOf(e) {
  let s = states.get(e.id);
  if (!s) {
    try { s = JSON.parse(e.getDynamicProperty(STATE) ?? 'null'); } catch { s = null; }
    if (!s) {   // 用 /summon 直接叫出來的船：當成全新的船
      const key = Object.keys(SHIPS).find((k) => SHIPS[k].entity === e.typeId);
      s = { id: newId(), key, struct: SHIPS[key]?.structure, rs: 0, yaw: e.getRotation().y, speed: 0, baseY: e.location.y };
    }
    s.speed = s.speed ?? 0;
    states.set(e.id, s);
  }
  return s;
}
function saveState(e, s) { try { e.setDynamicProperty(STATE, JSON.stringify(s)); } catch { /* 實體已消失 */ } }

// ───────────── 方塊操作（分批） ─────────────

function* clearShip(dim, ship, a) {
  const R = ship.runs;
  const sea = a.oy + ship.waterY;
  let n = 0;
  for (let i = R.length - 4; i >= 0; i -= 4) {   // 由上往下清，少一點掉落物
    const p0 = toWorld(ship, a, R[i], R[i + 1], R[i + 2]);
    const p1 = toWorld(ship, a, R[i], R[i + 1], R[i + 3]);
    try {
      dim.fillBlocks(new BlockVolume(p0, p1), p0.y <= sea ? 'minecraft:water' : 'minecraft:air', { ignoreChunkBoundErrors: true });
    } catch { /* 區塊未載入 */ }
    if (++n % 40 === 0) yield;
  }
}

/** 船身會占到的格子都是水或空氣嗎？回傳 { ok, bad, unloaded } */
function* checkFootprint(dim, ship, a, result) {
  const R = ship.runs;
  let n = 0;
  result.ok = true;
  for (let i = 0; i < R.length; i += 4) {
    for (let z = R[i + 2]; z <= R[i + 3]; z++) {
      const p = toWorld(ship, a, R[i], R[i + 1], z);
      let b;
      try { b = dim.getBlock(p); } catch { b = undefined; }
      if (!b) { result.ok = false; result.unloaded = true; return; }
      if (!PASSABLE.has(b.typeId)) { result.ok = false; result.bad = { ...p, id: b.typeId }; return; }
      if (++n % 1500 === 0) yield;
    }
  }
}

/** 把擷取下來的結構中「不屬於船」的格子設成結構空位，放回時才不會蓋掉周圍地形。 */
function* voidOutside(structure, ship, rs) {
  const [X, Y, Z] = ship.size;
  const m = maskOf(ship);
  let n = 0;
  for (let x = 0; x < X; x++) {
    for (let y = 0; y < Y; y++) {
      for (let z = 0; z < Z; z++) {
        if (m[(x * Y + y) * Z + z]) continue;
        const [rx, rz] = rotXZ(ship, rs, x, z);
        structure.setBlockPermutation({ x: rx, y, z: rz }, undefined);
        if (++n % 2500 === 0) yield;
      }
    }
  }
}

function killDrops(dim, ship, a) {
  const [dx, dy, dz] = dims(ship, a.r);
  try {
    for (const it of dim.getEntities({ type: 'minecraft:item', location: { x: a.ox - 2, y: a.oy - 2, z: a.oz - 2 }, volume: { x: dx + 4, y: dy + 4, z: dz + 4 } })) it.remove();
  } catch { /* 無妨 */ }
}

function probeOk(dim, ship, a) {
  const p = ship.probes[0];
  if (!p) return true;
  try { return dim.getBlock(toWorld(ship, a, p[0], p[1], p[2]))?.typeId === p[3]; } catch { return false; }
}

/** 放回方塊船；結構 Rotate90／270 的實際方向第一次放時用探針方塊確認，錯了自動校正。 */
async function placeShip(dim, ship, a) {
  const rel = ((a.r - a.rs) % 4 + 4) % 4;
  const swap = !!world.getDynamicProperty(ROT_SWAP);
  const enumIdx = swap ? (4 - rel) % 4 : rel;
  world.structureManager.place(a.struct, dim, { x: a.ox, y: a.oy, z: a.oz }, { rotation: ROT_ENUM[enumIdx] });
  await sleep(2);
  if (probeOk(dim, ship, a) || rel % 2 === 0) return probeOk(dim, ship, a);
  const alt = { ...a, r: (a.r + 2) % 4 };
  if (!probeOk(dim, ship, alt)) return false;
  // 90°／270° 方向跟假設相反：記下來、清掉放錯的、重放
  world.setDynamicProperty(ROT_SWAP, !swap);
  await runJob(clearShip(dim, ship, alt));
  world.structureManager.place(a.struct, dim, { x: a.ox, y: a.oy, z: a.oz }, { rotation: ROT_ENUM[(enumIdx + 2) % 4] });
  await sleep(2);
  killDrops(dim, ship, a);
  return probeOk(dim, ship, a);
}

// ───────────── 起錨：方塊 → 實體 ─────────────

async function raiseAnchor(player, a) {
  const ship = SHIPS[a.key];
  if (!ship || busy.has(a.id)) return;
  busy.add(a.id);
  const dim = world.getDimension(a.dim);
  try {
    const [dx, dy, dz] = dims(ship, a.r);
    const from = { x: a.ox, y: a.oy, z: a.oz };
    const to = { x: a.ox + dx - 1, y: a.oy + dy - 1, z: a.oz + dz - 1 };
    const sid = `eason_ship:s${a.id}_${system.currentTick}`;
    player.onScreenDisplay.setActionBar('§e起錨中……正在收起船身');
    const st = world.structureManager.createFromWorld(sid, dim, from, to, { includeEntities: false, includeBlocks: true, saveMode: StructureSaveMode.World });
    await runJob(voidOutside(st, ship, a.r));
    st.saveToWorld();
    if (a.struct !== ship.structure) {
      try { world.structureManager.delete(a.struct); } catch { /* 舊的已不存在 */ }
    }

    const onboard = dim.getPlayers({ location: { x: a.ox - 1, y: a.oy - 1, z: a.oz - 1 }, volume: { x: dx + 2, y: dy + 2, z: dz + 2 } });
    const [pwx, pwz] = rotXZ(ship, a.r, ship.pivot[0], ship.pivot[1]);
    const baseY = a.oy + ship.waterY + 1;
    const e = dim.spawnEntity(ship.entity, { x: a.ox + pwx + 0.5, y: baseY, z: a.oz + pwz + 0.5 });
    const s = { id: a.id, key: a.key, struct: sid, rs: a.r, yaw: YAW_OF[a.r], speed: 0, baseY };
    e.setRotation({ x: 0, y: s.yaw });
    states.set(e.id, s);
    saveState(e, s);
    const ride = e.getComponent('minecraft:rideable');
    const order = [player, ...onboard.filter((p) => p.id !== player.id)];
    for (const p of order) {
      try { ride?.addRider(p); } catch { /* 座位滿了 */ }
    }
    dropAnchorRecord(a.id);

    await runJob(clearShip(dim, ship, a));
    await sleep(3);
    killDrops(dim, ship, a);
    player.onScreenDisplay.setActionBar('§a起錨完成！W 加速、S 減速、A/D 轉舵；手持船舵按使用鍵拋錨');
  } catch (err) {
    player.sendMessage(`§c起錨失敗：${err}`);
    console.warn('[ship] raise failed', err, err?.stack);
  } finally {
    busy.delete(a.id);
  }
}

// ───────────── 拋錨：實體 → 方塊 ─────────────

async function dropAnchor(player, e) {
  const s = stateOf(e);
  const ship = SHIPS[s.key];
  if (!ship || busy.has(s.id)) return;
  busy.add(s.id);
  const dim = e.dimension;
  try {
    s.speed = 0;
    const r = headingOf(s.yaw);
    const pivot = { x: Math.floor(e.location.x), z: Math.floor(e.location.z) };
    const seaY = Math.round(s.baseY) - 1;
    const o = originFor(ship, r, pivot, seaY);
    const a = { id: s.id, key: s.key, dim: dim.id, ...o, r, struct: s.struct, rs: s.rs };
    const chk = {};
    player.onScreenDisplay.setActionBar('§e檢查錨地……');
    await runJob(checkFootprint(dim, ship, a, chk));
    if (!chk.ok) {
      player.sendMessage(chk.unloaded
        ? '§c這裡有區塊還沒載入，靠近一點再拋錨。'
        : `§c這裡不能拋錨：船身會撞到 ${chk.bad.id.replace('minecraft:', '')}（${chk.bad.x}, ${chk.bad.y}, ${chk.bad.z}）。換到更開闊、更深的海面。`);
      return;
    }
    const ride = e.getComponent('minecraft:rideable');
    const riders = ride ? ride.getRiders() : [];
    ride?.ejectRiders();
    const ok = await placeShip(dim, ship, a);
    const deck = toWorld(ship, a, ship.pivot[0], ship.deckY, ship.pivot[1]);
    riders.forEach((p, i) => {
      const off = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1]][i % 8];
      try { p.teleport({ x: deck.x + 0.5 + off[0], y: deck.y, z: deck.z + 0.5 + off[1] }, { rotation: { x: 0, y: YAW_OF[r] } }); } catch { /* 無妨 */ }
    });
    states.delete(e.id);
    e.remove();
    saveAnchor(a);
    player.onScreenDisplay.setActionBar(ok ? '§a已拋錨，船身變回方塊，可以下船進艙。' : '§e已拋錨（找不到探針方塊，請確認船有沒有放好）');
  } catch (err) {
    player.sendMessage(`§c拋錨失敗：${err}`);
    console.warn('[ship] drop failed', err, err?.stack);
  } finally {
    busy.delete(s.id);
  }
}

// ───────────── 新船與登記 ─────────────

function findSea(dim, x, z, yTop, yBottom) {
  for (let y = yTop; y >= yBottom; y--) {
    let b;
    try { b = dim.getBlock({ x, y, z }); } catch { return undefined; }
    if (!b) return undefined;
    if (b.typeId === 'minecraft:water') {
      const up = dim.getBlock({ x, y: y + 1, z });
      if (up && (up.isAir || up.typeId === 'minecraft:air')) return y;
    }
  }
  return undefined;
}

async function spawnNewShip(player, key) {
  const ship = SHIPS[key];
  const dim = player.dimension;
  const r = headingOf(player.getRotation().y);
  const f = [[0, -1], [1, 0], [0, 1], [-1, 0]][r];
  const back = ship.size[2] - 1 - ship.pivot[1];         // 樞紐到船尾的距離
  const dist = back + 5;
  const pivot = { x: Math.floor(player.location.x) + f[0] * dist, z: Math.floor(player.location.z) + f[1] * dist };
  const py = Math.floor(player.location.y);
  const seaY = findSea(dim, pivot.x, pivot.z, py + 6, py - 40);
  if (seaY === undefined) {
    player.sendMessage(`§c前方 ${dist} 格的地方找不到海面。面向開闊的海再試一次。`);
    return;
  }
  const a = { id: newId(), key, dim: dim.id, ...originFor(ship, r, pivot, seaY), r, struct: ship.structure, rs: 0 };
  const chk = {};
  await runJob(checkFootprint(dim, ship, a, chk));
  if (!chk.ok) {
    player.sendMessage(chk.unloaded ? '§c那裡的區塊還沒載入。' : `§c那裡放不下：會撞到 ${chk.bad.id.replace('minecraft:', '')}（${chk.bad.x}, ${chk.bad.y}, ${chk.bad.z}）。需要水深至少 6 格的開闊海面。`);
    return;
  }
  const ok = await placeShip(dim, ship, a);
  saveAnchor(a);
  player.sendMessage(`§a${ship.name}已停泊在前方海面（${a.ox}, ${a.oy}, ${a.oz}）。走上甲板，手持船舵按使用鍵就能起錨。${ok ? '' : '§e（探針方塊檢查沒通過，請看看船有沒有放好）'}`);
}

/** 找玩家附近用別的方式（建築包、放置台、結構方塊）放好的船，登記成可航行。 */
async function registerExisting(player) {
  const dim = player.dimension;
  const L = player.location;
  for (const [key, ship] of Object.entries(SHIPS)) {
    const [p0, p1] = ship.probes;
    if (!p0 || !p1) continue;
    const vol = new BlockVolume({ x: Math.floor(L.x) - 40, y: Math.floor(L.y) - 20, z: Math.floor(L.z) - 40 },
      { x: Math.floor(L.x) + 40, y: Math.floor(L.y) + 30, z: Math.floor(L.z) + 40 });
    let hits;
    try { hits = dim.getBlocks(vol, { includeTypes: [p0[3]] }, true); } catch (err) { console.warn('[ship] search', err); continue; }
    for (const loc of hits.getBlockLocationIterator()) {
      for (let r = 0; r < 4; r++) {
        const [rx, rz] = rotXZ(ship, r, p0[0], p0[2]);
        const a = { id: 0, key, dim: dim.id, ox: loc.x - rx, oy: loc.y - p0[1], oz: loc.z - rz, r, struct: ship.structure, rs: 0 };
        if (!ship.probes.every((p) => dim.getBlock(toWorld(ship, a, p[0], p[1], p[2]))?.typeId === p[3])) continue;
        if (loadAnchors().some((b) => b.dim === a.dim && b.ox === a.ox && b.oy === a.oy && b.oz === a.oz)) {
          player.sendMessage('§e這艘船已經登記過了，直接起錨就可以。');
          return;
        }
        a.id = newId();
        saveAnchor(a);
        player.sendMessage(`§a找到${ship.name}（原點 ${a.ox}, ${a.oy}, ${a.oz}，船首朝${['北', '東', '南', '西'][r]}），已登記。站上甲板用船舵起錨。`);
        return;
      }
    }
  }
  player.sendMessage('§c附近 40 格內沒找到可以登記的船。請站在船上或船旁再試。');
}

// ───────────── 船舵 ─────────────

function shipsNear(player, range) {
  return player.dimension.getEntities({ families: [FAMILY], location: player.location, maxDistance: range });
}

async function useWheel(player) {
  const riding = player.getComponent('minecraft:riding')?.entityRidingOn;
  if (riding && riding.matches({ families: [FAMILY] })) {
    await dropAnchor(player, riding);
    return;
  }
  const anchored = loadAnchors().find((a) => a.dim === player.dimension.id && SHIPS[a.key] && insideBox(SHIPS[a.key], a, player.location));
  if (anchored) {
    const ship = SHIPS[anchored.key];
    const inv = !!player.getDynamicProperty('ship_invert');
    const res = await new ActionFormData().title(ship.name)
      .body('船停泊中。起錨後整艘船會變成可以駕駛的實體，船上的玩家都會一起坐上去。\n航行時：W 加速、S 減速／倒退、A/D 轉舵，跳下船按蹲下。\n要再停下來，手持船舵按使用鍵拋錨。')
      .button('§l起錨出航')
      .button(`A/D 轉舵方向：${inv ? '反轉' : '正常'}（點一下切換）`)
      .button('取消')
      .show(player);
    if (res.canceled) return;
    if (res.selection === 0) await raiseAnchor(player, anchored);
    else if (res.selection === 1) {
      player.setDynamicProperty('ship_invert', !inv);
      player.sendMessage(`轉舵方向改為：${!inv ? '反轉' : '正常'}`);
    }
    return;
  }
  const near = shipsNear(player, 48);
  if (near.length) {
    const ride = near[0].getComponent('minecraft:rideable');
    if (ride?.addRider(player)) {
      player.onScreenDisplay.setActionBar('§a登船！');
      return;
    }
  }
  const keys = Object.keys(SHIPS);
  const form = new ActionFormData().title('船舵').body('附近沒有停泊的船。要做什麼？');
  for (const k of keys) form.button(`在前方海面放下新的${SHIPS[k].name}`);
  form.button('登記附近已經放好的船');
  form.button('取消');
  const res = await form.show(player);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection < keys.length) {
    const ok = await new MessageFormData().title('放下新船')
      .body(`會在你面向的方向、大約 ${SHIPS[keys[res.selection]].size[2] - SHIPS[keys[res.selection]].pivot[1] + 5} 格外的海面放一艘${SHIPS[keys[res.selection]].name}（船首朝你面向的方向）。\n需要開闊、水深至少 6 格的海面。`)
      .button1('放下').button2('取消').show(player);
    if (ok.selection === 0) await spawnNewShip(player, keys[res.selection]);
  } else if (res.selection === keys.length) {
    await registerExisting(player);
  }
}

world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== WHEEL) return;
  const p = ev.source;
  system.run(() => useWheel(p).catch((err) => { p.sendMessage(`§c船舵出錯：${err}`); console.warn('[ship]', err, err?.stack); }));
});

world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const p = ev.player;
  if (p.getDynamicProperty('ship_got_wheel')) return;
  p.setDynamicProperty('ship_got_wheel', true);
  p.getComponent('minecraft:inventory')?.container?.addItem(new ItemStack(WHEEL, 1));
});

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const p = ev.sourceEntity;
  if (ev.id === 'ship:wheel' && p?.typeId === 'minecraft:player') {
    p.getComponent('minecraft:inventory')?.container?.addItem(new ItemStack(WHEEL, 1));
  } else if (ev.id === 'ship:spawn' && p?.typeId === 'minecraft:player') {
    const key = SHIPS[ev.message.trim()] ? ev.message.trim() : Object.keys(SHIPS)[0];
    spawnNewShip(p, key).catch((err) => p.sendMessage(`§c${err}`));
  }
});

// ───────────── 航行 ─────────────

function blockedAhead(e, ship, s) {
  const dir = forward(s.yaw);
  const side = { x: -dir.z, z: dir.x };
  // 從船首（或船尾）往前一整段都取樣，薄牆、碼頭也擋得住；船首斜桅高出水面，所以也看水面上方
  const sgn = s.speed > 0 ? 1 : -1;
  const tip = s.speed > 0 ? ship.pivot[1] : ship.size[2] - 1 - ship.pivot[1];
  const far = tip + 2.5 + Math.abs(s.speed) * 10;
  const sea = Math.round(s.baseY) - 1;
  for (let d = tip - 12; d <= far; d += 1.5) {
    for (const lat of [-2, 0, 2]) {
      for (const dy of [-3, 0, 4]) {
        const p = { x: e.location.x + dir.x * d * sgn + side.x * lat, y: sea + dy, z: e.location.z + dir.z * d * sgn + side.z * lat };
        let b;
        try { b = e.dimension.getBlock(p); } catch { return true; }
        if (!b || !PASSABLE.has(b.typeId)) return true;
      }
    }
  }
  return false;
}

function tickShip(e) {
  const s = stateOf(e);
  const ship = SHIPS[s.key];
  if (!ship || busy.has(s.id)) return;
  const ride = e.getComponent('minecraft:rideable');
  const riders = ride ? ride.getRiders() : [];
  const driver = riders.find((r) => r.typeId === 'minecraft:player');
  let throttle = 0, steer = 0;
  if (driver) {
    try {
      const mv = driver.inputInfo.getMovementVector();
      throttle = mv.y; steer = mv.x;
    } catch { /* 舊版沒有 inputInfo */ }
    if (driver.getDynamicProperty('ship_invert')) steer = -steer;
  }
  if (throttle > 0.3) s.speed = Math.min(MAX_SPEED, s.speed + ACCEL);
  else if (throttle < -0.3) s.speed = Math.max(MAX_REVERSE, s.speed - ACCEL * 1.5);
  else { s.speed *= 0.985; if (Math.abs(s.speed) < 0.004) s.speed = 0; }

  if (Math.abs(steer) > 0.3) {
    const rate = 0.25 + 1.1 * Math.min(1, Math.abs(s.speed) / MAX_SPEED);
    s.yaw = wrapYaw(s.yaw - Math.sign(steer) * rate);    // A（x>0）往左＝yaw 變小
  }
  // 擱淺檢查：平常每 4 tick 一次；擱淺過的方向每 tick 都查，避免一點一點往前擠
  const dirNow = Math.sign(s.speed);
  if (dirNow !== 0 && (s.stuck === dirNow || system.currentTick % 4 === 0)) {
    if (blockedAhead(e, ship, s)) {
      s.speed = 0;
      if (s.stuck !== dirNow) driver?.onScreenDisplay.setActionBar('§c前方擱淺！倒退（S）或轉向再走');
      s.stuck = dirNow;
    } else if (s.stuck === dirNow) {
      s.stuck = 0;
    }
  }
  e.setRotation({ x: 0, y: s.yaw });
  const f = forward(s.yaw);
  const loc = e.location;
  if (s.tp) {   // 備用：impulse 推不動時改用傳送
    if (s.speed !== 0) e.teleport({ x: loc.x + f.x * s.speed, y: s.baseY, z: loc.z + f.z * s.speed }, { rotation: { x: 0, y: s.yaw } });
  } else {
    e.clearVelocity();
    e.applyImpulse({ x: f.x * s.speed, y: (s.baseY - loc.y) * 0.3, z: f.z * s.speed });
    // 推了 20 tick 卻幾乎沒動 → 改用傳送
    s.trackT = (s.trackT ?? 0) + 1;
    s.trackD = (s.trackD ?? 0) + Math.abs(s.speed);
    if (s.trackT === 1) s.trackFrom = { x: loc.x, z: loc.z };
    if (s.trackT >= 20) {
      const moved = Math.hypot(loc.x - s.trackFrom.x, loc.z - s.trackFrom.z);
      if (s.trackD > 2 && moved < s.trackD * 0.1) { s.tp = true; console.warn('[ship] impulse 無效，改用傳送移動'); }
      s.trackT = 0; s.trackD = 0;
    }
  }
  if (driver && system.currentTick % 10 === 0) {
    const kn = Math.abs(s.speed) * 20 * 1.944;
    const dir = DIR_NAMES[((Math.round(s.yaw / 45) % 8) + 8) % 8];
    driver.onScreenDisplay.setActionBar(`${ship.name}｜航速 ${kn.toFixed(1)} 節${s.speed < 0 ? '（倒退）' : ''}｜船首朝${dir}｜W 加速 S 減速 A/D 轉舵｜船舵：拋錨`);
  }
  if (system.currentTick % 40 === 0) saveState(e, s);
}

system.runInterval(() => {
  for (const id of ['minecraft:overworld', 'minecraft:nether', 'minecraft:the_end']) {
    let list;
    try { list = world.getDimension(id).getEntities({ families: [FAMILY] }); } catch { continue; }
    for (const e of list) {
      try { tickShip(e); } catch (err) { console.warn('[ship] tick', err); }
    }
  }
}, 1);

world.afterEvents.entityRemove.subscribe((ev) => states.delete(ev.removedEntityId));
