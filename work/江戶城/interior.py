"""室內陳設：天守各層分主題、隅櫓武具、御殿（上段之間、床之間、違棚、圍爐裏）、土藏。

家具語彙（都是 1 格內的小件，放在 keep 模式，不蓋掉既有構件）：
  座布團＝地毯、矮几＝下半磚、屏風＝竹活板門（金屏風）、掛軸＝白樺活板門貼牆、
  槍架＝兩支直立避雷針、行燈＝站立燈籠、米俵＝乾草塊、砲＝橫放磨製玄武岩＋黑蠟燭砲彈。
"""
from core import *
from parts import plaster
import tenshu
import yagura as yg

D4 = {'s': 0, 'w': 1, 'n': 2, 'e': 3}         # 'direction' 整數（裝飾陶罐、織布機、砂輪）


def free(x, y, z):
    return get(x, y, z) == 0


def place(x, y, z, b):
    put(x, y, z, b, keep=True)


# ------------------------------------------------------------ 家具
def cushion(x, y, z, color='red'):
    place(x, y, z, B(f'{color}_carpet'))


def low_table(x, y, z, mat='dark_oak'):
    place(x, y, z, slab(mat))


def andon(x, y, z):
    place(x, y, z, lantern())


def spear_rack(x, y, z):
    if free(x, y, z) and free(x, y + 1, z):
        put(x, y, z, B('waxed_lightning_rod', facing_direction=1))
        put(x, y + 1, z, B('waxed_lightning_rod', facing_direction=1))


def byobu(cells, y, side, h=2):
    """金屏風：一排竹活板門（立起來），side＝板子貼在格子的哪一側。"""
    for (x, z) in cells:
        for k in range(h):
            place(x, y + k, z, tdoor('bamboo_trapdoor', side, open=True))


def scroll(x, y, z, wall_side, h=2, mat='birch_trapdoor'):
    """掛軸：貼牆的白樺活板門。"""
    for k in range(h):
        place(x, y + k, z, tdoor(mat, wall_side, open=True))


def cannon(x, y, z, d):
    """砲：朝 d 方向（窗）的炮身一格，旁邊一疊砲彈。"""
    dx, dz = VEC[d]
    ax = 'x' if d in 'ew' else 'z'
    sx, sz = VEC[LEFT[d]]
    cells = [(x, z), (x + sx, z + sz)]
    if not all(free(cx, y, cz) for cx, cz in cells):
        return
    put(x, y, z, log('polished_basalt', ax))
    put(x + sx, y, z + sz, B('black_candle', candles=3, lit=False))


def rice(x, y, z, h=2):
    for k in range(h):
        place(x, y + k, z, log('hay_block', 'x' if (x + z + k) % 2 else 'z'))


def tatami(x0, z0, x1, z1, y):
    """疊蓆：2×1 的蓆子，相鄰兩張轉向（竹拼花＝蓆面、竹木板＝另一個方向）。只換掉原本的樓板。"""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if get(x, y, z) == 0 or get(x, y + 1, z) not in (0,) and 'stairs' in name_of(get(x, y + 1, z)):
                continue
            k = ((x - x0) // 2 + (z - z0)) % 2
            put(x, y, z, B('bamboo_mosaic' if k else 'bamboo_planks'))


def fusuma(x0, z0, x1, z1, yf, openings=(), gold=False):
    """襖隔間：一圈 3 格一柱；下 3 格襖（白樺／竹＝金襖）、長押、欄間（柵欄格子）、小壁。
    openings：留 2 格寬開口的格子（只挖掉襖，上面的長押與欄間保留）。"""
    for side, cells in __import__('parts').sides(x0, z0, x1, z1):
        n = len(cells)
        for i, (x, z) in enumerate(cells):
            post = i in (0, n - 1) or i % 3 == 0
            for k in range(1, 7):
                y = yf + k
                if post and k <= 5:
                    b = log('stripped_dark_oak_log', 'y')
                elif k <= 3:
                    b = B('bamboo_planks' if gold and (i // 3) % 2 else 'birch_planks')
                elif k == 4:
                    b = log('dark_oak_log', 'x' if side in 'ns' else 'z')
                elif k == 5:
                    b = B('spruce_fence')
                else:
                    b = plaster(x, y, z)
                put(x, y, z, b)
    for (x, z) in openings:
        for k in (1, 2, 3):
            put(x, yf + k, z, AIR)


# ------------------------------------------------------------ 天守
RES = (73, 51, 87, 61)       # 樓梯區（不放東西）


def in_res(x, z, m=0):
    return RES[0] - m <= x <= RES[2] + m and RES[1] - m <= z <= RES[3] + m


def corridor_racks(x0, z0, x1, z1, y, seq, skip=()):
    """沿外牆內側一圈，依 seq 輪流放東西（每 2 格一件），避開窗下的通道感與門口。"""
    from parts import sides
    k = 0
    for side, cells in sides(x0 + 1, z0 + 1, x1 - 1, z1 - 1):
        for i, (x, z) in enumerate(cells[1:-1]):
            if i % 2 or any(a <= x <= c and b <= z <= d for a, b, c, d in skip) or in_res(x, z, 1):
                continue
            f = seq[k % len(seq)]
            k += 1
            f(x, y, z, OPP[side])


def _barrel(x, y, z, face):
    place(x, y, z, B('barrel', facing_direction=FD[face]))


def _chest(x, y, z, face):
    place(x, y, z, B('chest', **{'minecraft:cardinal_direction': CARD[face]}))


def _spear(x, y, z, face):
    spear_rack(x, y, z)


def _grind(x, y, z, face):
    place(x, y, z, B('grindstone', attachment='standing', direction=D4[face]))


def _fletch(x, y, z, face):
    place(x, y, z, B('fletching_table'))


def _smith(x, y, z, face):
    place(x, y, z, B('smithing_table'))


def _pot(x, y, z, face):
    place(x, y, z, B('decorated_pot', direction=D4[face]))


def _rice(x, y, z, face):
    rice(x, y, z, 2)


def _shelf(x, y, z, face):
    place(x, y, z, B('bookshelf'))


def _loom(x, y, z, face):
    place(x, y, z, B('loom', direction=D4[face]))


def ceiling_lights(x0, z0, x1, z1, yt, pitch=4, skip=None):
    """在上一層樓板下（y=yt）吊燈：只放在頭上有樓板、本身是空格的地方。"""
    for x in range(x0 + 2, x1 - 1, pitch):
        for z in range(z0 + 2, z1 - 1, pitch):
            if skip and skip(x, z):
                continue
            if get(x, yt, z) == 0 and get(x, yt + 1, z) != 0 and get(x, yt - 1, z) == 0:
                put(x, yt, z, lantern(True))


def tenshu_rooms():
    T = tenshu.TIERS
    for (x0, z0, x1, z1), yf, yt in T[:3]:
        ceiling_lights(x0, z0, x1, z1, yt, pitch=4, skip=lambda x, z: in_res(x, z, 1))
    door = [(89, 67), (90, 67)]
    # ---- 一層：武具庫。外圈入側掛槍、砥石、矢；內室米俵與糧桶
    (x0, z0, x1, z1), yf, yt = T[0]
    corridor_racks(x0, z0, x1, z1, yf + 1, [_spear, _spear, _barrel, _grind, _spear, _spear, _fletch, _chest],
                   skip=[(87, 66, 92, 69)])
    ix0, iz0, ix1, iz1 = x0 + 3, z0 + 3, x1 - 3, z1 - 3
    fusuma(ix0, iz0, ix1, iz1, yf, openings=door + [(79, iz0), (80, iz0), (ix0, 55), (ix0, 56), (ix1, 55), (ix1, 56),
                                                     (72, iz1), (73, iz1)])
    for (cx, cz) in ((69, 47), (69, 63), (90, 47)):
        for dx in range(3):
            for dz in range(2):
                rice(cx + dx, yf + 1, cz + dz, 2 if (dx + dz) % 2 == 0 else 1)
    for (cx, cz) in ((90, 61), (84, 47), (74, 47)):
        for dx in range(2):
            place(cx + dx, yf + 1, cz, B('barrel', facing_direction=1))
            place(cx + dx, yf + 2, cz, B('barrel', facing_direction=1))
            place(cx + dx, yf + 1, cz + 1, B('decorated_pot', direction=0))
    # 砲：朝南北的窗
    for cx in (70, 86):
        cannon(cx, yf + 1, z0 + 1, 'n')
    cannon(76, yf + 1, z1 - 1, 's')

    # ---- 二層：武者溜（疊蓆大間）＋入側的甲冑櫃
    (x0, z0, x1, z1), yf, yt = T[1]
    ix0, iz0, ix1, iz1 = x0 + 3, z0 + 3, x1 - 3, z1 - 3
    tatami(ix0 + 1, iz0 + 1, ix1 - 1, iz1 - 1, yf)
    fusuma(ix0, iz0, ix1, iz1, yf, openings=[(79, iz0), (80, iz0), (79, iz1), (80, iz1), (ix0, 55), (ix0, 56),
                                             (ix1, 55), (ix1, 56)], gold=True)
    corridor_racks(x0, z0, x1, z1, yf + 1, [_chest, _spear, _smith, _chest, _loom, _spear])
    # 座布團兩列＋矮几（沿樓梯區南北兩側）
    for x in range(ix0 + 2, ix1 - 1, 2):
        if in_res(x, iz0 + 2) or in_res(x, iz1 - 2):
            continue
        cushion(x, yf + 1, iz0 + 2)
        cushion(x, yf + 1, iz1 - 2, 'purple')
    for x in (ix0 + 2, ix1 - 2):
        for z in range(iz0 + 2, iz1 - 1, 3):
            if not in_res(x, z, 1):
                low_table(x, yf + 1, z)
    byobu([(x, iz0 + 1) for x in range(ix0 + 2, ix0 + 6)], yf + 1, 'n')
    byobu([(x, iz0 + 1) for x in range(ix1 - 5, ix1 - 1)], yf + 1, 'n')
    for (x, z) in ((ix0 + 1, iz0 + 1), (ix1 - 1, iz0 + 1), (ix0 + 1, iz1 - 1), (ix1 - 1, iz1 - 1)):
        andon(x, yf + 1, z)

    # ---- 三層：軍議之間（北側長几＋座布團、地圖桌；南側金屏風與掛軸）
    (x0, z0, x1, z1), yf, yt = T[2]
    tatami(x0 + 1, z0 + 1, x1 - 1, z1 - 1, yf)
    zt = z0 + 2
    for x in range(76, 85):
        low_table(x, yf + 1, zt)
        cushion(x, yf + 1, zt - 1)
        if not in_res(x, zt + 1):
            cushion(x, yf + 1, zt + 1, 'purple')
    place(75, yf + 1, zt, B('cartography_table'))
    place(85, yf + 1, zt, B('cartography_table'))
    byobu([(x, z1 - 1) for x in range(74, 87) if not 78 <= x <= 82], yf + 1, 's')
    for x in (x0 + 2, x1 - 2):
        scroll(x, yf + 2, z0 + 1, 'n')
    for z in range(z0 + 3, z1 - 2, 4):
        andon(x0 + 1, yf + 1, z)
        andon(x1 - 1, yf + 1, z)
    for (x, z) in ((x0 + 1, z0 + 1), (x1 - 1, z0 + 1), (x0 + 1, z1 - 1), (x1 - 1, z1 - 1)):
        place(x, yf + 1, z, B('decorated_pot', direction=0))

    # ---- 四層：望樓前室（腰掛、太鼓、鐘）
    (x0, z0, x1, z1), yf, yt = T[3]
    for x in range(x0 + 2, x1 - 1):
        if x % 3 == 0:
            continue
        place(x, yf + 1, z0 + 1, stair('spruce', 'n'))          # 面向北窗的腰掛
    place(x0 + 1, yf + 1, z0 + 1, B('barrel', facing_direction=FD['e']))   # 太鼓（橫放的桶）
    place(x1 - 1, yf + 1, z0 + 1, B('barrel', facing_direction=FD['w']))
    place(x0 + 1, yt, z1 - 2, B('bell', attachment='hanging', direction=0))
    for (x, z) in ((x0 + 1, z1 - 1), (x1 - 1, z1 - 1)):
        andon(x, yf + 1, z)

    # ---- 五層：城主座敷（床之間、掛軸、金屏風、矮几、座布團）
    (x0, z0, x1, z1), yf, yt = T[4]
    for x in range(x0 + 1, x1):                                  # 床之間：北牆中段一段高起
        if 79 <= x <= 81:
            put(x, yf + 1, z0 + 1, slab('dark_oak'))
    scroll(80, yf + 2, z0 + 1, 'n', h=2)
    place(79, yf + 2, z0 + 1, B('decorated_pot', direction=0))
    place(81, yf + 2, z0 + 1, B('white_candle', candles=2, lit=True))
    byobu([(x, z0 + 1) for x in (76, 77, 83, 84)], yf + 1, 'n')
    low_table(82, yf + 1, z0 + 3)
    cushion(82, yf + 1, z0 + 2)
    cushion(83, yf + 1, z0 + 3, 'purple')
    andon(x0 + 1, yf + 1, z0 + 3)
    andon(x1 - 1, yf + 1, z0 + 3)
    # 室內四面牆下段改成金色腰板（竹木板），上段白壁
    for side, cells in __import__('parts').sides(x0, z0, x1, z1):
        for (x, z) in cells[1:-1]:
            if name_of(get(x, yf + 1, z)) in ('dark_oak_planks', 'spruce_planks', 'stripped_dark_oak_log'):
                put(x, yf + 1, z, B('bamboo_planks'))


# ------------------------------------------------------------ 隅櫓
def yagura_rooms():
    for rects, outs, door, plan in yg.RECTS:
        for i, ((a0, c0, a1, c1), yb, yt) in enumerate(rects):
            y = yb + 1
            seq = [_spear, _barrel, _spear, _grind] if i == 0 else [_chest, _spear, _pot, _shelf]
            from parts import sides
            k = 0
            stairs = []
            for j, (sx, sz, d, sd) in enumerate(plan):
                if j in (i - 1, i):
                    stairs.append((sx, sz))
            for side, cells in sides(a0 + 1, c0 + 1, a1 - 1, c1 - 1):
                for n, (x, z) in enumerate(cells[1:-1]):
                    if n % 3:
                        continue
                    if any(sx - 2 <= x <= sx + 9 and sz - 2 <= z <= sz + 3 for sx, sz in stairs):
                        continue
                    if abs(x - door[0]) <= 2 and abs(z - door[1]) <= 2:
                        continue
                    seq[k % len(seq)](x, y, z, OPP[side])
                    k += 1
            if i == 0:
                # 砲：朝城外兩面各一門
                cx, cz = (a0 + a1) // 2, (c0 + c1) // 2
                for s in outs:
                    if s == 's':
                        cannon(cx + 2, y, c1 - 1, 's')
                    elif s == 'n':
                        cannon(cx + 2, y, c0 + 1, 'n')
                    elif s == 'e':
                        cannon(a1 - 1, y, cz - 2, 'e')
                    else:
                        cannon(a0 + 1, y, cz - 2, 'w')


# ------------------------------------------------------------ 御殿
def goten_rooms():
    y = GS + 2                                            # 疊蓆上一格（下段之間）
    # 大廣間：西側上段之間（x39..43）高一格，x44 一排半階
    for x in range(39, 45):
        for z in range(87, 96):
            put(x, y, z, B('bamboo_mosaic' if (x + z) % 2 else 'bamboo_planks') if x < 44 else
                B('bamboo_mosaic_slab', **{'minecraft:vertical_half': 'bottom'}))
    yu = y + 1
    # 床之間（西牆中段一段高起）、掛軸、花器、燭台、違棚
    for z in range(89, 95):
        put(39, yu, z, B('dark_oak_planks'))
    for z in (91, 92):
        scroll(39, yu + 1, z, 'w')
    place(39, yu + 1, 90, B('decorated_pot', direction=1))
    place(39, yu + 1, 93, B('white_candle', candles=1, lit=True))
    put(39, yu + 1, 94, slab('dark_oak', top=True))
    put(39, yu + 2, 89, slab('dark_oak'))
    # 上段之間：城主座布團＋脇息、兩側金屏風
    byobu([(x, 88) for x in range(40, 44)], yu, 's')
    byobu([(x, 94) for x in range(40, 44)], yu, 'n')
    place(41, yu, 92, B('purple_carpet'))
    place(41, yu, 91, tdoor('spruce_trapdoor', 'w', open=False))       # 脇息（扶手）
    # 隔間（x=45）的襖改成金襖、開口上加長押、頂上一排欄間
    mx = 45
    for z in range(87, 96):
        if z in (91, 92):
            put(mx, GS + 5, z, log('dark_oak_log', 'z'))
        else:
            for yy in (GS + 2, GS + 3, GS + 4):
                put(mx, yy, z, B('bamboo_planks' if z % 2 else 'birch_planks'))
        put(mx, GS + 6, z, B('spruce_fence'))
    # 下段（謁見）：兩列座布團面向上段
    for x in range(47, 58, 2):
        for z in (88, 94):
            cushion(x, y, z)
    for (x, z) in ((46, 87), (57, 87), (46, 95), (57, 95)):
        andon(x, y, z)
    # 書院：西室茶室（圍爐裏、茶釜）、東室書齋（書架、書見台、矮几）
    for z in range(105, 112):
        put(46, GS + 6, z, B('spruce_fence'))
    put(44, GS + 1, 107, B('campfire', extinguished=False, **{'minecraft:cardinal_direction': 'north'}))
    for (x, z) in ((43, 106), (45, 106), (43, 108), (45, 108), (44, 106), (44, 108), (43, 107), (45, 107)):
        put(x, GS + 1, z, B('dark_oak_planks'))
    for yy in range(GS + 3, GS + 7):                       # 自在鉤：鐵鍊吊茶釜
        put(44, yy, 107, B('iron_chain', pillar_axis='y'))
    put(44, GS + 2, 107, B('cauldron'))
    cushion(43, y, 110)
    cushion(45, y, 110)
    for x in range(51, 56):
        place(x, y, 105, B('bookshelf'))
    place(55, y, 106, B('lectern', **{'minecraft:cardinal_direction': 'west'}))
    low_table(53, y, 109)
    cushion(53, y, 110)
    andon(47, y, 105)
    andon(47, y, 111)


# ------------------------------------------------------------ 土藏
def kura_rooms():
    for (x0, z0, x1, z1) in ((110, 47, 118, 54), (110, 59, 118, 66)):
        y = GS + 1
        cx = (x0 + x1) // 2
        for x in range(x0 + 1, x1):
            for z in (z0 + 1,):
                if x % 2:
                    rice(x, y, z, 2)
                else:
                    place(x, y, z, B('barrel', facing_direction=1))
                    place(x, y + 1, z, B('barrel', facing_direction=1))
            put(x, y + 2, z0 + 1, slab('spruce', top=True)) if get(x, y + 2, z0 + 1) == 0 else None
            place(x, y + 3, z0 + 1, B('decorated_pot', direction=0) if x % 3 == 0 else B('chest', **{'minecraft:cardinal_direction': 'south'}))
        for z in range(z0 + 2, z1 - 1):
            for x in (x0 + 1, x1 - 1):
                if z % 2:
                    place(x, y, z, B('chest', **{'minecraft:cardinal_direction': 'east' if x == x0 + 1 else 'west'}))
                else:
                    rice(x, y, z, 1)
        place(cx, y + 6, (z0 + z1) // 2, lantern(True))


def build():
    tenshu_rooms()
    yagura_rooms()
    goten_rooms()
    kura_rooms()
