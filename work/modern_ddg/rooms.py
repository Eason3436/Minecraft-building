"""艙室佈置（船殼內：第二、三、四甲板）：傢俱小工具、舷側艙室樣板、各層配置表。

舷側艙室的共同約定：靠通道牆那一排（|d|=7）是走道不放東西；門在通道牆上、房間前端往後第二格。
上層建築各層在 rooms_upper.py，機艙在 machinery.py。
"""
from core import *
import hull
import superstructure as S
import interior as I
from interior import (HOLD, DK4, DK3, DK2, L1F, L2F, L3F, L4F, WI, WO, free, hang, fill_wall, wall_x, wall_z,
                      opening, cabin_door, wt_door, hwi, hwo, W)

PO = 'pale_oak'
BK = {'s': 0, 'w': 1, 'n': 2, 'e': 3}                       # 鏤空書架的 direction（正面朝哪）
PIPE = 'waxed_lightning_rod'


def ok(x, y, z):
    """空的，而且腳下有東西撐著。"""
    return free(x, y, z) and A[x, y - 1, z] > 0


def P(x, y, z, b):
    """放在地板（或別的東西）上。"""
    if ok(x, y, z):
        A[x, y, z] = b
        return True
    return False


def Q(x, y, z, b):
    """只要是空的就放（貼牆、吊掛的東西）。"""
    if free(x, y, z):
        A[x, y, z] = b
        return True
    return False


def hw(F, z):
    """這一層 z 處的艙內半寬（腳的高度）。中線被設備擋住時改從旁邊量；只算腳下有地板的格子，量不到船外去。"""
    y = F + 1
    h = hwi(y, z)
    if h >= 0:
        return h
    for d0 in (1, 2, 3, 4):
        if free(CX + d0, y, z) and A[CX + d0, F, z] > 0:
            d = d0
            while free(CX + d + 1, y, z) and A[CX + d + 1, F, z] > 0:
                d += 1
            return d
    return -1


def face(name, facing):
    return B(name, **{'minecraft:cardinal_direction': CARD[facing]})


# ------------------------------------------------------------------ 傢俱
def bunk(x, y, z, to_head, tiers=2):
    """雙層床：下鋪、上半磚床板、上鋪。(x, z)＝床尾，to_head＝床尾指向床頭的方向。"""
    dx, dz = VEC[to_head]
    xh, zh = x + dx, z + dz
    if not (ok(x, y, z) and ok(xh, y, zh)):
        return False
    A[x, y, z] = bed(False, to_head); A[xh, y, zh] = bed(True, to_head)
    if tiers == 2 and free(x, y + 2, z) and free(xh, y + 2, zh):
        A[x, y + 1, z] = slab('white_concrete', top=True); A[xh, y + 1, zh] = slab('white_concrete', top=True)
        A[x, y + 2, z] = bed(False, to_head); A[xh, y + 2, zh] = bed(True, to_head)
    return True


def chair(x, y, z, back, name=PO):
    return P(x, y, z, stair(name, back))


def top(x, y, z, name='spruce'):
    """桌面／檯面：上半磚（深色木紋，跟白牆與淺色椅子分得開）。"""
    return P(x, y, z, slab(name, top=True))


def lockers(x, y, z, side, h=2):
    """置物櫃：立起的鐵活板門貼在 side 那一側的牆上。"""
    for i in range(h):
        Q(x, y + i, z, tdoor('iron_trapdoor', side))


def crate(x, y, z, n=1, name='barrel'):
    for i in range(n):
        if not (free(x, y + i, z) and A[x, y + i - 1, z] > 0):
            break
        A[x, y + i, z] = B('barrel', facing_direction=1) if name == 'barrel' else B(name)


def console(x, y, z, away, screen=None):
    """控制台：斜面桌（樓梯，高側在操作員對面）；screen 給方塊名的話在桌子上方疊一塊螢幕。"""
    if P(x, y, z, stair('polished_blackstone', away)):
        if screen:
            Q(x, y + 1, z, B(screen))
        return True
    return False


def rack(x, y, z, facing, h=2):
    """機櫃：鏤空書架（一格格像插件模組），正面朝 facing。"""
    for i in range(h):
        if free(x, y + i, z) and A[x, y + i - 1, z] > 0:
            A[x, y + i, z] = B('chiseled_bookshelf', direction=BK[facing], books_stored=R.choice((21, 45, 63, 27, 54, 59)))


def sink(x, y, z):
    return P(x, y, z, B('cauldron', cauldron_liquid='water', fill_level=5))


def extinguisher(x, y, z):
    return P(x, y, z, candle('red', 1))


def carpet(x, y, z, colour):
    return P(x, y, z, B(colour + '_carpet'))


def pump(x, y, z, pipe_h=2):
    """泵：漏斗當泵殼、上面接一根銅管。"""
    if P(x, y, z, B('hopper', facing_direction=0)):
        for i in range(1, pipe_h + 1):
            Q(x, y + i, z, rod(PIPE, 'u'))


def tank(x, y, z, h=2, name='polished_basalt'):
    """立式圓筒（空氣瓶、油櫃、濾器）。"""
    for i in range(h):
        if not (free(x, y + i, z) and A[x, y + i - 1, z] > 0):
            return
        A[x, y + i, z] = B(name, pillar_axis='y')
    Q(x, y + h, z, slab('smooth_stone'))


def ladder_way(x, z, F_lo, F_hi, on):
    """直梯：從 F_lo 層的地板上一路爬到 F_hi 層（那一格地板換成梯子，變成艙口）。on＝梯子貼的牆在哪一側。"""
    dx, dz = VEC[on]
    for y in range(F_lo + 1, F_hi + 1):
        if A[x + dx, y, z + dz] <= 0:
            A[x + dx, y, z + dz] = W()
        A[x, y, z] = ladder(on)
    for y in (F_hi + 1, F_hi + 2):
        if inb(x, y, z) and A[x, y, z] != 0:
            A[x, y, z] = AIR


def cross_wall(F, s, z, d0, d1=13, name='white_concrete'):
    """橫隔牆：從 d0 往舷側一路補到船殼（逐層量，跟著外飄走；不會補到船外）。"""
    for y in range(F + 1, F + 4):
        d = d0
        while d <= d1 and free(CX + s * d, y, z):
            A[CX + s * d, y, z] = B(name)
            d += 1


# ------------------------------------------------------------------ 舷側艙室樣板
class Side:
    """一間舷側艙室：side＝+1 右舷／−1 左舷，範圍 z0..z1，走道排在 |d|=d0，往外到船殼。"""

    def __init__(self, F, s, z0, z1, d0=WO + 1):
        self.F, self.s, self.z0, self.z1, self.d0 = F, s, z0, z1, d0
        self.y = F + 1
        self.out = 'e' if s > 0 else 'w'
        self.inn = OPP[self.out]

    def x(self, d):
        return CX + self.s * d

    def dmax(self, z):
        """這一列最外面一格還能放東西的 d（地板要在）；連走道排都不行就回傳 d0−1。"""
        d = self.d0
        if not ok(self.x(d), self.y, z):
            return self.d0 - 1
        while ok(self.x(d + 1), self.y, z):
            d += 1
        return d

    def light(self):
        zc = (self.z0 + self.z1) // 2
        for z in (zc, zc + 1, zc - 1, zc + 2, zc - 2):
            if hang(self.x(self.d0), self.F, z):
                break
        if self.z1 - self.z0 >= 10:
            for z in (self.z0 + 1, self.z1 - 1):
                hang(self.x(self.d0), self.F, z)


def berth(r):
    """士兵住艙：雙層床頭朝舷側一排排，床與床之間留一格；最後一格是置物櫃。"""
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if (z - r.z0) % 2 == 0 and dm >= r.d0 + 2:
            bunk(r.x(dm - 1), r.y, z, r.out)
            if dm >= r.d0 + 4:
                lockers(r.x(dm - 2), r.y, z, r.out)
    if (r.z1 - r.z0) % 2:
        for d in range(r.d0 + 1, r.dmax(r.z1) + 1):
            lockers(r.x(d), r.y, r.z1, 's')
    r.light()


def cabin(r, rank='po'):
    """兩人艙（士官，雙層床）或單人艙（軍官）：床沿舷側、書桌椅、置物櫃、地毯。"""
    y = r.y
    dm = min(r.dmax(r.z0), r.dmax(r.z0 + 1))
    if dm >= r.d0 + 1:
        bunk(r.x(dm), y, r.z0, 's', tiers=2 if rank == 'po' else 1)
    dz = r.dmax(r.z1)
    if dz >= r.d0 + 1:
        top(r.x(dz), y, r.z1)
        if dz - 1 > r.d0:
            chair(r.x(dz - 1), y, r.z1, r.inn)
        Q(r.x(dz), y + 1, r.z1, candle('white', 1, True))
    lockers(r.x(r.d0), y, r.z1, 's')
    if rank != 'po':
        for z in range(r.z0 + 1, r.z1):
            carpet(r.x(r.d0), y, z, 'cyan')
    r.light()


def heads(r):
    """廁所與盥洗：舷側一排便座，中間用立起的活板門隔開；門邊是洗手台。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm < r.d0 + 1:
            continue
        if (z - r.z0) % 2 == 0:
            P(r.x(dm), y, z, stair('smooth_quartz', r.out))
        else:
            Q(r.x(dm), y, z, tdoor('iron_trapdoor', 'n')); Q(r.x(dm), y + 1, z, tdoor('iron_trapdoor', 'n'))
    if r.dmax(r.z1) >= r.d0 + 2:
        sink(r.x(r.d0 + 1), y, r.z1)
        if r.z1 - r.z0 > 4:
            sink(r.x(r.d0 + 1), y, r.z0)
    r.light()


def store(r, kinds=('barrel', 'barrel', 'iron_block')):
    """庫房：沿舷側堆木桶、鐵箱。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        for d in range(max(r.d0 + 1, dm - 1), dm + 1):
            crate(r.x(d), y, z, R.choice((1, 2, 2, 3, 0)), R.choice(kinds))
    r.light()


def office(r):
    """辦公室：沿舷側的書桌與椅子、檔案櫃（書架）、講台。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm < r.d0 + 1:
            continue
        k = (z - r.z0) % 3
        if k == 0:
            top(r.x(dm), y, z)
            if dm - 1 > r.d0:
                chair(r.x(dm - 1), y, z, r.inn)
        elif k == 2:
            P(r.x(dm), y, z, B('bookshelf')); rack(r.x(dm), y + 1, z, r.inn, 1)
    if r.dmax(r.z1) >= r.d0 + 2:
        P(r.x(r.d0 + 1), y, r.z1, face('lectern', 'n'))
    r.light()


def workshop(r):
    """工作間：工作台、車床（切石機）、砂輪、鐵砧、工具櫃。"""
    y = r.y
    kit = [B('smithing_table'), face('stonecutter_block', r.inn), grind('standing', 0), B('crafting_table'),
           face('anvil', 'n'), face('blast_furnace', r.inn), B('barrel', facing_direction=1), B('iron_block')]
    i = 0
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm >= r.d0 + 1 and (z - r.z0) % 2 == 0:
            P(r.x(dm), y, z, kit[i % len(kit)])
            i += 1
    lockers(r.x(r.d0), y, r.z1, 's')
    r.light()


def rec(r):
    """休息室／圖書角：書牆、桌椅、唱機。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm < r.d0 + 1:
            continue
        k = (z - r.z0) % 4
        if k in (0, 1):
            P(r.x(dm), y, z, B('bookshelf')); Q(r.x(dm), y + 1, z, B('bookshelf'))
        elif k == 2:
            chair(r.x(dm), y, z, r.out)
        else:
            if dm - 1 > r.d0:
                top(r.x(dm - 1), y, z)
            chair(r.x(dm), y, z, r.out)
    if r.dmax(r.z0) >= r.d0 + 2:
        P(r.x(r.d0 + 1), y, r.z0, B('jukebox'))
    r.light()


def sickbay(r):
    """醫務室：單層病床、藥品台（釀造台）、洗手槽、隔簾。"""
    y = r.y
    for z in range(r.z0, r.z1 - 3, 3):
        dm = min(r.dmax(z), r.dmax(z + 1))
        if dm >= r.d0 + 1 and bunk(r.x(dm), y, z, 's', tiers=1):
            if dm - 1 > r.d0:
                Q(r.x(dm - 1), y, z + 2, tdoor('iron_trapdoor', 's'))
    dm = r.dmax(r.z1)
    top(r.x(dm), y, r.z1, 'smooth_quartz')
    Q(r.x(dm), y + 1, r.z1, B('brewing_stand'))
    if dm - 1 > r.d0:
        sink(r.x(dm - 1), y, r.z1)
    top(r.x(r.dmax(r.z1 - 2)), y, r.z1 - 2, 'smooth_quartz')
    r.light()


def magazine(r, axis='x'):
    """彈藥庫：一格一格疊起來的火箭彈（骨塊橫放，圓頭朝走道），前面用鐵柵擋住。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm < r.d0 + 2 or (z - r.z0) % 3 == 2:
            continue
        for d in range(r.d0 + 2, dm + 1):
            for i in range(3):
                if free(r.x(d), y + i, z):
                    A[r.x(d), y + i, z] = B('bone_block', pillar_axis=axis)
        Q(r.x(r.d0 + 1), y, z, B('iron_bars'))
    r.light()


def genset(r):
    """柴油發電機間：機體（高爐當汽缸體）＋發電機（鐵塊）＋排氣管，牆上配電盤，日用油櫃。"""
    y = r.y
    za = r.z0 + 4
    dm = min(r.dmax(z) for z in range(za, min(za + 6, r.z1) + 1))
    d = max(r.d0 + 2, dm - 1)
    x = r.x(d)
    for i, z in enumerate(range(za, min(za + 6, r.z1 - 1) + 1)):
        if i < 4:
            P(x, y, z, face('blast_furnace', r.inn)); Q(x, y + 1, z, B('polished_basalt', pillar_axis='z'))
        else:
            P(x, y, z, B('iron_block')); Q(x, y + 1, z, tdoor('iron_trapdoor', 'n', open=False))
    Q(x, y + 2, za, B('polished_basalt', pillar_axis='y'))    # 排氣管往上
    for z in (r.z1, r.z1 - 1):
        dz = r.dmax(z)
        if dz >= r.d0 + 1:
            rack(r.x(dz), y, z, r.inn)
    tank(r.x(r.d0 + 1), y, r.z1, 2)
    extinguisher(r.x(r.d0 + 1), y, r.z0 + 2)
    r.light()


def cold(r):
    """冷藏庫：浮冰磚襯裡的凍肉架、木桶、吊鉤。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if dm < r.d0 + 1:
            continue
        for d in range(max(r.d0 + 1, dm - 1), dm + 1):
            k = (z + d) % 3
            if k == 0:
                P(r.x(d), y, z, B('packed_ice'))
                if d == dm:
                    Q(r.x(d), y + 1, z, B('packed_ice'))
            elif k == 1:
                crate(r.x(d), y, z, R.choice((1, 2)))
            elif d == dm:
                P(r.x(d), y, z, B('blue_ice'))
        if (z - r.z0) % 3 == 1:
            Q(r.x(r.d0 + 1), y + 2, z, chain('y'))            # 吊鉤
    r.light()


def provisions(r):
    """乾貨庫：麵粉袋（乾草捆）、木桶。"""
    y = r.y
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        for d in range(max(r.d0 + 1, dm - 1), dm + 1):
            k = R.choice(('hay', 'barrel', 'barrel', 'none', 'hay2'))
            if k == 'hay':
                P(r.x(d), y, z, B('hay_block', pillar_axis='y'))
            elif k == 'hay2':
                if P(r.x(d), y, z, B('hay_block', pillar_axis='x')):
                    Q(r.x(d), y + 1, z, B('hay_block', pillar_axis='z'))
            elif k == 'barrel':
                crate(r.x(d), y, z, R.choice((1, 2, 3)))
    r.light()


TEMPLATES = {'berth': berth, 'cabin': cabin, 'heads': heads, 'store': store, 'office': office, 'workshop': workshop,
             'rec': rec, 'sickbay': sickbay, 'magazine': magazine, 'officer': lambda r: cabin(r, 'officer'),
             'genset': genset, 'cold': cold, 'provisions': provisions}


def side_rooms(F, s, z0, z1, spec, d0=WO + 1, wall0=False):
    """把 z0..z1 的舷側空間依 spec 切成幾間。spec＝[(種類, 長度), …]；每間之間立一道橫隔牆，門開在通道牆上。"""
    z = z0
    out = 'e' if s > 0 else 'w'
    if wall0:
        cross_wall(F, s, z0 - 1, d0)
    for i, (kind, n) in enumerate(spec):
        a, b = z, min(z + n - 1, z1)
        if i == len(spec) - 1:
            b = z1
        if b < z1:
            cross_wall(F, s, b + 1, d0)
        cabin_door(CX + s * (d0 - 1), F, a + 1, OPP[out])
        TEMPLATES[kind](Side(F, s, a, b, d0))
        z = b + 2
        if z > z1:
            break


# ------------------------------------------------------------------ 中央艙室（|d|≤2）
def centre_room(F, z0, z1, kind, door_s=1):
    """中央設備區的一間：寬 5（x CX−2…CX+2），前後各一道隔牆，門開在通道內側牆上（預設右舷）。"""
    y = F + 1
    for z in (z0 - 1, z1 + 1):
        for d in range(0, WI):
            for s in ((1, -1) if d else (1,)):
                fill_wall(CX + s * d, F, z)
    cabin_door(CX + door_s * WI, F, z0 + 1, 'e' if door_s > 0 else 'w')
    far = -door_s                                             # 遠離門的那一側
    xf, xn = CX + 2 * far, CX + 2 * door_s
    wf = 'e' if far > 0 else 'w'                              # 遠側牆的方向
    wn = OPP[wf]
    if kind == 'office':
        for z in range(z0, z1 + 1, 3):
            top(xf, y, z); chair(xf - far, y, z, OPP[wf])
            if z + 1 <= z1:
                P(xf, y, z + 1, B('bookshelf')); rack(xf, y + 1, z + 1, wn, 1)
        P(CX, y, z1, face('lectern', 'n'))
    elif kind == 'dc':                                        # 損管站：損害管制圖桌、紅色器材櫃、水帶、滅火器
        P(CX, y, (z0 + z1) // 2, B('cartography_table'))
        for z in range(z0, z1 + 1):
            if (z - z0) % 2 == 0:
                Q(xf, y + 1, z, tdoor('crimson_trapdoor', wf))
                extinguisher(xf, y, z)
            else:
                Q(xf, y + 1, z, grind('side', 1 if far < 0 else 3))
        if z1 - z0 >= 2:
            crate(xn, y, z1, 2)
    elif kind == 'heads':
        for z in range(z0, z1 + 1):
            if (z - z0) % 2 == 0:
                P(xf, y, z, stair('smooth_quartz', wf))
            else:
                Q(xf, y, z, tdoor('iron_trapdoor', 'n')); Q(xf, y + 1, z, tdoor('iron_trapdoor', 'n'))
        for z in range(z0 + 3, z1 + 1, 2):
            sink(xn, y, z)
    elif kind == 'laundry':
        for z in range(z0, z1 + 1):
            k = (z - z0) % 3
            P(xf, y, z, (B('cauldron', cauldron_liquid='water', fill_level=6), B('barrel', facing_direction=1), B('white_wool'))[k])
            if k == 2:
                Q(xf, y + 1, z, B('white_wool'))
        P(xn, y, z1, B('loom', direction=0))
    elif kind == 'store':
        for z in range(z0, z1 + 1):
            crate(xf, y, z, R.choice((1, 2, 3)), R.choice(('barrel', 'barrel', 'iron_block')))
            if z > z0 + 2:
                crate(xn, y, z, R.choice((0, 1, 2)))
    elif kind == 'workshop':
        kit = [B('smithing_table'), face('stonecutter_block', wn), grind('standing', 1), B('crafting_table'), face('anvil', 'n'),
               face('blast_furnace', wn), B('iron_block')]
        for i, z in enumerate(range(z0, z1 + 1)):
            if i % 2 == 0:
                P(xf, y, z, kit[(i // 2) % len(kit)])
        lockers(xn, y, z1, wn)
    elif kind == 'machinery':                                 # 飛彈裝填間：吊運軌、備彈、絞車
        for z in range(z0, z1 + 1):
            P(xf, y, z, B('quartz_pillar', pillar_axis='z'))
            Q(CX, y + 2, z, chain('z'))
        P(CX, y, z0, grind('standing', 1))
        P(xn, y, z1, B('iron_block'))
    elif kind == 'shop':                                      # 福利社
        for z in range(z0, z1 + 1):
            rack(xf, y, z, wn, 2)
        top(CX, y, z0 + 3); top(CX, y, z0 + 4)
        crate(xn, y, z0 + 4, 2)
    elif kind == 'switch':                                    # 配電室
        for z in range(z0, z1 + 1):
            rack(xf, y, z, wn, 2)
            if z - z0 >= 2:
                if P(xn, y, z, B('redstone_lamp')):
                    Q(xn, y + 1, z, B('target'))
    hang(CX, F, (z0 + z1) // 2)
    if z1 - z0 > 8:
        hang(CX, F, z0 + 1)


# ------------------------------------------------------------------ 通道
def passage_fittings(F, z0, z1, skip=(), pipes=True):
    """左右通道：吊燈、滅火器與消防箱、頭頂沿外側牆走的銅管。"""
    y = F + 1
    for z in range(z0, z1 + 1):
        if z in hull.BULK or z in skip:
            continue
        for s in (1, -1):
            x4, x5 = CX + 4 * s, CX + 5 * s
            if not free(x4, y, z) or A[x4, F, z] <= 0:
                continue
            if z % 6 == 3:
                hang(x4, F, z)
            if pipes and free(x5, F + 3, z) and A[x5, F + 4, z] > 0 and A[CX + 6 * s, F + 3, z] > 0:
                A[x5, F + 3, z] = rod(PIPE, 's')
            if z % 16 == 9 and name_of(A[CX + 6 * s, y, z]) == 'white_concrete' and free(x5, y, z):
                extinguisher(x5, y, z)
                Q(x5, y + 1, z, tdoor('crimson_trapdoor', 'e' if s > 0 else 'w'))


# ================================================================== 第二甲板
def deck2():
    F = DK2
    y = F + 1
    # C2 帆纜庫
    for z in range(22, 33):
        d = hw(F, z)
        for s in (1, -1):
            if d >= 1 and z % 2 == 0:
                crate(CX + s * d, y, z, R.choice((1, 2)))
    for z in (24, 27, 30):
        P(CX + (1 if z % 2 else -1), y, z, grind('standing', 0))    # 纜繩捲盤
    ladder_way(CX - 1, 33, DK3, DK2, 's')
    hang(CX, F, 27)
    P(CX + 1, y, 25, lantern(False)); P(CX - 1, y, 29, lantern(False))     # 艏舷弧下天花板高，改放立燈
    # C3 揚彈筒四周：待用彈架與長凳
    for s in (1, -1):
        for z in (45, 46, 47, 48):
            d = hw(F, z)
            if d >= 4:
                for i in range(2):
                    Q(CX + s * d, y + i, z, B('bone_block', pillar_axis='x'))
        chair(CX + 2 * s, y, 48, 's')
        extinguisher(CX + 3 * s, y, 36)
    hang(CX, F, 46); hang(CX + 3, F, 37); hang(CX - 3, F, 37)
    # C4 轉鼓庫兩側：置物櫃、滅火器
    for s in (1, -1):
        for z in range(52, 65, 2):
            d = hw(F, z)
            if d >= 6:
                lockers(CX + s * d, y, z, 'e' if s > 0 else 'w')
        extinguisher(CX + 2 * s, y, 52)
        hang(CX + 5 * s, F, 53); hang(CX + 5 * s, F, 63)
    # C5 士兵住艙＋盥洗
    for s in (1, -1):
        side_rooms(F, s, 67, 83, [('berth', 8), ('berth', 8)])
    centre_room(F, 70, 75, 'heads', 1)
    centre_room(F, 77, 83, 'heads', -1)
    # C6 醫務室、行政辦公室、庫房
    side_rooms(F, -1, 85, 99, [('sickbay', 15)])
    side_rooms(F, +1, 85, 99, [('office', 7), ('store', 7)])
    centre_room(F, 98, 99, 'dc', 1)
    # C7 士兵餐廳與廚房（整個艙間打通）
    mess_hall(F)
    # C8 住艙（煙道兩側）
    for s in (1, -1):
        side_rooms(F, s, 119, 135, [('berth', 8), ('berth', 8)])
    # C9 士官艙、休息室、盥洗
    side_rooms(F, -1, 137, 151, [('cabin', 4), ('cabin', 4), ('cabin', 5)])
    side_rooms(F, +1, 137, 151, [('rec', 15)])
    centre_room(F, 140, 151, 'heads', 1)
    # C10 住艙、洗衣間
    for s in (1, -1):
        side_rooms(F, s, 153, 167, [('berth', 7), ('berth', 7)])
    centre_room(F, 156, 167, 'laundry', -1)
    # C11 航空工作間、庫房、損管
    side_rooms(F, -1, 169, 185, [('workshop', 8), ('store', 8)])
    side_rooms(F, +1, 169, 185, [('store', 8), ('office', 8)])
    centre_room(F, 183, 185, 'dc', 1)
    # C12 反潛火箭彈藥庫（發射器正下方）、魚雷工作間
    for s in (1, -1):
        side_rooms(F, s, 187, 203, [('magazine', 17)])
    centre_room(F, 190, 203, 'workshop', 1)
    passage_fittings(F, 51, 203, skip=range(101, 118))


def mess_hall(F):
    """士兵餐廳：前端中央是廚房（爐灶、水槽、配膳檯），後面是一排排長桌長凳。"""
    y = F + 1
    z0, z1 = 101, 117
    for z in range(z0, z0 + 7):                               # 廚房：中央 |d|≤3、z 101–107
        wall_x(WI, F, z, z)
    for d in range(0, WI):
        for s in ((1, -1) if d else (1,)):
            x = CX + s * d
            A[x, y, z0 + 6] = slab('smooth_quartz', top=True)   # 配膳口的檯面
            A[x, y + 2, z0 + 6] = W()
    cabin_door(CX + WI, F, z0 + 1, 'e')
    line = (face('smoker', 'e'), face('furnace', 'e'), face('smoker', 'e'), B('cauldron', cauldron_liquid='water', fill_level=6), B('barrel', facing_direction=1))
    for z in range(z0, z0 + 5):
        P(CX - 2, y, z, line[z - z0])
        if z - z0 < 3:
            Q(CX - 2, y + 2, z, tdoor('iron_trapdoor', 'n', open=False, top=True))   # 抽油煙罩
    for z in (z0 + 1, z0 + 3):
        top(CX, y, z, 'smooth_quartz')
    crate(CX + 2, y, z0 + 4, 2); crate(CX + 2, y, z0 + 5, 1)
    hang(CX, F, z0 + 2)
    for s in (1, -1):                                         # 廚房兩側的四人桌
        for z in (z0 + 2, z0 + 5):
            for d in (7, 8, 9):
                top(CX + s * d, y, z)
                chair(CX + s * d, y, z + 1, 's'); chair(CX + s * d, y, z - 1, 'n')
    for z in (z0 + 9, z0 + 13):                               # 後半：橫向長桌，桌與桌之間留走道
        for d in range(0, 10):
            if d in (4, 5):
                continue                                      # 通道留空
            for s in ((1, -1) if d else (1,)):
                top(CX + s * d, y, z)
                chair(CX + s * d, y, z + 1, 's')
                chair(CX + s * d, y, z - 1, 'n')
    for z in (z0 + 3, z0 + 10, z0 + 14):
        for d in (0, 8):
            for s in ((1, -1) if d else (1,)):
                hang(CX + s * d, F, z)
    for s in (1, -1):
        hang(CX + 4 * s, F, 105); hang(CX + 4 * s, F, 111)
        extinguisher(CX + 6 * s, y, 108)


# ================================================================== 第三甲板
def deck3():
    F = DK3
    y = F + 1
    # C2 錨鏈艙：一堆堆錨鏈
    for z in range(23, 33):
        d = hw(F, z)
        for s in (1, -1):
            for dd in range(1, d + 1):
                if R.random() < 0.55 and not (s < 0 and z >= 31):
                    for i in range(R.choice((1, 1, 2))):
                        Q(CX + s * dd, y + i, z, chain(R.choice('yyxz')))
    hang(CX, F, 28)
    # C3 砲彈搬運間（揚彈筒在中間）
    for z in range(43, 50):
        d = hw(F, z)
        for s in (1, -1):
            if d >= 3:
                for i in range(2):
                    Q(CX + s * d, y + i, z, B('quartz_pillar', pillar_axis='x'))      # 藥筒
                if z % 2:
                    P(CX + s * (d - 1), y, z, candle('white', 4))                     # 待裝的砲彈
    for s in (1, -1):
        extinguisher(CX + 2 * s, y, 36)
        hang(CX + 2 * s, F, 36)
    hang(CX, F, 46)
    # C4 聲納控制室（左舷）＋士官長舖位（右舷）
    for z in range(53, 64, 2):
        d = hw(F, z)
        if d >= 4:
            console(CX - d, y, z, 'w', ('black_stained_glass', 'verdant_froglight')[(z // 2) % 2])
            chair(CX - d + 1, y, z, 'e')
    for z in (52, 55, 58):
        d = min(hw(F, z), hw(F, z + 1))
        bunk(CX + d, y, z, 's')
    for z in (61, 62):
        lockers(CX + hw(F, z), y, z, 'e')
    ladder_way(CX + 2, 65, DK4, DK3, 's')
    hang(CX, F, 54); hang(CX, F, 61)
    # C5 大通舖
    for z in (68, 70, 72, 74, 77, 79, 81):
        d = hw(F, z)
        for s in (1, -1):
            out = 'e' if s > 0 else 'w'
            bunk(CX + s * 2, y, z, out)
            bunk(CX + s * 5, y, z, out)
            if d >= 9:
                bunk(CX + s * 8, y, z, out)
    for s in (1, -1):
        for dd in (2, 3, 5, 6):
            lockers(CX + s * dd, y, 67, 'n')
        top(CX + s * 3, y, 76); chair(CX + s * 2, y, 76, 'w' if s > 0 else 'e')
        hang(CX + s * 4, F, 71); hang(CX + s * 4, F, 79)
    ladder_way(CX + 2, 83, DK4, DK3, 's')
    hang(CX, F, 75); hang(CX, F, 68); hang(CX, F, 82)
    # C6 梯塔四周：左舷損管中心、右舷電工器材；往機艙的門在兩舷最外側
    r = Side(F, -1, 86, 97, d0=4)
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        k = (z - r.z0) % 4
        if k == 0:
            P(r.x(dm), y, z, B('cartography_table'))
        elif k == 1:
            top(r.x(dm), y, z); chair(r.x(dm - 1), y, z, 'e')
        elif k == 2:
            Q(r.x(dm), y + 1, z, tdoor('crimson_trapdoor', 'w')); extinguisher(r.x(dm), y, z)
    r = Side(F, +1, 86, 97, d0=4)
    for z in range(r.z0, r.z1 + 1):
        dm = r.dmax(z)
        if (z - r.z0) % 3 != 2:
            rack(r.x(dm), y, z, 'w')
        else:
            crate(r.x(dm), y, z, 2, 'iron_block')
    for s in (1, -1):
        hang(CX + 6 * s, F, 87); hang(CX + 6 * s, F, 96)
    P(CX, y, 96, face('lectern', 'n'))                        # 輪機日誌
    hang(CX, F, 97)
    # C11 柴油發電機間（兩舷）、配電室
    for s in (1, -1):
        side_rooms(F, s, 169, 185, [('genset', 17)])
    centre_room(F, 182, 185, 'switch', 1)
    # C12 糧食庫：冷藏、乾貨
    side_rooms(F, -1, 187, 203, [('cold', 8), ('provisions', 8)])
    side_rooms(F, +1, 187, 203, [('provisions', 8), ('store', 8)])
    centre_room(F, 190, 199, 'store', -1)
    ladder_way(CX, 203, DK4, DK3, 's')
    passage_fittings(F, 169, 203)
    # C13 後轉鼓庫：備彈架、裝填絞車
    for z in range(206, 221):
        d = hw(F, z)
        for s in (1, -1):
            if d >= 8 and z % 5 != 0:
                for i in range(2):
                    Q(CX + s * d, y + i, z, B('quartz_pillar', pillar_axis='z'))
    for s in (1, -1):
        P(CX + 7 * s, y, 206, grind('standing', 1))
        extinguisher(CX + 3 * s, y, 206)
        hang(CX + 6 * s, F, 208); hang(CX + 6 * s, F, 219)
    ladder_way(CX + 3, 221, DK4, DK3, 's')
    hang(CX, F, 207); hang(CX, F, 220)
    # C14 舵機艙：舵桿、舵柄、左右油壓缸、油泵、應急操舵輪
    for yy in (y, y + 1, y + 2):
        A[CX, yy, 230] = B('polished_basalt', pillar_axis='y')
    for z in (227, 228, 229):
        P(CX, y, z, B('polished_basalt', pillar_axis='z'))
    for s in (1, -1):
        P(CX + s, y, 227, B('polished_basalt', pillar_axis='x'))
        P(CX + 2 * s, y, 227, B('piston', facing_direction=FD['w' if s > 0 else 'e']))
        P(CX + 3 * s, y, 227, B('iron_block'))
        pump(CX + 5 * s, y, 232)
        tank(CX + 6 * s, y, 225, 2)
        lockers(CX + 7 * s, y, 223, 'n')
        hang(CX + 4 * s, F, 226)
    P(CX, y, 224, grind('standing', 1))
    P(CX + 1, y, 224, face('lectern', 's'))
    hang(CX, F, 233)
    for s in (1, -1):
        hang(CX + 8 * s, F, 232)


# ================================================================== 第四甲板
def deck4():
    F = DK4
    y = F + 1
    # C3 主砲彈藥庫：兩側彈架（直梯從揚彈筒下來）
    for z in range(36, 50):
        d = hw(F, z)
        for s in (1, -1):
            if d >= 2:
                for i in range(3):
                    Q(CX + s * d, y + i, z, B('bone_block', pillar_axis='x'))
            if d >= 3 and z % 2 == 0:
                P(CX + s * (d - 1), y, z, candle('white', 4))
    hang(CX, F, 45); hang(CX + 1, F, 37)
    extinguisher(CX + 1, y, 49)
    # C4 聲納機房
    for z in range(52, 65):
        d = hw(F, z)
        for s in (1, -1):
            if d >= 3 and not (s > 0 and z >= 63):
                rack(CX + s * d, y, z, 'w' if s > 0 else 'e', 2)
    for yy in (y, y + 1, y + 2):
        A[CX, yy, 57] = B('polished_basalt', pillar_axis='y')    # 聲納圍阱
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        Q(CX + dx, y, 57 + dz, B('iron_bars'))
    console(CX, y, 61, 'n', 'verdant_froglight')
    hang(CX, F, 54); hang(CX, F, 63)
    # C5 庫房
    for z in range(68, 83):
        d = hw(F, z)
        for s in (1, -1):
            for dd in (d, d - 1):
                if dd >= 3 and not (s > 0 and z >= 81 and dd <= 3):
                    crate(CX + s * dd, y, z, R.choice((0, 1, 2, 2, 3)), R.choice(('barrel', 'barrel', 'iron_block')))
        if z % 4 == 0:
            crate(CX - 1, y, z, R.choice((1, 2)))
    hang(CX, F, 70); hang(CX, F, 78)
    # C6 陀螺儀室（前）、內部通訊配電（梯塔後面的門廳）
    if P(CX - 5, y, 86, B('lodestone')):
        Q(CX - 5, y + 1, 86, B('iron_bars'))
        for dx in (-1, 1):
            Q(CX - 5 + dx, y, 86, B('iron_bars'))
    for x in range(CX + 3, CX + 8):
        rack(x, y, 85, 's')
    for z in range(94, 100):
        d = hw(F, z)
        for s in (1, -1):
            if z % 2 == 0:
                rack(CX + s * d, y, z, 'w' if s > 0 else 'e')
    for s in (1, -1):
        hang(CX + 5 * s, F, 90); hang(CX + 5 * s, F, 86)
    hang(CX, F, 96)
    # C11 輔機艙：穩定鰭與燃油泵
    for s in (1, -1):
        for z in (170, 172):
            pump(CX + 7 * s, y, z)
        for z in (180, 182, 184):
            tank(CX + hw(F, z) * s, y, z, 2)
        hang(CX + 5 * s, F, 171); hang(CX + 5 * s, F, 182)
    P(CX, y, 183, B('smithing_table')); P(CX + 1, y, 183, B('crafting_table'))
    hang(CX, F, 181)
    # C12 備品庫（牆上掛著備用俥葉）
    for z in range(188, 203):
        d = hw(F, z)
        for s in (1, -1):
            for dd in (d, d - 1):
                crate(CX + s * dd, y, z, R.choice((0, 1, 2, 2)), R.choice(('barrel', 'iron_block', 'barrel')))
    for dx in (-3, -2, 2, 3):
        Q(CX + dx, y + 1, 187, tdoor('waxed_copper_trapdoor', 'n'))
    hang(CX, F, 190); hang(CX, F, 199)
    # C13 轉鼓庫下層
    for s in (1, -1):
        for z in range(206, 221, 2):
            d = hw(F, z)
            if d >= 8:
                crate(CX + s * d, y, z, R.choice((1, 2)), 'iron_block')
        hang(CX + 6 * s, F, 208); hang(CX + 6 * s, F, 219)
    hang(CX, F, 220)
    for s in (1, -1):                                         # 驗證找到的暗角
        for d, z in ((5, 81), (7, 98), (9, 176), (6, 190), (6, 196), (6, 202)):
            hang(CX + d * s, F, z)


def build():
    deck2()
    deck3()
    deck4()
    import rooms_upper
    rooms_upper.build()
