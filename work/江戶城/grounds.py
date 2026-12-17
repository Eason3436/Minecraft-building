"""本丸御殿、書院、土藏、井戶、步道、松與櫻、石燈籠、草叢。"""
import random

from core import *
from parts import *
from roof import Roof, eave_band

PATH = [('gravel', 6), ('andesite', 1), ('tuff', 0.6), ('coarse_dirt', 0.4)]


def path_rect(x0, z0, x1, z1):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if get(x, GS + 1, z) == 0 and name_of(get(x, GS, z)) in ('grass_block', 'moss_block', 'coarse_dirt', 'gravel'):
                put(x, GS, z, B(pick(PATH, x, z, 5)))


def paths():
    # 櫓門出口 → 東 → 北 → 西到天守石階
    path_rect(102, 111, 108, 119)
    path_rect(104, 97, 108, 119)
    path_rect(60, 97, 108, 100)
    path_rect(86, 97, 93, 100)
    # 往北（土藏、井戶）
    path_rect(104, 48, 107, 97)
    path_rect(104, 55, 114, 56)
    path_rect(104, 67, 114, 68)
    path_rect(108, 73, 120, 75)
    # 天守台腳一圈砂礫
    for x in range(56, 105):
        for z in range(34, 79):
            if rdist(x, z) > TOPR + 2 and (x in range(56, 59) or x in range(102, 105) or z in range(34, 37) or z in range(76, 79)):
                path_rect(x, z, x, z)
    # 外堤散步道（r=5..6）
    for x in range(X):
        for z in range(Z):
            if rdist(x, z) in (5, 6) and get(x, GS + 1, z) == 0:
                put(x, GS, z, B(pick(PATH, x, z, 6)))


def shoji_wall(x0, z0, x1, z1, y0, h, door_cells=()):
    """書院造的外牆：柱間 3 格，下段腰板、中段障子（白色玻璃片）、上段白壁＋長押。"""
    for side, cells in sides(x0, z0, x1, z1):
        n = len(cells)
        for i, (x, z) in enumerate(cells):
            for k in range(h):
                y = y0 + k
                if i in (0, n - 1) or i % 3 == 0:
                    b = log('dark_oak_log' if i in (0, n - 1) else 'stripped_dark_oak_log', 'y')
                elif k == 0:
                    b = B('dark_oak_planks')
                elif k == h - 1:
                    b = plaster(x, y, z)
                elif k == h - 2:
                    b = log('dark_oak_log', 'x' if side in 'ns' else 'z')
                else:
                    b = B('white_stained_glass_pane')
                put(x, y, z, b)
    for (x, z) in door_cells:
        put(x, y0, z, AIR)
        put(x, y0 + 1, z, AIR)


def hall(x0, z0, x1, z1, axis, G, tag, rooms=True):
    """御殿一棟：石礎、架高樓板、緣側（外圈一格＋欄杆柱）、障子牆、入母屋屋頂。"""
    y0 = GS + 1                     # 樓板
    # 礎石與床下（緣側外緣用礎石＋暗色床下）
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            put(x, GS, z, B('polished_andesite' if (x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1)) else 'stone'))
    floor(x0 - 1, z0 - 1, x1 + 1, z1 + 1, y0, inner='spruce_planks', edge='stripped_spruce_log')
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                put(x, y0, z, slab('spruce', top=True))
    # 室內疊蓆
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            put(x, y0, z, B('bamboo_mosaic' if ((x - x0) // 2 + (z - z0)) % 4 else 'bamboo_planks'))
    h = 5
    doors = []
    for c in ((x0 + x1) // 2, (x0 + x1) // 2 + 1):
        doors += [(c, z1), (c, z0)]
    shoji_wall(x0, z0, x1, z1, y0 + 1, h, door_cells=doors)
    box(x0 + 1, y0 + 1, z0 + 1, x1 - 1, y0 + h, z1 - 1, AIR)
    # 緣側外緣的柱（撐屋簷）
    for x in range(x0 - 1, x1 + 2, 4):
        for z in (z0 - 1, z1 + 1):
            box(x, y0 + 1, z, x, y0 + h, z, B('spruce_fence'))
    for z in range(z0 - 1, z1 + 2, 4):
        for x in (x0 - 1, x1 + 1):
            box(x, y0 + 1, z, x, y0 + h, z, B('spruce_fence'))
    # 屋頂
    o = (x0 - 3, z0 - 3, x1 + 3, z1 + 3)
    rf = Roof(*o, y0 + h + 1, wall=(x0, z0, x1, z1), flat=7, tag=tag).irimoya(G, axis=axis)
    rf.build()
    eave_band(x0 - 1, z0 - 1, x1 + 1, z1 + 1, y0 + h)
    # 室內：襖隔間（中間一道，留兩個開口）、燈、床之間
    if rooms:
        if axis == 'x':
            mx = (x0 + x1) // 2 - 3
            for z in range(z0 + 1, z1):
                if z in ((z0 + z1) // 2, (z0 + z1) // 2 + 1):
                    continue
                for y in range(y0 + 1, y0 + h):
                    put(mx, y, z, B('birch_planks') if y < y0 + h - 1 else log('dark_oak_log', 'z'))
        for x in range(x0 + 3, x1 - 1, 5):
            for z in range(z0 + 3, z1 - 1, 5):
                if get(x, y0 + h, z) == 0:
                    hang_lantern(x, y0 + h, z, chain=0)
        # 床之間（上座）：一段高起的檯、掛軸（白樺活板門）、花瓶
        put(x0 + 1, y0 + 1, (z0 + z1) // 2, slab('dark_oak'))
        put(x0 + 1, y0 + 1, (z0 + z1) // 2 + 1, slab('dark_oak'))
        put(x0 + 1, y0 + 2, (z0 + z1) // 2, B('flower_pot'))
    return y0


def goten():
    hall(38, 86, 58, 96, 'x', 6, 61)                 # 大廣間
    hall(42, 104, 56, 112, 'x', 5, 62)               # 書院
    # 渡廊（大廣間 ↔ 書院）
    for z in range(97, 104):
        for x in range(48, 51):
            put(x, GS, z, B('stone'))
            put(x, GS + 1, z, slab('spruce', top=True) if x != 49 else B('spruce_planks'))
        for x in (47, 51):
            put(x, GS + 1, z, slab('spruce', top=True))
            if z % 2 == 0:
                box(x, GS + 2, z, x, GS + 5, z, B('spruce_fence'))
        for x in range(46, 53):
            put(x, GS + 6, z, stair('deepslate_tile', 'e' if x < 49 else 'w') if x != 49 else B('deepslate_tiles'))
        put(49, GS + 7, z, slab('deepslate_tile'))
    # 玄關石段
    for x in (48, 49):
        put(x, GS + 1, 98, AIR)


def kura(x0, z0, x1, z1, tag):
    """土藏：海鼠壁腰（黑白斜格）、白壁、小窗、切妻屋頂。"""
    y0 = GS + 1
    floor(x0, z0, x1, z1, GS, inner='spruce_planks', edge='stone_bricks')
    for side, cells in sides(x0, z0, x1, z1):
        for i, (x, z) in enumerate(cells):
            for y in range(y0, y0 + 7):
                if y < y0 + 2:
                    b = B('smooth_quartz' if (i + y) % 2 else 'polished_blackstone_bricks')
                else:
                    b = plaster(x, y, z)
                put(x, y, z, b)
    box(x0 + 1, y0, z0 + 1, x1 - 1, y0 + 6, z1 - 1, AIR)
    # 觀音開窗（鐵柵）與門
    cx = (x0 + x1) // 2
    put(cx, y0 + 4, z1, B('iron_bars'))
    put(cx, y0 + 4, z0, B('iron_bars'))
    put(cx, y0, z1, AIR)
    put(cx, y0 + 1, z1, AIR)
    put(cx - 1, y0 + 2, z1 + 1, stair('deepslate_tile', 'n'))
    put(cx, y0 + 2, z1 + 1, stair('deepslate_tile', 'n'))
    put(cx + 1, y0 + 2, z1 + 1, stair('deepslate_tile', 'n'))
    rf = Roof(x0 - 1, z0 - 2, x1 + 1, z1 + 2, y0 + 7, wall=(x0, z0, x1, z1), flat=3, tag=tag).gable('x')
    rf.build(fill='spruce_planks')
    for x in (x0 - 1, x1 + 1):
        for z in range(z0, z1 + 1):
            pass
    put(cx, y0 + 5, z0 + 1, lantern(True)) if False else None
    put(x0 + 1, y0, z0 + 1, B('barrel', facing_direction=1))
    put(x1 - 1, y0, z0 + 1, B('chest', **{'minecraft:cardinal_direction': 'south'}))
    put(x0 + 1, y0, z1 - 1, B('hay_block'))


def well(x, z):
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                put(x + dx, GS + 1, z + dz, B('cobblestone_wall'))
            else:
                box(x, GS - 3, z, x, GS, z, B('water'))
    for dx in (-1, 1):
        box(x + dx, GS + 2, z, x + dx, GS + 4, z, B('spruce_fence'))
    for dx in (-2, -1, 0, 1, 2):
        put(x + dx, GS + 5, z - 1, stair('spruce', 's'))
        put(x + dx, GS + 5, z + 1, stair('spruce', 'n'))
        put(x + dx, GS + 5, z, B('spruce_planks'))
    put(x, GS + 4, z, B('iron_chain', pillar_axis='y'))
    put(x, GS + 3, z, B('cauldron'))


def cherry(x, y, z, seed):
    r = random.Random(seed)
    h = r.randint(4, 6)
    for i in range(h):
        put(x, y + i, z, log('cherry_log'))
    leaves = B('cherry_leaves', persistent_bit=True)
    for (bx, bz) in ((2, 0), (-2, 1), (0, -2), (1, 2)):
        put(x + bx // 2, y + h - 1, z + bz // 2, log('cherry_log', 'x' if bx else 'z'), keep=True)
    for dx in range(-4, 5):
        for dy in range(-1, 3):
            for dz in range(-4, 5):
                d = dx * dx + (dy * 1.6) ** 2 + dz * dz
                if d <= 12 - r.random() * 4:
                    put(x + dx, y + h + dy, z + dz, leaves, keep=True)
    for i in range(10):
        px, pz = x + r.randint(-4, 4), z + r.randint(-4, 4)
        if get(px, y, pz) == 0 and name_of(get(px, y - 1, pz)) == 'grass_block':
            put(px, y, pz, B('pink_petals', growth=r.randint(0, 3)))


def trees():
    y = GS + 1
    # 本丸內：松
    spots = [(36, 52, 'e'), (36, 66, 'e'), (40, 76, 's'), (124, 52, 'n'), (126, 80, 'w'),
             (114, 90, 'n'), (124, 100, 's'), (50, 34, 'e'), (106, 34, 'w'), (52, 40, 's'), (70, 80, 's'),
             (34, 104, 'n'), (62, 114, 'e')]
    for i, (x, z, d) in enumerate(spots):
        if get(x, y, z) == 0:
            pine(x, y, z, h=8 + i % 3, seed=i, lean=d)
    for i, (x, z) in enumerate([(124, 64), (126, 88), (46, 72), (118, 104)]):
        cherry(x, y, z, 50 + i)
    # 外堤：櫻與松交錯，r=2
    k = 0
    for t in range(6, X - 6, 11):
        for (x, z) in ((t, 2), (t, Z - 3), (2, t), (X - 3, t)):
            if 66 <= x <= 94 and z > 140:
                continue                                   # 土橋前留空
            if k % 2:
                cherry(x, y, z, 100 + k)
            else:
                pine(x, y, z, h=7 + k % 3, seed=200 + k, lean='e' if x < 80 else 'w')
            k += 1


def lanterns():
    y = GS + 1
    for (x, z) in [(70, 146), (90, 146), (70, 136), (90, 136),                   # 土橋兩端
                   (103, 121), (109, 109), (103, 101), (95, 101), (85, 101), (75, 101), (65, 101),
                   (109, 90), (109, 75), (109, 60), (85, 99), (94, 99), (60, 91), (60, 99)]:
        if get(x, y, z) == 0 and get(x, y + 1, z) == 0:
            stone_lantern(x, y, z)


def tufts():
    y = GS + 1
    plants = [('short_grass', 5), ('short_dry_grass', 3), ('tall_dry_grass', 1), ('fern', 1.5), ('bush', 1)]
    for x in range(X):
        for z in range(Z):
            if get(x, y, z) == 0 and name_of(get(x, GS, z)) == 'grass_block' and hrand(x, z, 404) < 0.09:
                put(x, y, z, B(pick(plants, x, z, 405)))
            elif get(x, y, z) == 0 and name_of(get(x, GS, z)) in ('gravel', 'tuff') and hrand(x, z, 406) < 0.03:
                put(x, y, z, B('short_dry_grass'))


def build():
    paths()
    goten()
    kura(110, 47, 118, 54, 71)
    kura(110, 59, 118, 66, 72)
    well(122, 74)
    trees()
    lanterns()
    tufts()
