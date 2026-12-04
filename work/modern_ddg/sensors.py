"""桅杆與感測器：艦橋頂球形雷達罩、砲瞄雷達、主桅（塔座、平台、橫桁、桅頂平板雷達）、照射雷達、
導航雷達、電戰天線、後桅（桁架）、煙囪頂、鞭狀天線與信號索。

遠看靠輪廓與色塊（球、平板、平台、橫桁），近看才用細桿與薄片（天線、欄杆、信號索）。
"""
from core import *
import hull
import superstructure as S

MAST_Z = (85, 92)               # 主桅塔座底層的 z 範圍
P1, P2, P3 = 46, 55, 62         # 主桅三層平台的 y
RADAR_Y = P3 + 3                # 桅頂平板雷達最下面一列


def W():
    return B('white_concrete')


def LG():
    return B('light_gray_concrete')


def Dk():
    return B('gray_concrete')


def bars():
    return B('iron_bars')


# ------------------------------------------------------------------ 球形雷達罩（艦橋頂）
def radome(zc=75, y0=D04 + 1, r=3.45):
    """基座（八角矮筒）＋球。球用平滑石英，比艦體的白混凝土暖一點、亮一點，是全艦最醒目的一顆。"""
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) <= 3:
                put(CX + dx, y0, zc + dz, LG())
    cy = y0 + 1 + r - 0.35
    sculpt(ball(CX + 0.5, cy, zc + 0.5, r), CX - 4, y0 + 1, zc - 4, CX + 4, y0 + 8, zc + 4, 'smooth_quartz')
    put(CX, y0 + 8, zc, rod('waxed_lightning_rod', 'u'), keep=True)
    put(CX + 3, y0, zc + 2, tdoor('iron_trapdoor', 'w'), keep=True)      # 基座檢修門
    put(CX - 3, y0, zc + 2, tdoor('iron_trapdoor', 'e'), keep=True)


def knob(x, y, z, name='light_gray_concrete', r=1.5):
    """3×3×3 的小球罩（底面在 y）。"""
    sculpt(ball(x + 0.5, y + 1.5, z + 0.5, r), x - 1, y, z - 1, x + 1, y + 2, z + 1, name)


def front_dome(x, y, z):
    """照射雷達：短座＋灰色小球罩。全艦六座。"""
    put(x, y, z, B('andesite_wall'))
    knob(x, y + 1, z)


def small_dome(x, y, z, name='smooth_quartz'):
    """更小的白色天線罩：一塊＋一片半磚（1 格寬）。"""
    put(x, y, z, B(name))
    put(x, y + 1, z, slab(name))


# ------------------------------------------------------------------ 砲瞄雷達（艦橋頂前端）
def gun_director(zc=69, y0=D04 + 1):
    """座＋朝前的碟形天線：3×3 的樓梯圍一圈、中間凹一格，像一個淺碟。"""
    put(CX, y0, zc + 1, LG())
    put(CX, y0 + 1, zc + 1, W())
    put(CX, y0 + 2, zc + 1, W())                              # 碟背
    for dx, dy, high, ud in ((-1, 1, 'e', False), (1, 1, 'w', False), (0, 3, 's', True), (0, 1, 's', False),
                             (-1, 2, 'e', False), (1, 2, 'w', False), (-1, 3, 'e', True), (1, 3, 'w', True)):
        put(CX + dx, y0 + dy, zc, stair('white_concrete', high, ud=ud))
    put(CX, y0 + 2, zc, tdoor('iron_trapdoor', 's'))          # 碟心的網狀副反射面
    put(CX, y0 + 2, zc - 1, rod('waxed_lightning_rod', 'n'))        # 饋源
    put(CX - 1, y0, zc + 1, tdoor('iron_trapdoor', 'e'), keep=True)
    put(CX + 1, y0, zc + 1, tdoor('iron_trapdoor', 'w'), keep=True)


def nav_radar(x, y, z):
    """導航雷達：細柱頂著一根橫桿天線（平躺的鐵活板門＝薄板）。"""
    put(x, y, z, bars())
    put(x, y + 1, z, tdoor('iron_trapdoor', 'n', open=False))


def whip(x, y, z, n=3):
    for i in range(n):
        put(x, y + i, z, bars(), keep=True)


# ------------------------------------------------------------------ 主桅
def box_tower(y0, y1, z0, z1, hw, hollow=True, name='white_concrete'):
    for y in range(y0, y1 + 1):
        for z in range(z0, z1 + 1):
            for d in range(0, hw + 1):
                wall = d == hw or z in (z0, z1)
                sym(d, y, z, B(name) if (wall or not hollow) else AIR)


def platform(y, z0, z1, hw, holes=()):
    """平台：薄板（上半磚）外挑；外緣鐵柵欄杆。holes＝爬梯穿過的格子 (x, z)，那一格不鋪板也不裝欄杆。"""
    for z in range(z0, z1 + 1):
        for d in range(0, hw + 1):
            for s in ((1, -1) if d else (1,)):
                x = CX + s * d
                if (x, z) in holes:
                    continue
                put(x, y, z, slab('white_concrete', top=True), keep=True)
                if d == hw or z in (z0, z1):
                    put(x, y + 1, z, bars(), keep=True)


def brackets(y, z0, z1, d, step=2):
    """平台下的三角托架：倒樓梯，高側貼著塔身。"""
    for z in range(z0, z1 + 1, step):
        symd(d, y, z, lambda o: stair('white_concrete', OPP[o], ud=True), keep=True)


def top_plate(y, zc, style=None):
    """桅頂三座標雷達：兩面背靠背的平板天線，側面看是 Λ 形。y＝最下面一列；佔 z=zc−1…zc+2、寬 9。"""
    style = style or VAR.get('radar', 'D')
    rows = ((zc - 1, zc + 2), (zc - 1, zc + 2), (zc, zc + 1), (zc, zc + 1))
    for d in range(0, 5):
        for i, (zf, zb) in enumerate(rows):
            if style == 'A':                                  # A：鐵柵桁架（透空）
                sym(d, y + i, zf, bars())
                sym(d, y + i, zb, bars())
            elif style == 'B':                                # B：立起的鐵活板門薄板，逐列往內錯
                sym(d, y + i, zf, tdoor('iron_trapdoor', 's' if i % 2 else 'n'))
                sym(d, y + i, zb, tdoor('iron_trapdoor', 'n' if i % 2 else 's'))
            else:                                             # C／D：實心斜板，樓梯做出傾角
                nm = 'gray_concrete'
                if i % 2:
                    sym(d, y + i, zf, stair(nm, 's'))
                    sym(d, y + i, zb, stair(nm, 'n'))
                else:
                    sym(d, y + i, zf, B(nm))
                    sym(d, y + i, zb, B(nm))
    if style == 'D':                                          # D：C 的實心斜板＋板面貼鐵活板門格柵（近看有陣列的紋理）
        for d in range(0, 5):
            sym(d, y, zc - 2, tdoor('iron_trapdoor', 's'), keep=True)
            sym(d, y, zc + 3, tdoor('iron_trapdoor', 'n'), keep=True)
            sym(d, y + 2, zc - 1, tdoor('iron_trapdoor', 's'), keep=True)
            sym(d, y + 2, zc + 2, tdoor('iron_trapdoor', 'n'), keep=True)
        for z in (zc - 1, zc + 2):                            # 兩端的端框
            sym(5, y, z, bars(), keep=True)
            sym(5, y + 1, z, bars(), keep=True)


def main_mast():
    z0, z1 = MAST_Z
    zc = (z0 + z1) // 2                                       # 88；桅心在 zc 與 zc+1 之間
    # 第一段：雷達機房（中空 3 格高，上面實心）
    box_tower(D04 + 1, P1 - 1, z0, z1, 3)
    for y in range(D04 + 4, P1 + 1):
        for z in range(z0 + 1, z1):
            for d in range(0, 3):
                sym(d, y, z, W())
    for z in range(z0, z1 + 1):
        for d in range(0, 4):
            sym(d, P1, z, W())
    lad1 = (CX + 2, z1 + 1)
    platform(P1, z0 - 1, z1 + 1, 5, holes=(lad1,))
    brackets(P1 - 1, z0, z1, 4)
    for d in (0, 2):
        symd(d, P1 - 1, z0 - 1, lambda o: stair('white_concrete', 's', ud=True), keep=True)
    # 兩舷外伸的照射雷達座
    for z in range(z0 + 3, z0 + 6):
        for d in (6, 7):
            sym(d, P1, z, slab('white_concrete', top=True))
        sym(5, P1 + 1, z, AIR)
    brackets(P1 - 1, z0 + 3, z0 + 5, 5, step=1)
    front_dome(CX + 6, P1 + 1, z0 + 4)
    front_dome(CX - 6, P1 + 1, z0 + 4)
    # 第二段
    box_tower(P1 + 1, P2 - 1, z0 + 1, z1 - 1, 2, hollow=False)
    for z in range(z0 + 1, z1):
        for d in range(0, 3):
            sym(d, P2, z, W())
    lad2 = (CX + 1, z1)
    platform(P2, z0, z1, 4, holes=(lad2,))
    brackets(P2 - 1, z0 + 1, z1 - 1, 3)
    # 第三段（深灰：真船桅頂怕煙燻，塗深色）
    box_tower(P2 + 1, P3 - 1, z0 + 2, z1 - 2, 1, hollow=False, name='gray_concrete')
    for z in range(z0 + 2, z1 - 1):
        for d in range(0, 2):
            sym(d, P3, z, Dk())
    lad3 = (CX, z1 - 1)
    platform(P3, z0 + 1, z1 - 1, 3, holes=(lad3,))
    brackets(P3 - 1, z0 + 2, z1 - 2, 2)
    # 桅頂：旋轉座＋平板雷達＋頂桿
    for y in range(P3 + 1, RADAR_Y + 2):
        put(CX, y, zc, Dk()); put(CX, y, zc + 1, Dk())
    top_plate(RADAR_Y, zc)
    for y in range(RADAR_Y + 4, RADAR_Y + 7):
        put(CX, y, zc + 1, bars(), keep=True)
    put(CX, RADAR_Y + 7, zc + 1, rod('waxed_lightning_rod', 'u'))
    put(CX, RADAR_Y + 4, zc, tdoor('iron_trapdoor', 'n', open=False), keep=True)   # 敵我識別天線橫桿
    # 下橫桁（第二段前緣）：兩舷伸出去的細梁、末端短桿、信號索垂到信號甲板
    yz = z0 + 1
    for d in range(3, 8):
        sym(d, 51, yz, slab('white_concrete', top=True))
    symd(3, 50, yz, lambda o: stair('white_concrete', OPP[o], ud=True), keep=True)
    for d in (5, 7):
        sym(d, 52, yz, bars())
    for y in range(D03 + 1, 51):
        sym(7, y, yz, chain('y'), keep=True)
    for y, col in ((44, 'red'), (42, 'yellow'), (40, 'blue')):          # 右舷掛一串信號旗（兩片相連的色玻璃片＝一面旗）
        put(CX + 7, y, yz, B(col + '_stained_glass_pane'))
        put(CX + 7, y, yz + 1, B(col + '_stained_glass_pane'))
    # 上橫桁（第三段）
    for d in range(2, 6):
        sym(d, 59, zc, slab('gray_concrete', top=True))
    sym(5, 60, zc, bars()); sym(5, 61, zc, bars())
    sym(3, 60, zc, slab('smooth_quartz'))
    # 第一平台前伸托架上的導航雷達、第二平台的導航雷達、四角的電戰天線罩、桅頂平台的鞭狀天線
    for z in (z0 - 2, z0 - 3):
        put(CX, P1, z, slab('white_concrete', top=True))
    put(CX, P1 - 1, z0 - 2, stair('white_concrete', 's', ud=True))
    put(CX, P1 + 1, z0 - 1, AIR)
    nav_radar(CX, P1 + 1, z0 - 3)
    nav_radar(CX + 3, P2 + 1, z0 + 1); nav_radar(CX - 3, P2 + 1, z0 + 1)
    for z in (z0, z1):
        sym(4, P2 + 1, z, B('smooth_quartz'))
        sym(4, P2 + 2, z, slab('smooth_quartz'))
    for i in range(3):
        sym(3, P3 + 1 + i, z1 - 1, bars())
    # 爬梯（每段在後壁，錯開一格）
    for y in range(D04 + 1, P1 + 1):
        put(lad1[0], y, lad1[1], ladder('n'))
    for y in range(P1 + 1, P2 + 1):
        put(lad2[0], y, lad2[1], ladder('n'))
    for y in range(P2 + 1, P3 + 1):
        put(lad3[0], y, lad3[1], ladder('n'))
    # 桅燈：朝前的白燈（末地燭）
    put(CX, 58, z0 + 1, rod('end_rod', 'n'))
    put(CX, 49, z0, rod('end_rod', 'n'))
    # 機房門（開向後方）與窗
    put(CX, D04 + 1, z1, AIR); put(CX, D04 + 2, z1, AIR)
    put_door(CX, D04 + 1, z1, 'iron_door', 's', open=True)
    put(CX + 1, D04 + 2, z1 - 1, lever('n', on=True))
    for z in (z0 + 2, z0 + 5):
        sym(3, D04 + 2, z, B('black_stained_glass'))
    # 從信號甲板（03）爬上艦橋頂的外梯
    for s in (1, -1):
        for y in range(D03 + 1, D04 + 1):
            put(CX + 5 * s, y, z1 - 1, ladder('w' if s > 0 else 'e'))
        S.NO_RAIL.add((CX + 4 * s, D04 + 1, z1 - 1))


# ------------------------------------------------------------------ 後桅（桁架）
def aft_mast(zc=140, y0=D03 + 1):
    """四腳桁架桅：鐵柵立柱往上收窄、每四格一道橫隔，頂上一顆小球罩與橫桁。"""
    top = 50
    mid = y0 + 7
    for y in range(y0, top + 1):
        h = 2 if y <= mid else 1
        for dx in (-h, h):
            for dz in (-h, h):
                put(CX + dx, y, zc + dz, bars())
        if (y - y0) % 4 == 3:                                 # 橫隔
            for dx in range(-h, h + 1):
                for dz in range(-h, h + 1):
                    if abs(dx) == h or abs(dz) == h:
                        put(CX + dx, y, zc + dz, bars(), keep=True)
            put(CX, y, zc, tdoor('iron_trapdoor', 'n', open=False, top=True))
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            put(CX + dx, top + 1, zc + dz, slab('white_concrete', top=True))
            if abs(dx) == 2 or abs(dz) == 2:
                put(CX + dx, top + 2, zc + dz, bars())
    knob(CX, top + 2, zc, 'smooth_quartz', r=1.6)
    for d in range(3, 7):                                     # 橫桁
        sym(d, top - 3, zc, slab('white_concrete', top=True))
    sym(6, top - 2, zc, bars())
    put(CX, top - 2, zc - 3, slab('white_concrete', top=True))
    put(CX, top - 2, zc - 2, slab('white_concrete', top=True), keep=True)
    nav_radar(CX, top - 1, zc - 3)
    put(CX, top - 6, zc + 2, rod('end_rod', 's'), keep=True)  # 後桅燈（朝後）


# ------------------------------------------------------------------ 煙囪頂與煙囪上的東西
def funnel_gear():
    z0, z1 = S.FUNNEL
    top = S.FUNNEL_TOP
    a, b = int(round(z0 + 4.2)), int(round(z1 - 1.2))
    for z in range(a + 1, b):                                 # 頂蓋
        for d in range(0, 4):
            sym(d, top - 1, z, B('black_concrete'))
    for z in (a + 3, a + 6, a + 9):                           # 排煙管
        sym(1, top, z, B('polished_blackstone_wall'))
        sym(1, top + 1, z, B('polished_blackstone_wall'))
    put(CX, top, a + 4, B('campfire', extinguished=False))    # 冒煙
    put(CX, top, a + 8, B('campfire', extinguished=False))
    for z in range(z0 + 3, z1 - 3):                           # 兩側進氣格柵：黑底內凹＋外罩鐵柵（疊層）
        for y in (D02 + 3, D02 + 4, D02 + 5):
            sym(5, y, z, B('black_concrete'))
            sym(6, y, z, bars(), keep=True)
    for s in (1, -1):                                         # 煙囪兩側的資料鏈球罩與托架
        put(CX + 6 * s, 41, z0 + 8, slab('white_concrete', top=True))
        small_dome(CX + 6 * s, 42, z0 + 8)
    put(CX, 40, a - 1, rod('waxed_lightning_rod', 'n'), keep=True)  # 汽笛
    whip(CX + 3, top + 1, b - 1, 4)
    whip(CX - 3, top + 1, b - 1, 4)


def build():
    radome()
    gun_director()
    main_mast()
    aft_mast()
    funnel_gear()
    # 艦橋頂兩側：照射雷達、導航雷達、鞭狀天線
    front_dome(CX + 5, D04 + 1, 81); front_dome(CX - 5, D04 + 1, 81)
    nav_radar(CX + 4, D04 + 1, 68); nav_radar(CX - 4, D04 + 1, 68)
    whip(CX + 5, D04 + 1, 71, 4); whip(CX - 5, D04 + 1, 71, 4)
    # 機庫頂：後方照射雷達、衛星通信罩、天線
    front_dome(CX + 4, D03 + 1, 150); front_dome(CX - 4, D03 + 1, 150)
    knob(CX, D03 + 1, 156, 'smooth_quartz')
    whip(CX + 6, D03 + 1, 161, 5); whip(CX - 6, D03 + 1, 161, 5)
