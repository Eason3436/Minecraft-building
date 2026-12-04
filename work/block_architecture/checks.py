"""兩座建築的程式化檢查：步行可達、岩漿外流、火源附近可燃物、附魔書櫃有效數。"""
import numpy as np
from core import *

FLAM_KEYS = ('planks', 'log', 'wood', 'spruce', 'oak', 'wool', 'carpet', 'bookshelf', 'hay', 'leaves', 'barrel', 'chest', 'crafting', 'loom', 'fletching',
             'cartography', 'smithing_table', 'lectern', 'composter', 'bamboo', 'jungle', 'dry_grass', 'short_grass', 'tall_grass', 'fern', 'coal_block', 'banner', 'bed', 'scaffold')


def stand_ys(W, seen, u, v):
    return [y for y in range(1, W.size[1] - 1) if seen[u + W.ox, y, v + W.oz]]


def find_start(W, u, vs):
    for v in vs:
        for y in range(1, 6):
            try:
                return (u, y, v), walk(W, (u + W.ox, y, v + W.oz))
            except AssertionError:
                pass
    raise SystemExit('找不到起點')


def flammable_near_heat(W, r=2, up=4):
    X, Y, Z = W.size
    names = W.names
    flam = np.array([any(k in n for k in FLAM_KEYS) and 'stone' not in n and 'blackstone' not in n for n in names])
    hot = np.array([n in ('lava', 'fire') for n in names])
    bad = {}
    for x, y, z in zip(*[c.tolist() for c in np.nonzero(hot[W.a])]):
        sub = W.a[max(x - r, 0):min(x + r + 1, X), max(y - 1, 0):min(y + up + 1, Y), max(z - r, 0):min(z + r + 1, Z)]
        for i in np.unique(sub[flam[sub]]):
            bad[names[i]] = bad.get(names[i], 0) + 1
    return bad


def check_furnace(W):
    out = {}
    start, seen = find_start(W, 13, (-4, -3, -5))
    out['start'] = start; out['reach'] = int(seen.sum())
    pts = {'北門內': (13, 2), '大廳中央': (13, 11), '火室前': (13, 14), '二樓中央': (13, 11), '陽台': (26, 13), '屋頂': (13, 8), '南門階': (13, 26),
           '西北塔': (3, 3), '東北塔': (23, 3), '西南塔': (3, 23), '東南塔': (23, 23)}
    out['reach_pts'] = {k: stand_ys(W, seen, *p) for k, p in pts.items()}
    out['lava_leaks'] = liquid_leaks(W, 'lava')
    out['water_leaks'] = liquid_leaks(W, 'water')
    out['flammable_near_heat'] = flammable_near_heat(W)
    return out


def check_enchant(W, C=13):
    out = {}
    start, seen = find_start(W, 20, (33, 34, 35, 32))
    out['start'] = start; out['reach'] = int(seen.sum())
    pts = {'南廊': (16, 22), '東廊': (22, 16), '北廊': (10, 4), '西廊': (4, 10), '內殿南門': (13, 17), '附魔台南': (13, 14), '附魔台東': (14, 13), '附魔台北': (13, 12), '附魔台西': (12, 13)}
    out['reach_pts'] = {k: stand_ys(W, seen, *p) for k, p in pts.items()}
    ok = blocked = 0
    for du in range(-2, 3):
        for dv in range(-2, 3):
            if max(abs(du), abs(dv)) != 2: continue
            for y in (4, 5):
                if W.name(C + du, y, C + dv) == 'bookshelf':
                    mu, mv = (du > 0) - (du < 0), (dv > 0) - (dv < 0)
                    if W.name(C + mu, y, C + mv) == 'air': ok += 1
                    else: blocked += 1
    out['bookshelves_effective'] = ok; out['bookshelves_blocked'] = blocked
    out['table'] = W.name(C, 4, C)
    out['lava'] = int(sum((W.a == i).sum() for i, n in enumerate(W.names) if n in ('lava', 'fire')))
    return out


if __name__ == '__main__':
    import furnace, enchant, json
    W = furnace.build(); W.auto_connect(); W.auto_stairs()
    r = check_furnace(W); print(json.dumps(r, ensure_ascii=False, default=str)); print(W.stats(skip=('grass_block', 'dirt')))
    E = enchant.build(); E.auto_connect(); E.auto_stairs()
    r = check_enchant(E); print(json.dumps(r, ensure_ascii=False, default=str)); print(E.stats(skip=('warped_nylium',)))
