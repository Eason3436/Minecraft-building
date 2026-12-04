import { T, step, registerStructure, entities, world } from './mc.js';
import { UI } from './ui.js';
import { SHIPS } from '../BP/scripts/ships_data.js';
const swap = process.argv[2] === 'swap';
T.swapGame = swap;
const ship = SHIPS.carrack; const [X, Y, Z] = ship.size;
const mask = new Set(); const R = ship.runs;
for (let i = 0; i < R.length; i += 4) for (let z = R[i + 2]; z <= R[i + 3]; z++) mask.add(`${R[i]},${R[i + 1]},${z}`);
const probeAt = new Map(ship.probes.map((p) => [`${p[0]},${p[1]},${p[2]}`, p[3]])); const probeTypes = new Set(ship.probes.map((p) => p[3]));
registerStructure(ship.structure, ship.size, (x, y, z) => { const k = `${x},${y},${z}`; return mask.has(k) ? (probeAt.get(k) ?? 'cell:' + k) : null; });
await import('./main_t.js');
const msgs = [];
let mv = { x: 0, y: 0 };
const player = { typeId: 'minecraft:player', id: 'p1', location: { x: 0.5, y: 63, z: 0.5 }, rot: { x: 0, y: 180 }, dp: {},
  getRotation() { return this.rot; }, dimension: world.getDimension(), onScreenDisplay: { setActionBar: (t) => msgs.push('[bar] ' + t) },
  sendMessage: (t) => msgs.push(t), getComponent(c) { return c === 'minecraft:riding' && this.ridingOn ? { entityRidingOn: this.ridingOn } : undefined; },
  getDynamicProperty(k) { return this.dp[k]; }, setDynamicProperty(k, v) { this.dp[k] = v; }, inputInfo: { getMovementVector: () => mv }, teleport(p) { this.location = p; } };
T.player = player;
const use = async () => { T.itemUse({ itemStack: { typeId: 'eason:ship_wheel' }, source: player }); await step(400); };
function rot(r, x, z) { switch (r) { case 0: return [x, z]; case 1: return [Z - 1 - z, x]; case 2: return [X - 1 - x, Z - 1 - z]; default: return [z, X - 1 - x]; } }
function verify(a, label) {
  let bad = 0, n = 0;
  for (const k of mask) {
    const [x, y, z] = k.split(',').map(Number); const [rx, rz] = rot(a.r, x, z);
    const t = T.blocks.get(`${a.ox + rx},${a.oy + y},${a.oz + rz}`);
    const want = probeAt.get(k) ?? 'cell:' + k; n++;
    if (t !== want) { if (bad < 3) console.log('  mismatch', k, t, want); bad++; }
  }
  const stray = [...T.blocks.entries()].filter(([k, v]) => v.startsWith('cell:') || probeTypes.has(v)).length - (n - bad);
  console.log(label, `r=${a.r} origin=(${a.ox},${a.oy},${a.oz})`, bad ? `錯 ${bad}/${n}` : `全部 ${n} 格正確`, stray ? `多餘 ${stray}` : '無殘留');
  return !bad && !stray;
}
const anchors = () => world.getDynamicPropertyIds().filter((k) => k.startsWith('ship_anchor:')).map((k) => JSON.parse(world.getDynamicProperty(k)));
// 1) 放新船（面向北）
UI.answers = [0, 0]; await use();
let a = anchors()[0]; console.log(msgs.splice(0).join('\n'));
let ok = verify(a, '放新船');
// 2) 走上甲板起錨
const deck = (a) => { const [rx, rz] = rot(a.r, ship.pivot[0], ship.pivot[1]); return { x: a.ox + rx + 0.5, y: a.oy + ship.deckY, z: a.oz + rz + 0.5 }; };
player.location = deck(a);
UI.answers = [0]; await use();
const e = entities.find((x) => x.valid);
const left = [...T.blocks.values()].filter((v) => v.startsWith('cell:')).length;
console.log('起錨：實體', e?.typeId, 'yaw', e?.rot.y, '位置', e?.location, '騎乘', player.ridingOn === e, '世界殘留船格', left, anchors().length ? '停泊紀錄仍在!' : '停泊紀錄已清');
ok = ok && e && player.ridingOn === e && left === 0;
// 3) 往前開 120 tick，再左轉 90 tick，再開
mv = { x: 0, y: 1 }; const p0 = { ...e.location }; await step(120);
console.log('直行後', e.location, '位移 z', (e.location.z - p0.z).toFixed(1));
mv = { x: 1, y: 1 }; for (let i = 0; i < 9; i++) { await step(10); process.stdout.write(e.rot.y.toFixed(1) + ' '); } console.log('左轉後 yaw', e.rot.y.toFixed(1));
mv = { x: 0, y: 0 }; await step(200);
console.log(msgs.splice(0).filter((m) => !m.startsWith('[bar] 聖')).slice(-5).join('\n'));
// 4) 拋錨
await use();
a = anchors()[0]; console.log(msgs.splice(0).join('\n'));
ok = verify(a, '拋錨後') && ok;
console.log('玩家位置', player.location, '實體還在?', e.valid, '旋轉校正', world.getDynamicProperty('ship_rot_swap'));
// 5) 再起錨＋拋錨一次（用擷取的結構，rs≠0）
player.location = deck(a); UI.answers = [0]; await use();
const e2 = entities.find((x) => x.valid);
mv = { x: -1, y: 1 }; await step(160); mv = { x: 0, y: 0 }; await step(200);
await use(); a = anchors()[0]; console.log(msgs.splice(0).filter((m) => !m.startsWith('[bar] 聖')).join('\n'));
ok = verify(a, '第二次拋錨') && ok;
console.log(ok ? 'PASS' : 'FAIL');
