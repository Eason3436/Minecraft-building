"""艙內結構：縱向通道與隔間、水密門、兩座剪刀梯塔、煙道圍壁、主砲揚彈筒、前後防空飛彈轉鼓庫、直梯與艙口。

配置原則（全艦一致）：中央設備區 |x−CX|≤2、左右兩條縱向通道 |x−CX|=4,5、通道外側是舷側艙室。
樓層地板 y：艙底 5、第四甲板 9、第三甲板 13、第二甲板 17、主甲板 21、01 甲板 25、02 甲板 29、03 甲板 33。
傢俱與設備在 rooms.py／machinery.py。
"""
from core import *
import hull
import superstructure as S

HOLD, DK4, DK3, DK2, L1F, L2F, L3F, L4F = 5, 9, 13, 17, 21, 25, 29, 33
WI, WO = 3, 6                   # 通道內側、外側隔間牆離中線的格數
TOWERS = {'fwd': dict(z0=88, floors=(5, 9, 13, 17, 21, 25, 29, 33)),
          'aft': dict(z0=173, floors=(5, 9, 13, 17, 21))}
CASING = (119, 133)             # 煙道圍壁的 z 範圍（|x−CX|≤3）
DRUM_F = dict(zc=58, y0=18, y1=24)      # 前防空飛彈轉鼓庫（第二甲板＋主甲板層）
DRUM_A = dict(zc=214, y0=10, y1=16)     # 後防空飛彈轉鼓庫（第四＋第三甲板）
BARBETTE = dict(zc=40, y0=14, y1=20)    # 主砲揚彈筒（第三、第二甲板）
LIGHTS = []                     # (x, y, z)：已掛的艙內燈，檢查用


def W():
    return B('white_concrete')


def free(x, y, z):
    return inb(x, y, z) and A[x, y, z] == 0


def hwi(y, z):
    """(y, z) 這一列從中線往外連續是空氣的格數（艙內半寬）；中線不是空氣回傳 −1。"""
    if not free(CX, y, z):
        return -1
    d = 0
    while CX + d + 1 < X and A[CX + d + 1, y, z] == 0:
        d += 1
    return d


def hwo(y, z, d0=4):
    """從通道（d0）往外數到船殼的艙內半寬；不受中央設備（煙道、轉鼓庫）擋住的影響。"""
    if not free(CX + d0, y, z):
        return -1
    d = d0
    while CX + d + 1 < X and A[CX + d + 1, y, z] == 0:
        d += 1
    return d


def fill_wall(x, F, z, name='white_concrete', h=3):
    """在 (x, z) 立一道隔間牆（只填空氣格，不動船殼與既有東西）。"""
    for y in range(F + 1, F + 1 + h):
        if free(x, y, z):
            A[x, y, z] = B(name)


def wall_x(d, F, z0, z1, sides=(1, -1), name='white_concrete', h=3):
    for z in range(z0, z1 + 1):
        for s in sides:
            fill_wall(CX + s * d, F, z, name, h)


def wall_z(z, F, d0, d1, sides=(1, -1), name='white_concrete', h=3):
    for d in range(d0, d1 + 1):
        for s in (sides if d else (1,)):
            fill_wall(CX + s * d, F, z, name, h)


def opening(x, F, z, h=2):
    for y in range(F + 1, F + 1 + h):
        if inb(x, y, z):
            A[x, y, z] = AIR


def wt_door(x, F, z, plane='z', lever_dx=1):
    """水密門：開著的鐵門＋旁邊艙壁上的拉桿（扳下＝門開著掛住）。plane='z'＝門在橫艙壁上（通行方向沿 z）。"""
    opening(x, F, z)
    if plane == 'z':
        put_door(x, F + 1, z, 'iron_door', 's', open=True)
        if A[x + lever_dx, F + 2, z] > 0 and free(x + lever_dx, F + 2, z + 1):
            put(x + lever_dx, F + 2, z + 1, lever('s', on=True))
        elif A[x - lever_dx, F + 2, z] > 0 and free(x - lever_dx, F + 2, z + 1):
            put(x - lever_dx, F + 2, z + 1, lever('s', on=True))
    else:
        put_door(x, F + 1, z, 'iron_door', 'e', open=True)
        if A[x, F + 2, z + 1] > 0 and free(x + lever_dx, F + 2, z + 1):
            put(x + lever_dx, F + 2, z + 1, lever('e' if lever_dx > 0 else 'w', on=True))


def cabin_door(x, F, z, panel):
    """艙室門：淺色木門（關著，可以用手開）。"""
    opening(x, F, z)
    put_door(x, F + 1, z, 'pale_oak_door', panel, open=False)


def hang(x, F, z, name='lantern'):
    """天花板吊燈（吊在上一層地板下）。"""
    y = F + 3
    if free(x, y, z) and A[x, y + 1, z] > 0:
        put(x, y, z, lantern(True, name))
        LIGHTS.append((x, y, z))
        return True
    return False


# ================================================================== 剪刀梯塔
def tower(z0, floors, x0=CX, rail_top=False):
    """兩道並排的斜梯（各 1 格寬、4 階），每層交錯方向。x0 這一排往艦尾上、x0+1 往艦艏上。

    每層只有一端開口：第 0、2、4… 個樓層開在前端（z0−1 以前是門廳），第 1、3、5… 個開在後端。
    """
    zs = (z0 + 1, z0 + 2, z0 + 3, z0 + 4)                     # 梯級佔的四格；z0 與 z0+5 是兩端的平台
    n = len(floors)
    for i, F in enumerate(floors):
        fwd_open = i % 2 == 0
        last = i == n - 1
        if last and rail_top:
            # 頂層：只在梯井開口四周圍欄杆，房間才不會被牆切碎
            hx = x0 if (i - 1) % 2 == 0 else x0 + 1          # 下面那道梯所在的那一排
            hole = zs[:3] if hx == x0 else zs[1:]
            for z in hole:
                for x in (hx - 1, hx + 1):
                    if free(x, F + 1, z):
                        A[x, F + 1, z] = B('iron_bars')
            ze = z0 if hx == x0 else z0 + 5
            if free(hx, F + 1, ze):
                A[hx, F + 1, ze] = B('iron_bars')
            continue
        for z in range(z0, z0 + 6):                           # 梯井兩側的牆
            for x in (x0 - 1, x0 + 2):
                fill_wall(x, F, z)
        zc = z0 + 5 if fwd_open else z0                       # 封起來的那一端
        for x in (x0, x0 + 1):
            for y in range(F + 1, F + 4):
                A[x, y, zc] = W()
        if last:
            continue
        up_x = x0 if fwd_open else x0 + 1                     # 這一層往上的梯
        order = zs if fwd_open else zs[::-1]
        high = 's' if fwd_open else 'n'
        for k, z in enumerate(order):
            y = F + 1 + k
            A[up_x, y, z] = stair('white_concrete', high)
            for yy in range(y + 1, F + 8):                    # 梯級上方淨空（穿過上一層地板，直到上一層的天花板下）
                A[up_x, yy, z] = AIR


def towers():
    tower(TOWERS['fwd']['z0'], TOWERS['fwd']['floors'], rail_top=True)
    tower(TOWERS['aft']['z0'], TOWERS['aft']['floors'], rail_top=False)


# ================================================================== 煙道圍壁
def casing():
    z0, z1 = CASING
    dark = B('gray_concrete')
    for y in range(DK2, D02):
        for z in range(z0, z1 + 1):
            for d in range(0, 4):
                wall_ = d == 3 or z in (z0, z1)
                for s in ((1, -1) if d else (1,)):
                    x = CX + s * d
                    if wall_:
                        A[x, y, z] = dark
                    else:
                        A[x, y, z] = AIR
    for z in (z0 + 4, z0 + 10):                               # 四根排煙管一路通到煙囪頂
        for s in (1, -1):
            for y in range(DK3 + 3, S.FUNNEL_TOP):
                if free(CX + s, y, z):
                    A[CX + s, y, z] = B('polished_basalt', pillar_axis='y')


# ================================================================== 轉鼓庫與揚彈筒
def drum(zc, y0, y1):
    """防空飛彈轉鼓庫：鐵柵圍成的圓筒（兩層樓高，中間那層地板挖空），十二枚直立的飛彈繞著中柱排成一圈。"""
    for dz in range(-4, 5):
        for dx in range(-4, 5):
            r = math.hypot(dx, dz)
            x, z = CX + dx, zc + dz
            if r >= 3.5:
                continue
            for y in range(y0, y1 + 1):
                A[x, y, z] = B('iron_bars') if r >= 2.5 else AIR
    for y in range(y0, y1 + 1):                               # 中柱（轉軸）
        A[CX, y, zc] = B('polished_basalt', pillar_axis='y')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2 and abs(dx) + abs(dz) <= 3:
                x, z = CX + dx, zc + dz
                for y in range(y0, y1 - 1):
                    A[x, y, z] = B('quartz_pillar', pillar_axis='y')
                A[x, y1 - 1, z] = B('diorite_wall')           # 彈頭
    for y in (y0, y0 + 1):                                    # 朝艦尾留一個檢修口
        A[CX, y, zc + 3] = AIR
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):         # 轉盤輻條
        A[CX + dx, y1, zc + dz] = slab('smooth_stone', top=True)


def barbette():
    """主砲揚彈筒：圓筒壁貫穿第二、三甲板，筒內是揚彈機（鐵柵中柱）與一路通到彈藥庫的直梯。"""
    zc, y0, y1 = BARBETTE['zc'], BARBETTE['y0'], BARBETTE['y1']
    for dz in range(-3, 4):
        for dx in range(-3, 4):
            r = math.hypot(dx, dz)
            x, z = CX + dx, zc + dz
            if 1.9 <= r < 2.9:
                for y in range(y0, y1 + 1):
                    if A[x, y, z] == 0:
                        A[x, y, z] = W()
    for y in range(DK4 + 1, y1 + 1):
        A[CX, y, zc] = B('iron_bars')                         # 揚彈機
        if A[CX, y, zc - 2] == 0:
            A[CX, y, zc - 2] = W()                            # 直梯背後的筒壁一路做到彈藥庫
        A[CX, y, zc - 1] = ladder('n')
    for F in (DK3, DK2):                                      # 每層朝艦尾開一個口
        for y in (F + 1, F + 2):
            A[CX, y, zc + 2] = AIR


# ================================================================== 第二甲板
def deck2():
    F = DK2
    y = F + 1
    # 縱向通道的隔間牆（z 67–203）；通道本身 |d|=4,5
    for z in range(67, 204):
        if z in hull.BULK:
            continue
        if 101 <= z <= 117:
            continue                                          # 士兵餐廳整個打通
        h = max(hwi(y, z), hwo(y, z))
        if not (CASING[0] <= z <= CASING[1]):
            wall_x(WI, F, z, z)
        if h >= 8:
            wall_x(WO, F, z, z)
    for bz in (66, 84, 100, 118, 136, 152, 168, 186):         # 橫艙壁上的水密門（左右通道各一）
        for s in (1, -1):
            wt_door(CX + 4 * s, F, bz, lever_dx=s)
    for bz in (34, 50):                                       # 艏段只有中線一道門
        wt_door(CX, F, bz)
    # 中央設備區的橫向通道（把左右通道接起來）：在這些 z 把內側牆打開
    for z in (67, 68, 85, 86, 87, 94, 95, 96, 134, 135, 137, 138, 153, 154, 169, 170, 171, 172, 179, 180, 187, 188):
        for s in (1, -1):
            opening(CX + WI * s, F, z, 3)
    # C4：前轉鼓庫兩側通道（|d|=4,5 天然留空），C3：揚彈筒
    return


def deck3():
    F = DK3
    # 艏段橫艙壁的門（中線）
    for bz in (50, 66, 84):
        wt_door(CX, F, bz)
    # 機艙段：兩舷走道上的門
    for bz in (100, 118, 136, 152, 168):
        for s in (1, -1):
            wt_door(CX + 9 * s, F, bz, lever_dx=-s)
    # 艉段：左右通道
    for bz in (186, 204, 222):
        for s in (1, -1):
            wt_door(CX + 5 * s, F, bz, lever_dx=-s)
    for z in range(169, 204):
        if z in hull.BULK:
            continue
        wall_x(WI, F, z, z)
        wall_x(WO, F, z, z)
    for z in (169, 170, 171, 172, 179, 180, 187, 188, 201, 202):
        for s in (1, -1):
            opening(CX + WI * s, F, z, 3)


# ================================================================== 主甲板層（上層建築第一層）
def level1():
    F = L1F
    fp = S.FP[1]
    for z in range(50, 190):
        h = fp.get(z)
        if h is None:
            continue
        if not (CASING[0] <= z <= CASING[1]) and h >= 6:
            wall_x(WI, F, z, z)
        if h >= 9:
            wall_x(WO, F, z, z)
    # 橫向通道
    for z in (62, 63, 85, 86, 87, 94, 95, 96, 97, 101, 102, 134, 135, 148, 149, 169, 170, 171, 172, 179, 180, 181, 188, 189):
        for s in (1, -1):
            opening(CX + WI * s, F, z, 3)
    # 露天門後面的門廳：把舷側艙室在門口那一段清空，並用橫牆隔開
    for z in S.SIDE_DOORS[1]:
        h = fp[z]
        if h < 9:
            continue
        for s in (1, -1):
            for zz in (z - 1, z, z + 1):
                opening(CX + WO * s, F, zz, 3)
            for zz in (z - 2, z + 2):
                for d in range(WO + 1, h):
                    fill_wall(CX + s * d, F, zz)


def build():
    LIGHTS.clear()
    casing()
    drum(DRUM_F['zc'], DRUM_F['y0'], DRUM_F['y1'])
    drum(DRUM_A['zc'], DRUM_A['y0'], DRUM_A['y1'])
    barbette()
    deck2()
    deck3()
    level1()
    towers()
    import rooms
    rooms.build()
    import machinery
    machinery.build()
    untangle()


_LEVER_SUPPORT = {'east': (-1, 0, 0), 'west': (1, 0, 0), 'south': (0, 0, -1), 'north': (0, 0, 1)}


def untangle():
    """拉桿和被它貼住的方塊，四周六格除了要撐開的鐵門以外不留別的活板門：
    不然玩家扳拉桿關水密門時，旁邊的消防板、床尾擋板會跟著翻（docs/紅石犯錯紀錄.md 第 18 條的同類問題）。
    消防板直接拿掉（底下的滅火器還在），鐵活板門換成鐵柵。"""
    n = 0
    for x, y, z in np.argwhere(A > 0):
        x, y, z = int(x), int(y), int(z)
        if name_of(A[x, y, z]) != 'lever':
            continue
        d = _LEVER_SUPPORT.get(str(M.palette[int(A[x, y, z])]['states']['lever_direction']))
        if not d:
            continue
        for cx, cy, cz in ((x, y, z), (x + d[0], y + d[1], z + d[2])):
            for ex, ey, ez in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (cx + ex, cy + ey, cz + ez)
                if not (0 <= q[0] < X and 0 <= q[1] < Y and 0 <= q[2] < Z):
                    continue
                nm = name_of(A[q])
                if nm.endswith('trapdoor'):
                    A[q] = B('iron_bars') if nm == 'iron_trapdoor' else AIR
                    n += 1
    return n
