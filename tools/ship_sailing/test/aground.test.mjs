import { T, step, registerStructure, entities, world } from './mc.js';
import { UI } from './ui.js';
import { SHIPS } from '../BP/scripts/ships_data.js';
T.swapGame = process.argv[2] === 'swap';
const ship = SHIPS.carrack; const [X, Y, Z] = ship.size;
const mask = new Set(); const R = ship.runs;
for (let i = 0; i < R.length; i += 4) for (let z = R[i + 2]; z <= R[i + 3]; z++) mask.add(`${R[i]},${R[i + 1]},${z}`);
const probeAt = new Map(ship.probes.map((p) => [`${p[0]},${p[1]},${p[2]}`, p[3]]));
registerStructure(ship.structure, ship.size, (x, y, z) => { const k = `${x},${y},${z}`; return mask.has(k) ? (probeAt.get(k) ?? 'cell:' + k) : null; });
await import('./main_t.js');
const msgs = []; let mv = { x: 0, y: 0 };
const player = { typeId: 'minecraft:player', id: 'p1', location: { x: 0.5, y: 63, z: 0.5 }, rot: { x: 0, y: -90 }, dp: {},
  getRotation() { return this.rot; }, dimension: world.getDimension(), onScreenDisplay: { setActionBar: (t) => msgs.push('[bar] ' + t) },
  sendMessage: (t) => msgs.push(t), getComponent(c) { return c === 'minecraft:riding' && this.ridingOn ? { entityRidingOn: this.ridingOn } : undefined; },
  getDynamicProperty(k) { return this.dp[k]; }, setDynamicProperty(k, v) { this.dp[k] = v; }, inputInfo: { getMovementVector: () => mv }, teleport(p) { this.location = p; } };
T.player = player;
const use = async () => { T.itemUse({ itemStack: { typeId: 'eason:ship_wheel' }, source: player }); await step(400); };
const anchors = () => world.getDynamicPropertyIds().filter((k) => k.startsWith('ship_anchor:')).map((k) => JSON.parse(world.getDynamicProperty(k)));
// 面向東放船
UI.answers = [0, 0]; await use();
let a = anchors()[0];
const [px, pz] = ship.pivot; const bell = ship.probes[0];
function rot(r, x, z) { switch (r) { case 0: return [x, z]; case 1: return [Z - 1 - z, x]; case 2: return [X - 1 - x, Z - 1 - z]; default: return [z, X - 1 - x]; } }
const [bx, bz] = rot(a.r, bell[0], bell[2]);
console.log('面向東放船 r', a.r, '鐘在', T.blocks.get(`${a.ox + bx},${a.oy + bell[1]},${a.oz + bz}`), '校正', world.getDynamicProperty('ship_rot_swap'));
const cellsLeft = [...T.blocks.values()].filter((v) => v.startsWith('cell:')).length;
console.log('世界中船格數', cellsLeft, '(應為', mask.size - 3, ')');
// 起錨後往東開，前方 60 格放一道石牆
const [rx, rz] = rot(a.r, px, pz);
player.location = { x: a.ox + rx + 0.5, y: a.oy + ship.deckY, z: a.oz + rz + 0.5 };
UI.answers = [0]; await use();
const e = entities.find((x) => x.valid);
const wallX = Math.floor(e.location.x) + 70;
for (let y = 50; y < 70; y++) for (let z = -40; z < 40; z++) T.blocks.set(`${wallX},${y},${z}`, 'minecraft:stone');
mv = { x: 0, y: 1 }; for (let i=0;i<40;i++){ await step(10); process.stdout.write(e.location.x.toFixed(1)+' '); } console.log();
console.log('撞牆前停下：船樞紐 x', e.location.x.toFixed(1), '牆 x', wallX, '船首斜桅尖約在', (e.location.x + ship.pivot[1] + 0.5).toFixed(1), msgs.filter((m) => m.includes('擱淺')).length ? '有擱淺提示' : '沒有提示');
// 在牆邊拋錨 → 應該被拒絕？（船首不會碰到牆的話可以）
mv = { x: 0, y: 0 }; await use();
console.log(msgs.filter((m) => !m.startsWith('[bar]')).slice(-2).join('\n'));
