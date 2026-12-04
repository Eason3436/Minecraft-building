"""甲板機具與露天細節：欄杆、錨機、繫纜樁、擋浪板、救生設備、小艇與吊架、艙口、通風筒、消防站、
舷梯、直升機與甲板標線、佈雷軌、旗桿、航行燈與甲板照明。

每個函式只做一種構件（可調大小的小函式），位置集中寫在 build() 之前的各區段函式裡；外型由第 6b 節的試片定案。
"""
from core import *
import hull
import superstructure as S

FLOOR_NAMES = ('white_concrete', 'gray_concrete', 'light_gray_concrete', 'yellow_concrete', 'red_concrete', 'black_concrete')


def bars():
    return B('iron_bars')


def torch(name='torch'):
    return B(name, torch_facing_direction='top')


# ================================================================== 欄杆
def _floor_mask(y):
    ids = [k for k, p in enumerate(M.palette) if str(p['name'])[10:] in FLOOR_NAMES]
    return np.isin(A[:, y, :], ids)


def deck_edges(y, z0=0, z1=Z - 1):
    """y 這一層露天甲板的邊緣格：回傳 [(x, z, 朝外方向字母…)]。

    條件：腳下是整塊甲板、上面是空的；某個方向的鄰格「同層沒有地板而且上面也是空的」（會掉下去），
    而且反方向那一格是可以站的甲板（只有一格寬、貼著牆的收邊不算走道，不裝欄杆）。
    """
    fl = _floor_mask(y)
    air1 = A[:, y + 1, :] == 0
    out = []
    for x in range(X):
        for z in range(max(z0, 0), min(z1, Z - 1) + 1):
            if not (fl[x, z] and air1[x, z]):
                continue
            dirs = []
            for d, (dx, dz) in VEC.items():
                a, c = x + dx, z + dz
                drop = not (0 <= a < X and 0 <= c < Z) or (A[a, y, c] == 0 and A[a, y + 1, c] == 0)
                if not drop:
                    continue
                b, e = x - dx, z - dz
                if 0 <= b < X and 0 <= e < Z and fl[b, e] and A[b, y + 1, e] <= 0:
                    dirs.append(d)
            if dirs:
                out.append((x, z, dirs))
    return out


def _rail_cell(x, y, z, dirs, style, corner):
    if (x, y, z) in S.NO_RAIL or A[x, y, z] != 0:
        return
    if style == 'A':
        put(x, y, z, bars())
    elif style == 'C':
        put(x, y, z, B('light_gray_stained_glass_pane'))
    elif style == 'B':
        along_z = dirs[0] in ('e', 'w')
        post = corner or (z % 3 == 0 if along_z else x % 3 == 2)
        if post:
            put(x, y, z, bars())
            put(x, y + 1, z, bars(), keep=True)
        else:
            put(x, y, z, chain('z' if along_z else 'x'))
            put(x, y + 1, z, chain('z' if along_z else 'x'), keep=True)
    elif style == 'T':                                        # 實心擋風板（艦橋翼台）：立起的鐵活板門貼在外緣
        put(x, y, z, tdoor('iron_trapdoor', dirs[0]))


def railings():
    style = VAR.get('rail', 'B')
    # 主甲板艏段（有舷弧，邊緣高度逐格變化）
    for z in range(hull.BULWARK_END + 1, 56):
        full, has_slab = hull.deck_lvl(z)
        n, prev, nxt = hull.EDGE[z], hull.EDGE.get(z - 1, 0), hull.EDGE.get(z + 1, 0)
        y = full + (2 if has_slab else 1)
        for s, side in ((1, 'e'), (-1, 'w')):
            for d in range(min(prev, nxt, n) + 1 if min(prev, nxt) < n else n, n + 1):
                x = CX + s * d
                if A[x, y - 1, z] != 0:
                    _rail_cell(x, y, z, [side], style, corner=d < n)
    # 其餘各層：主甲板（平直段）、後甲板、01–04 甲板
    for y in (MAIN, 17, D01, D02, D03, D04):
        for x, z, dirs in deck_edges(y, z0=56 if y == MAIN else 0):
            wing = y == D03 and S.WING[0] <= z <= 75 and abs(x - CX) > 7
            _rail_cell(x, y + 1, z, dirs, 'T' if wing else style, corner=len(dirs) > 1)


# ================================================================== 小構件（試片定案後的預設值寫在 VAR.get 裡）
def seat(x, z):
    """艏樓甲板有舷弧：回傳 (x, z) 可以放東西的 y；這一格甲板若是半磚，先補成整塊當機具底座。"""
    full, has_slab = hull.deck_lvl(z)
    if has_slab:
        put(x, full + 1, z, B('gray_concrete'))
        return full + 2
    return full + 1


def bollard(x, y, z, axis='z', style=None):
    """繫纜樁（雙柱）。"""
    style = style or VAR.get('bollard', 'A')
    dx, dz = (0, 1) if axis == 'z' else (1, 0)
    if style == 'A':                                          # 兩根黑石牆柱，中間空一格
        put(x, y, z, B('polished_blackstone_wall'))
        put(x + 2 * dx, y, z + 2 * dz, B('polished_blackstone_wall'))
    elif style == 'B':                                        # 兩格相鄰的黑蠟燭
        put(x, y, z, candle('black', 2))
        put(x + dx, y, z + dz, candle('black', 2))
    else:                                                     # C：重核（半格高的小方墩）相鄰兩顆
        put(x, y, z, B('heavy_core'))
        put(x + dx, y, z + dz, B('heavy_core'))


def capstan(x, y, z, style=None):
    """絞盤。"""
    style = style or VAR.get('capstan', 'B')
    if style == 'A':
        put(x, y, z, grind('standing', 0))
    elif style == 'B':
        put(x, y, z, B('lodestone'))
        put(x, y + 1, z, B('heavy_weighted_pressure_plate'))
    else:
        windlass(x, y, z)


def windlass(x, y, z):
    """錨機：中間機殼（高爐）、兩側各一個鏈輪（側掛砂輪）。寬 3、朝艦尾。"""
    put(x, y, z, B('blast_furnace', **{'minecraft:cardinal_direction': 'south'}))
    put(x - 1, y, z, grind('side', 1))
    put(x + 1, y, z, grind('side', 3))
    put(x, y + 1, z, B('heavy_weighted_pressure_plate'))


def raft(x, y, z, axis='z', n=2, style=None):
    """救生筏筒：白色圓筒橫躺在甲板邊。"""
    style = style or VAR.get('raft', 'A')
    dx, dz = (0, 1) if axis == 'z' else (1, 0)
    for i in range(n):
        a, c = x + dx * i, z + dz * i
        if style == 'A':
            put(a, y, c, B('bone_block', pillar_axis=axis))
        elif style == 'B':
            put(a, y, c, B('quartz_pillar', pillar_axis=axis))
        else:                                                 # C：架高在鐵柵托架上
            put(a, y, c, bars())
            put(a, y + 1, c, B('bone_block', pillar_axis=axis))


def vent(x, y, z, style=None, h=1):
    """通風筒。"""
    style = style or VAR.get('vent', 'C')
    if style == 'A':                                          # 灰色蘑菇頭
        for i in range(h):
            put(x, y + i, z, B('andesite_wall'))
        put(x, y + h, z, slab('smooth_stone'))
    elif style == 'B':                                        # 漏斗＝喇叭口風斗
        for i in range(h - 1):
            put(x, y + i, z, bars())
        put(x, y + h - 1, z, B('hopper', facing_direction=0))
    else:                                                     # C：白色蘑菇頭
        for i in range(h):
            put(x, y + i, z, B('diorite_wall'))
        put(x, y + h, z, slab('white_concrete'))


def hatch(x, y, z, style=None):
    """甲板艙口蓋。"""
    style = style or VAR.get('hatch', 'A')
    if style == 'A':
        put(x, y, z, tdoor('iron_trapdoor', 'n', open=False))
    elif style == 'B':
        put(x, y, z, B('heavy_weighted_pressure_plate'))
    else:
        put(x, y, z, B('daylight_detector'))


def life_ring(x, y, z, side):
    """救生圈：立起的紅樹活板門（紅框圓洞），貼在 side 那一側的牆或欄杆上。"""
    put(x, y, z, tdoor('mangrove_trapdoor', side), keep=True)


def louvre(x, y, z, side):
    """百葉通風口：立起的鐵活板門貼在牆上。"""
    put(x, y, z, tdoor('iron_trapdoor', side), keep=True)


def fire_station(x, y, z, side, reel_dz=1):
    """消防站：紅色消防箱（緋紅活板門貼牆）、旁邊牆上的水帶捲盤（側掛砂輪）、地上的滅火器（紅蠟燭）。"""
    put(x, y + 1, z, tdoor('crimson_trapdoor', side), keep=True)
    put(x, y, z, candle('red', 1), keep=True)
    d = {'e': 3, 'w': 1, 's': 2, 'n': 0}[side]
    put(x, y + 1, z + reel_dz, grind('side', d), keep=True)


def wall_light(x, y, z):
    """艙壁燈：把牆上那一塊換成珠光蛙明燈（白天是一塊淺色燈罩，夜裡發亮）。"""
    put(x, y, z, B('pearlescent_froglight'))


def hang_lantern(x, y, z):
    put(x, y, z, lantern(True), keep=True)


def locker(x, y, z):
    put(x, y, z, B('iron_block'), keep=True)


def lamp(x, y, z, style=None):
    """試片用：三種露天照明。"""
    style = style or 'A'
    if style == 'A':
        put(x, y, z, B('andesite_wall')); put(x, y + 1, z, B('andesite_wall')); put(x, y + 2, z, lantern(False))
    elif style == 'B':
        put(x, y, z, B('andesite_wall')); put(x, y + 1, z, B('andesite_wall')); put(x, y + 2, z, rod('end_rod', 'u'))
    else:
        put(x, y, z, B('white_concrete')); put(x, y + 1, z, B('white_concrete')); put(x, y + 2, z, B('pearlescent_froglight'))


def flag(x, y, z, colours, length=2):
    """旗：相連的色玻璃片，從旗桿往艦尾飄。colours＝由上到下每一列的顏色。"""
    for i, col in enumerate(colours):
        for k in range(length + 1):
            put(x, y - i, z + k, B(col + '_stained_glass_pane'))


# ================================================================== 艏樓甲板
def forecastle():
    # 艦艏旗桿、錨燈、艦艏旗
    y = seat(CX, 7)
    for i in range(5):
        put(CX, y + i, 7, bars())
    put(CX, y + 5, 7, rod('end_rod', 'u'))
    flag(CX, y + 4, 7, ('red',), length=1)
    y = seat(CX, 9)
    put(CX, y, 9, B('heavy_core'))                            # 艦艏導纜孔旁的單柱
    # 錨鏈：從兩舷的錨鏈孔拉到錨機
    for x in (CX - 1, CX + 1):
        y = seat(x, 12)
        put(x, y - 1, 12, B('black_concrete'))                # 錨鏈孔
        put(x, y, 12, chain('z'))
        y = seat(x, 13)
        put(x, y, 13, chain('z'))
        y = seat(x, 14)
        put(x, y, 14, chain('z'))
    yw = seat(CX, 15); seat(CX - 1, 15); seat(CX + 1, 15)
    windlass(CX, yw, 15)
    for x in (CX - 2, CX + 2):                                # 錨機兩側的止鏈器
        y = seat(x, 16)
        put(x, y, 16, B('heavy_core'))
    # 絞盤與繫纜樁
    y = seat(CX, 18)
    capstan(CX, y, 18)
    for s in (1, -1):
        y = seat(CX + 2 * s, 19)
        bollard(CX + 2 * s, y, 19, 'z')
        seat(CX + 2 * s, 21)
    # 擋浪板（V 形，尖端朝前）
    for i, z in enumerate((23, 23, 24, 25, 26)):
        d = i
        y = seat(CX + d, z)
        symd(d, y, z, lambda o: stair('white_concrete', 's'))
    # 砲前甲板：艙口、通風筒、備用錨鏈箱
    hatch(CX - 3, seat(CX - 3, 29), 29)
    vent(CX + 4, seat(CX + 4, 32), 32)
    vent(CX - 4, seat(CX - 4, 33), 33)
    # 砲後甲板（z 45–46）：兩舷繫纜樁、救生筏、船鐘
    for s in (1, -1):
        bollard(CX + 6 * s, MAIN + 1, 45, 'z')
        raft(CX + 7 * s, MAIN + 1, 49, 'z', 3)
    put(CX, MAIN + 1, 46, B('bell', attachment='standing', direction=0))


# ================================================================== 舯部與小艇甲板
def boat(s, z0, name, kind):
    """小艇（寬 3、長 9）：掛在 01 甲板外緣的吊艇架上，三分之二懸在舷外；s＝+1 右舷、−1 左舷。

    艇身用倒樓梯拼出 V 形艇底（上面是平的），上面鋪地毯當帆布罩；艇艏只留龍骨那一格，俯視是尖的。
    """
    y = D01 + 2                                               # 艇底那一層
    xs = [CX + s * d for d in (9, 10, 11)]                    # 內、龍骨、外
    out, inn = ('e', 'w') if s > 0 else ('w', 'e')
    for z in range(z0, z0 + 9):
        if z == z0:                                           # 艇艏
            put(xs[1], y, z, stair(name, 's', ud=True))
        elif z == z0 + 8:                                     # 艇艉板
            for x in xs:
                put(x, y, z, slab(name, top=True))
        else:
            put(xs[0], y, z, stair(name, out, ud=True))
            put(xs[1], y, z, B(name))
            put(xs[2], y, z, stair(name, inn, ud=True))
    if kind == 'launch':                                      # 交通艇：藍色帆布罩、艉部駕駛位
        for z in range(z0, z0 + 6):
            for x in (xs if z > z0 else xs[1:2]):
                put(x, y + 1, z, B('blue_carpet'))
        put(xs[1], y + 1, z0 + 6, B('light_gray_stained_glass_pane'))
        put(xs[1], y + 1, z0 + 7, B('heavy_core'))
    else:                                                     # 充氣快艇：黑色艇底、橘色浮具、舷外機
        for z in range(z0 + 1, z0 + 8):
            put(xs[1], y + 1, z, B('black_carpet'))
        put(xs[1], y + 1, z0 + 5, B('heavy_core'))
        put(xs[0], y + 1, z0 + 3, candle('orange', 3)); put(xs[2], y + 1, z0 + 3, candle('orange', 3))
        put(xs[1], y + 1, z0 + 8, B('polished_blackstone_wall'))
    for z, dz in ((z0 - 1, 1), (z0 + 9, -1)):                 # 兩端的吊艇架：甲板邊的立柱＋外伸吊臂＋吊索
        for yy in range(D01 + 1, D01 + 5):
            put(xs[0], yy, z, B('diorite_wall'))
            S.NO_RAIL.add((xs[0], yy, z))
        put(xs[0], D01 + 5, z, B('white_concrete'))
        put(xs[1], D01 + 5, z, slab('white_concrete', top=True))
        put(xs[1], D01 + 5, z + dz, slab('white_concrete', top=True))
        for yy in (D01 + 3, D01 + 4):
            put(xs[1], yy, z + dz, chain('y'))


def accommodation_ladder(z0=120, n=10):
    """右舷舷梯：從主甲板沿著船殼外側斜下到水面的小平台（錨泊時放下，玩家可以從水裡走上船）。"""
    x = X - 1
    for z in (z0 - 1, z0):                                    # 上平台與欄杆缺口
        put(x, MAIN, z, B('white_concrete'))
        S.NO_RAIL.add((x - 1, MAIN + 1, z)); S.NO_RAIL.add((x - 1, MAIN + 2, z))
    for i in range(n):
        put(x, MAIN - i, z0 + 1 + i, stair('white_concrete', 'n'))
    zb = z0 + n
    for z in (zb + 1, zb + 2):                                # 水面平台
        put(x, WL + 1, z, slab('white_concrete'))
    put(x, MAIN + 1, z0 - 2, bars()); put(x, MAIN + 2, z0 - 2, bars())           # 上平台前端的立柱與吊桿
    put(x, MAIN + 3, z0 - 2, bars())
    put(x, MAIN + 3, z0 - 1, chain('z')); put(x, MAIN + 3, z0, chain('z'))


def waist():
    # 舯部主甲板（z 101–116，魚雷管兩側）：繫纜樁、通風筒、救生筏
    for s in (1, -1):
        bollard(CX + 12 * s, MAIN + 1, 100, 'z')
        vent(CX + 7 * s, MAIN + 1, 102, h=2)
        raft(CX + 7 * s, MAIN + 1, 105, 'z', 4)
        hatch(CX + 8 * s, MAIN + 1, 111)
    # 小艇甲板（01 甲板 z 117–146 外側）
    boat(+1, 121, 'white_concrete', 'launch')
    boat(-1, 121, 'gray_concrete', 'rhib')
    for s in (1, -1):
        raft(CX + 8 * s, D01 + 1, 134, 'z', 2)
        vent(CX + 7 * s, D01 + 1, 118, h=1)
    # 主甲板後段（z 117–146 外側通道）：繫纜樁、艙口
    for s in (1, -1):
        bollard(CX + 12 * s, MAIN + 1, 136, 'z')
        hatch(CX + 11 * s, MAIN + 1, 144)
    accommodation_ladder()


# ================================================================== 艦橋周邊
def bridge_area():
    # 翼台：舷燈（左紅右綠）、羅經複示器、信號燈、救生圈
    y = D03 + 1
    put(CX - 11, y, 70, torch('redstone_torch'))
    put(CX + 11, y, 70, torch('copper_torch'))
    for s in (1, -1):
        put(CX + 10 * s, y, 73, B('andesite_wall')); put(CX + 10 * s, y + 1, 73, B('heavy_core'))    # 羅經複示器
        put(CX + 11 * s, y, 75, B('andesite_wall')); put(CX + 11 * s, y + 1, 75, lantern(False))     # 信號燈
        life_ring(CX + 9 * s, y, 69, 'n')
    # 信號甲板（03 甲板主桅兩側）：旗箱、救生筏
    for s, face in ((1, 1), (-1, 3)):
        put(CX + 6 * s, y, 95, B('chiseled_bookshelf', direction=2, books_stored=0b101101))
        put(CX + 6 * s, y + 1, 95, B('chiseled_bookshelf', direction=2, books_stored=0b011011))
        raft(CX + 6 * s, y, 81, 'z', 2)
    # 飛彈筒平台（01 甲板 z 56–78）：平台前端的救生筏、通風筒
    for s in (1, -1):
        vent(CX + 9 * s, D01 + 1, 57, h=1)
        life_ring(CX + 10 * s, D01 + 1, 78, 's')
    # 02 甲板艦橋前（z 62–65 的小露台）不放東西，留給視野


# ================================================================== 直升機甲板與機庫口
def helicopter(zn=171, y0=D01 + 1):
    """卡-28 艦載直升機：短胖機身、共軸雙旋翼、雙垂尾。機頭朝艦艏，停在著艦圈中央。"""
    g = 'light_gray_concrete'
    for dx in (-1, 1):
        put(CX + dx, y0, zn + 2, B('polished_blackstone_wall'))             # 前輪
    for dx in (-2, 2):
        put(CX + dx, y0, zn + 7, B('polished_blackstone_wall'))             # 主輪
        put(CX + dx, y0 + 1, zn + 7, slab(g))
    for z in range(zn + 1, zn + 10):                                        # 機身
        for dx in (-1, 0, 1):
            for y in range(y0 + 1, y0 + 4):
                put(CX + dx, y, z, B(g))
    for dx in (-1, 0, 1):                                                   # 機鼻
        put(CX + dx, y0 + 1, zn, stair(g, 's', ud=True))
        put(CX + dx, y0 + 2, zn, B('black_stained_glass'))
        put(CX + dx, y0 + 3, zn, stair(g, 's'))
    put(CX, y0, zn + 1, slab('gray_concrete', top=True))                    # 機鼻下的搜索雷達罩
    for dx in (-1, 1):
        for z in (zn + 1, zn + 2, zn + 5):
            put(CX + dx, y0 + 2, z, B('black_stained_glass'))               # 駕駛艙與機艙側窗
        put(CX + 2 * dx, y0 + 2, zn + 4, tdoor('iron_trapdoor', 'w' if dx > 0 else 'e'), keep=True)   # 滑門
    for z in range(zn + 3, zn + 8):                                         # 發動機艙
        put(CX, y0 + 4, z, B('gray_concrete'))
        for dx in (-1, 1):
            put(CX + dx, y0 + 4, z, slab('gray_concrete'))
    put(CX, y0 + 4, zn + 2, stair('gray_concrete', 's'))
    put(CX, y0 + 4, zn + 8, stair('gray_concrete', 'n'))
    zr = zn + 5                                                             # 旋翼軸與上下兩層旋翼
    for y in (y0 + 5, y0 + 6, y0 + 7):
        put(CX, y, zr, B('polished_blackstone_wall'))
    for k in range(1, 9):
        for sg in (1, -1):
            put(CX, y0 + 6, zr + sg * k, tdoor('iron_trapdoor', 'n', open=False, top=True), keep=True)
            put(CX + sg * k, y0 + 7, zr, tdoor('iron_trapdoor', 'n', open=False, top=True), keep=True)
    for z in range(zn + 10, zn + 13):                                       # 尾桁
        put(CX, y0 + 3, z, B(g))
        put(CX, y0 + 2, z, stair(g, 'n', ud=True) if z == zn + 10 else slab(g, top=True))
    for dx in (-2, -1, 1, 2):                                               # 平尾與雙垂尾
        put(CX + dx, y0 + 3, zn + 12, slab(g, top=True))
    for dx in (-2, 2):
        put(CX + dx, y0 + 4, zn + 12, B(g))
        put(CX + dx, y0 + 5, zn + 12, slab(g))
    put(CX, y0 + 4, zn + 12, torch('redstone_torch'))                       # 防撞燈


def flight_deck():
    z0, z1 = S.FLIGHT
    zc = 177
    white, yellow = B('white_concrete'), B('yellow_concrete')
    for z in range(z0 + 1, z1):
        for d in range(0, 13):
            r = math.hypot(d, z - zc)
            if 8.0 <= r < 9.0:
                sym(d, D01, z, white)                                       # 著艦圈
            elif r < 1.5:
                sym(d, D01, z, yellow)                                      # 魚叉格柵位置
        if z % 2 == 0 and abs(z - zc) > 9:
            put(CX, D01, z, white)                                          # 中線
    for d in range(9, 12):
        sym(d, D01, zc, white)                                              # 橫向對位線
    for z in range(z0 + 1, z1):                                             # 兩舷安全網（平躺的鐵活板門外伸一格），不裝欄杆
        for s, side in ((1, 'e'), (-1, 'w')):
            x = CX + s * 14
            if inb(x, D01, z):
                put(x, D01, z, tdoor('iron_trapdoor', side, open=False, top=True), keep=True)
            S.NO_RAIL.add((CX + s * 13, D01 + 1, z)); S.NO_RAIL.add((CX + s * 13, D01 + 2, z))
    helicopter()
    # 機庫口兩側：消防站、滅火器、甲板管制燈
    for s, side in ((1, 'w'), (-1, 'e')):
        fire_station(CX + 7 * s, D01 + 1, 164, 'n', reel_dz=0)
        put(CX + 8 * s, D01 + 1, 164, candle('red', 2), keep=True)
        put(CX + 6 * s, D01 + 6, 164, lantern(True), keep=True)


# ================================================================== 艉段與後甲板
def stern():
    y = MAIN + 1
    # 艉段主甲板（z 191–204）：反潛火箭旁的備彈箱、繫纜樁
    for s in (1, -1):
        locker(CX + 3 * s, y, 201)
        bollard(CX + 12 * s, y, 196, 'z')
        vent(CX + 2 * s, y, 196, h=1)
    q = 18
    # 後甲板：佈雷軌（兩道）、絞盤、繫纜樁、艙口、通風筒
    for z in range(219, ZS):
        for s in (1, -1):
            put(CX + 7 * s, q, z, B('rail', rail_direction=0), keep=True)
    capstan(CX, q, 228)
    for s in (1, -1):
        bollard(CX + 9 * s, q, 222, 'z')
        bollard(CX + 9 * s, q, 231, 'z')
        hatch(CX + 4 * s, q, 221)
        vent(CX + 3 * s, q, 233, h=1)
        raft(CX + 10 * s, q, 226, 'z', 2)
    put(CX - 4, q, 230, grind('standing', 1))                               # 拖曳誘餌絞車
    put(CX - 4, q, 231, B('blast_furnace', **{'minecraft:cardinal_direction': 'north'}))
    put(CX + 4, q, 231, B('iron_block')); put(CX + 5, q, 231, B('iron_block'))   # 器材箱
    # 艦尾旗桿、艦旗、艉燈
    for i in range(3):
        put(CX, q + i, ZS, bars())
    flag(CX, q + 4, ZS, ('white', 'blue'), length=2)
    put(CX, q + 5, ZS, bars())
    put(CX + 3, q, ZS, rod('end_rod', 's'), keep=True)
    life_ring(CX + 5, q, ZS - 1, 's'); life_ring(CX - 5, q, ZS - 1, 's')


# ================================================================== 艙壁上的東西與照明
def bulkhead_fittings():
    """主甲板兩側通道的艙壁：消防站、救生圈、百葉、艙壁燈；有頂通道的吊燈。"""
    fp = S.FP[1]
    y = MAIN + 1
    plan = {                                                               # z → 種類（兩舷相同；真船兩舷大致對稱）
        51: 'ring', 57: 'fire', 66: 'louvre', 74: 'ring', 82: 'louvre', 86: 'fire', 94: 'louvre', 98: 'ring',
        104: 'louvre', 110: 'louvre', 121: 'louvre', 123: 'louvre', 129: 'fire', 133: 'louvre', 138: 'ring',
        145: 'louvre', 150: 'louvre', 154: 'fire', 162: 'ring', 170: 'louvre', 174: 'fire', 182: 'ring', 186: 'louvre',
    }
    for z, kind in plan.items():
        h = fp.get(z)
        if h is None or fp.get(z - 1) != h or fp.get(z + 1) != h:
            continue
        for s, side in ((1, 'w'), (-1, 'e')):                               # side＝東西貼牆的那一側
            x = CX + s * (h + 1)
            if A[x, y, z] != 0 or A[x, y + 1, z] != 0:
                continue
            if kind == 'ring':
                life_ring(x, y + 1, z, side)
            elif kind == 'louvre':
                louvre(x, y + 2, z, side)
            elif kind == 'fire':
                fire_station(x, y, z, side)
    # 艙壁燈：每扇露天門上方一盞
    for (x, y0, z, side) in S.DOORS:
        if side in ('e', 'w'):
            wall_light(x, y0 + 2, z)
    # 有頂通道的吊燈（飛彈筒平台下、機庫兩側與直升機甲板下）
    for z in range(58, 78, 6):
        for s in (1, -1):
            hang_lantern(CX + s * (fp[z] + 2), D01 - 1, z)
    for z in range(150, 190, 8):
        for s in (1, -1):
            hang_lantern(CX + s * 12, D01 - 1, z)
    # 上層各層的門旁：救生圈與百葉
    for lvl, zs in ((2, (84, 94, 138)), (3, (84, 92, 144))):
        fp2 = S.FP[lvl]
        yy = S.LV[lvl][0]
        for i, z in enumerate(zs):
            h = fp2.get(z)
            if h is None or fp2.get(z - 1) != h or fp2.get(z + 1) != h:
                continue
            for s, side in ((1, 'w'), (-1, 'e')):
                x = CX + s * (h + 1)
                if A[x, yy - 1, z] == 0:
                    continue                                                # 外面沒有甲板可站
                if i % 2 == 0:
                    life_ring(x, yy + 1, z, side)
                else:
                    louvre(x, yy + 2, z, side)


def build():
    forecastle()
    waist()
    bridge_area()
    flight_deck()
    stern()
    bulkhead_fittings()
    railings()
