"""天守台、五重天守、附櫓、登城石階。"""
from core import *
from land import stone_at
from parts import *
from roof import Roof, eave_band

TX, TZ = 80, 56
BASE = (59, 37, 101, 75)          # 天守台底（y=GS+1）
DAI_TOP = 27                      # 天守台頂面方塊
DAI_BAT = [0, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4]

# (牆範圍 x0,z0,x1,z1, 樓板 y, 牆頂 y)
TIERS = [
    ((64, 42, 96, 70), 27, 34),
    ((67, 45, 93, 67), 35, 42),
    ((70, 48, 90, 64), 43, 50),
    ((73, 51, 87, 61), 51, 58),
    ((75, 53, 85, 59), 59, 65),
]
WIN = {'v': 'iron_bars'}
LANE_A = 54                       # 樓梯道（z=54..55，往東上）
LANE_B = 57                       # 樓梯道（z=57..58，往西上）
DOOR_X = (89, 90)                 # 一層南牆入口（接附櫓）
TERRACE = (82, 72, 98, 93)        # 附櫓石台
TER_TOP = 21


def tenshudai():
    x0, z0, x1, z1 = BASE
    for y in range(GS - 3, DAI_TOP + 1):
        t = max(0, y - (GS + 1))
        b = DAI_BAT[min(t, len(DAI_BAT) - 1)]
        a0, c0, a1, c1 = x0 + b, z0 + b, x1 - b, z1 - b
        for x in range(a0, a1 + 1):
            for z in range(c0, c1 + 1):
                edge = x in (a0, a1) or z in (c0, c1)
                if edge:
                    # 算木積角石
                    cx = min(x - a0, a1 - x)
                    cz = min(z - c0, c1 - z)
                    if cx <= 2 and cz <= 2 and (cx == 0 or cz == 0):
                        long_x = y % 2 == 0
                        if (long_x and cz == 0) or (not long_x and cx == 0) or (cx == 0 and cz == 0):
                            put(x, y, z, B('smooth_stone' if y % 2 else 'polished_andesite'))
                            continue
                    put(x, y, z, stone_at(x, y, z, low_until=GS + 3, salt=21))
                elif y == DAI_TOP or y < GS + 1:
                    put(x, y, z, B('stone'))
    # 天端壓頂石
    b = DAI_BAT[-1]
    for x in range(x0 + b, x1 - b + 1):
        for z in range(z0 + b, z1 - b + 1):
            if x in (x0 + b, x1 - b) or z in (z0 + b, z1 - b):
                put(x, DAI_TOP, z, B(pick([('smooth_stone', 2), ('polished_andesite', 1)], x, z)))


def hollow_dai():
    """天守台內部的穴藏（地下倉庫）：由附櫓下層進出。"""
    box(68, GS + 1, 46, 92, DAI_TOP - 1, 66, AIR)
    floor(68, 46, 92, 66, GS + 1, inner='packed_mud', edge='stone_bricks')
    # 石牆與木柱
    for x in range(68, 93, 6):
        for z in (46, 66):
            box(x, GS + 2, z, x, DAI_TOP - 1, z, log('dark_oak_log'))
    for x in range(70, 92, 6):
        for z in range(50, 64, 6):
            box(x, GS + 2, z, x, DAI_TOP - 1, z, log('stripped_dark_oak_log'))
    for x in range(70, 92, 6):
        box(x, DAI_TOP - 1, 46, x, DAI_TOP - 1, 66, log('dark_oak_log', 'z'))


def tiers():
    for i, ((x0, z0, x1, z1), yf, yt) in enumerate(TIERS):
        # 樓板
        floor(x0 + 1, z0 + 1, x1 - 1, z1 - 1, yf, inner='spruce_planks', edge='dark_oak_planks')
        box(x0 + 1, yf + 1, z0 + 1, x1 - 1, yt, z1 - 1, AIR)
        rows = (yf + 4, yf + 5) if i else (yf + 3, yf + 4)
        if i == 4:
            rows = (yf + 3, yf + 4)
        body(x0, z0, x1, z1, yf + 1, yt, white_top=2, lower='board', post=4,
             win_rows=rows, win_pitch=4, win_w=2, win_off=2, win=WIN['v'],
             band=(yf + 1, 'dark_oak_log') if i == 0 else None)
        # 天花板梁
        for x in range(x0 + 4, x1, 4):
            box(x, yt, z0 + 1, x, yt, z1 - 1, log('dark_oak_log', 'z'))
        interior_pillars(x0, z0, x1, z1, yf + 1, yt - 1, pitch=6, skip=[(74, 52, 86, 60)])


def roofs():
    T = [t[0] for t in TIERS]

    def grow(r, k):
        return (r[0] - k, r[1] - k, r[2] + k, r[3] + k)

    # 一重：南北各兩個千鳥破風，東西各一
    o = grow(T[0], 3)
    rf = Roof(*o, TIERS[0][2] + 1, wall=T[0], hole=T[1], flat=6, tag=1).hip()
    for c in (72, 88):
        rf.chidori('s', c, 5, lift=2).chidori('n', c, 5, lift=2)
    rf.chidori('e', TZ, 6, lift=2).chidori('w', TZ, 6, lift=2)
    rf.build()
    eave_band(*T[0], TIERS[0][2])
    # 二重：南北一個大千鳥破風
    o = grow(T[1], 3)
    rf = Roof(*o, TIERS[1][2] + 1, wall=T[1], hole=T[2], flat=6, tag=2).hip()
    rf.chidori('s', TX, 7, lift=2).chidori('n', TX, 7, lift=2).build()
    eave_band(*T[1], TIERS[1][2])
    # 三重：南北兩個小的，東西一個
    o = grow(T[2], 3)
    rf = Roof(*o, TIERS[2][2] + 1, wall=T[2], hole=T[3], flat=6, tag=3).hip()
    for c in (75, 85):
        rf.chidori('s', c, 4, lift=2).chidori('n', c, 4, lift=2)
    rf.chidori('e', TZ, 4, lift=2).chidori('w', TZ, 4, lift=2).build()
    eave_band(*T[2], TIERS[2][2])
    # 四重：東西各一
    o = grow(T[3], 3)
    rf = Roof(*o, TIERS[3][2] + 1, wall=T[3], hole=T[4], flat=6, tag=4).hip()
    rf.chidori('e', TZ, 4, lift=2).chidori('w', TZ, 4, lift=2).build()
    eave_band(*T[3], TIERS[3][2])
    # 五重：入母屋，屋脊東西向，兩端金鯱
    o = grow(T[4], 3)
    rf = Roof(*o, TIERS[4][2] + 1, wall=T[4], flat=3, tag=5).irimoya(4, axis='x')
    rf.build()
    eave_band(*T[4], TIERS[4][2])
    ry = TIERS[4][2] + 1 + int(rf.h.max()) // 2
    for x, d in ((o[0] + 4, 'e'), (o[2] - 4, 'w')):
        shachi(x, ry, TZ, d, gold=True)


def stairs():
    for i, ((x0, z0, x1, z1), yf, yt) in enumerate(TIERS[:-1]):
        if i % 2 == 0:
            stair_run(76, LANE_A + 1, yf + 1, 'e', 7, width=2, side='l', mat='spruce', clear=3)
        else:
            stair_run(84, LANE_B, yf + 1, 'w', 7, width=2, side='l', mat='spruce', clear=3)


def terrace():
    """附櫓的石台與登城石階。"""
    x0, z0, x1, z1 = TERRACE
    bat = [0, 1, 1, 1, 2, 2, 2]
    for y in range(GS - 2, TER_TOP + 1):
        t = max(0, y - (GS + 1))
        b = bat[min(t, len(bat) - 1)]
        a0, a1, c1 = x0 + b, x1 - b, z1 - b
        for x in range(a0, a1 + 1):
            for z in range(z0, c1 + 1):
                if get(x, y, z) and z < 76:
                    continue
                if x in (a0, a1) or z == c1:
                    put(x, y, z, stone_at(x, y, z, low_until=GS + 2, salt=33))
                else:
                    put(x, y, z, B('stone'))
    # 石階：x 88..91，從 z=97（y=15）往北上到 z=91（y=20），之後是石台頂
    for i in range(6):
        z = 97 - i
        y = GS + 1 + i
        for x in range(87, 93):
            if x in (87, 92):
                box(x, GS + 1, z, x, y, z, B(pick([('stone_bricks', 3), ('andesite', 1)], x, z)))
                put(x, y + 1, z, slab('stone_brick') if i < 6 else B('stone_brick_wall'))
            else:
                box(x, GS + 1, z, x, y - 1, z, B('stone'))
                put(x, y, z, stair('stone_brick', 'n'))
                for h in range(1, 4):
                    put(x, y + h, z, AIR)
    # 石台頂鋪石
    for x in range(x0 + 2, x1 - 1):
        for z in range(76, z1 - 1):
            put(x, TER_TOP, z, B(pick([('polished_andesite', 3), ('stone_bricks', 2), ('smooth_stone', 1)], x, z, 4)))


def tsuke_yagura():
    """附櫓：兩層，下層在石台上（y=21），上層與天守一層同高（y=27），北端接天守南牆入口。"""
    x0, z0, x1, z1 = 84, 71, 94, 85
    # 下層牆 y22..26（只在石台上 z>=76）
    body(x0, 76, x1, z1, TER_TOP + 1, DAI_TOP - 1, white_top=5, lower='plaster', post=5,
         win_rows=(TER_TOP + 3, TER_TOP + 3), win_pitch=5, win_w=1, win_off=2, win='dark_oak_trapdoor',
         door=[(89, z1), (90, z1)])
    box(x0 + 1, TER_TOP + 1, 76, x1 - 1, DAI_TOP - 1, z1 - 1, AIR)
    floor(x0 + 1, 76, x1 - 1, z1 - 1, TER_TOP, inner='spruce_planks')
    # 上層 y28..32
    floor(x0, z0, x1, z1, DAI_TOP, inner='spruce_planks')
    body(x0, z0, x1, z1, DAI_TOP + 1, DAI_TOP + 5, white_top=5, lower='plaster', post=5,
         win_rows=(DAI_TOP + 3, DAI_TOP + 3), win_pitch=3, win_w=1, win_off=1, win='dark_oak_trapdoor')
    box(x0 + 1, DAI_TOP + 1, z0 + 1, x1 - 1, DAI_TOP + 5, z1 - 1, AIR)
    # 北牆（貼天守）開門洞進天守一層
    for x in DOOR_X:
        for y in (DAI_TOP + 1, DAI_TOP + 2):
            put(x, y, z0, AIR)
            put(x, y, TIERS[0][0][3], AIR)
    # 室內樓梯：下層往北上到上層
    stair_run(86, 84, TER_TOP + 1, 'n', 5, width=2, side='r', mat='spruce', clear=3)
    # 下層門口吊燈、門內樓梯旁柵欄
    hang_lantern(89, DAI_TOP - 1, 80, chain=0) if False else None
    # 屋頂：入母屋，屋脊南北向，南面見妻
    rf = Roof(x0 - 2, z0 + 1, x1 + 2, z1 + 2, DAI_TOP + 6, wall=(x0, z0, x1, z1), flat=4, tag=9).irimoya(3, axis='z')
    rf.build()
    eave_band(x0, z0 + 1, x1, z1, DAI_TOP + 5)
    # 下層屋頂（腰屋根）：南、東、西三面一圈小庇
    for x in range(x0 - 1, x1 + 2):
        put(x, DAI_TOP, z1 + 1, stair('deepslate_tile', 'n'))
    for z in range(76, z1 + 1):
        put(x0 - 1, DAI_TOP, z, stair('deepslate_tile', 'e'))
        put(x1 + 1, DAI_TOP, z, stair('deepslate_tile', 'w'))


def small_gate():
    """石階頂的冠木門：兩根柱＋冠木＋小切妻屋頂。"""
    z = 89
    for x in (87, 92):
        box(x, TER_TOP + 1, z, x, TER_TOP + 4, z, log('dark_oak_log'))
    box(87, TER_TOP + 5, z, 92, TER_TOP + 5, z, log('dark_oak_log', 'x'))
    for x in range(86, 94):
        put(x, TER_TOP + 6, z - 1, stair('deepslate_tile', 's'))
        put(x, TER_TOP + 6, z + 1, stair('deepslate_tile', 'n'))
        put(x, TER_TOP + 6, z, B('deepslate_tiles'))
        put(x, TER_TOP + 7, z, slab('deepslate_tile'))


def interior():
    """各層陳設：燈、武具架（木桶、箱）、最上層的望樓座敷。"""
    for i, ((x0, z0, x1, z1), yf, yt) in enumerate(TIERS):
        # 吊燈：掛在每一道天花梁下，沿梁每 6 格一盞（避開樓梯道）
        for x in range(x0 + 4, x1, 4):
            for z in range(z0 + 3, z1 - 1, 6):
                if 74 <= x <= 86 and z in (LANE_A - 1, LANE_A, LANE_A + 1, LANE_A + 2, LANE_B - 1, LANE_B, LANE_B + 1, LANE_B + 2) and z != 56:
                    continue
                if get(x, yt - 1, z) == 0 and get(x, yt, z) != 0:
                    put(x, yt - 1, z, lantern(True))
        # 牆邊的木桶與箱子（武具、糧）
        if i < 3:
            for x in range(x0 + 2, x1 - 1, 5):
                put(x, yf + 1, z0 + 1, B('barrel', facing_direction=1))
                put(x + 1, yf + 1, z0 + 1, B('chest', **{'minecraft:cardinal_direction': 'south'}))
            for z in range(z0 + 3, z1 - 1, 6):
                put(x0 + 1, yf + 1, z, B('barrel', facing_direction=5))
                put(x1 - 1, yf + 1, z, B('barrel', facing_direction=4))
    # 最上層：疊蓆（竹蓆＋黑緣）與床之間
    (x0, z0, x1, z1), yf, yt = TIERS[4]
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            if LANE_B <= z <= LANE_B + 1 and 77 <= x <= 84:
                continue
            put(x, yf, z, B('bamboo_mosaic' if (x + z) % 3 else 'bamboo_planks'))


def build():
    tenshudai()
    pass
    terrace()
    tiers()
    stairs()
    tsuke_yagura()
    small_gate()
    roofs()
    interior()
