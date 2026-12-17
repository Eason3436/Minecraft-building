"""土塀：石垣頂一圈（r=31）＋枡形內側的兩道。白壁、石基、瓦頂雙側出挑、狹間。"""
from core import *
from parts import plaster

RING = TOPR + 1


def cap(cells, ycap):
    """瓦頂：牆上一格整塊＋脊，兩側（不是牆的鄰格）放樓梯，高側朝牆。"""
    wall = set(cells)
    for (x, z) in cells:
        put(x, ycap, z, B('deepslate_tiles'))
        put(x, ycap + 1, z, slab(pick([('deepslate_tile', 5), ('cobbled_deepslate', 1)], x, z)))
        for d, (dx, dz) in VEC.items():
            nx, nz = x + dx, z + dz
            if (nx, nz) in wall:
                continue
            if get(nx, ycap, nz) == 0:
                put(nx, ycap, nz, stair(pick([('deepslate_tile', 6), ('cobbled_deepslate', 1), ('mossy_cobblestone', 0.6)], nx, nz), OPP[d]))
                if get(nx, ycap - 1, nz) == 0:
                    put(nx, ycap - 1, nz, slab('smooth_quartz', top=True))


def dobei(cells, y0, stone_rows=1, white_rows=2, sama_every=5):
    """cells：沿牆的格子（依順序）。y0：牆腳第一格。"""
    for i, (x, z) in enumerate(cells):
        y = y0
        for k in range(stone_rows):
            put(x, y, z, B(pick([('stone_bricks', 4), ('andesite', 2), ('mossy_stone_bricks', 1), ('cobblestone', 1)], x, y, z)))
            y += 1
        for k in range(white_rows):
            put(x, y, z, plaster(x, y, z))
            y += 1
        # 狹間：方孔（矢狹間）與低一點的孔（鐵砲狹間）交錯
        if sama_every and i % sama_every == 2:
            hy = y - 1 if (i // sama_every) % 2 else y - 2
            put(x, hy, z, AIR)
    cap(cells, y0 + stone_rows + white_rows)


def ring_cells():
    cells = []
    for x in range(X):
        for z in range(Z):
            if rdist(x, z) == RING and not any(in_rect(x, z, r, 1) for r in EXCL):
                cells.append((x, z))
    # 依角度排序沒有必要（狹間只用 i），但讓分佈均勻：依 (x+z) 排
    cells.sort(key=lambda c: (c[0] + c[1]) if c[0] <= c[1] else (10000 - c[0] - c[1]))
    return cells


def masugata_walls():
    x0, z0, x1, z1 = MASU_IN
    west = [(x0 - 1, z) for z in range(z0 - 1, Z - 1 - RING)]
    north = [(x, z0 - 1) for x in range(x0, x1 + 1)]
    dobei(west + north, GS + 1, stone_rows=2, white_rows=2, sama_every=4)


def buttresses(cells, every=7):
    """控柱：土塀內側每隔幾格一根木柱，用上半磚拉一根繫梁到牆上。"""
    lo, hi = RING, X - 1 - RING
    for i, (x, z) in enumerate(cells):
        if x == lo:
            d = 'e'
        elif x == hi:
            d = 'w'
        elif z == lo:
            d = 's'
        elif z == hi:
            d = 'n'
        else:
            continue
        if (z if d in 'ew' else x) % every != 3:
            continue
        dx, dz = VEC[d]
        p1, p2 = (x + dx, z + dz), (x + 2 * dx, z + 2 * dz)
        if any(get(px, y, pz) != 0 for px, pz in (p1, p2) for y in (GS + 1, GS + 2)):
            continue
        if name_of(get(p2[0], GS, p2[1])) not in ('grass_block', 'moss_block', 'gravel', 'coarse_dirt'):
            continue
        put(p2[0], GS, p2[1], B('andesite'))
        put(p2[0], GS + 1, p2[1], log('stripped_spruce_log', 'y'))
        put(p2[0], GS + 2, p2[1], log('stripped_spruce_log', 'y'))
        put(p1[0], GS + 2, p1[1], slab('spruce', top=True))


def build():
    cells = ring_cells()
    dobei(cells, GS + 1, stone_rows=1, white_rows=2)
    masugata_walls()
    buttresses(cells)
