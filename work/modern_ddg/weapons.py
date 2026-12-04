"""武器：主砲、防空飛彈發射架、反艦飛彈筒、近防武器、反潛火箭、魚雷管、干擾彈發射器。

每件武器先拆部位（座圈／砲塔體／防盾／砲管／瞄準具…）再各找外型；方案由第 6b 節的試片定案。
函式裡保留試片用的 A/B/C 方案（lab.py 會呼叫），正式建模用 'D'。
"""
from core import *
import hull
import superstructure as S


def W():
    return B('white_concrete')


def LG():
    return B('light_gray_concrete')


def oct_w(dz, hw=3, hl=4):
    """八角形俯視輪廓：dz 處的半寬（超出範圍回傳 -1）。"""
    a = abs(dz)
    if a > hl:
        return -1
    return hw if a < hl else hw - 1


def in_oct(dx, dz, hw=3, hl=4):
    w = oct_w(dz, hw, hl)
    return w >= 0 and abs(dx) <= w


def ring_stairs(zc, y, hw, hl, ud, name='white_concrete'):
    """八角形最外一圈放樓梯（高側朝內）；回傳內部格子清單。"""
    inner = []
    for dz in range(-hl, hl + 1):
        for dx in range(-hw, hw + 1):
            if not in_oct(dx, dz, hw, hl):
                continue
            out_x = dx != 0 and not in_oct(dx + (1 if dx > 0 else -1), dz, hw, hl)
            out_z = dz != 0 and not in_oct(dx, dz + (1 if dz > 0 else -1), hw, hl)
            if out_z and abs(dz) == hl:
                high = 's' if dz < 0 else 'n'
            elif out_x:
                high = 'w' if dx > 0 else 'e'
            elif out_z:
                high = 's' if dz < 0 else 'n'
            else:
                inner.append((dx, dz))
                continue
            put(CX + dx, y, zc + dz, stair(name, high, ud=ud))
    return inner


# ------------------------------------------------------------------ 主砲（雙管 130 公厘）
def ak130(zc=40, y0=23, style=None):
    """砲塔中心 zc、座圈所在的 y0。砲口朝艦艏（−Z）。"""
    style = style or 'D'
    white, lg, dark = W(), LG(), B('gray_concrete')
    if style == 'A':                                          # A：素面八角箱＋末地燭砲管
        for dz in range(-4, 5):
            w = oct_w(dz)
            for dx in range(-w, w + 1):
                for y in range(y0, y0 + 3):
                    put(CX + dx, y, zc + dz, white)
                if abs(dz) < 4 and abs(dx) < w:
                    put(CX + dx, y0 + 3, zc + dz, slab('white_concrete'))
        for s in (1, -1):
            for z in range(zc - 14, zc - 4):
                put(CX + s, y0 + 1, z, rod('end_rod', 'n'))
        return
    # 共同的砲塔體：小一圈的座圈（下緣一道陰影）＋下緣內收＋頂緣斜面＋頂蓋
    for dz in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dz * dz <= 6.5:
                put(CX + dx, y0, zc + dz, lg)
    for dx, dz in ring_stairs(zc, y0 + 1, 3, 4, True):
        put(CX + dx, y0 + 1, zc + dz, white)
    for dz in range(-4, 5):
        w = oct_w(dz)
        for dx in range(-w, w + 1):
            put(CX + dx, y0 + 2, zc + dz, white)
    for dx, dz in ring_stairs(zc, y0 + 3, 3, 4, False):
        put(CX + dx, y0 + 3, zc + dz, white)
    if style == 'B':                                          # B：圓頂＋鏈條砲管，沒有其他細節
        for dz in range(-2, 3):
            for dx in range(-1, 2):
                put(CX + dx, y0 + 4, zc + dz, slab('white_concrete'))
        for s in (1, -1):
            for z in range(zc - 14, zc - 4):
                put(CX + s, y0 + 2, z, chain('z'))
        return
    if style == 'C':                                          # C：深色防盾做成張口＋石英套筒＋末地燭砲管
        for dx in (-1, 0, 1):
            put(CX + dx, y0 + 2, zc - 4, dark)
            put(CX + dx, y0 + 1, zc - 4, stair('gray_concrete', 's', ud=True))
            put(CX + dx, y0 + 3, zc - 4, stair('gray_concrete', 's'))
        for s in (1, -1):
            put(CX + s, y0 + 2, zc - 5, B('quartz_pillar', pillar_axis='z'))
            for z in range(zc - 14, zc - 5):
                put(CX + s, y0 + 2, z, rod('end_rod', 'n'))
        put(CX, y0 + 2, zc - 5, dark)
        put(CX + 2, y0 + 4, zc + 1, lg)
        put(CX + 2, y0 + 4, zc, B('black_stained_glass'))
        return
    # D（定案）：B 的量體 ＋ 平整的深色防盾 ＋ 白色水冷套筒 ＋ 鏈條細砲管 ＋ 砲塔頂與兩側的小件
    for dz in range(-2, 3):
        for dx in range(-1, 2):
            put(CX + dx, y0 + 4, zc + dz, slab('white_concrete'))
    for dx in (-1, 0, 1):                                     # 防盾（砲眼）
        put(CX + dx, y0 + 2, zc - 4, dark)
    for s in (1, -1):
        put(CX + s, y0 + 2, zc - 5, B('quartz_pillar', pillar_axis='z'))      # 水冷套筒
        put(CX + s, y0 + 2, zc - 6, B('quartz_pillar', pillar_axis='z'))
        for z in range(zc - 14, zc - 6):
            put(CX + s, y0 + 2, z, chain('z'))
    put(CX, y0 + 2, zc - 5, slab('gray_concrete', top=True))  # 兩管之間的防盾延伸
    # 砲塔頂：瞄準具罩（面向前方的深色窗）、艙蓋、鞭狀天線
    put(CX + 2, y0 + 4, zc + 1, lg)
    put(CX + 2, y0 + 4, zc, B('black_stained_glass'))
    put(CX - 2, y0 + 4, zc + 1, B('heavy_weighted_pressure_plate'))
    put(CX, y0 + 5, zc + 2, B('iron_bars'))
    put(CX, y0 + 4, zc + 2, white)
    # 兩側檢修門（鐵活板門貼在側面）與後方拋殼口
    for s, side in ((1, 'e'), (-1, 'w')):
        put(CX + 4 * s, y0 + 2, zc + 1, tdoor('iron_trapdoor', OPP[side]))
    put(CX, y0 + 2, zc + 5, tdoor('iron_trapdoor', 'n'))


def gun_ring(zc=40, y=22, r=5.3):
    """主砲基座：一圈略高於甲板的圓台（白邊、深灰面），把舷弧造成的半格高低差收掉。"""
    for dz in range(-6, 7):
        for dx in range(-6, 7):
            d2 = dx * dx + dz * dz
            if d2 <= r * r:
                put(CX + dx, y, zc + dz, W() if d2 > (r - 1.05) ** 2 else B('gray_concrete'))
                for yy in range(y + 1, y + 3):
                    if get(CX + dx, yy, zc + dz) and name_of(get(CX + dx, yy, zc + dz)).endswith('slab'):
                        put(CX + dx, yy, zc + dz, AIR)


# ------------------------------------------------------------------ 反艦飛彈筒（四聯裝，斜置）
def bore(d0, y, z, name='white_concrete'):
    """2×2 格拼成一個空心筒口（四個樓梯的缺角朝中心，中間留一個方孔）。左右對稱放。"""
    for s, side in ((1, 'e'), (-1, 'w')):
        inner, outer = CX + s * d0, CX + s * (d0 + 1)
        put(inner, y + 1, z, stair(name, OPP[side], ud=True))       # 上內：缺右下（朝筒心）
        put(outer, y + 1, z, stair(name, side, ud=True))
        put(inner, y, z, stair(name, OPP[side]))
        put(outer, y, z, stair(name, side))


def kt190(dx0, z_front, y_rear, style=None, length=14):
    """兩舷對稱。dx0＝筒組內側離中線格數；z_front＝筒口；y_rear＝尾端底面那一格的 y。每 4 格抬高 1 格。"""
    style = style or 'D'
    white = W()
    z_rear = z_front + length - 1

    def lift(z):
        return (z_rear - z) // 4

    if style == 'A':                                          # A：4×4 白色箱體階梯式抬高
        for z in range(z_front, z_rear + 1):
            y = y_rear + lift(z)
            for d in range(dx0, dx0 + 4):
                for yy in range(y, y + 4):
                    sym(d, yy, z, white)
        for d in range(dx0, dx0 + 4):
            for yy in range(y_rear + lift(z_front), y_rear + lift(z_front) + 4):
                sym(d, yy, z_front, LG())
        return
    if style in ('B', 'C'):                                   # B／C：2×2 骨塊或石英柱（比例太細，淘汰）
        tube = (lambda: B('bone_block', pillar_axis='z')) if style == 'B' else (lambda: B('quartz_pillar', pillar_axis='z'))
        d0 = dx0 + 1
        for z in range(z_front, z_rear + 1):
            y = y_rear + 1 + lift(z)
            for d in (d0, d0 + 1):
                for yy in (y, y + 1):
                    collar = style == 'C' and (z - z_front) % 4 == 3
                    sym(d, yy, z, LG() if collar else tube())
            if z > z_front and lift(z - 1) > lift(z):
                for d in (d0, d0 + 1):
                    sym(d, y + 2, z, slab('smooth_quartz'))
                    sym(d, y, z - 1, slab('smooth_quartz', top=True), keep=True)
        for z in range(z_front + 1, z_rear + 1, 4):
            y = y_rear + 1 + lift(z)
            for yy in range(y_rear, y):
                for d in (d0, d0 + 1):
                    sym(d, yy, z, B('iron_bars') if style == 'B' else white, keep=True)
        return
    # D（定案）：4×4 截面（每個筒 2×2）、筒口與筒尾用樓梯拼出四個空心圓孔、箍環、半磚修順、白色托架、導流板
    for z in range(z_front, z_rear + 1):
        y = y_rear + lift(z)
        end = z in (z_front, z_rear)
        collar = (z - z_front) % 4 == 2 and not end
        for d in range(dx0, dx0 + 4):
            for yy in range(y, y + 4):
                sym(d, yy, z, LG() if collar else white)
        if end:
            for d0 in (dx0, dx0 + 2):
                for yy in (y, y + 2):
                    bore(d0, yy, z)
        if z > z_front and lift(z - 1) > lift(z):             # 階梯處：上緣補半磚、下緣補倒半磚
            for d in range(dx0, dx0 + 4):
                sym(d, y + 4, z, slab('white_concrete'))
                sym(d, y, z - 1, slab('white_concrete', top=True), keep=True)
    # 托架：前三段下面各一道橫向支座，最前面一道加斜撐
    for z in range(z_front + 1, z_rear - 3, 4):
        y = y_rear + lift(z)
        for yy in range(y_rear, y):
            for d in (dx0, dx0 + 3):
                sym(d, yy, z, white, keep=True)
            if yy == y - 1:
                for d in (dx0 + 1, dx0 + 2):
                    sym(d, yy, z, slab('white_concrete', top=True), keep=True)
    for d in (dx0, dx0 + 3):
        symd(d, y_rear, z_front + 2, lambda o: stair('white_concrete', 'n'), keep=True)
    # 尾焰導流板
    for d in range(dx0, dx0 + 4):
        symd(d, y_rear, z_rear + 2, lambda o: stair('white_concrete', 's'), keep=True)
        symd(d, y_rear + 1, z_rear + 3, lambda o: stair('white_concrete', 's'), keep=True)
        sym(d, y_rear, z_rear + 3, white, keep=True)


# ------------------------------------------------------------------ 單臂防空飛彈發射架
def shtil(zc, y0, style=None, face='n'):
    """座圈（3×3 樓梯圍成的圓錐台）＋迴旋座＋俯仰耳軸＋單臂導軌。y0＝座圈那一格。face＝導軌指向。"""
    style = style or 'B'
    f = -1 if face == 'n' else 1
    for dx, dz, high in ((1, 0, 'w'), (-1, 0, 'e'), (0, 1, 'n'), (0, -1, 's')):
        put(CX + dx, y0, zc + dz, stair('light_gray_concrete', high))
    for dx in (-1, 1):
        for dz in (-1, 1):
            put(CX + dx, y0, zc + dz, slab('light_gray_concrete'))
    put(CX, y0, zc, LG())
    if style == 'A':                                          # A：導軌直立（裝填位置），整塊堆疊
        put(CX, y0 + 1, zc, W())
        for y in range(y0 + 2, y0 + 5):
            put(CX, y, zc, B('diorite_wall'))
        return
    # B（定案）：迴旋座上一對耳軸夾著導軌，導軌水平前伸、下方掛著滑塊
    put(CX, y0 + 1, zc, W())
    put(CX, y0 + 2, zc, B('quartz_pillar', pillar_axis='x'))  # 耳軸（橫放的柱，兩端的同心方紋像軸承蓋）
    for s, side in ((1, 'e'), (-1, 'w')):
        put(CX + s, y0 + 2, zc, tdoor('iron_trapdoor', OPP[side]))      # 耳軸護板
        put(CX + s, y0 + 1, zc, B('stone_button', facing_direction=FD[side]))
    for i in range(1, 4):                                     # 導軌：上半磚連成一根懸臂
        put(CX, y0 + 3, zc + f * i, slab('white_concrete'))
    put(CX, y0 + 3, zc, W())
    put(CX, y0 + 3, zc - f, slab('light_gray_concrete'))      # 配重
    put(CX, y0 + 2, zc + f * 2, chain('y'))                   # 掛彈滑塊
    put(CX, y0 + 2, zc + f * 3, B('iron_bars'))


def shtil_hatches(zc, y, face='n'):
    """發射架兩側的彈庫裝填口（下面是垂直的轉輪彈庫）。"""
    for s in (1, -1):
        put(CX + 3 * s, y, zc, B('heavy_weighted_pressure_plate'))
        put(CX + 3 * s, y, zc + 1, B('heavy_weighted_pressure_plate'))


# ------------------------------------------------------------------ 彈砲合一近防系統
def kashtan(x, y0, z, out):
    """3×3 佔地、4 格高：座圈、塔身、兩側的轉管砲與飛彈筒、頂上的雷達。out＝朝外（e/w）。"""
    s = 1 if out == 'e' else -1
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            put(x + dx, y0, z + dz, LG() if abs(dx) + abs(dz) < 2 else AIR)
    put(x, y0 + 1, z, W())
    put(x, y0 + 2, z, W())
    for dz in (-1, 1):                                        # 兩側各一組：下層轉管砲、上層飛彈筒
        put(x, y0 + 1, z + dz, B('polished_deepslate'))
        put(x + s, y0 + 1, z + dz, chain('x'))
        put(x, y0 + 2, z + dz, B('bone_block', pillar_axis='x'))
        put(x + s, y0 + 2, z + dz, B('bone_block', pillar_axis='x'))
    put(x, y0 + 3, z, slab('deepslate_tile'))                 # 追蹤雷達的陣列面（薄板）。不用日光感測器：它白天會供電，旁邊的鐵活板門會跟著日夜開合
    put(x - s, y0 + 3, z, tdoor('iron_trapdoor', out))        # 搜索雷達天線
    put(x + s, y0 + 2, z, B('black_stained_glass'))           # 光電頭


# ------------------------------------------------------------------ 反潛火箭發射器（六管）
def rbu(x, y0, z, style=None):
    """座＋六管束。朝艦尾外側仰起（方塊做不出仰角，用上下錯位表示）。"""
    style = style or 'B'
    put(x, y0, z, LG())
    if style == 'A':
        put(x, y0 + 1, z, B('dispenser', facing_direction=FD['s']))
        put(x, y0 + 2, z, B('dispenser', facing_direction=FD['s']))
        return
    if style == 'C':                                          # C：鏤空書架的六個格子當六個管口
        put(x, y0 + 1, z, B('chiseled_bookshelf', direction=0, books_stored=0))
        put(x, y0 + 2, z, slab('light_gray_concrete'))
        return
    # B：兩疊三管 → 兩個橫放骨塊疊成一束，後面是裝填機
    for dx in (0,):
        put(x + dx, y0 + 1, z, B('bone_block', pillar_axis='z'))
        put(x + dx, y0 + 2, z - 1, B('bone_block', pillar_axis='z'))
        put(x + dx, y0 + 2, z, slab('white_concrete'))
        put(x + dx, y0 + 1, z - 1, stair('light_gray_concrete', 's', ud=True))
    put(x, y0, z + 1, stair('light_gray_concrete', 'n'))


# ------------------------------------------------------------------ 雙聯裝魚雷管
def torpedo(dx, y0, z0, length=9):
    """兩舷對稱：兩根並排的管（骨塊橫放，管口是圓的）、中段的迴旋座與操作罩。"""
    for z in range(z0, z0 + length):
        for d in (dx, dx + 1):
            sym(d, y0 + 1, z, B('bone_block', pillar_axis='z'))
    zc = z0 + length // 2
    for d in (dx, dx + 1):
        sym(d, y0, zc, LG())
        sym(d, y0, zc - 3, slab('light_gray_concrete', top=True))
        sym(d, y0, zc + 3, slab('light_gray_concrete', top=True))
        sym(d, y0 + 2, zc + 2, slab('white_concrete'))
        sym(d, y0 + 2, zc + 3, slab('white_concrete'))
    sym(dx, y0 + 2, zc + 1, B('black_stained_glass'))         # 操作罩的窗
    sym(dx + 1, y0 + 2, zc + 1, W())
    for d in (dx, dx + 1):                                    # 後膛蓋
        symd(d, y0 + 1, z0 + length, lambda o: button('stone_button', 's'))


# ------------------------------------------------------------------ 干擾彈發射器
def decoy(x, y0, z, out):
    """固定式多管干擾彈發射箱：斜架上的一排管口（發射器的臉朝外）。"""
    put(x, y0, z, B('dispenser', facing_direction=FD[out]))
    put(x, y0, z + 1, B('dispenser', facing_direction=FD[out]))
    s = 1 if out == 'e' else -1
    put(x - s, y0, z, stair('light_gray_concrete', out))
    put(x - s, y0, z + 1, stair('light_gray_concrete', out))


def build():
    gun_ring()
    ak130()
    kt190(7, 60, D01 + 1)
    # 前防空發射架：前甲板室頂
    shtil(54, D01 + 1)
    shtil_hatches(54, D01 + 1)
    # 後防空發射架：後甲板上的矮圓台
    for dz in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dz * dz <= 10:
                put(CX + dx, 18, 214 + dz, W() if dx * dx + dz * dz > 5 else B('gray_concrete'))
    shtil(214, 19, face='s')
    # 近防系統平台（02 甲板高度，後桅兩側）
    for z in range(137, 146):
        for d in range(8, 12):
            sym(d, D02, z, W() if d == 11 or z in (137, 145) else B('gray_concrete'))
        if z in (138, 141, 144):
            symd(8, D02 - 1, z, lambda o: stair('white_concrete', OPP[o], ud=True))
            symd(9, D02 - 2, z, lambda o: stair('white_concrete', OPP[o], ud=True), keep=True)
    kashtan(CX + 10, D02 + 1, 141, 'e')
    kashtan(CX - 10, D02 + 1, 141, 'w')
    # 反潛火箭：艉段主甲板兩側
    rbu(CX + 5, MAIN + 1, 199)
    rbu(CX - 5, MAIN + 1, 199)
    # 魚雷管：舯部主甲板兩舷
    torpedo(10, MAIN + 1, 103)
    # 干擾彈：01 甲板前後
    for z in (99, 150):
        decoy(CX + 9 if z == 99 else CX + 12, D01 + 1, z, 'e')
        decoy(CX - 9 if z == 99 else CX - 12, D01 + 1, z, 'w')
