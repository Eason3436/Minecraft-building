"""收尾：快速 auto_connect（只掃有連接 state 的格子）、步行可達檢查。"""
from collections import deque

import numpy as np

from core import *

PASS_SUB = ('air', 'short_grass', 'short_dry_grass', 'tall_dry_grass', 'fern', 'bush', 'pink_petals', 'light_block',
            'seagrass', 'kelp', 'water', 'iron_chain', 'lantern', 'flower_pot')


def fast_connect():
    conn = [k for k, p in enumerate(M.palette)
            if any(s.startswith('minecraft:connection_') or s.startswith('wall_connection_type_') for s in p['states'])]
    cells = np.argwhere(np.isin(A, conn))
    if not len(cells):
        return 0
    x0, y0, z0 = cells.min(0)
    x1, y1, z1 = cells.max(0)
    # 只在每個有連接方塊的格子做一次 auto_connect 的單格版本
    n = 0
    for x, y, z in cells:
        n += M.auto_connect(region=(int(x), int(y), int(z), int(x), int(y), int(z)))
    return n


def kinds():
    """每個 palette 索引：0 可穿過、1 可站上去（實心）。"""
    out = np.zeros(len(M.palette) + 1, np.int8)
    for k, p in enumerate(M.palette):
        n = str(p['name'])[10:]
        if k == 0 or any(n.startswith(s) or n == s for s in PASS_SUB) or n.endswith(('_door', 'trapdoor')) and False:
            out[k] = 0
        elif n.endswith('_door'):
            out[k] = 0
        else:
            out[k] = 1
    return out


def reach(start):
    K = kinds()
    S = K[A]                                     # 1 實心
    water = A == B('water')
    stand = np.zeros(A.shape, bool)
    stand[:, 1:-1, :] = (S[:, :-2, :] == 1) & (S[:, 1:-1, :] == 0) & (S[:, 2:, :] == 0) & ~water[:, 1:-1, :]
    # 柵欄、牆不能站（高 1.5）
    tall = np.zeros(len(M.palette) + 1, bool)
    for k, p in enumerate(M.palette):
        n = str(p['name'])[10:]
        tall[k] = n.endswith(('_fence', '_wall')) or n == 'iron_bars' or n.endswith('pane')
    stand[:, 1:, :] &= ~tall[A[:, :-1, :]]
    seen = np.zeros(A.shape, bool)
    q = deque([start])
    assert stand[start], start
    seen[start] = True
    while q:
        x, y, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (0 <= nx < X and 0 <= nz < Z):
                continue
            for dy in (0, 1, -1, -2, -3):
                ny = y + dy
                if not (1 <= ny < Y - 1):
                    continue
                if dy == 1 and S[x, y + 2, z] != 0:          # 往上一階：頭頂要有空間
                    continue
                if dy < 0 and any(S[nx, y + t, nz] != 0 for t in range(dy, 2) if 0 <= y + t < Y and t >= 0):
                    continue
                if stand[nx, ny, nz] and not seen[nx, ny, nz]:
                    seen[nx, ny, nz] = True
                    q.append((nx, ny, nz))
                    break
                if stand[nx, ny, nz]:
                    break
    return seen, stand


START = (80, GS + 1, 152)
TARGETS = {
    '土橋': (80, GS + 1, 140), '高麗門內': (80, GS + 1, 125), '枡形': (75, GS + 1, 112), '櫓門門洞': (98, GS + 1, 115),
    '櫓門二樓': (97, 22, 110), '天守石階頂': (89, 22, 88), '附櫓上層': (88, 28, 80),
    '天守一層': (79, 28, 66), '天守二層': (80, 36, 60), '天守三層': (80, 44, 60), '天守四層': (80, 52, 59), '天守五層': (80, 60, 56),
    '三重櫓東南三層': (121, 30, 122), '三重櫓西北三層': (36, 30, 37), '二重櫓西南二層': (37, 23, 123), '二重櫓東北二層': (122, 23, 36),
    '大廣間': (50, 16, 91), '書院': (50, 16, 108), '土藏': (114, 15, 50),
    '上段之間': (42, 17, 90), '茶室': (43, 16, 105), '天守一層內室': (71, 28, 52), '天守一層西北入側': (66, 28, 44),
    '天守二層座敷': (75, 36, 52), '天守三層軍議': (88, 44, 50),
}

if __name__ == '__main__':
    import build
    build.run()
    print('connect', fast_connect())
    seen, stand = reach(START)
    print('reach', int(seen.sum()))
    for k, p in TARGETS.items():
        ok = seen[p]
        if not ok:
            x, y, z = p
            near = [(dx, dy, dz) for dx in range(-2, 3) for dy in range(-1, 2) for dz in range(-2, 3) if seen[x + dx, y + dy, z + dz]]
            print('  ✗', k, p, 'stand' if stand[p] else 'not-stand', near[:3])
        else:
            print('  ✓', k)
