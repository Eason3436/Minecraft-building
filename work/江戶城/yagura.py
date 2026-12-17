"""隅櫓：三重櫓（東南、西北）與二重櫓（西南、東北）。白漆喰、銅綠千鳥破風、鯱。"""
from core import *
from parts import *
from roof import Roof, eave_band


RECTS = []          # [(rects, out_sides, door)]：給 interior 用


def yagura(rect, tiers, out_sides, door, stair_plan, tag=0, gold=False):
    """rect：一層牆範圍。tiers：[(內縮, 牆高)…]（第一層內縮 0）。
    out_sides：朝城外的兩面（千鳥破風放在這兩面）。door：(x,z) 一層門口。
    stair_plan：每一層往上的樓梯 [(x, z, 方向, 寬度方向 'l'/'r')…]。"""
    x0, z0, x1, z1 = rect
    yf = GS                       # 一層樓板＝地面那一格
    rects = []
    for i, (ins, h) in enumerate(tiers):
        a0, c0, a1, c1 = x0 + ins, z0 + ins, x1 - ins, z1 - ins
        rects.append(((a0, c0, a1, c1), yf, yf + h))
        floor(a0 + 1, c0 + 1, a1 - 1, c1 - 1, yf, inner='spruce_planks')
        box(a0 + 1, yf + 1, c0 + 1, a1 - 1, yf + h, c1 - 1, AIR)
        first = i == 0
        body(a0, c0, a1, c1, yf + 1, yf + h, white_top=h, lower='plaster', post=0,
             win_rows=(yf + (3 if first else 4), yf + (4 if first else 5)), win_pitch=4 if first else 3,
             win_w=2 if first else 1, win_off=3 if first else 2, win='spruce_trapdoor',
             door=[door] if first else None)
        # 長押：白壁上的兩道細橫線（用帶紋理的 quartz_bricks／白樺原木做出陰影線）
        for side, cells in sides(a0, c0, a1, c1):
            for (x, z) in cells[1:-1]:
                if get(x, yf + h - 1, z) not in (0,) and name_of(get(x, yf + h - 1, z)) in ('calcite', 'smooth_quartz', 'white_concrete', 'quartz_block'):
                    put(x, yf + h - 1, z, B('quartz_bricks'))
        yf = yf + h + 1
    # 一層四角的石落（出窗）
    (a0, c0, a1, c1), y1, yt1 = rects[0]
    ishiotoshi(a0, c0, a1, c1, y1 + 2, yt1 - 1, w=3)
    # 一層的「腰」：牆腳一圈外凸的白線（倒樓梯）
    for side, cells in sides(a0, c0, a1, c1):
        dx, dz = VEC[side]
        for (x, z) in cells:
            if (x, z) == door:
                continue
            put(x + dx, y1 + 2, z + dz, stair('smooth_quartz', OPP[side], ud=True), keep=True)
    # 屋頂
    for i, ((a0, c0, a1, c1), yb, yt) in enumerate(rects):
        o = (a0 - 3, c0 - 3, a1 + 3, c1 + 3)
        last = i == len(rects) - 1
        if not last:
            hole = rects[i + 1][0]
            rf = Roof(*o, yt + 1, wall=(a0, c0, a1, c1), hole=hole, flat=6, tag=tag * 10 + i).hip()
            for s in out_sides:
                c = (a0 + a1) // 2 if s in 'ns' else (c0 + c1) // 2
                half = (min(a1 - a0, c1 - c0) // 2 - 1) if i == 0 else 3
                rf.chidori(s, c, half, lift=2)
            rf.build()
        else:
            axis = 'x' if (a1 - a0) >= (c1 - c0) else 'z'
            rf = Roof(*o, yt + 1, wall=(a0, c0, a1, c1), flat=3, tag=tag * 10 + i).irimoya(4, axis=axis)
            rf.build()
            ry = yt + 1 + int(rf.h.max()) // 2
            if axis == 'x':
                mz = (c0 + c1) // 2
                shachi(o[0] + 4, ry, mz, 'e', gold)
                shachi(o[2] - 4, ry, mz, 'w', gold)
            else:
                mx = (a0 + a1) // 2
                shachi(mx, ry, o[1] + 4, 's', gold)
                shachi(mx, ry, o[3] - 4, 'n', gold)
        eave_band(a0, c0, a1, c1, yt)
    # 樓梯與燈
    for i, ((a0, c0, a1, c1), yb, yt) in enumerate(rects):
        if i < len(rects) - 1:
            sx, sz, d, sd = stair_plan[i]
            stair_run(sx, sz, yb + 1, d, yt - yb, width=2, side=sd, mat='spruce', clear=3)
        cx, cz = (a0 + a1) // 2, (c0 + c1) // 2
        box(a0 + 1, yt, cz, a1 - 1, yt, cz, log('dark_oak_log', 'x'), keep=True)      # 天花梁
        for lx in range(a0 + 2, a1 - 1, 4):
            if get(lx, yt - 1, cz) == 0 and get(lx, yt, cz) != 0:
                put(lx, yt - 1, cz, lantern(True))
        # 牆邊的武具架（木桶）與箱
        put(a0 + 1, yb + 1, c0 + 1, B('barrel', facing_direction=1), keep=True)
        put(a1 - 1, yb + 1, c1 - 1, B('barrel', facing_direction=1), keep=True)
    RECTS.append((rects, out_sides, door, stair_plan))
    return rects


def build():
    # 三重櫓 東南：17×15，外側是南與東
    yagura(SANJU_SE, [(0, 7), (2, 6), (2, 6)], 'se', door=(113, 120),
           stair_plan=[(116, 118, 'e', 'r'), (118, 120, 'e', 'r')], tag=1)
    # 三重櫓 西北：外側是北與西
    yagura(SANJU_NW, [(0, 7), (2, 6), (2, 6)], 'nw', door=(46, 38),
           stair_plan=[(33, 33, 'e', 'r'), (35, 36, 'e', 'r')], tag=2)
    # 二重櫓 西南
    yagura(NIJU_SW, [(0, 7), (2, 6)], 'sw', door=(44, 121),
           stair_plan=[(33, 121, 'e', 'r')], tag=3)
    # 二重櫓 東北
    yagura(NIJU_NE, [(0, 7), (2, 6)], 'ne', door=(115, 35),
           stair_plan=[(118, 34, 'e', 'r')], tag=4)
