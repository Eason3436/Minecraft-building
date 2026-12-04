"""上層建築：各層甲板室量體與開口、飛彈筒平台、艦橋翼台、機庫、直升機甲板、煙囪本體、露天梯。

每一層用「俯視輪廓」（z → 半寬）描述；牆 1 格厚、屋頂就是上一層的露天甲板。
武器、雷達、欄杆、小物件在別的模組；這裡只做量體、門窗與露天通路。
"""
from core import *
import hull

LV = {1: (22, 24), 2: (26, 28), 3: (30, 32), 4: (34, 36)}     # 各層外牆的 y 範圍（地板 y0-1、屋頂 y1+1）
TIERS = {
    1: [(47, 47, 4), (48, 48, 5), (49, 61, 6), (62, 78, 8), (79, 100, 9), (101, 116, 6), (117, 146, 9), (147, 190, 10)],
    2: [(62, 62, 3), (63, 63, 4), (64, 78, 5), (79, 98, 8), (117, 134, 6), (135, 146, 7), (147, 163, 7)],
    3: [(64, 64, 3), (65, 65, 4), (66, 78, 5), (79, 96, 7), (136, 146, 5), (147, 163, 7)],
    4: [(66, 66, 4), (67, 67, 5), (68, 82, 6), (83, 94, 4)],
}
SPONSON = (56, 78, 11)          # 反艦飛彈筒平台：01 甲板向外延伸到這個半寬
WING = (69, 78, 12)             # 艦橋翼台（03 甲板高度）
FLIGHT = (164, 190)             # 直升機甲板（01 甲板高度）
HANGAR = (147, 163, 7)
FUNNEL = (118, 134)
FUNNEL_TOP = 47

FP = {}                         # 層 -> {z: 半寬}
NO_RAIL = set()                 # (x, y, z)：這些格子不放欄杆（梯口）
DOORS = []                      # (x, y, z, 朝外方向)：露天門，給室內與燈具模組用


def W():
    return B('white_concrete')


def D():
    return B('gray_concrete')


def fp_of(ranges):
    d = {}
    for z0, z1, h in ranges:
        for z in range(z0, z1 + 1):
            d[z] = h
    return d


def tier(fp, y0, y1):
    """依輪廓蓋一層：外牆 y0..y1、屋頂（甲板）y1+1；牆頂一圈留白色收邊。"""
    for z, h in fp.items():
        hp, hn = fp.get(z - 1, -1), fp.get(z + 1, -1)
        for d in range(0, h + 1):
            wall = d == h or d > hp or d > hn
            for y in range(y0, y1 + 1):
                sym(d, y, z, W() if wall else AIR)
            sym(d, y1 + 1, z, W() if wall else D())


def stairs_up(dx, y0, z0, dz, n=4, name='white_concrete'):
    """露天斜梯（兩舷對稱）：從 (z0, 地板 y0-1) 往 dz 方向每格升一格，共 n 階。梯口的欄杆位置記進 NO_RAIL。"""
    high = 's' if dz > 0 else 'n'
    for i in range(n):
        z, y = z0 + dz * i, y0 + i
        sym(dx, y, z, stair(name, high))
        for yy in range(y + 1, y + 4):
            sym(dx, yy, z, AIR)
    zt = z0 + dz * n
    for s in (1, -1):
        for yy in (y0 + n, y0 + n + 1):
            NO_RAIL.add((CX + s * dx, yy, zt))
            NO_RAIL.add((CX + s * dx, yy, zt - dz))
        NO_RAIL.add((CX + s * dx, y0, z0 - dz))


def build():
    FP.clear()
    NO_RAIL.clear()
    DOORS.clear()
    for k, r in TIERS.items():
        FP[k] = fp_of(r)
        tier(FP[k], *LV[k])
    sponsons()
    wings()
    hangar()
    flight_deck()
    funnel()
    weather_stairs()
    doors()
    scuttles()
    bridge_windows()


def sponsons():
    """反艦飛彈筒平台（01 甲板外伸），下面是有頂的舷側通道。"""
    z0, z1, d1 = SPONSON
    for z in range(z0, z1 + 1):
        inner = FP[1].get(z, 0)
        e = min(d1, hull.edge(z))
        for d in range(inner + 1, e + 1):
            sym(d, D01, z, W() if d == e or z in (z0, z1) else D())
        if z % 4 == 1:                                        # 托架
            symd(inner + 1, D01 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))
            symd(e, D01 - 1, z, lambda o: stair('white_concrete', o, ud=True))


def wings():
    """艦橋翼台：從艦橋側牆伸到船舷，下面用倒樓梯托住；往後接到主桅兩側的信號甲板。"""
    z0, z1, d1 = WING
    for z in range(z0, z1 + 1):
        inner = max(FP[4].get(z, 0), FP[3].get(z, 0))
        for d in range(inner + 1, d1 + 1):
            if z >= 76 and d > 7:
                continue                                      # 後段只留一格寬的走道
            edge_ = d == d1 or z == z0 or (z == 75 and d > 7) or (z >= 76 and d == 7)
            sym(d, D03, z, W() if edge_ else D())
        symd(inner + 1, D03 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))
    for z in (z0, 75):                                        # 斜撐
        for i, d in enumerate(range(8, d1)):
            if i < 3:
                symd(d, D03 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))


def hangar():
    """機庫（兩層樓高），門朝艦尾開向直升機甲板，門已捲起。"""
    z0, z1, h = HANGAR
    for z in range(z0 + 1, z1):
        for d in range(0, h):
            for y in range(D01 + 1, D03):
                sym(d, y, z, AIR)
    for d in range(0, h):                                     # 機庫前端艙壁
        for y in range(D01 + 1, D03):
            sym(d, y, z0, W())
    for d in range(0, 5):                                     # 門洞 9 寬 × 5 高
        for y in range(D01 + 1, D01 + 6):
            sym(d, y, z1, AIR)
    for d in range(0, 5):                                     # 捲起的門簾留一截
        sym(d, D01 + 5, z1, B('iron_trapdoor', direction=TDIR['n'], open_bit=True))
    for y in range(D01 + 1, D01 + 6):                         # 門軌
        sym(5, y, z1, B('light_gray_concrete'))


def flight_deck():
    z0, z1 = FLIGHT
    for z in range(z0, z1 + 1):
        e = hull.edge(z)
        for d in range(0, e + 1):
            sym(d, D01, z, W() if d == e or z == z1 else D())
        if z % 5 == 2:                                        # 外伸部分的托架
            symd(11, D01 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))
            symd(e, D01 - 1, z, lambda o: stair('white_concrete', o, ud=True))
    # 機庫兩側 01 甲板的外緣也伸到船舷，讓小艇甲板一路通到直升機甲板
    for z in range(HANGAR[0], HANGAR[1] + 1):
        e = hull.edge(z)
        for d in range(10, e + 1):
            sym(d, D01, z, W() if d == e else D())
        if z % 5 == 2:
            symd(11, D01 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))
            symd(e, D01 - 1, z, lambda o: stair('white_concrete', o, ud=True))


def funnel():
    """寬大的單煙囪：前緣後傾、頂部黑帽；內部中空留給煙道。"""
    black = B('black_concrete')
    z0, z1 = FUNNEL
    top = FUNNEL_TOP
    for y in range(D02 + 1, top + 1):
        t = (y - D02) / (top - D02)
        a = int(round(z0 + 4.2 * t))            # 前緣後傾
        b = int(round(z1 - 1.2 * t))
        h = 5 if y < 40 else 4
        col = black if y >= top - 2 else W()
        for z in range(a, b + 1):
            for d in range(0, h + 1):
                edge_ = d == h or z in (a, b)
                if d == h and z in (a, b):
                    continue                    # 轉角倒掉一格，俯視是圓角矩形
                if edge_ or (d == h - 1 and z in (a, b)):
                    sym(d, y, z, col)
                else:
                    sym(d, y, z, AIR)
    for z in range(z0 + 2, z1 - 1):             # 煙道往下通進機艙棚
        for d in range(0, 3):
            sym(d, D02, z, AIR)


def weather_stairs():
    """露天通路：主甲板 ⇄ 01 甲板 ⇄ 直升機甲板 ⇄ 艉段主甲板 ⇄ 後甲板。"""
    stairs_up(7, MAIN + 1, 52, +1)              # 艏樓甲板 → 飛彈筒平台（沿前甲板室側牆）
    stairs_up(8, MAIN + 1, 113, +1)             # 舯部主甲板 → 小艇甲板
    # 直升機甲板 → 艉段主甲板（往艦尾下）
    for i in range(4):
        z, y = FLIGHT[1] + 1 + i, D01 - i
        for d in (8, 9):
            symd(d, y, z, lambda o: stair('white_concrete', 'n'))
            for s in (1, -1):
                NO_RAIL.add((CX + s * d, D01 + 1, FLIGHT[1]))
    # 艉段主甲板 → 後甲板
    for i in range(4):
        z, y = hull.BREAK + 1 + i, MAIN - i
        for d in (9, 10):
            symd(d, y, z, lambda o: stair('white_concrete', 'n'))
            for s in (1, -1):
                NO_RAIL.add((CX + s * d, MAIN + 1, hull.BREAK))


SIDE_DOORS = {1: (54, 70, 90, 108, 126, 142, 158, 178), 2: (72, 90, 140), 3: (88, 141), 4: (72,)}


def doors():
    """露天水密門：鐵門＋內側拉桿（拉桿扳下＝門開著掛住，像錨泊時的常態）；門檻墊高一格當水密門檻的意思用門框表達。"""
    for lvl, zs in SIDE_DOORS.items():
        y0 = LV[lvl][0]
        for z in zs:
            h = FP[lvl][z]
            for side in ('e', 'w'):
                s = 1 if side == 'e' else -1
                x = CX + s * h
                put_door(x, y0, z, 'iron_door', side, open=True, hinge=(side == 'w'))
                put(x - s, y0 + 1, z + 1, lever(OPP[side], on=True))
                DOORS.append((x, y0, z, side))
    # 第一層後端通往艉段主甲板的門、機庫內通往第二層的門
    put_door(CX, LV[1][0], 190, 'iron_door', 's', open=True)
    put(CX + 1, LV[1][0] + 1, 189, lever('n', on=True))
    DOORS.append((CX, LV[1][0], 190, 's'))


def scuttles():
    """上層建築側牆的方窗：每個房間眼睛高度一格，避開門與轉角。"""
    glass = B('black_stained_glass')
    skip2 = range(117, 135)                                   # 煙囪基座（進氣格柵在 deckgear）
    for lvl in (1, 2, 3):
        y = LV[lvl][0] + 1
        fp = FP[lvl]
        doors_z = set(SIDE_DOORS.get(lvl, ()))
        for z, h in fp.items():
            if fp.get(z - 1) != h or fp.get(z + 1) != h or fp.get(z - 2) != h or fp.get(z + 2) != h:
                continue
            if any(abs(z - dz) <= 1 for dz in doors_z):
                continue
            if lvl == 2 and z in skip2:
                continue
            if lvl >= 2 and HANGAR[0] <= z <= HANGAR[1]:
                continue
            if lvl == 1 and (z % 4 != 0):
                continue
            if lvl > 1 and (z % 3 != 0):
                continue
            sym(h, y, z, glass)


def bridge_windows():
    """艦橋窗帶（第四層前段 z 66..82）：正面與兩側連續的深色窗。方案由試片決定。"""
    style = VAR.get('window', 'B')
    y = LV[4][0] + 1
    fp = FP[4]
    cells = []                                                # (dx, z, 朝外方向)
    for z in range(66, 82):
        h = fp[z]
        hp = fp.get(z - 1, -1)
        if hp < h:                                            # 正面（含削角的階梯面）
            for d in range(max(hp + 1, 0), h + 1):
                cells.append((d, z, 'n' if d < h or hp < 0 else 'e'))
        elif z >= 69:
            cells.append((h, z, 'e'))
    for d, z, out in cells:
        corner = (out == 'n' and d == fp[z] and z > 66) or (out == 'e' and z in (68, 81))
        if style == 'A':
            if not corner and not (out == 'e' and z % 3 == 0) and not (out == 'n' and z == 66 and d in (2,)):
                sym(d, y, z, B('black_stained_glass'))
        else:
            if corner:
                continue
            sym(d, y, z, B('gray_stained_glass_pane') if style in ('B', 'C') else B('black_stained_glass'))
            # 窗上的遮陽簷：倒樓梯往外挑一格
            if out == 'n':
                sym(d, y + 1, z - 1, stair('white_concrete', 's', ud=True), keep=True)
            else:
                symd(d + 1, y + 1, z, lambda o: stair('white_concrete', OPP[o], ud=True), keep=True)
    if style == 'C':                                          # 夜裡艦橋內的紅色夜燈
        for z in (70, 76):
            sym(3, LV[4][0], z, B('redstone_torch', torch_facing_direction='top'))
