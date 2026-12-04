"""機艙：前後主機艙（各一組蒸汽渦輪＋減速齒輪箱帶一根軸）、兩間鍋爐艙、軸隧、艙底泵艙。

四個機艙都把第三、四甲板中間挖空成挑高空間（艙底 y=6 到第二甲板底下 y=16），兩舷留上下兩層走道，
一端留橫向走道；人從第三甲板兩舷最外側的水密門進出，直梯在每間後艙壁的兩舷。
"""
from core import *
import hull
import interior as I
from interior import HOLD, DK4, DK3, DK2, free, wt_door, W, LIGHTS
from rooms import P, Q, ok, ladder_way, pump, tank, rack, console, extinguisher, PIPE, face

SPACES = {'er1': (101, 117), 'br1': (119, 135), 'br2': (137, 151), 'er2': (153, 167)}
WELL = 6                        # |d|≤WELL 挖空
SHAFT = 5                       # 推進軸離中線的格數
LG, GR = 'light_gray_concrete', 'gray_concrete'
BAS = 'polished_basalt'


def lamp(x, y, z):
    if free(x, y, z) and A[x, y + 1, z] > 0:
        A[x, y, z] = lantern(True)
        LIGHTS.append((x, y, z))
        return True
    return False


def bulb(x, y, z):
    """把艙壁上那一塊換成亮著的銅燈（兩邊艙間都照得到）。"""
    A[x, y, z] = B('waxed_copper_bulb', lit=True)
    LIGHTS.append((x, y, z))


def pipe(x, y, z, axis):
    A[x, y, z] = B(BAS, pillar_axis=axis)


def cyl(xc, yc, z0, z1, name):
    """沿 z 的圓筒：3×3 斷面，四個角用樓梯修圓。"""
    for z in range(z0, z1 + 1):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx and dy:
                    b = stair(name, 'e' if dx < 0 else 'w', ud=dy < 0)
                else:
                    b = B(name)
                A[xc + dx, yc + dy, z] = b


def well(z0, z1, cross):
    """挖空成挑高機艙，留兩舷走道（上下兩層）與一端的上層橫向走道。cross='f' 前端／'a' 後端。"""
    zc = (z0, z0 + 1, z0 + 2) if cross == 'f' else (z1 - 2, z1 - 1, z1)
    for z in range(z0, z1 + 1):
        for d in range(-WELL, WELL + 1):
            A[CX + d, DK4, z] = AIR
            if z not in zc:
                A[CX + d, DK3, z] = AIR
        for s in (1, -1):
            x = CX + s * (WELL + 1)
            if free(x, DK4 + 1, z) and A[x, DK4, z] > 0:
                A[x, DK4 + 1, z] = B('iron_bars')
            if z not in zc and free(x, DK3 + 1, z) and A[x, DK3, z] > 0:
                A[x, DK3 + 1, z] = B('iron_bars')
    ze = zc[2] if cross == 'f' else zc[0]
    for d in range(-WELL, WELL + 1):
        A[CX + d, DK3 + 1, ze] = B('iron_bars')
    for s in (1, -1):                                         # 直梯：艙底 → 下層走道 → 上層走道
        ladder_way(CX + s * 8, z1, HOLD, DK3, 's')


def gallery_fit(z0, z1):
    """走道上的東西：靠船殼的配電盤與器材、走道底下的油水櫃、照明。"""
    for s in (1, -1):
        inn = 'w' if s > 0 else 'e'
        for z in range(z0 + 3, z1 - 2):
            d = 8
            while ok(CX + s * (d + 1), DK4 + 1, z):
                d += 1
            if d >= 9 and z % 3 == 0:
                rack(CX + s * d, DK4 + 1, z, inn, 2)
            if z % 4 == 1:
                tank(CX + s * 8, HOLD + 1, z, 2)
        for z in (z0 + 4, z1 - 4):
            lamp(CX + s * 9, DK3 - 1, z)                       # 上層走道底下
            lamp(CX + s * 8, DK4 - 1, z)                       # 下層走道底下
        extinguisher(CX + s * 10, DK3 + 1, z0 + 5)
    zm = (z0 + z1) // 2
    for x, z in ((CX, zm), (CX - 4, z0 + 5), (CX + 4, z0 + 5), (CX - 4, z1 - 3), (CX + 4, z1 - 3), (CX - 9, zm), (CX + 9, zm)):
        lamp(x, DK2 - 1, z)


def steam_main(s, za, zb, y=11):
    x = CX + s * SHAFT
    for z in range(min(za, zb), max(za, zb) + 1):
        pipe(x, y, z, 'z')


def engine_room(z0, z1, s, steam_from):
    """主機艙：s 那一舷是主機（高壓渦輪→低壓渦輪→減速齒輪箱→推進軸），另一舷是渦輪發電機與蒸發器。"""
    well(z0, z1, 'f')
    x = CX + s * SHAFT
    zt = z0 + 4
    cyl(x, 7, zt, zt + 2, LG)                                 # 高壓渦輪
    pipe(x, 7, zt + 3, 'z')
    cyl(x, 7, zt + 4, zt + 7, LG)                             # 低壓渦輪
    for z in (zt + 5, zt + 6):
        A[x, 9, z] = slab(GR)                                 # 排汽罩
    pipe(x, 7, zt + 8, 'z')
    gz0, gz1 = zt + 9, z1 - 1                                 # 減速齒輪箱
    for z in range(gz0, gz1 + 1):
        for d in range(SHAFT - 2, SHAFT + 2):
            for y in range(6, 11):
                edge = (z in (gz0, gz1)) + (d in (SHAFT - 2, SHAFT + 1)) + (y in (6, 10))
                A[CX + s * d, y, z] = B('iron_block') if edge >= 2 else B(LG)
            if d != SHAFT:
                A[CX + s * d, 11, z] = tdoor('iron_trapdoor', 'n', open=False)      # 檢視蓋
    A[CX + s * (SHAFT - 1), 8, gz0] = B('target')
    A[x, 6, z1] = B(BAS, pillar_axis='z')
    # 主蒸汽管：從鍋爐艙那一側的艙壁進來，沿頂上走到高壓渦輪再往下接
    if steam_from == 'aft':
        steam_main(s, zt + 1, z1 + 1)
    else:
        steam_main(s, z0 - 1, zt + 1)
    for y in (9, 10):
        pipe(x, y, zt + 1, 'y')
    # 另一舷：渦輪發電機、蒸發器
    xo = CX - s * 4
    cyl(xo, 7, z0 + 5, z0 + 7, GR)
    cyl(xo, 7, z0 + 8, z0 + 10, 'polished_andesite')
    A[xo, 9, z0 + 6] = rod(PIPE, 'u'); A[xo, 10, z0 + 6] = rod(PIPE, 'u')
    cyl(xo, 7, z0 + 12, z1 - 1, 'smooth_quartz')
    for z in (z0 + 13, z1 - 2):
        A[xo, 9, z] = rod(PIPE, 'u')
    # 中間走道：滑油泵、濾器
    pump(CX, 6, z0 + 4, 2); pump(CX + s, 6, z1 - 1, 2)
    tank(CX - s, 6, z1, 3)
    # 上層橫向走道＝機艙控制台：背後艙壁上一排儀表
    for d in (-2, -1, 1, 2):
        console(CX + d, DK3 + 1, z0 + 1, 's')
    for d in (-2, -1, 0, 1, 2):
        A[CX + d, DK3 + 2, z0 - 1] = B('target')
    for d in (-4, 4):
        bulb(CX + d, DK3 + 2, z0 - 1)
    P(CX, DK3 + 1, z0, face('lectern', 's'))
    gallery_fit(z0, z1)


def boiler_room(z0, z1, zb, steam_to):
    """鍋爐艙：左右各一座鍋爐（zb 起 7 格長），爐前朝艦尾，上面是汽鼓與接進煙囪的煙道。"""
    well(z0, z1, 'a')
    for s in (1, -1):
        inn = 'w' if s > 0 else 'e'
        for z in range(zb, zb + 7):
            for d in range(1, 5):
                for y in range(6, 13):
                    b = B(GR) if y == 6 else B(LG)
                    if y == 12 and d == 4:
                        b = stair(LG, inn)
                    A[CX + s * d, y, z] = b
        zf = zb + 6
        for d in (2, 3):
            A[CX + s * d, 7, zf] = face('lit_blast_furnace', 's')     # 燃燒器
            A[CX + s * d, 10, zf] = B('target')                       # 汽壓表
        A[CX + s * 1, 9, zf] = B('iron_block'); A[CX + s * 4, 9, zf] = B('iron_block')
        for z in range(zb, zb + 7):
            pipe(CX + s * 3, 13, z, 'z')                              # 汽鼓
        for z in range(zb + 1, zb + 6):                               # 煙道
            for d in (1, 2):
                for y in (13, 14, 15, 16):
                    A[CX + s * d, y, z] = B(GR)
        # 爐前：給水泵、燃油加熱器
        pump(CX + s * 2, 6, z1 - 2, 3)
        tank(CX + s * 4, 6, z1 - 1, 2)
        Q(CX + s * 3, 6, zf + 2, lever('u', on=False)) if False else None
        lamp(CX + s * 3, DK2 - 1, zf + 3)
    # 主蒸汽管：從汽鼓接到主機艙
    s, zr, zend = steam_to
    x = CX + s * SHAFT
    steam_main(s, zr, zend)
    for y in (12, 13):
        pipe(x, y, zr, 'y')
    pipe(CX + s * 4, 13, zr, 'x')
    for d in (-4, 4):
        bulb(CX + d, DK3 + 2, z1 + 1)
    gallery_fit(z0, z1)


def shaft(s, z_from, z_to):
    """推進軸：一路穿過艙壁到艉軸管；每隔一段一個軸承座。"""
    x = CX + s * SHAFT
    for z in range(z_from, z_to + 1):
        if not (z in hull.BULK or free(x, HOLD + 1, z)):
            break
        A[x, HOLD + 1, z] = B('iron_block') if z % 12 == 6 else B(BAS, pillar_axis='z')


def aux_spaces():
    """艙底：前泵艙（前梯塔底）、軸隧（後梯塔底到艉）。"""
    y = HOLD + 1
    wt_door(CX, HOLD, 186)
    for s in (1, -1):
        pump(CX + s * 4, y, 86, 2); pump(CX + s * 6, y, 86, 2)
        for z in (95, 97):
            tank(CX + s * 7, y, z, 2)
        lamp(CX + s * 5, DK4 - 1, 87); lamp(CX + s * 5, DK4 - 1, 96)
        tank(CX + s * 8, y, 171, 2); tank(CX + s * 8, y, 183, 2)
        pump(CX + s * 2, y, 195, 2)
        lamp(CX + s * 3, DK4 - 1, 171); lamp(CX + s * 3, DK4 - 1, 183)
        lamp(CX + s * 3, DK4 - 1, 192); lamp(CX + s * 3, DK4 - 1, 200)
    for z in (88, 92, 174, 178, 189, 196, 202):               # 艙底多掛幾盞
        for s in (1, -1):
            lamp(CX + s * 7, DK4 - 1, z)
    for z in (104, 110, 116, 122, 130, 140, 148, 156, 162):   # 機艙底層：走道底下與中間
        for s in (1, -1):
            lamp(CX + s * 8, DK4 - 1, z)
    P(CX - 3, y, 96, B('cauldron', cauldron_liquid='water', fill_level=6))
    P(CX, y, 98, B('iron_block')); P(CX + 1, y, 98, B('target'))
    P(CX, y, 181, B('crafting_table')); P(CX - 1, y, 181, B('barrel', facing_direction=1))
    extinguisher(CX + 1, y, 187)


def build():
    engine_room(*SPACES['er1'], +1, 'aft')
    boiler_room(*SPACES['br1'], 120, (+1, 118, 121))
    boiler_room(*SPACES['br2'], 139, (-1, 144, 152))
    engine_room(*SPACES['er2'], -1, 'fwd')
    # 後鍋爐艙的煙道：貼著天花板往前穿過艙壁，接到煙囪後面那一對排煙管
    for z in range(128, 140):
        for s in (1, -1):
            for d in (1, 2):
                A[CX + s * d, DK2 - 1, z] = B(GR)
    shaft(+1, 118, 204)
    shaft(-1, 168, 204)
    aux_spaces()
