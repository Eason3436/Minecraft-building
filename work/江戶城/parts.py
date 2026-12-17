"""城郭構件：牆身（白漆喰／下見板）、窗、樓板、樓梯、鯱、燈。"""
from core import *
from roof import Roof, eave_band

PLASTER = [('calcite', 4), ('smooth_quartz', 3), ('white_concrete', 2), ('quartz_block', 0.6)]
BOARD = [('dark_oak_planks', 5), ('spruce_planks', 2.2), ('stripped_dark_oak_log', 0.8)]
BOARD_LIGHT = [('spruce_planks', 4), ('dark_oak_planks', 2), ('stripped_spruce_log', 1)]


def plaster(x, y, z):
    return B(pick(PLASTER, x, y, z, 11))


def board(x, y, z, pool=BOARD):
    b = pick(pool, x, y, z, 12)
    if b.startswith('stripped'):
        return log(b, 'y')
    return B(b)


def sides(x0, z0, x1, z1):
    """牆面四邊：(side, 沿牆座標串, 固定座標)。side 是外法線。"""
    return [('s', [(x, z1) for x in range(x0, x1 + 1)]), ('n', [(x, z0) for x in range(x1, x0 - 1, -1)]),
            ('e', [(x1, z) for z in range(z1, z0 - 1, -1)]), ('w', [(x0, z) for z in range(z0, z1 + 1)])]


def body(x0, z0, x1, z1, y0, y1, *, white_top=2, lower='board', post=4, win_rows=None, win_pitch=4, win_w=2,
         win_off=2, win='spruce_trapdoor', post_mat='stripped_dark_oak_log', band=None, door=None, fill_in=False):
    """立一圈牆：y0..y1。上 white_top 行白漆喰，下面 lower（'board' 下見板／'plaster'）。
    post：柱距（0＝只有角柱）。win_rows：窗所在的行 (ya, yb)；窗寬 win_w、距 win_pitch，從 win_off 起算。
    band：(y, mat) 一道橫向長押（木條）。door：[(x,z)…] 這些位置留門洞（y0..y0+1）。"""
    corners = {(x0, z0), (x0, z1), (x1, z0), (x1, z1)}
    for side, cells in sides(x0, z0, x1, z1):
        n = len(cells)
        for i, (x, z) in enumerate(cells):
            for y in range(y0, y1 + 1):
                if (x, z) in corners:
                    put(x, y, z, log('dark_oak_log', 'y'))
                    continue
                is_post = post and (i % post == 0) and 0 < i < n - 1
                top = y > y1 - white_top
                if top:
                    b = plaster(x, y, z)
                elif is_post:
                    b = log(post_mat, 'y')
                elif lower == 'board':
                    b = board(x, y, z)
                else:
                    b = plaster(x, y, z)
                if band and y == band[0] and not top:
                    b = log(band[1], 'x' if side in 'ns' else 'z')
                put(x, y, z, b)
            if win_rows and not (x, z) in corners and 0 < i < n - 1:
                j = (i - win_off) % win_pitch
                if 0 <= i - win_off and j < win_w and i <= n - 1 - win_off and not (post and i % post == 0):
                    for y in range(win_rows[0], win_rows[1] + 1):
                        if win == 'iron_bars':
                            put(x, y, z, B('iron_bars'))
                        elif win == 'framed':                          # 白框＋鐵格子：窗台與楣用白色上下半磚
                            put(x, y, z, B('iron_bars'))
                            dx, dz = VEC[side]
                            put(x + dx, win_rows[0] - 1, z + dz, slab('smooth_quartz', top=True), keep=True)
                        else:
                            put(x, y, z, tdoor(win, OPP[side], open=True))     # 板子貼在室內側 → 外面看是凹進去的格子
                    wd = VAR.get('win_deco', 'none')
                    dx, dz = VEC[side]
                    if wd in ('hood', 'hood_sill'):        # 突上戶：窗上方往外撐開的木板（平放在上半格）
                        put(x + dx, win_rows[1] + 1, z + dz, tdoor('dark_oak_trapdoor', side, open=False, top=True), keep=True)
                    if wd == 'hood_sill':                  # 窗台：深色上半磚
                        put(x + dx, win_rows[0] - 1, z + dz, slab('dark_oak', top=True), keep=True)
                    if wd == 'sill_white':                 # 窗台：白色上半磚
                        put(x + dx, win_rows[0] - 1, z + dz, slab('smooth_quartz', top=True), keep=True)
    if door:
        for (x, z) in door:
            for y in range(y0, y0 + 2):
                put(x, y, z, AIR)


def floor(x0, z0, x1, z1, y, inner='spruce_planks', edge='dark_oak_planks'):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            e = x in (x0, x1) or z in (z0, z1)
            put(x, y, z, B(edge if e else pick([(inner, 6), ('stripped_spruce_log', 0)], x, z)))


def interior_pillars(x0, z0, x1, z1, y0, y1, pitch=4, skip=()):
    for x in range(x0 + pitch, x1, pitch):
        for z in range(z0 + pitch, z1, pitch):
            if any(a <= x <= c and b <= z <= d for a, b, c, d in skip):
                continue
            for y in range(y0, y1 + 1):
                put(x, y, z, log('stripped_dark_oak_log', 'y'))


def stair_run(x, z, y, d, n, width=2, side='r', mat='spruce', clear=4):
    """直跑樓梯：從 (x,y,z) 往 d 方向上升 n 階；寬度往 d 的右手邊（side='r'）或左手邊展開。
    會把每一階頭上 clear 格挖空（含上層樓板開口）。回傳最上一階的下一格（落腳處）。"""
    dx, dz = VEC[d]
    sd = RIGHT[d] if side == 'r' else LEFT[d]
    sx, sz = VEC[sd]
    for i in range(n):
        for w in range(width):
            cx, cz = x + dx * i + sx * w, z + dz * i + sz * w
            put(cx, y + i, cz, stair(mat, d))
            for h in range(1, clear + 1):
                put(cx, y + i + h, cz, AIR)
            if y + i - 1 >= 0 and get(cx, y + i - 1, cz) == 0 and i > 0:
                put(cx, y + i - 1, cz, slab(mat, top=True))
    return x + dx * n, z + dz * n


def shachi(x, y, z, inward, gold=False):
    """鯱：放在屋脊端，inward＝朝屋脊中心的方向。身體一格、上翹的尾巴一格。"""
    if gold:
        put(x, y, z, B('gold_block'))
        put(x, y + 1, z, stair('waxed_cut_copper_stairs', OPP[inward]) if False else B('raw_gold_block'))
        put(x, y + 2, z, B('waxed_lightning_rod', facing_direction=1))
    else:
        put(x, y, z, B('waxed_oxidized_copper'))
        put(x, y + 1, z, stair('waxed_oxidized_cut_copper_stairs', OPP[inward]))
        put(x, y + 2, z, B('waxed_oxidized_lightning_rod', facing_direction=1))


def hang_lantern(x, y, z, chain=1):
    """從天花板 y+chain+1 往下：鏈＋吊燈籠。"""
    for i in range(chain):
        put(x, y + 1 + i, z, B('iron_chain', pillar_axis='y'))
    put(x, y, z, lantern(True))


def stone_lantern(x, y, z):
    """石燈籠（地面 y 站立）：基座、竿、火袋（燈籠藏在石牆裡）、笠、寶珠。"""
    put(x, y, z, B('polished_andesite'))
    put(x, y + 1, z, B('stone_brick_wall'))
    put(x, y + 2, z, lantern())
    put(x, y + 3, z, slab('stone_brick'))
    put(x, y + 3, z, B('andesite_slab', **{'minecraft:vertical_half': 'bottom'}))


def pine(x, y, z, h=9, seed=0, lean='e'):
    """日本黑松：彎曲樹幹、層層水平的葉盤（雲片），不是正方形。"""
    r = __import__('random').Random(seed)
    cx, cz = x, z
    lx, lz = VEC[lean]
    trunk = []
    for i in range(h):
        if i in (3, 6) and r.random() < 0.8:
            cx += lx
            cz += lz
        trunk.append((cx, y + i, cz))
        put(cx, y + i, cz, log('dark_oak_log' if i < h - 2 else 'spruce_log', 'y'))
    leaves = B('spruce_leaves', persistent_bit=True)
    leaves2 = B('dark_oak_leaves', persistent_bit=True)
    pads = [(h - 1, 3.2), (h - 3, 2.6), (h - 5, 2.2)]
    for k, (ly, rad) in enumerate(pads):
        tx, ty, tz = trunk[min(ly, h - 1)]
        ox, oz = r.choice([(2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1)]) if k else (0, 0)
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                if dx * dx + dz * dz <= rad * rad - r.random() * 1.5:
                    put(tx + ox + dx, ty + 1, tz + oz + dz, leaves if r.random() < 0.7 else leaves2, keep=True)
                    if dx * dx + dz * dz <= (rad - 1.4) ** 2:
                        put(tx + ox + dx, ty + 2, tz + oz + dz, leaves, keep=True)
        if k:
            # 枝：從幹橫伸到葉盤
            for t in range(1, 3):
                put(tx + (ox * t) // 2, ty, tz + (oz * t) // 2, log('dark_oak_log', 'x' if ox else 'z'), keep=True)


def ishiotoshi(x0, z0, x1, z1, yb, yt, w=3, corners='nesw'):
    """石落：牆角外凸一格的小出窗，包住轉角各 w 格；底部倒樓梯托架（往下開的投石口），上面白壁。
    corners：要做的角（'n'＝西北 'e'＝東北 's'＝東南 'w'＝西南）。只在全空的地方蓋。"""
    spec = {'n': (x0, z0, -1, -1), 'e': (x1, z0, 1, -1), 's': (x1, z1, 1, 1), 'w': (x0, z1, -1, 1)}
    for key in corners:
        cx, cz, sx, sz = spec[key]
        cells = [(cx + sx, cz + sz, None)]
        cells += [(cx + sx, cz - sz * k, 'x') for k in range(w)]          # 東西面外側
        cells += [(cx - sx * k, cz + sz, 'z') for k in range(w)]          # 南北面外側
        if any(get(x, y, z) != 0 for x, z, _ in cells for y in range(yb, yt + 1)):
            continue
        for x, z, ax in cells:
            out = ('e' if sx > 0 else 'w') if ax == 'x' else ('s' if sz > 0 else 'n')
            for y in range(yb + 1, yt + 1):
                if ax is None:
                    put(x, y, z, log('dark_oak_log', 'y'))
                elif y == yt:
                    put(x, y, z, B('quartz_bricks'))
                else:
                    put(x, y, z, plaster(x, y, z))
            if ax is None:
                put(x, yb, z, B('dark_oak_planks'))
            else:
                put(x, yb, z, stair('dark_oak', OPP[out], ud=True))       # 托架：倒樓梯，斜面朝外下方
        # 側面小窗（鐵砲狹間）
        x, z, ax = cells[2]
        put(x, yb + 2, z, B('iron_bars'))
        x, z, ax = cells[w + 2]
        put(x, yb + 2, z, B('iron_bars'))
