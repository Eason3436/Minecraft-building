"""船殼：參數化線型 → 外殼、主甲板、內部甲板與水密艙壁；details() 加上舷號、舷窗、錨穴、舭龍骨、俥葉與舵。

線型由四條曲線決定：艏柱傾斜 zstem(y)、甲板俯視半寬、水線俯視半寬、折角線高度。
水線以上的外飄用倒置樓梯修順；水線以下的船殼只用整塊（避免含水方塊漏水）。
長艏樓船型：z<=BREAK 是艏樓甲板（艦舯 y=21），z>BREAK 降一層成為後甲板（y=17）。
"""
from core import *

FLOORS = (17, 13, 9, 5)                                      # 船殼內各層甲板方塊 y
BULK = (20, 34, 50, 66, 84, 100, 118, 136, 152, 168, 186, 204, 222)   # 水密艙壁 z
BULWARK_END = 13                                             # 艦艏舷牆做到這個 z
BREAK = 204                                                  # 艏樓甲板到此為止，之後是低一層的後甲板
RED_TOP = 13                                                 # 紅色船底漆塗到這個 y（水線上露出兩格）


# ---------------------------------------------------------------- 線型
def sheer(z):
    return 6.0 * ((56 - z) / 54.0) ** 2 if z < 56 else 0.0


def deck_top0(z):
    """不含艉段落差的甲板頂面連續高度（艦舯 22.0）。"""
    return 22.0 + sheer(z)


def deck_top(z):
    return 18.0 if z > BREAK else deck_top0(z)


def _lvl(e):
    e = round(e * 2) / 2
    return int(math.floor(e + 1e-9)) - 1, (e - math.floor(e + 1e-9)) >= 0.5


def deck_lvl(z):
    """(最上面整塊甲板的 y, 其上是否再加一片半磚)。"""
    return _lvl(deck_top(z))


def walk_y(z):
    """站在主甲板上時腳所在那一格的 y（半磚段回傳半磚那格）。"""
    return deck_lvl(z)[0] + 1


def knuckle(z):
    """折角線那一列的 y：甲板下兩格，全長連續（不跟著艉段落差掉下去）。"""
    return _lvl(deck_top0(z))[0] - 2


def zstem(yc):
    top = deck_top0(ZB)
    if yc >= 12:
        return ZB + 13.0 * (max(top - yc, 0.0) / (top - 12.0)) ** 0.92
    return 15.0 + 6.5 * ((12 - yc) / 10.0) ** 1.6


def keel(z):
    return 2.0 if z <= 165 else 2.0 + 8.5 * ((z - 165) / 71.0) ** 1.6


def taper(z):
    return 1.0 - 0.12 * ((z - 190) / 46.0) ** 2 if z > 190 else 1.0


def plan(z, z0, length, power, bmax):
    t = clamp((z - z0) / length)
    return bmax * (1 - (1 - t) ** power) * taper(z)


def section(z):
    t = clamp((z - 25) / 65.0)
    c, n = 0.72 * t, lerp(1.0, 0.45, t)
    if z > 195:
        c = lerp(0.72, 0.9, clamp((z - 195) / 30.0))
    return c, n


def hb(z, yc):
    """高度 yc 處的半寬（以「最外一格離中線的格數」為單位，可為小數）；船外回傳 -1。"""
    zs = zstem(yc)
    if z < zs - 0.5 or z > ZS:
        return -1.0
    k = keel(z)
    if yc < k:
        return -1.0
    kn = knuckle(z) + 1.0
    bdeck = plan(z, zs, 93.0, 2.2, 13.0)
    if z >= ZS - 1:                                           # 艦尾板轉角倒角
        bdeck -= 1.0 if z == ZS else 0.5
    if yc >= kn:
        return bdeck
    bk = bdeck - min(1.0, 0.3 * bdeck)
    w = min(plan(z, zs, 105.0, 1.6, 12.0), bk)
    if yc >= 12:
        s = (yc - 12.0) / (kn - 12.0)
        return w + (bk - w) * s ** 1.4
    q = (yc - k) / (12.0 - k)
    c, n = section(z)
    return w * (c + (1 - c) * q ** n)


# ---------------------------------------------------------------- 體積
FULL = np.zeros((X, Y, Z), bool)        # 船殼體積（整格）
PART = np.zeros((X, Y, Z), np.int8)     # 1 倒樓梯（外飄）、2 上半磚、3 甲板半磚、4 艏柱倒樓梯
EDGE = {}                               # z -> 甲板邊緣（最外一格離中線格數）


def _volume():
    FULL[:] = False
    PART[:] = 0
    EDGE.clear()
    for z in range(ZB, ZS + 1):
        full, has_slab = deck_lvl(z)
        for y in range(0, full + 1):
            if y <= WL:
                h = hb(z, y + 0.5)
                if h >= 0:
                    n = int(math.floor(h + 0.25))
                    FULL[CX - n:CX + n + 1, y, z] = True
                continue
            lo, hi = hb(z, y + 0.25), hb(z, y + 0.75)
            if hi < 0:
                continue
            if lo < 0:                                       # 艏柱前傾：上半有、下半沒有
                PART[CX, y, z] = 4
                continue
            n = int(math.floor(lo + 0.25))
            FULL[CX - n:CX + n + 1, y, z] = True
            m = int(math.floor(hi + 0.25))
            if m > n:
                d = n + 1
                kind = 1 if lo >= d - 0.75 else 2
                PART[CX + d, y, z] = PART[CX - d, y, z] = kind
        n = int(np.nonzero(FULL[CX:, full, z])[0].max()) if FULL[CX:, full, z].any() else 0
        EDGE[z] = n
        if has_slab:
            PART[CX - n:CX + n + 1, full + 1, z] = 3
    # 聲納罩
    for x in range(CX - 4, CX + 5):
        for y in range(0, 7):
            for z in range(12, 34):
                if ((x - CX) / 3.3) ** 2 + ((y + 0.5 - 2.9) / 3.3) ** 2 + ((z - 23.0) / 9.6) ** 2 <= 1.0:
                    FULL[x, y, z] = True


def edge(z):
    """主甲板邊緣那一格離中線的格數。"""
    return EDGE[min(max(z, ZB), ZS)]


def half_at(z, y):
    """(z, y) 這一列船殼整格的最外一格離中線格數；沒有則 -1。"""
    col = np.nonzero(FULL[CX:, y, z])[0]
    return int(col.max()) if len(col) else -1


def hull_col(y):
    return 'red_concrete' if y <= RED_TOP else 'white_concrete'


# ---------------------------------------------------------------- 外殼與甲板
def build_hull():
    _volume()
    white, red = B('white_concrete'), B('red_concrete')
    deck = B('gray_concrete')
    F = FULL
    nb = np.zeros_like(F)                                     # 六鄰都在體積內的格子＝內部
    nb[1:-1, 1:-1, 1:-1] = (F[2:, 1:-1, 1:-1] & F[:-2, 1:-1, 1:-1] & F[1:-1, 2:, 1:-1] & F[1:-1, :-2, 1:-1]
                            & F[1:-1, 1:-1, 2:] & F[1:-1, 1:-1, :-2])
    shell = F & ~nb
    for y in range(Y):
        A[:, y, :][shell[:, y, :]] = red if y <= RED_TOP else white
    # 內部先全部留空（之後 interior 再佈置）；內部甲板與艙壁
    inner = F & nb
    floor = B('smooth_stone')
    for y in FLOORS:
        A[:, y, :][inner[:, y, :]] = floor
    for z in BULK:
        A[:, :, z][inner[:, :, z]] = white
    # 外飄修順
    for x, y, z in np.argwhere(PART > 0):
        k = PART[x, y, z]
        out = 'e' if x > CX else 'w'
        col = hull_col(y)
        if k == 1:
            A[x, y, z] = stair(col, OPP[out], ud=True)
        elif k == 2:
            A[x, y, z] = slab(col, top=True)
        elif k == 4:
            A[x, y, z] = stair(col, 's', ud=True)
    # 折角線：上段比下段多出的那一格下面墊倒樓梯
    for z in range(ZB + 3, ZS):
        k = knuckle(z)
        if k + 1 > deck_lvl(z)[0]:
            continue                                          # 後甲板比折角線低，沒有上段
        n = half_at(z, k + 1)
        if n > 0 and not F[CX + n, k, z] and PART[CX + n, k, z] == 0:
            symd(n, k, z, lambda o: stair(hull_col(k), OPP[o], ud=True))
    # 主甲板：最上層改甲板色，最外一圈留船殼色
    for z in range(ZB, ZS + 1):
        full, has_slab = deck_lvl(z)
        n = EDGE[z]
        prev = EDGE.get(z - 1, -1)
        nxt = EDGE.get(z + 1, -1)
        for d in range(0, n + 1):
            rim = d >= n or d > min(prev, nxt) or z == ZS     # 邊緣一圈（含俯視轉折處）
            if has_slab:                                      # 邊緣那一圈用整塊（欄杆才有地方站），其餘半磚
                sym(d, full + 1, z, white if rim else slab('gray_concrete'))
            sym(d, full, z, white if rim else deck)
    # 艦艏舷牆
    for z in range(ZB, BULWARK_END + 4):
        full, has_slab = deck_lvl(z)
        n = EDGE[z]
        prev = EDGE.get(z - 1, -1)
        for d in range(max(prev, 0) if z > ZB else 0, n + 1):
            if z <= BULWARK_END:
                sym(d, full + 1, z, white)
                if has_slab:
                    sym(d, full + 2, z, slab('white_concrete'))
            elif z == BULWARK_END + 1:
                sym(d, full + 1, z, white if has_slab else stair('white_concrete', 'n'))


# ---------------------------------------------------------------- 船殼外部細節
FONT = {'1': ('.#.', '##.', '.#.', '.#.', '###'),
        '3': ('###', '..#', '.##', '..#', '###'),
        '8': ('###', '#.#', '###', '#.#', '###')}
NUM_Z, NUM_Y = 21, 14            # 舷號最靠艦艏那一格的 z、最下面一列的 y


def paint(side, y, z, col):
    """把 (y,z) 這一列最外層的船殼（連同外面的修順樓梯／半磚）換成 col 色。"""
    n = half_at(z, y)
    if n < 0:
        return
    s = 1 if side == 'e' else -1
    put(CX + s * n, y, z, B(col))
    x = CX + s * (n + 1)
    if inb(x, y, z):
        k = PART[x, y, z]
        if k == 1:
            put(x, y, z, stair(col, OPP[side], ud=True))
        elif k == 2:
            put(x, y, z, slab(col, top=True))


def hull_number(text='138'):
    """兩舷的舷號。右舷從艦艏往後是 8、3、1（從外面看由左讀到右是 138），左舷相反。"""
    style = VAR.get('number', 'A')
    ink, shadow = {'A': ('black_concrete', None), 'B': ('smooth_quartz', 'black_concrete'),
                   'C': ('gray_concrete', None)}[style]
    gap = 2 if shadow else 1
    cols = []                                               # 由讀的方向排的每一行：5 個布林（上到下）
    for i, ch in enumerate(text):
        g = FONT[ch]
        for c in range(3):
            cols.append([g[r][c] == '#' for r in range(5)])
        if i < len(text) - 1:
            cols.extend([[False] * 5] * gap)
    n = len(cols)
    for side in ('e', 'w'):
        ink_cells = set()
        for i, col in enumerate(cols):
            # 右舷：讀的方向＝往艦艏（z 遞減）；左舷：讀的方向＝往艦尾
            z = NUM_Z + (n - 1 - i) if side == 'e' else NUM_Z + i
            for r, on in enumerate(col):
                if on:
                    ink_cells.add((i, r))
                    paint(side, NUM_Y + 4 - r, z, ink)
        if shadow:
            for (i, r) in ink_cells:
                j, q = i + 1, r + 1                           # 陰影：往讀的方向一格、往下一格
                if (j, q) in ink_cells or q > 4 or j >= n + 1:
                    continue
                z = NUM_Z + (n - 1 - j) if side == 'e' else NUM_Z + j
                paint(side, NUM_Y + 4 - q, z, shadow)


def portholes():
    """舷窗：第二甲板（地板 y=17）眼睛高度一排，避開艙壁；夜裡由艙內燈光透出來。"""
    style = VAR.get('porthole', 'glass')
    y = 19
    for z in range(38, BREAK - 2):
        if (z - 38) % 4 or any(abs(z - b) <= 0 for b in BULK):
            continue
        n = half_at(z, y)
        if n < 6 or knuckle(z) < y:
            continue
        if style == 'glass':
            sym(n, y, z, B('black_stained_glass'))
        elif style == 'button':
            symd(n + 1, y, z, lambda o: B('polished_blackstone_button', facing_direction=FD[o]))
    # 後甲板下那一層（第三甲板，地板 y=13）
    for z in range(BREAK + 4, ZS - 6, 4):
        n = half_at(z, 15)
        if n >= 6 and style == 'glass':
            sym(n, 15, z, B('black_stained_glass'))


def anchors():
    """艦艏兩舷的錨穴：黑色凹穴裡收著錨；右舷的錨已放下，錨鏈垂入水中（錨泊狀態，和參考照片同一舷）。"""
    black = B('black_concrete')
    for side in ('e', 'w'):
        s = 1 if side == 'e' else -1
        for z in (9, 10):
            for y in (23, 24):
                n = half_at(z, y)
                if n >= 0:
                    put(CX + s * n, y, z, black)
                    if PART[CX + s * (n + 1), y, z]:
                        put(CX + s * (n + 1), y, z, AIR)
        n = half_at(9, 23)
        x = CX + s * (n + 1)
        if side == 'w':
            # 收著的錨：只露出一小段錨桿（鏈不需要支撐，也不會掉落）
            put(x, 23, 9, chain('y'))
            put(x, 22, 9, chain('y'))
        else:
            for y in range(23, -1, -1):
                if get(x, y, 9) == 0 or y <= WL:
                    wput(x, y, 9, chain('y'))


def bilge_keels():
    red = B('red_concrete')
    for z in range(88, 152):
        n = half_at(z, 4)
        if n > 0:
            sym(n + 1, 4, z, red)


def running_gear():
    """雙軸俥葉、支架與單舵（水下，非整塊的零件都做成含水方塊）。"""
    red = B('red_concrete')
    for s in (1, -1):
        x = CX + 5 * s
        for z in range(200, 224):
            if not FULL[x, 5, z]:
                wput(x, 5, z, rod('waxed_lightning_rod', 's'))
        for y in (6, 7, 8):                                   # 人字架
            if not FULL[x, y, 216]:
                put(x, y, 216, red)
        put(x, 5, 224, B('waxed_copper'))                      # 槳轂
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
            wput(x + dx, 5 + dy, 224, tdoor('waxed_copper_trapdoor', 's'))
        wput(x, 5, 225, rod('waxed_lightning_rod', 's'))             # 槳帽
    for z in range(228, 232):                                  # 舵
        for y in range(3, 10):
            if not FULL[CX, y, z] and not (y == 3 and z in (228, 231)):
                put(CX, y, z, red)


def details():
    hull_number()
    portholes()
    anchors()
    bilge_keels()
    running_gear()


def finish_exterior():
    """水線以下、船殼體積以外且仍是空氣的格子改成 -1（保留原有海水）。在所有外部構件完成後呼叫。"""
    out = (A[:, :WL + 1, :] == 0) & ~FULL[:, :WL + 1, :]
    A[:, :WL + 1, :][out] = -1
    return int(out.sum())


def check_watertight():
    """洪泛：從船外水下的空格出發，經六鄰的空格／-1／含水方塊能否走到船殼內部。回傳漏水的格數。"""
    from collections import deque
    sub = A[:, :WL + 1, :]
    open_ = (sub <= 0) | (W2[:, :WL + 1, :] > 0)
    seen = np.zeros_like(open_)
    dq = deque()
    for x, y, z in np.argwhere((sub == -1) | (W2[:, :WL + 1, :] > 0)):
        seen[x, y, z] = True
        dq.append((x, y, z))
    leak = 0
    while dq:
        x, y, z = dq.popleft()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            a, b, c = x + dx, y + dy, z + dz
            if 0 <= a < X and 0 <= b <= WL and 0 <= c < Z and open_[a, b, c] and not seen[a, b, c]:
                seen[a, b, c] = True
                if sub[a, b, c] == 0:
                    leak += 1
                dq.append((a, b, c))
    return leak
