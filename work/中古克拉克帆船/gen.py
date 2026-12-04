"""中古克拉克帆船「聖克拉拉號」生成器。

座標：X=寬（船中線 x=10）、Y=高（水線 y=5）、Z=長（船首 -Z、船尾 +Z）。
pass：hull → castles → details → interior → rigging → finish。
"""
import sys, math, random, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'))
from structure_builder import StructureBuilder

VER = (1 << 24) | (26 << 16) | (60 << 8)
X, Y, Z = 21, 52, 64
CX = 10
WATER = 5
FC_END = 23      # 艏樓後牆 z
AC_START = 45    # 艉樓前牆 z
T2_END = 16      # 上艏樓後牆 z
POOP = 51        # 艉樓上層前牆 z
FM, MM, MZ = 19, 35, 55   # 前桅、主桅、後桅 z

M = StructureBuilder((X, Y, Z), HERE / 'mojang-blocks.json', block_version=VER)
A = M.blocks
R = random.Random(1204)
B = M.block


def inb(x, y, z):
    return 0 <= x < X and 0 <= y < Y and 0 <= z < Z


def put(x, y, z, b):
    if inb(x, y, z):
        A[x, y, z] = b


def put_air(x, y, z, b):
    if inb(x, y, z) and A[x, y, z] == 0:
        A[x, y, z] = b


def mix(*pairs):
    tot = sum(w for _, w in pairs)
    r = R.random() * tot
    for b, w in pairs:
        r -= w
        if r < 0:
            return b
    return pairs[-1][0]


# ---------------- 調色盤 ----------------
TAR = [(B('dark_oak_planks'), 6), (B('stripped_dark_oak_wood'), 2), (B('dark_oak_log', pillar_axis='z'), 1)]
HULL = [(B('spruce_planks'), 6), (B('stripped_spruce_wood'), 2), (B('dark_oak_planks'), 1)]
DECK = [(B('oak_planks'), 6), (B('stripped_oak_wood'), 2), (B('spruce_planks'), 1)]
FLOOR = [(B('spruce_planks'), 5), (B('oak_planks'), 2)]
WALE = B('dark_oak_log', pillar_axis='z')
WALE_X = B('dark_oak_log', pillar_axis='x')
RIDER = B('stripped_dark_oak_log', pillar_axis='y')
KEEL = B('dark_oak_log', pillar_axis='z')
POST = B('stripped_spruce_log')
FENCE = B('spruce_fence')
DFENCE = B('dark_oak_fence')
GLASS = B('glass_pane')
LANTERN = B('lantern')
HLANTERN = B('lantern', hanging=True)
SHIELDS = [B('red_wool'), B('white_wool'), B('yellow_wool'), B('white_wool')]
SAIL = B('white_wool')
CROSS = B('red_wool')
MAST = B('spruce_log')
TOPMAST = B('stripped_spruce_log')
YARD_X = B('spruce_log', pillar_axis='x')
YARD_Z = B('spruce_log', pillar_axis='z')
SLAB_TOP = B('spruce_slab', **{'minecraft:vertical_half': 'top'})
DSLAB_TOP = B('dark_oak_slab', **{'minecraft:vertical_half': 'top'})


def stairs(d, up=False, wood='spruce'):
    return B(f'{wood}_stairs', weirdo_direction=d, upside_down_bit=up)


def door(x, y, z, facing, wood='spruce'):
    put(x, y, z, B(f'{wood}_door', **{'minecraft:cardinal_direction': facing}, upper_block_bit=False))
    put(x, y + 1, z, B(f'{wood}_door', **{'minecraft:cardinal_direction': facing}, upper_block_bit=True))


# ---------------- 船形 ----------------
WY = [0.6, 3.0, 4.6, 5.6, 6.3, 6.7, 7.0, 7.1, 7.1, 7.0, 6.9, 6.7, 6.6, 6.5, 6.4, 6.2, 6.1, 6.0, 5.9, 5.9]


def zf(y):
    return 19 - 8 * math.sqrt(min(y, 13) / 13)


def ze(y):
    return 58 + min(2, min(y, 13) // 4)


def fz(z, y):
    yy = min(y, 13)
    a, b = zf(yy), ze(yy)
    if z < math.floor(a) or z > b:
        return 0.0
    d = max(z - a + 0.25, 0.05)
    fb = 1.0 if d >= 15 else math.sqrt(max(0.0, 1 - (1 - d / 15) ** 2))
    s0 = b - 9
    fs = 1.0
    if z > s0:
        t = (z - s0) / 9
        end = min(0.78, 0.3 + 0.06 * yy)
        fs = 1 - (1 - end) * t * t
    return fb * fs


def hull_mask(y):
    m = np.zeros((X, Z), bool)
    for z in range(Z):
        w = WY[y] * fz(z, y)
        if w <= 0:
            continue
        for x in range(X):
            if abs(x - CX) <= w + 0.35:
                m[x, z] = True
    return m


def tri_mask(y, zp, zmax, inset):
    m = np.zeros((X, Z), bool)
    for z in range(zp, zmax + 1):
        w = min(WY[y] - inset, (z - zp + 0.5) * 0.8)
        for x in range(X):
            if abs(x - CX) <= w + 0.35:
                m[x, z] = True
    return m


def ring(m):
    e = m.copy()
    e[1:, :] &= m[:-1, :]
    e[:-1, :] &= m[1:, :]
    e[:, 1:] &= m[:, :-1]
    e[:, :-1] &= m[:, 1:]
    e[0, :] = e[-1, :] = False
    e[:, 0] = e[:, -1] = False
    return m & ~e


ZI = np.arange(Z)[None, :].repeat(X, 0)
H = [hull_mask(y) for y in range(20)]
F1 = {y: (H[y] | tri_mask(y, 8, FC_END, 0.3)) & (ZI <= FC_END) for y in range(10, 14)}
F2 = {y: tri_mask(y, 7, T2_END, 0.6) for y in range(15, 18)}
Q = {y: H[y] & (ZI >= AC_START) for y in range(11, 14)}
P = {y: H[y] & (ZI >= POOP) for y in range(15, 18)}
WAIST = H[11] & (ZI > FC_END) & (ZI < AC_START)
OUTLINE = {}


def mark(y, m):
    OUTLINE[y] = OUTLINE.get(y, np.zeros((X, Z), bool)) | m


def cells(m):
    return list(zip(*np.nonzero(m)))


def span(m, z):
    xs = np.nonzero(m[:, z])[0]
    return (int(xs.min()), int(xs.max())) if len(xs) else None


# ================= pass 1：船殼 =================
def hull():
    for y in range(0, 11):
        m = H[y]
        mark(y, m)
        if y == 0:
            for x, z in cells(m):
                put(x, 0, z, KEEL)
            continue
        sh = ring(m) | (m & ~H[y - 1])
        for x, z in cells(sh):
            if y in (WATER, 8):
                b = WALE
            elif y <= WATER - 1:
                b = mix(*TAR)
            else:
                b = mix(*HULL)
            put(x, y, z, b)
        inner = m & ~sh
        for x, z in cells(inner):
            if y == 1:
                put(x, y, z, B('gravel'))
            elif y == 2 or y == 6:
                put(x, y, z, mix(*FLOOR))
            elif y == 10:
                put(x, y, z, mix(*DECK))
    # 腰部舷牆 y=11（舷緣木）＋欄杆 y=12
    mark(11, H[11])
    for x, z in cells(ring(H[11]) & WAIST):
        put(x, 11, z, WALE)
        put(x, 12, z, FENCE)
    mark(12, WAIST)
    # 船首柱與船尾柱
    for y in range(0, 11):
        z0 = int(math.floor(zf(y)))
        while z0 < Z and not H[y][CX, z0]:
            z0 += 1
        put(CX, y, z0, B('dark_oak_log'))
        z1 = int(ze(y))
        while z1 > 0 and not H[y][CX, z1]:
            z1 -= 1
        put(CX, y, z1, B('dark_oak_log'))


# ================= pass 2：艏樓、艉樓 =================
def wall_block(y):
    return mix(*HULL)


def castles():
    # ---- 艏樓第一層 y11..13，地板 y10（含外挑）----
    over = F1[13] & ~H[10]
    for x, z in cells(F1[11] & ~H[10]):
        put(x, 10, z, mix(*FLOOR))
    mark(10, F1[11])
    for y in range(11, 14):
        mark(y, F1[y])
        for x, z in cells(ring(F1[y])):
            put(x, y, z, wall_block(y))
    deck14 = F1[13] | (np.any(np.stack(list(F2.values())), 0))
    mark(14, deck14)
    for x, z in cells(deck14):
        put(x, 14, z, mix(*DECK))
    for x, z in cells(ring(deck14)):
        put(x, 14, z, WALE)
    # 外挑下緣托架（倒置樓梯朝內）
    for x, z in cells(ring(F1[11]) & ~H[9]):
        if A[x, 9, z] == 0:
            put(x, 9, z, B('dark_oak_slab', **{'minecraft:vertical_half': 'top'}))
    # 艏樓甲板欄杆 y15
    f2any = np.any(np.stack(list(F2.values())), 0)
    rail = ring(deck14) & ~f2any
    mark(15, rail)
    for x, z in cells(rail):
        put(x, 15, z, FENCE)
    # ---- 上艏樓 y15..17，甲板 y18，欄杆 y19 ----
    for y in range(15, 18):
        mark(y, F2[y])
        for x, z in cells(ring(F2[y])):
            put(x, y, z, wall_block(y))
    mark(18, F2[17]);
    for x, z in cells(F2[17]):
        put(x, 18, z, mix(*DECK))
    for x, z in cells(ring(F2[17])):
        put(x, 18, z, WALE)
    mark(19, ring(F2[17]))
    for x, z in cells(ring(F2[17])):
        put(x, 19, z, FENCE)
    # 上艏樓外挑托架
    for x, z in cells(ring(F2[15]) & ~deck14):
        pass
    # ---- 艉樓第一層 y11..13（大艙），後甲板 y14 ----
    for y in range(11, 14):
        mark(y, Q[y])
        for x, z in cells(ring(Q[y])):
            put(x, y, z, wall_block(y))
    q14 = H[13] & (ZI >= AC_START)
    mark(14, q14)
    for x, z in cells(q14):
        put(x, 14, z, mix(*DECK))
    for x, z in cells(ring(q14)):
        put(x, 14, z, WALE)
    rail = ring(q14) & ~P[15]
    mark(15, rail)
    for x, z in cells(rail):
        put(x, 15, z, FENCE)
    # ---- 艉樓上層 y15..17，艉樓甲板 y18，欄杆 y19 ----
    for y in range(15, 18):
        mark(y, P[y])
        for x, z in cells(ring(P[y])):
            put(x, y, z, wall_block(y))
    mark(18, P[17])
    for x, z in cells(P[17]):
        put(x, 18, z, mix(*DECK))
    for x, z in cells(ring(P[17])):
        put(x, 18, z, WALE)
    mark(19, ring(P[17]))
    for x, z in cells(ring(P[17])):
        put(x, 19, z, FENCE)
    # ---- 樓梯 ----
    # 主甲板 → 艏樓甲板（高側朝北 = 3）
    for xs in ((5, 6), (14, 15)):
        for i, z in enumerate((27, 26, 25, 24)):
            y = 11 + i
            for x in xs:
                put(x, y, z, stairs(3))
                for yy in range(11, y):
                    put(x, yy, z, B('spruce_planks'))
            for x in xs:
                put(x, 15, FC_END, 0)
    # 主甲板 → 後甲板（高側朝南 = 2）
    for xs in ((5, 6), (14, 15)):
        for i, z in enumerate((41, 42, 43, 44)):
            y = 11 + i
            for x in xs:
                put(x, y, z, stairs(2))
                for yy in range(11, y):
                    put(x, yy, z, B('spruce_planks'))
            for x in xs:
                put(x, 15, AC_START, 0)
    # 後甲板 → 艉樓甲板
    for x in (5, 15):
        for i, z in enumerate((47, 48, 49, 50)):
            y = 15 + i
            put(x, y, z, stairs(2))
            for yy in range(15, y):
                put(x, yy, z, B('spruce_planks'))
        put(x, 19, POOP, 0)
        # 樓梯旁欄杆讓出
    # 艏樓甲板 → 上艏樓甲板：上艏樓後牆兩側梯
    for x in (7, 13):
        pass


# ================= pass 3：細節 =================
def details():
    # 豎向加強材（船殼側面 y6..10、艏艉樓側面）
    for y in list(range(6, 11)):
        for x, z in cells(ring(H[y])):
            if z % 4 == 2 and 20 <= z <= 56 and y != 8 and abs(x - CX) >= 5:
                put(x, y, z, RIDER)
    for lvl, masks in ((range(11, 14), F1), (range(11, 14), Q), (range(15, 18), F2), (range(15, 18), P)):
        for y in lvl:
            m = masks[y]
            r = ring(m)
            for x, z in cells(r):
                if z in (FC_END, AC_START, T2_END, POOP) or z >= 59:
                    continue
                if z % 3 == 0 and abs(x - CX) >= 3:
                    put(x, y, z, RIDER)
    # 盾牌列：艏樓、上艏樓、後甲板、艉樓甲板、腰部欄杆
    def shields(y, m, step):
        for x, z in cells(m):
            if A[x, y, z] == FENCE and abs(x - CX) >= 4 and z % step == 0:
                put(x, y, z, SHIELDS[(z // step + (x > CX)) % len(SHIELDS)])
    shields(19, ring(F2[17]), 2)
    shields(19, ring(P[17]), 2)
    shields(15, ring(H[13]) & (ZI >= AC_START), 2)
    shields(15, ring(F1[13]), 2)
    shields(12, ring(H[11]) & WAIST, 3)
    # 腰部欄杆燈
    for z in (29, 39):
        for x in (span(H[11], z)):
            put(x, 13, z, LANTERN)
    # 砲門與砲（下甲板 y7）
    inner7 = H[7] & ~ring(H[7])
    for z in (30, 41, 47):
        xl, xr = span(H[7], z)
        for xe, sgn in ((xl, 1), (xr, -1)):
            put(xe, 7, z, 0)
            put(xe + sgn, 7, z, B('polished_basalt', pillar_axis='x'))
            put(xe + 2 * sgn, 7, z, B('dark_oak_slab'))
            put(xe - sgn, 8, z, B('spruce_trapdoor', direction=0 if sgn < 0 else 1, open_bit=True))
    # 窗：艏樓第一層側窗、大艙側窗、上層艙側窗、上艏樓箭孔
    for z in (48, 52, 56):
        for x in span(Q[12], z):
            put(x, 12, z, GLASS)
    for z in (54, 57):
        for x in span(P[16], z):
            put(x, 16, z, GLASS)
    for z in (15, 20):
        for x in span(F1[12], z):
            put(x, 12, z, GLASS)
    for z in (10, 13):
        s = span(F2[16], z)
        if s:
            for x in s:
                put(x, 16, z, 0)
    # 艏樓後牆（z=23）門與窗
    door(CX, 11, FC_END, 'east')
    for x in (7, 13):
        put(x, 12, FC_END, GLASS)
    # 上艏樓後牆（z=16）
    door(CX, 15, T2_END, 'east')
    for x in (8, 12):
        put(x, 16, T2_END, GLASS)
    # 大艙前牆（z=45）
    door(CX, 11, AC_START, 'west')
    for x in (7, 13):
        put(x, 12, AC_START, GLASS)
    # 艉樓上層前牆（z=51）
    door(CX, 15, POOP, 'west')
    for x in (8, 12):
        put(x, 16, POOP, GLASS)
    # 前牆上方簷口（倒置樓梯朝外）
    for x in range(X):
        if A[x, 14, FC_END] != 0 and A[x, 13, FC_END + 1] == 0 and abs(x - CX) <= 6:
            put(x, 13, FC_END + 1, stairs(3, up=True, wood='dark_oak'))
        if A[x, 14, AC_START] != 0 and A[x, 13, AC_START - 1] == 0 and abs(x - CX) <= 6:
            put(x, 13, AC_START - 1, stairs(2, up=True, wood='dark_oak'))
        if A[x, 18, POOP] != 0 and A[x, 17, POOP - 1] == 0 and abs(x - CX) <= 5:
            put(x, 17, POOP - 1, stairs(2, up=True, wood='dark_oak'))
        if A[x, 18, T2_END] != 0 and A[x, 17, T2_END + 1] == 0 and abs(x - CX) <= 5:
            put(x, 17, T2_END + 1, stairs(3, up=True, wood='dark_oak'))
    # 船尾板：艉窗、艉廊門、艉廊
    zt = 60
    for x in (7, 9, 11, 13):
        put(x, 12, zt, GLASS)
        put(x, 13, zt, B('dark_oak_planks'))
        put(x, 11, zt, B('dark_oak_planks'))
    for x in (8, 12):
        put(x, 16, zt, GLASS)
    door(CX, 15, zt, 'east')
    for x in range(6, 15):
        put(x, 14, zt + 1, B('spruce_slab', **{'minecraft:vertical_half': 'top'}))
        put(x, 15, zt + 2, FENCE)
        put(x, 14, zt + 2, B('spruce_slab', **{'minecraft:vertical_half': 'top'}))
        put(x, 13, zt + 1, stairs(2, up=True, wood='dark_oak') if x % 2 == 0 else 0)
    for x in (5, 15):
        put(x, 15, zt + 1, FENCE)
        put(x, 15, zt + 2, FENCE)
        put(x, 14, zt + 1, B('spruce_slab', **{'minecraft:vertical_half': 'top'}))
        put(x, 14, zt + 2, B('spruce_slab', **{'minecraft:vertical_half': 'top'}))
    # 艉燈三座
    for x, h in ((6, 1), (10, 2), (14, 1)):
        for k in range(h):
            put(x, 20 + k, zt, DFENCE)
        put(x, 20 + h, zt, LANTERN)
    # 舵
    for y in range(1, 13):
        z1 = int(ze(y)) + 1
        put(CX, y, z1, B('dark_oak_planks') if y % 3 else B('stripped_dark_oak_wood'))
        if y <= 8:
            put(CX, y, z1 + 1, B('dark_oak_planks'))
    # 錨（左右舷艏部）＋吊錨架
    za = 16
    for side in (-1, 1):
        s13 = span(F1[13], za)
        edge = s13[0] if side < 0 else s13[1]
        xa = edge + side * 2
        for x in range(edge + side, xa + side, side):
            put(x, 13, za, WALE_X)
        put(xa, 12, za, B('iron_chain'))
        for z in (za - 1, za, za + 1):
            put(xa, 11, z, WALE)
        for y in (8, 9, 10):
            put(xa, y, za, B('iron_chain'))
        put(xa, 7, za, B('iron_block'))
        for z in (za - 1, za + 1):
            put(xa, 7, z, B('iron_bars'))
            put(xa, 8, z, B('iron_bars'))
    # 錨鏈孔
    for side in (-1, 1):
        s = span(H[9], 15)
        put(s[0] if side < 0 else s[1], 9, 15, B('coal_block'))


# ================= pass 4：室內 =================
def inner_span(m, z):
    inn = m & ~ring(m)
    return span(inn, z)


def interior():
    # 艙口豎井（貨艙 ↔ 下甲板 ↔ 主甲板）x=10, z=38，梯子貼 z=37 柱
    zl = 38
    for y in range(3, 11):
        if y in (6, 10):
            put(CX, y, zl, 0)
        else:
            put(CX, y, zl - 1, POST)
    for y in range(3, 11):
        put(CX, y, zl, B('ladder', facing_direction=3))
    # 主甲板格柵（倒置關閉活板門）
    for x in range(8, 13):
        for z in range(37, 41):
            if (x, z) in ((CX, zl), (CX, zl - 1)):
                continue
            put(x, 10, z, B('spruce_trapdoor', upside_down_bit=True))
    # ---------- 貨艙 y3..5 ----------
    hold = H[3] & ~ring(H[3])
    zs = [z for z in range(Z) if hold[:, z].any()]
    for z in zs:
        xl, xr = inner_span(H[3], z)
        for x in (xl, xr):
            if 16 <= z <= 22:
                put(x, 3, z, R.choice([B('white_wool'), B('brown_wool'), B('light_gray_wool')]))
                if z % 2 == 0:
                    put(x, 4, z, R.choice([B('white_wool'), B('brown_wool')]))
            elif 23 <= z <= 33:
                put(x, 3, z, B('barrel', facing_direction=4 if x < CX else 5))
                if z % 3 != 0:
                    put(x, 4, z, B('barrel', facing_direction=4 if x < CX else 5))
            elif 40 <= z <= 46:
                put(x, 3, z, B('chest', **{'minecraft:cardinal_direction': 'east' if x < CX else 'west'}) if z % 3 == 0 else B('decorated_pot'))
            elif 47 <= z <= 55:
                put(x, 3, z, B('hay_block'))
                if z % 2:
                    put(x, 4, z, B('pumpkin'))
        if 24 <= z <= 32:
            xm = (xl + xr) // 2
            for x in (xl + 1, xr - 1):
                if z % 2 == 0:
                    put(x, 3, z, B('barrel', facing_direction=1))
    for z in range(16, 57):                 # 中央貨堆（留 x=10 走道）
        s = inner_span(H[3], z)
        if not s or z in (19, 35, 36, 37, 38, 39, 55):
            continue
        for x in (CX - 2, CX + 2):
            if A[x, 3, z] != 0:
                continue
            if 16 <= z <= 22:
                put(x, 3, z, B('light_gray_wool') if z % 2 else B('white_wool'))
            elif 24 <= z <= 33 and z % 2:
                put(x, 3, z, B('barrel', facing_direction=2))
            elif 41 <= z <= 46:
                put(x, 3, z, B('chest', **{'minecraft:cardinal_direction': 'south' if z % 2 else 'north'}) if z % 3 else B('barrel', facing_direction=1))
            elif 48 <= z <= 54:
                put(x, 3, z, B('hay_block'))
    for z in (20, 29, 44, 51):
        put(CX, 5, z, HLANTERN)
    put(CX - 1, 3, 36, B('cauldron', fill_level=6))      # 舭水泵
    put(CX + 1, 3, 36, B('grindstone'))
    # ---------- 下甲板 y7..9 ----------
    ld = H[7]
    for z in range(13, 19):
        s = inner_span(ld, z)
        if not s:
            continue
        xl, xr = s
        put(xl, 7, z, B('white_wool'))       # 帆布庫
        put(xr, 7, z, B('brown_wool'))       # 纜繩
        if z % 2:
            put(xl, 8, z, B('white_wool'))
    put(CX - 2, 7, 17, B('crafting_table'))
    put(CX + 2, 7, 17, B('chest', **{'minecraft:cardinal_direction': 'south'}))
    # 船員床位
    for z in (20, 24, 31):
        xl, xr = inner_span(ld, z)
        for x in (xl, xr):
            put(x, 7, z, B('bed', direction=0, head_piece_bit=False))
            put(x, 7, z + 1, B('bed', direction=0, head_piece_bit=True))
            put(x, 7, z + 2, B('barrel', facing_direction=1))
    # 船員長桌
    for z in range(23, 29):
        put(CX, 7, z, B('spruce_slab', **{'minecraft:vertical_half': 'top'}))
        put(CX - 1, 7, z, B('spruce_slab'))
        put(CX + 1, 7, z, B('spruce_slab'))
    put(CX, 8, 24, B('candle', candles=2, lit=True))
    put(CX, 8, 27, B('candle', candles=1, lit=True))
    # 廚房（主桅旁）
    xl, xr = inner_span(ld, 35)
    put(xl, 7, 34, B('smoker', **{'minecraft:cardinal_direction': 'east'}))
    put(xl, 7, 35, B('furnace', **{'minecraft:cardinal_direction': 'east'}))
    put(xl, 7, 36, B('cauldron', fill_level=6))
    put(xl, 8, 34, B('brick_block'))
    put(xl, 8, 35, B('brick_block'))
    put(xr, 7, 34, B('barrel', facing_direction=1))
    put(xr, 7, 35, B('hay_block'))
    put(xr, 7, 36, B('barrel', facing_direction=1))
    put(xr, 8, 35, B('barrel', facing_direction=1))
    # 火藥桶與砲彈
    for z in (44, 50):
        put(CX - 1, 7, z, B('barrel', facing_direction=1))
        put(CX + 1, 7, z, B('barrel', facing_direction=1))
        put(CX, 7, z, B('tnt') if z == 50 else B('barrel', facing_direction=1))
    # 船尾儲藏
    for z in (54, 56):
        s = inner_span(ld, z)
        if s:
            put(s[0], 7, z, B('chest', **{'minecraft:cardinal_direction': 'east'}))
            put(s[1], 7, z, B('chest', **{'minecraft:cardinal_direction': 'west'}))
    for z in (16, 23, 29, 42, 49, 55):
        put(CX if z not in (55,) else CX - 2, 9, z, HLANTERN)
    # ---------- 艏樓第一層（水手長倉庫）y11..13 ----------
    for z in range(11, 23):
        s = inner_span(F1[11], z)
        if not s:
            continue
        xl, xr = s
        if z in (12, 13):
            pass
        if 17 <= z <= 21:
            put(xl, 11, z, B('barrel', facing_direction=1))
            put(xr, 11, z, B('brown_wool') if z % 2 else B('barrel', facing_direction=1))
    for x in range(CX - 2, CX + 3):     # 起錨絞盤
        put(x, 11, 13, WALE_X)
    put(CX - 3, 11, 13, B('dark_oak_fence'))
    put(CX + 3, 11, 13, B('dark_oak_fence'))
    put(CX - 2, 11, 21, B('chest', **{'minecraft:cardinal_direction': 'south'}))
    put(CX + 2, 11, 21, B('chest', **{'minecraft:cardinal_direction': 'south'}))
    put(CX, 13, 15, HLANTERN)
    put(CX, 13, 21, HLANTERN)
    # ---------- 上艏樓（弓弩手室）y15..17 ----------
    put(CX - 2, 15, 13, B('fletching_table'))
    put(CX + 2, 15, 13, B('smithing_table'))
    put(CX - 1, 15, 11, B('barrel', facing_direction=1))
    put(CX + 1, 15, 11, B('chest', **{'minecraft:cardinal_direction': 'south'}))
    put(CX, 15, 10, B('target'))
    put(CX, 17, 13, HLANTERN)
    # ---------- 大艙：前廳餐室 z46..50、船長室 z52..59 ----------
    for x in range(X):
        if Q[11][x, POOP] and not ring(Q[11])[x, POOP]:
            for y in (11, 12, 13):
                put(x, y, POOP, B('stripped_spruce_wood') if abs(x - CX) != 2 else POST)
    door(CX, 11, POOP, 'west')
    for z in (47, 48, 49):
        put(CX, 11, z, DSLAB_TOP)
        put(CX - 1, 11, z, stairs(0))
        put(CX + 1, 11, z, stairs(1))
    put(CX, 12, 47, B('candle', candles=3, lit=True))
    put(CX, 12, 49, B('candle', candles=2, lit=True))
    xl, xr = inner_span(Q[11], 47)
    put(xl, 11, 47, B('barrel', facing_direction=1))
    put(xr, 11, 47, B('barrel', facing_direction=1))
    put(xl, 11, 49, B('bookshelf'))
    put(xr, 11, 49, B('chest', **{'minecraft:cardinal_direction': 'west'}))
    put(CX, 13, 48, HLANTERN)
    # 船長室
    xl, xr = inner_span(Q[11], 57)
    put(xl, 11, 57, B('bed', direction=0, head_piece_bit=False))
    put(xl, 11, 58, B('bed', direction=0, head_piece_bit=True))
    put(xl, 11, 56, B('chest', **{'minecraft:cardinal_direction': 'east'}))
    xl2, xr2 = inner_span(Q[11], 53)
    for z in (52, 53, 54):
        put(xr2, 11, z, B('bookshelf'))
        put(xr2, 12, z, B('bookshelf'))
    put(xr, 11, 57, B('cartography_table'))
    put(xr, 11, 58, B('lectern', **{'minecraft:cardinal_direction': 'west'}))
    put(CX + 1, 11, 53, DSLAB_TOP)       # 書桌
    put(CX + 1, 12, 53, B('candle', candles=1, lit=True))
    put(CX, 11, 53, stairs(1))
    put(xl2, 11, 53, B('decorated_pot'))
    for z in range(52, 60):
        for x in range(CX - 1, CX + 2):
            if A[x, 11, z] == 0 and not (x == CX and z == MZ):
                put(x, 11, z, B('red_carpet'))
    put(CX - 2, 13, 56, HLANTERN)
    put(CX + 2, 13, 52, HLANTERN)
    # ---------- 艉樓上層：領航員艙 y15..17 ----------
    xl, xr = inner_span(P[15], 54)
    put(xl, 15, 53, B('cartography_table'))
    put(xl, 15, 54, B('lectern', **{'minecraft:cardinal_direction': 'east'}))
    put(xr, 15, 53, B('lodestone'))
    put(xr, 16, 53, B('candle', candles=1, lit=True))
    xl, xr = inner_span(P[15], 58)
    put(xl, 15, 57, B('bed', direction=0, head_piece_bit=False))
    put(xl, 15, 58, B('bed', direction=0, head_piece_bit=True))
    put(xr, 15, 58, B('chest', **{'minecraft:cardinal_direction': 'west'}))
    put(xr, 15, 57, B('barrel', facing_direction=1))
    for z in range(52, 60):
        if A[CX, 15, z] == 0 and z != MZ:
            put(CX, 15, z, B('blue_carpet'))
    put(CX + 2, 17, 56, HLANTERN)
    # ---------- 主甲板 ----------
    # 小艇（z25..32）
    for z in range(26, 32):
        put(CX, 11, z, B('oak_planks'))
        put(CX - 1, 12, z, B('oak_planks'))
        put(CX + 1, 12, z, B('oak_planks'))
    put(CX, 12, 25, B('oak_planks'))
    put(CX, 12, 32, B('oak_planks'))
    put(CX, 12, 28, B('oak_slab'))
    put(CX, 12, 30, B('oak_slab'))
    for z in (27, 30):
        put(CX - 1, 11, z, B('dark_oak_slab'))
        put(CX + 1, 11, z, B('dark_oak_slab'))
    # 主桅繫索欄
    for x in (CX - 1, CX + 1):
        for z in (MM - 1, MM, MM + 1):
            put(x, 11, z, FENCE)
    put(CX, 11, MM - 1, FENCE)
    put(CX, 11, MM + 1, FENCE)
    # 絞盤
    put(CX, 11, 42, POST)
    put(CX, 12, 42, B('spruce_slab'))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        put(CX + dx, 12, 42 + dz, B('spruce_trapdoor', direction={(1, 0): 1, (-1, 0): 0, (0, 1): 3, (0, -1): 2}[(dx, dz)], open_bit=False, upside_down_bit=False))
    # 甲板雜物
    xl, xr = inner_span(H[10], 33)
    put(xl + 1, 11, 33, B('barrel', facing_direction=1))
    put(xl + 1, 11, 32, B('barrel', facing_direction=1))
    put(xr - 1, 11, 33, B('barrel', facing_direction=1))
    put(xr - 1, 11, 39, B('hay_block'))
    put(xl + 1, 11, 39, B('chest', **{'minecraft:cardinal_direction': 'east'}))
    # 船鐘（後甲板前緣）
    for x in (CX - 1, CX + 1):
        put(x, 15, AC_START + 1, DFENCE)
    for x in (CX - 1, CX, CX + 1):
        put(x, 16, AC_START + 1, B('dark_oak_slab'))
    put(CX, 15, AC_START + 1, B('bell', attachment='hanging'))
    # 後甲板舵柄柱與羅盤座
    put(CX, 15, 49, B('barrel', facing_direction=1))
    put(CX, 16, 49, LANTERN)
    # 艏樓甲板 → 上艏樓甲板的梯子（貼上艏樓後牆）
    for x in (7, 13):
        for y in range(15, 19):
            put(x, y, T2_END + 1, B('ladder', facing_direction=3))
        put(x, 19, T2_END, 0)
        put(x, 17, T2_END + 1, B('ladder', facing_direction=3))
    # 上艏樓甲板船首燈
    put(CX, 19, 7, DFENCE)
    put(CX, 20, 7, LANTERN)


# ================= pass 5：桅杆、帆、索具 =================
def line(p, q, b, only_air=True):
    (x0, y0, z0), (x1, y1, z1) = p, q
    n = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    for i in range(n + 1):
        t = i / n if n else 0
        x, y, z = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), round(z0 + (z1 - z0) * t)
        if only_air:
            put_air(x, y, z, b)
        else:
            put(x, y, z, b)


def square_sail(zs, y0, y1, xw_top, xw_bot, cross=True, bulge=1):
    """zs: 帆面 z；往船首（-z）鼓起。"""
    h = y1 - y0
    for y in range(y0, y1 + 1):
        t = (y1 - y) / h if h else 0
        w = xw_top + (xw_bot - xw_top) * t
        for x in range(X):
            dx = abs(x - CX)
            if dx > w + 0.3:
                continue
            # 下緣兩角略收
            if y == y0 and dx > w - 1:
                continue
            inner = dx <= w - 2 and y0 + 1 < y < y1 - 1
            z = zs - bulge if inner else zs
            if inner and bulge:
                put(x, y, zs, 0)
            b = SAIL
            if cross:
                ym = y0 + h * 0.55
                if dx <= 1 and y0 + 1 <= y <= y1 - 1:
                    b = CROSS
                if abs(y - ym) <= 0.6 and dx <= w - 2:
                    b = CROSS
            put(x, y, z, b)


def mast(z, y0, y1, ytop, cap):
    for y in range(y0, y1 + 1):
        put(CX, y, z, MAST)
    for y in range(y1 + 1, ytop + 1):
        put(CX, y, z, TOPMAST)
    put(CX, ytop + 1, z, DFENCE)
    put(CX, ytop + 2, z, DFENCE)


def fighting_top(z, y):
    for x in range(CX - 2, CX + 3):
        for zz in range(z - 2, z + 3):
            dx, dz = abs(x - CX), abs(zz - z)
            if dx + dz > 3:
                continue
            if (x, zz) != (CX, z):
                put(x, y, zz, B('spruce_planks'))
            if dx + dz >= 2 and (dx == 2 or dz == 2 or dx + dz == 3):
                put(x, y + 1, zz, SHIELDS[(x + zz) % 4] if (x + zz) % 2 == 0 else FENCE)
    for x, zz in ((CX - 1, z), (CX + 1, z), (CX, z - 1), (CX, z + 1)):
        d = 1 if x < CX else 0 if x > CX else (3 if zz < z else 2)
        put(x, y - 1, zz, B('spruce_stairs', weirdo_direction=d, upside_down_bit=True))


def rigging():
    # 主桅
    mast(MM, 1, 36, 48, True)
    fighting_top(MM, 36)
    for x in range(2, 19):
        put(x, 33, MM - 1, YARD_X)
    square_sail(MM - 1, 22, 32, 7.0, 7.6)
    for x in range(5, 16):
        put(x, 46, MM - 1, YARD_X)
    square_sail(MM - 1, 39, 45, 3.6, 4.6)
    # 前桅
    mast(FM, 1, 32, 40, True)
    fighting_top(FM, 32)
    for x in range(4, 17):
        put(x, 29, FM - 1, YARD_X)
    square_sail(FM - 1, 20, 28, 5.6, 6.2)
    for x in range(7, 14):
        put(x, 39, FM - 1, YARD_X)
    square_sail(FM - 1, 34, 38, 2.6, 3.4, cross=False)
    # 後桅（立在下甲板）＋拉丁三角帆
    for y in range(6, 37):
        put(CX, y, MZ, MAST)
    for y in (37, 38):
        put(CX, y, MZ, DFENCE)
    ya, za, yb, zb = 21, 46, 38, 61
    for z in range(za, zb + 1):
        yy = ya + (z - za) * (yb - ya) / (zb - za)
        for y in (math.floor(yy), math.ceil(yy)):
            put(CX + 1, y, z, YARD_Z)
    for z in range(za + 1, zb):
        ytop = ya + (z - za) * (yb - ya) / (zb - za)
        for y in range(22, math.floor(ytop)):
            if z > 59:
                continue
            put(CX + 1, y, z, SAIL)
            if 24 <= y <= math.floor(ytop) - 3 and za + 3 <= z <= 57:
                put(CX + 1, y, z, 0)
                put(CX + 2, y, z, SAIL)
    for z in range(za + 2, 60):             # 下緣紅帶
        if A[CX + 1, 22, z] == SAIL:
            put(CX + 1, 22, z, CROSS)
    # 船首斜桅與斜桅帆
    for z in range(0, 10):
        y = round(12 + (9 - z) * 7 / 9)
        put(CX, y, z, YARD_Z)
    for x in range(6, 15):
        put(x, 16, 2, YARD_X)
    for y in range(11, 16):
        for x in range(7, 14):
            if y == 11 and x in (7, 13):
                continue
            put(x, y, 2, SAIL)
    # 三角旗
    for (z, y, n) in ((MM, 50, 9), (FM, 42, 6), (MZ, 39, 4)):
        for k in range(1, n + 1):
            put(CX, y, z + k, CROSS if k % 3 else SAIL)
        for k in range(1, n // 2):
            put(CX, y - 1, z + k, CROSS)
    # 側支索（主桅、前桅）
    for z in (MM - 2, MM, MM + 2):
        for x0, xt in ((span(H[11], z)[0], CX - 2), (span(H[11], z)[1], CX + 2)):
            line((x0, 13, z), (xt, 35, MM), DFENCE)
    for z in (FM - 1, FM + 1, FM + 3):
        s = span(F1[13], z)
        for x0, xt in ((s[0], CX - 2), (s[1], CX + 2)):
            line((x0, 16, z), (xt, 31, FM), DFENCE)
    for z in (MZ - 1, MZ + 1):
        s = span(P[17], z)
        for x0, xt in ((s[0], CX - 1), (s[1], CX - 1)):
            line((x0, 20, z), (xt, 34, MZ), DFENCE)
    # 爬桅梯（桅杆後側）通往戰鬥桅盤
    for z, y0, ytop in ((MM, 11, 36), (FM, 15, 32)):
        for y in range(y0, ytop + 1):
            put(CX, y, z + 1, B('ladder', facing_direction=3))
    # 前後支索
    line((CX, 36, MM - 1), (CX, 15, FM + 2), DFENCE)        # 主支索
    line((CX, 32, FM - 1), (CX, 17, 3), DFENCE)             # 前支索
    line((CX, 47, MM - 1), (CX, 40, FM + 1), DFENCE)        # 主頂桅支索
    line((CX, 39, FM - 1), (CX, 19, 0), DFENCE)             # 前頂桅支索
    line((CX, 36, MZ - 1), (CX, 37, MM + 3), DFENCE)        # 後桅支索


# ================= pass 6：收尾 =================
def finish():
    # 船殼外的空氣改成 -1（保留海水）
    for y in range(Y):
        ol = OUTLINE.get(y, np.zeros((X, Z), bool))
        if y <= 10:
            ol = ol | H[y]
        mask = (A[:, y, :] == 0) & ~ol
        A[:, y, :][mask] = -1
    # auto_connect 用的 is_solid 會把 -1 當 air；暫時轉回 0 再還原
    void = A == -1
    A[void] = 0
    n = M.auto_connect()
    A[void] = -1
    return n


def build():
    hull()
    castles()
    details()
    interior()
    rigging()
    global STATS
    STATS = M.stats()
    return finish()


if __name__ == '__main__':
    n = build()
    st = STATS
    print('auto_connect', n)
    print(json.dumps(st, ensure_ascii=False))
    out = M.save(HERE / 'carrack.mcstructure')
    np.save(HERE / 'blocks.npy', A)
    names = [str(p['name'])[10:] for p in M.palette]
    states = [{k: (v.py_data if hasattr(v, 'py_data') else str(v)) for k, v in p['states'].items()} for p in M.palette]
    (HERE / 'palette.json').write_text(json.dumps({'names': names, 'states': [{k: str(v) for k, v in s.items()} for s in states]}, ensure_ascii=False))
    print(out)
