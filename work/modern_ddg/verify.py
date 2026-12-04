"""驗證：方塊統計、支撐檢查、玩家可達性（從艏甲板出發走不走得到每個艙間）、照明覆蓋。  py -3 verify.py"""
import json
import sys
from collections import Counter, deque

import numpy as np

from core import *
import build

NONFULL = ('stairs', 'slab', 'wall', 'fence', 'pane', 'bars', 'door', 'carpet', 'candle', 'lantern', 'torch', 'lever', 'button',
           'ladder', 'rail', 'chain', '_rod', 'bed', 'cauldron', 'hopper', 'grindstone', 'lectern', 'bell', 'campfire', 'pressure_plate',
           'brewing_stand', 'anvil', 'stonecutter', 'daylight_detector', 'flower_pot', 'heavy_core', 'water', 'light_block', 'banner')
PASS = ('door', 'carpet', 'ladder', 'torch', 'lever', 'button', 'pressure_plate', 'rail', 'candle', 'light_block', 'water')
LIGHT = {'lantern': 15, 'soul_lantern': 10, 'pearlescent_froglight': 15, 'verdant_froglight': 15, 'ochre_froglight': 15, 'waxed_copper_bulb': 15,
         'lit_blast_furnace': 13, 'end_rod': 14, 'campfire': 15, 'redstone_torch': 7, 'copper_torch': 14, 'torch': 14, 'sea_lantern': 15,
         'glowstone': 15, 'copper_lantern': 15}
VEC6 = {2: (0, 0, -1), 3: (0, 0, 1), 4: (-1, 0, 0), 5: (1, 0, 0), 0: (0, -1, 0), 1: (0, 1, 0)}
NB6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def tables():
    names, states = [], []
    for p in M.palette:
        names.append(str(p['name']).split(':')[-1])
        states.append({k: (v.py_data if hasattr(v, 'py_data') else v) for k, v in p['states'].items()})
    return names, states


def stats(names):
    c = Counter()
    ids, cnt = np.unique(A[A > 0], return_counts=True)
    for i, n in zip(ids, cnt):
        c[names[i]] += int(n)
    hidden = sum(c.pop(n) for n in [n for n in c if n.startswith('light_block')])
    tot = sum(c.values())
    if hidden:
        print(f'隱形光源（light_block，不計入下面的統計）：{hidden} 個')
    top = c.most_common(8)
    print(f'方塊總數 {tot}，種類 {len(c)}，最多的是 {top[0][0]} {top[0][1] / tot:.1%}')
    print('  前八：', [(n, v, round(v / tot, 3)) for n, v in top])
    return c, tot


def full(names, k):
    if k <= 0:
        return False
    n = names[k]
    if n in ('air', 'structure_void'):
        return False
    return not any(t in n for t in NONFULL)


def topface(names, states, k):
    """頂面是不是完整的一格：整塊、上半磚、倒樓梯。"""
    if k <= 0:
        return False
    n = names[k]
    if n.endswith('slab'):
        return str(states[k].get('minecraft:vertical_half')) == 'top'
    if n.endswith('stairs'):
        return bool(states[k].get('upside_down_bit'))
    return full(names, k)


def support(names, states):
    bad = Counter()
    ex = {}
    it = np.argwhere(A > 0)
    for x, y, z in it:
        k = A[x, y, z]
        n, st = names[k], states[k]

        def at(dx, dy, dz):
            u, v, w = x + dx, y + dy, z + dz
            return A[u, v, w] if inb(u, v, w) else 0
        why = None
        if n.endswith('lantern') and 'froglight' not in n:
            if st.get('hanging'):
                up = at(0, 1, 0)
                if not (full(names, up) or (up > 0 and names[up] == 'iron_chain')):
                    why = f'吊燈上面是 {names[up] if up > 0 else "空的"}（要整塊或鏈）'
            elif not (topface(names, states, at(0, -1, 0)) or (at(0, -1, 0) > 0 and names[at(0, -1, 0)].endswith('wall'))):
                why = '立燈下面沒有完整頂面'
        elif 'candle' in n:
            b = at(0, -1, 0)
            nb = names[b] if b > 0 else 'air'
            sb = states[b] if b > 0 else {}
            okb = full(names, b) or (nb.endswith('slab') and sb.get('minecraft:vertical_half') == 'top') or (nb.endswith('stairs') and sb.get('upside_down_bit'))
            if not okb:
                why = f'蠟燭下面是 {nb}'
        elif n == 'lever':
            d = str(st.get('lever_direction'))
            v = {'north': (0, 0, 1), 'south': (0, 0, -1), 'east': (-1, 0, 0), 'west': (1, 0, 0)}.get(d)
            if v is None:
                v = (0, -1, 0) if d.startswith('up') else (0, 1, 0)
            if not full(names, at(*v)):
                why = '拉桿沒貼在整塊方塊上'
        elif n == 'ladder':
            v = VEC6[int(st.get('facing_direction', 2))]
            if not full(names, at(-v[0], -v[1], -v[2])):
                why = '梯子背後不是整塊'
        elif n.endswith('_door') and not n.endswith('trapdoor'):
            if not st.get('upper_block_bit'):
                up = at(0, 1, 0)
                if not topface(names, states, at(0, -1, 0)):
                    why = '門下面沒有完整頂面'
                elif up <= 0 or names[up] != n or not states[up].get('upper_block_bit'):
                    why = '門少了上半'
            elif names[at(0, -1, 0)] != n if at(0, -1, 0) > 0 else True:
                why = '門少了下半'
        elif n.endswith('carpet'):
            if at(0, -1, 0) <= 0:
                why = '下面是空的'
        elif n in ('rail', 'golden_rail') or n.endswith('pressure_plate'):
            if not topface(names, states, at(0, -1, 0)):
                why = '下面沒有完整頂面'
        elif n.endswith('_button'):
            v = VEC6[int(st.get('facing_direction', 1))]
            if not full(names, at(-v[0], -v[1], -v[2])):
                why = '按鈕沒貼在整塊方塊上'
        elif n in ('anvil', 'bell'):
            if not topface(names, states, at(0, -1, 0)):
                why = '下面沒有完整頂面'
        elif n.endswith('torch'):
            if str(st.get('torch_facing_direction')) == 'top' and not full(names, at(0, -1, 0)):
                why = '火把下面不是整塊'
        elif n == 'bed':
            pass
        if why:
            bad[(n, why)] += 1
            ex.setdefault((n, why), []).append((int(x), int(y), int(z)))
    print('支撐檢查：', '全部通過' if not bad else '')
    for k, v in bad.most_common():
        print('  ✗', k, v, ex[k][:6])
    return bad


def passable(names, states, k):
    if k <= 0:
        return True
    n = names[k]
    if n.endswith('_door') and not n.endswith('trapdoor'):
        return not (n == 'iron_door' and not states[k].get('open_bit'))
    return any(t in n for t in PASS)


def reach(names, states, start):
    pas = np.zeros(A.shape, bool)
    flo = np.zeros(A.shape, bool)       # 可以踩的東西（整塊、半磚、樓梯、活板門蓋板…）
    lad = np.zeros(A.shape, bool)
    for k in np.unique(A):
        m = A == k
        pas[m] = passable(names, states, int(k))
        if k > 0:
            n = names[k]
            lad[m] = n == 'ladder'
            flo[m] = not passable(names, states, int(k)) and not any(t in n for t in ('pane', 'bars', 'chain', '_rod', 'lantern', 'wall'))
            if n.endswith('carpet'):
                flo[m] = False
    X_, Y_, Z_ = A.shape

    def stand(x, y, z):
        if not (0 <= x < X_ and 1 <= y < Y_ - 1 and 0 <= z < Z_):
            return False
        if not (pas[x, y, z] and pas[x, y + 1, z]):
            return False
        return flo[x, y - 1, z] or lad[x, y, z] or lad[x, y - 1, z]
    seen = np.zeros(A.shape, bool)
    q = deque([start])
    assert stand(*start), start
    seen[start] = True
    while q:
        x, y, z = q.popleft()
        cand = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            u, w = x + dx, z + dz
            if not (0 <= u < X_ and 0 <= w < Z_):
                continue
            for dy in (1, 0, -1, -2, -3):
                v = y + dy
                if dy == 1 and not pas[x, y + 2, z]:
                    continue
                if dy < 0 and not all(pas[u, yy, w] for yy in range(v, y + 2)):
                    continue
                if stand(u, v, w):
                    cand.append((u, v, w))
                    break
        if lad[x, y, z] or lad[x, y + 1, z] or lad[x, y - 1, z]:
            for dy in (1, -1):
                v = y + dy
                if 1 <= v < Y_ - 1 and pas[x, v, z] and pas[x, v + 1, z] and (lad[x, v, z] or lad[x, v - 1, z] or flo[x, v - 1, z] or lad[x, v + 1, z]):
                    cand.append((x, v, z))
        for c in cand:
            if not seen[c]:
                seen[c] = True
                q.append(c)
    return seen, stand


def light_field(names):
    import lighting
    return lighting.light_field()


def _light_field_old(names):
    lv = np.zeros(A.shape, np.int8)
    opaque = np.zeros(A.shape, bool)
    for k in np.unique(A):
        if k > 0:
            opaque[A == k] = full(names, int(k)) and 'glass' not in names[k] and 'froglight' not in names[k] and 'bulb' not in names[k]
    q = deque()
    for k in np.unique(A):
        if k > 0:
            n = names[k]
            L = LIGHT.get(n)
            if L is None and 'candle' in n and M.palette[k]['states'].get('lit'):
                L = 6
            if L:
                for p in np.argwhere(A == k):
                    lv[tuple(p)] = L
                    q.append(tuple(p))
    while q:
        x, y, z = q.popleft()
        L = lv[x, y, z] - 1
        if L <= 0:
            continue
        for dx, dy, dz in NB6:
            u, v, w = x + dx, y + dy, z + dz
            if inb(u, v, w) and not opaque[u, v, w] and lv[u, v, w] < L:
                lv[u, v, w] = L
                q.append((u, v, w))
    return lv


def main():
    build.run('all')
    names, states = tables()
    c, tot = stats(names)
    bad = support(names, states)
    from hull import walk_y
    ys = next(y for y in range(21, 30) if A[CX + 3, y, 30] == 0 and A[CX + 3, y + 1, 30] == 0)
    start = (CX + 3, ys, 30)
    seen, stand = reach(names, states, start)
    print('可達的站立格', int(seen.sum()))
    # 艙內各層：地板高度上能站卻走不到的格子
    import interior as I
    floors = {'艙底': 5, '第四甲板': 9, '第三甲板': 13, '第二甲板': 17, '主甲板層': 21, '01 甲板': 25, '02 甲板': 29, '03 甲板': 33}
    lv = light_field(names)
    rep = {}
    for nm, F in floors.items():
        y = F + 1
        tot_s = miss = dark = 0
        missing = []
        for x in range(X):
            for z in range(Z):
                if A[x, y, z] == -1:
                    continue
                roofed = any(A[x, yy, z] > 0 for yy in range(y + 2, min(y + 9, Y)))
                if not roofed or not stand(x, y, z):
                    continue
                tot_s += 1
                if not seen[x, y, z]:
                    miss += 1
                    missing.append((x, z))
                elif lv[x, y + 1, z] < 4:
                    dark += 1
        rep[nm] = (tot_s, miss, dark)
        zs = Counter((z // 4) * 4 for _, z in missing)
        print(f'{nm} y={F}：站立格 {tot_s}，走不到 {miss}，偏暗(<4) {dark}', dict(sorted(zs.items())) if miss else '')
        if '--list' in sys.argv and missing:
            print('   ', missing[:60])
    json.dump({'blocks': tot, 'kinds': len(c), 'top': c.most_common(12), 'support_bad': [[list(k), v] for k, v in bad.items()],
               'reach': rep}, open(HERE / 'out' / 'verify.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
