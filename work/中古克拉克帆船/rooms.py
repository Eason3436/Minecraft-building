"""貨艙隔間、下甲板房間、船長室（由 gen.interior() 呼叫）。"""
from gen import *  # noqa: F401,F403  共用 put/B/H/ring/span 等

PL = B('spruce_planks')
BEAM_Z = B('stripped_spruce_log', pillar_axis='z')
BEAM_X = B('stripped_spruce_log', pillar_axis='x')
CORNER = B('stripped_spruce_log')


def inner(y):
    return H[y] & ~ring(H[y])


def ispan(y, z):
    return span(inner(y), z)


def wall_z(z, xa, xb, ys, b=PL):
    """沿 X 的隔牆（只蓋在船殼內部格）。"""
    for y in ys:
        m = inner(y)
        for x in range(min(xa, xb), max(xa, xb) + 1):
            if m[x, z]:
                put(x, y, z, b)


def side_range(y, z, side):
    s = ispan(y, z)
    return (s[0], 8) if side < 0 else (12, s[1])


def bed(x, y, z, head_dx=0, head_dz=0):
    """head_dx/head_dz：床頭相對床尾的方向。direction 0/1/2/3 = 床頭朝南/西/北/東。"""
    d = {(0, 1): 0, (-1, 0): 1, (0, -1): 2, (1, 0): 3}[(head_dx, head_dz)]
    put(x, y, z, B('bed', direction=d, head_piece_bit=False))
    put(x + head_dx, y, z + head_dz, B('bed', direction=d, head_piece_bit=True))


def chest(x, y, z, facing):
    put(x, y, z, B('chest', **{'minecraft:cardinal_direction': facing}))


# ======================= 貨艙（Y3–5）：穀物與補給隔間 =======================
HOLD_WALLS = (22, 28, 34, 40, 47, 54)
HOLD_BAYS = [  # (z0, z1, 門 z, 西舷, 東舷)
    (23, 27, 25, 'grain', 'flour'),
    (29, 33, 31, 'casks', 'veg'),
    (41, 46, 43, 'trade', 'cloth'),
    (48, 53, 50, 'grain', 'powder'),
]


def fill_bay(kind, side, z0, z1):
    for z in range(z0, z1 + 1):
        for y in (3, 4, 5):
            s = ispan(y, z)
            xs = range(s[0], 8) if side < 0 else range(13, s[1] + 1)
            for x in xs:
                k = (x * 7 + z * 3 + y * 5) % 11
                b = None
                if kind == 'grain':
                    if y < 5 or k < 6:
                        b = B('hay_block', pillar_axis='x' if (x + z) % 2 else 'z')
                elif kind == 'flour':
                    if y == 3:
                        b = B('barrel', facing_direction=1) if k % 3 else B('composter', composter_fill_level=7)
                    elif y == 4 and k < 6:
                        b = B('barrel', facing_direction=1)
                elif kind == 'casks':
                    if y < 5:
                        b = B('barrel', facing_direction=4 if side < 0 else 5)
                elif kind == 'veg':
                    if y == 3:
                        b = B('pumpkin') if (x + z) % 2 else B('melon_block')
                    elif y == 4 and k < 5:
                        b = B('pumpkin') if k % 2 else B('melon_block')
                elif kind == 'trade':
                    if y == 3:
                        b = B('chest', **{'minecraft:cardinal_direction': 'east' if side < 0 else 'west'}) if z % 2 else B('barrel', facing_direction=1)
                    elif y == 4 and z % 2 == 0:
                        b = B('decorated_pot')
                elif kind == 'cloth':
                    if y < 5 or k < 4:
                        b = [B('white_wool'), B('light_gray_wool'), B('brown_wool'), B('red_wool'), B('blue_wool'), B('cyan_wool')][k % 6]
                elif kind == 'powder':
                    if y == 3:
                        b = B('tnt') if k % 2 else B('barrel', facing_direction=1)
                    elif y == 4 and k < 5:
                        b = B('barrel', facing_direction=1)
                if b is not None:
                    put(x, y, z, b)


def hold_rooms():
    # 橫向隔艙壁
    for z in HOLD_WALLS:
        for side in (-1, 1):
            for y in (3, 4, 5):
                xa, xb = side_range(y, z, side)
                wall_z(z, xa, xb, (y,))
    # 隔間正面（x=9 / x=11）：下板、上柵、頂梁，中間一扇門
    for z0, z1, zd, wk, ek in HOLD_BAYS:
        for xf, side, kind in ((9, -1, wk), (11, 1, ek)):
            for z in range(z0, z1 + 1):
                solid = kind == 'powder'
                put(xf, 3, z, PL)
                put(xf, 4, z, PL if solid else B('spruce_fence'))
                put(xf, 5, z, BEAM_Z)
            door(xf, 3, zd, 'north' if side < 0 else 'south')
            fill_bay(wk if side < 0 else ek, side, z0, z1)
            # 門內一格走道（x=8 / x=12）
            xw = 8 if side < 0 else 12
            for z in range(z0, z1 + 1):
                put(xw, 3, z, 0); put(xw, 4, z, 0)
            if kind != 'powder':
                put(xw, 5, z0 + 1, HLANTERN)
    # 火藥庫門口加鐵欄小窗以外全封；門前不掛燈
    # 船首纜繩艙（z16–21）
    for z in range(17, 22):
        s = ispan(3, z)
        put(s[0], 3, z, B('brown_wool')); put(s[1], 3, z, B('brown_wool'))
        if z % 2:
            put(s[0], 4, z, B('brown_wool')); put(s[1], 4, z, B('white_wool'))
    for z in (20, 21):
        put(8, 3, z, B('iron_chain', pillar_axis='z'))
        put(12, 3, z, B('iron_chain', pillar_axis='z'))
    # 泵房與梯井（z35–39）
    put(9, 3, 36, B('cauldron', fill_level=6))
    put(11, 3, 36, B('grindstone'))
    for z in range(35, 40):
        put(6, 3, z, B('spruce_log', pillar_axis='z'))      # 備用桅桁
        put(7, 3, z, B('spruce_log', pillar_axis='z'))
        put(6, 4, z, B('spruce_log', pillar_axis='z'))
        put(14, 3, z, B('barrel', facing_direction=5))      # 淡水桶
        put(13, 3, z, B('barrel', facing_direction=5) if z % 2 else 0)
        put(14, 4, z, B('barrel', facing_direction=5) if z % 2 == 0 else 0)
    # 船尾儲藏（z55–57）
    for z in (55, 56):
        s = ispan(3, z)
        put(s[0], 3, z, B('barrel', facing_direction=1)); put(s[1], 3, z, B('barrel', facing_direction=1))
    chest(9, 3, 56, 'south'); chest(11, 3, 56, 'south')
    for z in (24, 30, 44, 56):
        put(CX, 5, z, HLANTERN)


# ======================= 下甲板（Y7–9）：牢房、船員艙、廚房、食堂、砲室、軍官艙 =======================
LD = (7, 8, 9)


def front(x, z0, z1, zd, kind='spruce'):
    for z in range(z0, z1 + 1):
        for y in LD:
            put(x, y, z, PL)
    door(x, 7, zd, 'north' if x < CX else 'south', wood=kind)


def lower_rooms():
    # ---------- 船首：看守處＋繩索 z14–16 ----------
    put(9, 7, 15, stairs(2))                       # 看守椅（面向北）
    chest(11, 7, 15, 'west')
    put(11, 7, 14, B('barrel', facing_direction=1))
    put(8, 7, 15, B('brown_wool')); put(12, 7, 15, B('brown_wool'))
    put(10, 9, 16, HLANTERN)
    # ---------- 牢房 z17–21 ----------
    for side in (-1, 1):
        xa, xb = side_range(7, 16, side)
        wall_z(16, xa, xb, LD)
        xa, xb = side_range(7, 22, side)
        wall_z(22, xa, xb, LD)
        xf = 8 if side < 0 else 12
        for z in (17, 21):
            for y in LD:
                put(xf, y, z, B('iron_bars'))
        for z in (18, 20):
            for y in LD:
                put(xf, y, z, PL)
        door(xf, 7, 19, 'north' if side < 0 else 'south', wood='iron')
        put(xf, 9, 19, PL)
        # 拉桿貼在門旁柱子的走道面：柱子被強充能 → 相鄰的鐵門上半開啟
        put(xf - side, 8, 18, B('lever', lever_direction='east' if side < 0 else 'west'))
        # 牢房內：乾草鋪、水鍋、鐐銬鐵鍊、蜘蛛網
        xi = 6 if side < 0 else 14
        xo = 5 if side < 0 else 15
        put(xi, 7, 17, B('hay_block'))
        put(xi + (1 if side < 0 else -1), 7, 17, B('yellow_carpet'))
        put(xo, 7, 21, B('cauldron', fill_level=3))
        put(xo, 9, 20, B('iron_chain')); put(xo, 8, 20, B('iron_chain'))
        put(xi + (1 if side < 0 else -1), 9, 21, B('web'))
    # ---------- 船員艙 z23–33（左右各三間）----------
    for z in (26, 30, 34):
        for side in (-1, 1):
            xa, xb = side_range(7, z, side)
            wall_z(z, xa, xb, LD)
    carpets = [B('red_carpet'), B('green_carpet'), B('blue_carpet'), B('light_gray_carpet'), B('yellow_carpet'), B('brown_carpet')]
    for i, (z0, z1, zd) in enumerate(((23, 25, 24), (27, 29, 28), (31, 33, 32))):
        front(8, z0, z1, zd)
        front(12, z0, z1, zd)
        for side in (-1, 1):
            xh = 4 if side < 0 else 16            # 床頭貼船殼
            xf = xh - side                        # 床尾
            xn = 7 if side < 0 else 13            # 靠門側
            special = i == 2
            bed(xf, 7, z0, head_dx=side)
            if special and side < 0:              # 水手長室：書桌取代第二張床
                put(xh, 7, z1, DSLAB_TOP); put(xh, 8, z1, B('candle', candles=1, lit=True))
                put(xf, 7, z1, stairs(0))
                put(xh, 8, zd, B('bookshelf')); put(xh, 7, zd, B('bookshelf'))
            elif special and side > 0:            # 木匠室：工作台、砂輪、切石機
                put(xh, 7, z1, B('crafting_table'))
                put(xf, 7, z1, B('grindstone'))
                put(xh, 7, zd, B('stonecutter_block', **{'minecraft:cardinal_direction': 'west'}))
            else:
                bed(xf, 7, z1, head_dx=side)
                chest(xh, 7, zd, 'east' if side < 0 else 'west')
            put(xn, 7, z0, B('barrel', facing_direction=1))
            put(xn, 8, z0, B('candle', candles=2, lit=True))
            for x in (xf, xf - side):
                if A[x, 7, zd] == 0:
                    put(x, 7, zd, carpets[(i * 2 + (side > 0)) % 6])
            put(xf - side, 9, zd, HLANTERN)
    # ---------- 廚房（西）與食堂（東）z35–39 ----------
    for side in (-1, 1):
        xa, xb = side_range(7, 40, side)
        wall_z(40, xa, xb, LD)
    put(4, 7, 35, B('smoker', **{'minecraft:cardinal_direction': 'east'}))
    put(4, 7, 36, B('furnace', **{'minecraft:cardinal_direction': 'east'}))
    put(4, 7, 37, B('brick_block'))
    put(4, 8, 37, B('campfire', **{'minecraft:cardinal_direction': 'east'}))
    put(4, 7, 38, B('cauldron', fill_level=6))
    put(4, 7, 39, B('barrel', facing_direction=1))
    for z in (35, 36, 38):
        put(4, 8, z, B('brick_block'))
    for z in (35, 36, 37, 38):
        put(4, 9, z, B('brick_block'))
    for y in (10, 11, 12):                         # 煙囪穿出主甲板
        put(4, y, 37, B('brick_block'))
    put(4, 13, 37, B('brick_slab'))
    put(6, 7, 39, SLAB_TOP); put(6, 8, 39, B('decorated_pot'))
    put(7, 7, 39, B('barrel', facing_direction=1))
    put(5, 7, 35, B('hay_block'))
    put(6, 9, 37, HLANTERN)
    for z in (36, 37, 38):                         # 食堂長桌與長凳
        put(14, 7, z, SLAB_TOP)
        put(13, 7, z, B('spruce_slab'))
        put(15, 7, z, B('spruce_slab'))
    put(14, 8, 36, B('candle', candles=3, lit=True))
    put(14, 8, 38, B('candle', candles=2, lit=True))
    put(16, 7, 35, B('barrel', facing_direction=1)); put(16, 7, 39, B('barrel', facing_direction=1))
    chest(16, 7, 37, 'west')
    put(14, 9, 37, HLANTERN)
    # ---------- 砲室 z41–49（砲在 details() 的砲門）----------
    for z in (43, 47):
        put(7, 7, z, B('barrel', facing_direction=1)); put(13, 7, z, B('barrel', facing_direction=1))
        put(6, 7, z, B('barrel', facing_direction=1)); put(14, 7, z, B('barrel', facing_direction=1))
        put(CX, 9, z, HLANTERN)
    # ---------- 軍官艙 z51–58：西大副室、東船醫室 ----------
    for side in (-1, 1):
        xa, xb = side_range(7, 50, side)
        wall_z(50, xa, xb, LD)
    front(8, 51, 58, 53)
    front(12, 51, 58, 53)
    bed(5, 7, 51, head_dx=-1)                      # 大副室
    put(4, 7, 52, B('bookshelf')); put(4, 8, 52, B('bookshelf'))
    put(4, 7, 54, DSLAB_TOP); put(4, 8, 54, B('candle', candles=1, lit=True))
    put(5, 7, 54, stairs(0))
    chest(5, 7, 57, 'east')
    put(6, 7, 58, B('barrel', facing_direction=1))
    for z in (53, 55, 56):
        for x in (6, 7):
            if A[x, 7, z] == 0:
                put(x, 7, z, B('blue_carpet'))
    put(6, 9, 54, HLANTERN)
    bed(15, 7, 51, head_dx=1)                      # 船醫室
    put(16, 7, 53, B('brewing_stand'))
    put(16, 7, 54, B('cauldron', fill_level=6))
    put(15, 7, 56, B('barrel', facing_direction=1))
    chest(14, 7, 57, 'west')
    put(16, 7, 52, B('flower_pot'))
    put(16, 7, 55, B('decorated_pot'))
    for z in (53, 54, 55):
        for x in (13, 14):
            if A[x, 7, z] == 0:
                put(x, 7, z, B('white_carpet'))
    put(14, 9, 54, HLANTERN)
    chest(9, 7, 58, 'north'); chest(11, 7, 58, 'north')
    for z in (21, 28, 32):
        put(CX, 9, z, HLANTERN)


# ======================= 船長室（Y11–13，z52–59）=======================
def captain_cabin():
    # 艉窗下的窗台長椅
    for x in range(7, 14):
        put(x, 11, 59, stairs(2))
    chest(6, 11, 59, 'north')                    # 船長寶箱
    put(14, 11, 59, B('barrel', facing_direction=1))
    put(14, 12, 59, B('candle', candles=3, lit=True))
    # 大書桌與座椅（面北）
    for x in (9, 10, 11):
        put(x, 11, 57, DSLAB_TOP)
    put(10, 11, 58, stairs(2))
    put(9, 12, 57, B('candle', candles=2, lit=True))
    put(11, 12, 57, B('decorated_pot'))
    put(10, 12, 57, B('flower_pot'))
    # 床鋪角落（西北）
    bed(5, 11, 53, head_dz=-1)                     # 床頭朝北，頭在 z52
    put(6, 11, 52, B('barrel', facing_direction=1)); put(6, 12, 52, B('candle', candles=1, lit=True))
    chest(5, 11, 54, 'east')
    put(5, 11, 56, B('barrel', facing_direction=1)); put(5, 12, 56, B('barrel', facing_direction=1))
    # 東牆書架、海圖桌、講台
    for z in (53, 54, 55, 56):
        put(15, 11, z, B('bookshelf'))
        put(15, 12, z, B('chiseled_bookshelf', books_stored=63, direction=1) if z % 2 else B('bookshelf'))
    put(15, 11, 57, B('cartography_table'))
    put(15, 11, 58, B('lectern', **{'minecraft:cardinal_direction': 'west'}))
    put(13, 11, 53, DSLAB_TOP); put(13, 12, 53, B('lodestone') if False else B('candle', candles=1, lit=True))
    # 地毯：黃邊紅心
    for x in range(8, 13):
        for z in range(52, 57):
            if A[x, 11, z] == 0 and not (x == CX and z == MZ):
                edge = x in (8, 12) or z in (52, 56)
                put(x, 11, z, B('yellow_carpet') if edge else B('red_carpet'))
    put(CX, 13, 53, HLANTERN)
    put(8, 13, 57, HLANTERN)
    put(13, 13, 57, HLANTERN)
