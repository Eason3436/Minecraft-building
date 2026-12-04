"""重新解析 NBT、找浮空方塊與支撐問題。"""
import json, sys
from pathlib import Path
import numpy as np
import amulet_nbt as n
from collections import deque
HERE = Path(__file__).resolve().parent
raw = (HERE / 'carrack.mcstructure').read_bytes()
root = n.load(raw, compressed=False, little_endian=True).compound
size = [int(v) for v in root['size']]
st = root['structure']; pal = st['palette']['default']['block_palette']
L0 = np.array([int(v) for v in st['block_indices'][0]]).reshape(size)
L1 = np.array([int(v) for v in st['block_indices'][1]])
names = [str(p['name'])[10:] for p in pal]
print('size', size, 'palette', len(pal), 'L0 range', L0.min(), L0.max(), 'L1 uniq', np.unique(L1))
assert L0.max() < len(pal) and L0.min() >= -1
solid = (L0 > 0) & np.array([names[k] != 'air' if k >= 0 else False for k in L0.ravel()]).reshape(size)
lab = np.zeros(size, int); nc = 0; sizes = []
for p in map(tuple, np.argwhere(solid)):
    if lab[p]: continue
    nc += 1; lab[p] = nc; q = deque([p]); cnt = 0
    while q:
        x, y, z = q.popleft(); cnt += 1
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    t = (x + dx, y + dy, z + dz)
                    if 0 <= t[0] < size[0] and 0 <= t[1] < size[1] and 0 <= t[2] < size[2] and solid[t] and not lab[t]:
                        lab[t] = nc; q.append(t)
    sizes.append(cnt)
sizes = np.array(sizes)
print('components', nc, sorted(sizes.astype(int))[-5:])
for i, s_ in enumerate(sizes):
    if s_ < 200:
        pos = np.argwhere(lab == i + 1)
        print(' floating', int(s_), [(tuple(map(int, p)), names[L0[tuple(p)]]) for p in pos[:4]])
# 吊燈要有上方支撐、蠟燭/地毯/床/門下方要有支撐
need_below = ('candle', 'carpet', 'bed', 'door', 'lantern', 'bell', 'decorated_pot', 'ladder')
X, Y, Z = size
bad = []
for (x, y, z) in np.argwhere(L0 > 0):
    nm = names[L0[x, y, z]]
    stt = {k: v for k, v in pal[L0[x, y, z]]['states'].items()}
    if nm == 'lantern' and int(stt['hanging']):
        if y + 1 >= Y or L0[x, y + 1, z] <= 0: bad.append(('hanging lantern no top', x, y, z))
    elif nm == 'bell':
        if L0[x, y + 1, z] <= 0: bad.append(('bell', x, y, z))
    elif any(k in nm for k in ('candle', 'carpet', 'bed', 'lantern', 'decorated_pot')) or nm.endswith('_door'):
        if y == 0 or L0[x, y - 1, z] <= 0: bad.append((nm + ' no support', x, y, z))
print('support issues', bad[:20], len(bad))
# 水線以下船殼外不得有 air（index 0）
air0 = names.index('air')
print('air below waterline outside interior? count of air cells y<=5:', int(((L0 == air0)[:, :6, :]).sum()))

# 門兩側可通行、鐵門旁有拉桿充能的柱子
PASS = ('air', 'carpet', 'ladder', 'lever', 'candle', 'lantern')
def passable(k):
    if k <= 0: return True
    nm = names[k]
    return nm == 'air' or any(p in nm for p in ('carpet', 'ladder', 'lever'))
def solid_full(k):
    if k <= 0: return False
    nm = names[k]
    return not any(s in nm for s in ('air', 'door', 'carpet', 'fence', 'bars', 'pane', 'stairs', 'slab', 'lantern', 'lever', 'ladder', 'chain', 'candle', 'trapdoor'))
doors = []
for (x, y, z) in np.argwhere(L0 > 0):
    nm = names[L0[x, y, z]]
    if nm.endswith('_door') and not int(pal[L0[x, y, z]]['states']['upper_block_bit']):
        doors.append((nm, x, y, z))
blocked = []
for nm, x, y, z in doors:
    if not (L0[x, y + 1, z] > 0 and names[L0[x, y + 1, z]] == nm): blocked.append(('no upper', nm, x, y, z)); continue
    along_z = solid_full(L0[x, y, z - 1]) or solid_full(L0[x, y, z + 1]) or 'bars' in names[max(L0[x, y, z - 1], 0)]
    nbrs = [(x - 1, z), (x + 1, z)] if along_z else [(x, z - 1), (x, z + 1)]
    for (a_, b_) in nbrs:
        if not (0 <= a_ < X and 0 <= b_ < Z): continue
        if not (passable(L0[a_, y, b_]) and passable(L0[a_, y + 1, b_])):
            blocked.append((nm, (x, y, z), 'side', (a_, y, b_), names[L0[a_, y, b_]], names[L0[a_, y + 1, b_]]))
print('doors', len(doors), 'blocked', blocked)
for nm, x, y, z in doors:
    if nm == 'iron_door':
        lev = [(x + dx, y + 1, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
        posts = [(x, y + 1, z - 1), (x, y + 1, z + 1)]
        ok = False
        for px, py, pz in posts:
            for lx, lz in ((px - 1, pz), (px + 1, pz), (px, pz - 1), (px, pz + 1)):
                k = L0[lx, py, lz]
                if k > 0 and names[k] == 'lever': ok = solid_full(L0[px, py, pz])
        print('iron door', (x, y, z), 'lever-powered post adjacent:', ok)
