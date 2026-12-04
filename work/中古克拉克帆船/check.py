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
