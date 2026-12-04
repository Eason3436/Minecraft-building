// 假的 @minecraft/server：方塊世界、結構管理、實體（只為了測試腳本邏輯）
export const StructureRotation = { None: 'None', Rotate90: 'Rotate90', Rotate180: 'Rotate180', Rotate270: 'Rotate270' };
export const StructureSaveMode = { Memory: 'Memory', World: 'World' };
export class BlockVolume { constructor(from, to) { this.from = from; this.to = to; } }
export class ItemStack { constructor(t, n) { this.typeId = t; this.amount = n; } }
const blocks = new Map();
const K = (p) => `${p.x},${p.y},${p.z}`;
export const T = { blocks, swapGame: false, ticks: 0, log: [] };
const SEA = 62;
function getType(p) { return blocks.get(K(p)) ?? (p.y <= SEA ? 'minecraft:water' : 'minecraft:air'); }
const props = new Map();
const entities = [];
let eid = 0;
const timeouts = [];
export const system = {
  get currentTick() { return T.ticks; },
  run(cb) { timeouts.push([T.ticks, cb]); },
  runTimeout(cb, d) { timeouts.push([T.ticks + d, cb]); },
  runInterval(cb) { T.interval = cb; },
  runJob(gen) { T.jobs = T.jobs || []; T.jobs.push(gen); },
  afterEvents: { scriptEventReceive: { subscribe() {} } },
};
export async function step(n = 1) {
  for (let i = 0; i < n; i++) {
    T.ticks++;
    for (const j of [...(T.jobs || [])]) { const r = j.next(); if (r.done) T.jobs.splice(T.jobs.indexOf(j), 1); }
    for (const t of [...timeouts]) if (t[0] <= T.ticks) { timeouts.splice(timeouts.indexOf(t), 1); t[1](); }
    if (T.interval) T.interval();
    await new Promise((r) => setImmediate(r));
  }
}
class Block { constructor(p) { this.location = p; this.typeId = getType(p); this.isAir = this.typeId === 'minecraft:air'; } }
const structs = new Map();
function rot(r, X, Z, x, z) { switch (r) { case 0: return [x, z]; case 1: return [Z - 1 - z, x]; case 2: return [X - 1 - x, Z - 1 - z]; default: return [z, X - 1 - x]; } }
const dimension = {
  id: 'minecraft:overworld',
  getBlock(p) { p = { x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }; return new Block(p); },
  fillBlocks(v, t) {
    for (let x = Math.min(v.from.x, v.to.x); x <= Math.max(v.from.x, v.to.x); x++)
      for (let y = Math.min(v.from.y, v.to.y); y <= Math.max(v.from.y, v.to.y); y++)
        for (let z = Math.min(v.from.z, v.to.z); z <= Math.max(v.from.z, v.to.z); z++) blocks.set(K({ x, y, z }), t);
  },
  getEntities(q) { return entities.filter((e) => e.valid && (!q.families || q.families.includes('eason_ship')) && (!q.type || q.type === e.typeId)); },
  getPlayers() { return [T.player]; },
  spawnEntity(id, loc) { const e = new Entity(id, loc); entities.push(e); return e; },
  getBlocks() { return { getBlockLocationIterator: function* () {} }; },
};
class Entity {
  constructor(id, loc) { this.typeId = id; this.id = 'e' + (++eid); this.location = { ...loc }; this.rot = { x: 0, y: 0 }; this.valid = true; this.dp = {}; this.vel = { x: 0, y: 0, z: 0 }; this.riders = []; this.dimension = dimension; }
  setRotation(r) { this.rot = r; } getRotation() { return this.rot; }
  getDynamicProperty(k) { return this.dp[k]; } setDynamicProperty(k, v) { this.dp[k] = v; }
  clearVelocity() { this.vel = { x: 0, y: 0, z: 0 }; }
  applyImpulse(v) { this.vel = { x: this.vel.x + v.x, y: this.vel.y + v.y, z: this.vel.z + v.z }; this.location.x += this.vel.x; this.location.y += this.vel.y; this.location.z += this.vel.z; }
  teleport(p) { this.location = { ...p }; }
  remove() { this.valid = false; }
  matches(q) { return q.families?.includes('eason_ship') && this.typeId.startsWith('eason:'); }
  getComponent(c) {
    const self = this;
    if (c === 'minecraft:rideable') return { addRider(p) { self.riders.push(p); p.ridingOn = self; return true; }, getRiders() { return self.riders; }, ejectRiders() { self.riders.forEach((p) => (p.ridingOn = undefined)); self.riders = []; } };
    return undefined;
  }
}
export const world = {
  getDimension(id) { return !id || id === 'minecraft:overworld' ? dimension : { getEntities: () => [] }; },
  getDynamicPropertyIds() { return [...props.keys()]; },
  getDynamicProperty(k) { return props.get(k); },
  setDynamicProperty(k, v) { if (v === undefined) props.delete(k); else props.set(k, v); },
  structureManager: {
    createFromWorld(id, dim, from, to) {
      const sx = to.x - from.x + 1, sy = to.y - from.y + 1, sz = to.z - from.z + 1;
      const cells = new Map();
      for (let x = 0; x < sx; x++) for (let y = 0; y < sy; y++) for (let z = 0; z < sz; z++) cells.set(`${x},${y},${z}`, getType({ x: from.x + x, y: from.y + y, z: from.z + z }));
      const s = { id, size: { x: sx, y: sy, z: sz }, cells, setBlockPermutation(l, p) { if (p === undefined) cells.set(`${l.x},${l.y},${l.z}`, null); }, saveToWorld() {} };
      structs.set(id, s); return s;
    },
    place(id, dim, loc, opt) {
      const s = structs.get(id);
      let r = ['None', 'Rotate90', 'Rotate180', 'Rotate270'].indexOf(opt.rotation);
      if (T.swapGame && r % 2) r = 4 - r;
      for (const [k, t] of s.cells) {
        if (t === null) continue;
        const [x, y, z] = k.split(',').map(Number);
        const [rx, rz] = rot(r, s.size.x, s.size.z, x, z);
        blocks.set(K({ x: loc.x + rx, y: loc.y + y, z: loc.z + rz }), t);
      }
    },
    delete(id) { structs.delete(id); },
    get(id) { return structs.get(id); },
  },
  afterEvents: { itemUse: { subscribe(cb) { T.itemUse = cb; } }, playerSpawn: { subscribe() {} }, entityRemove: { subscribe() {} } },
};
export function registerStructure(id, size, typeAt) {
  const cells = new Map();
  for (let x = 0; x < size[0]; x++) for (let y = 0; y < size[1]; y++) for (let z = 0; z < size[2]; z++) cells.set(`${x},${y},${z}`, typeAt(x, y, z));
  structs.set(id, { id, size: { x: size[0], y: size[1], z: size[2] }, cells });
}
export { entities, dimension };
