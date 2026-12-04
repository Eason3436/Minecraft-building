"""三個方向不同的簷下方案（試片用）。F 是沿牆座標系：a 沿牆、h 高度、o 向外（o=0 是柱列那一排）。"""
from swatch import roles


def clear(M, F, a0, a1):
    air = M.block('air')
    for a in range(a0, a1 + 1):
        for h in (15, 16):
            for o in (1, 2, 3):
                F.put(a, h, o, air)
        if F.get(a, 12, 0) and 'log' not in str(M.palette[F.get(a, 12, 0)]['name']):
            F.put(a, 12, 0, air)


# ------------------------------------------------------------------ A 青綠疊栱（實心雕塑感）
def scheme_a(M, F, cols):
    R = roles(cols)
    a0, a1 = cols[0], cols[-1]
    clear(M, F, a0, a1)
    b = M.block
    lime = lambda d: b('lime_glazed_terracotta', facing_direction=F.facing_direction(d))
    blue = lambda d: b('blue_glazed_terracotta', facing_direction=F.facing_direction(d))
    for a in range(a0, a1 + 1):
        role, bay, i, w = R[a]
        if role != 'C':
            ends = i in (0, w - 1)
            flip = 'right' if i < w / 2 else 'left'
            green_ends = bay % 2 == 0
            # 大額枋：箍頭與枋心青綠互換，左右鏡射
            F.put(a, 14, 0, (lime if (ends == green_ends) else blue)(flip))
            # 小額枋：倒樓梯做出下緣斜面，紅地
            F.put(a, 13, 0, b('mangrove_stairs', upside_down_bit=True, weirdo_direction=F.stairs('in')))
            if not ends:
                F.put(a, 13, 1, b('bamboo_trapdoor', open_bit=True, direction=F.trapdoor('in')))
            # 雀替
            if i == 0:
                F.put(a, 12, 0, b('waxed_oxidized_cut_copper_stairs', upside_down_bit=True, weirdo_direction=F.stairs('left')))
            if i == w - 1:
                F.put(a, 12, 0, b('waxed_oxidized_cut_copper_stairs', upside_down_bit=True, weirdo_direction=F.stairs('right')))
        # 平板枋
        F.put(a, 15, 0, b('dark_prismarine'))
        if role in 'CB':
            green = (a // 2) % 2 == 0
            st = 'green_concrete_stairs' if green else 'blue_concrete_stairs'
            F.put(a, 15, 1, b(st, upside_down_bit=True, weirdo_direction=F.stairs('in')))
            F.put(a, 16, 0, b('waxed_oxidized_chiseled_copper' if green else 'lapis_block'))
            F.put(a, 16, 1, b('green_concrete' if green else 'blue_concrete'))
            F.put(a, 15, 2, b('birch_trapdoor', upside_down_bit=True))
            F.put(a, 16, 2, b(st, upside_down_bit=True, weirdo_direction=F.stairs('in')))
            F.put(a, 16, 3, b('waxed_oxidized_lightning_rod', facing_direction=F.facing_direction('out')))
        else:
            F.put(a, 16, 0, b('red_glazed_terracotta', facing_direction=F.facing_direction('left' if a % 4 == 1 else 'right')))
            F.put(a, 16, 2, b('warped_slab', **{'minecraft:vertical_half': 'top'}))


# ------------------------------------------------------------------ B 金絲透雕（薄片與鏤空）
def scheme_b(M, F, cols):
    R = roles(cols)
    a0, a1 = cols[0], cols[-1]
    clear(M, F, a0, a1)
    b = M.block
    for a in range(a0, a1 + 1):
        role, bay, i, w = R[a]
        if role != 'C':
            ends = i in (0, w - 1)
            F.put(a, 14, 0, b('lapis_block') if ends else b('raw_gold_block'))
            F.put(a, 13, 0, b('warped_planks') if ends else b('lapis_block'))
            F.put(a, 14, 1, b('bamboo_trapdoor' if ends else 'waxed_oxidized_copper_trapdoor', open_bit=True, direction=F.trapdoor('in')))
            F.put(a, 13, 1, b('waxed_oxidized_copper_trapdoor' if ends else 'bamboo_trapdoor', open_bit=True, direction=F.trapdoor('in')))
            if ends:   # 雀替：柱邊垂下的鏤空板
                F.put(a, 12, 0, b('bamboo_trapdoor', open_bit=True, direction=F.trapdoor('in')))
        F.put(a, 15, 0, b('warped_planks'))
        F.put(a, 16, 0, b('mangrove_planks'))
        if role in 'CB':
            side = F.world('right')            # 柵欄門的朝向垂直於門板：門板要沿 o 方向
            for o in (1, 2, 3):
                F.put(a, 16, o, b('bamboo_fence_gate', **{'minecraft:cardinal_direction': side}))
            F.put(a, 15, 1, b('bamboo_fence_gate', **{'minecraft:cardinal_direction': side}))
            F.put(a, 15, 2, b('bamboo_fence'))
        else:
            F.put(a, 16, 1, b('waxed_oxidized_copper_trapdoor', open_bit=True, direction=F.trapdoor('in')))
            F.put(a, 15, 1, b('waxed_oxidized_copper_trapdoor', upside_down_bit=True))
            F.put(a, 16, 3, b('bamboo_trapdoor', upside_down_bit=True))


# ------------------------------------------------------------------ C 內透光（光從細節裡出來）
def scheme_c(M, F, cols):
    R = roles(cols)
    a0, a1 = cols[0], cols[-1]
    clear(M, F, a0, a1)
    b = M.block
    for a in range(a0, a1 + 1):
        role, bay, i, w = R[a]
        if role != 'C':
            ends = i in (0, w - 1)
            if ends:
                F.put(a, 14, 0, b('blue_glazed_terracotta', facing_direction=F.facing_direction('right' if i == 0 else 'left')))
                F.put(a, 13, 0, b('dark_prismarine'))
                F.put(a, 12, 0, b('dark_prismarine_stairs', upside_down_bit=True, weirdo_direction=F.stairs('left' if i == 0 else 'right')))
            else:
                F.put(a, 14, 0, b('ochre_froglight'))
                F.put(a, 13, 0, b('ochre_froglight'))
                F.put(a, 14, 1, b('mangrove_trapdoor', open_bit=True, direction=F.trapdoor('in')))
                F.put(a, 13, 1, b('mangrove_trapdoor', open_bit=True, direction=F.trapdoor('in')))
        F.put(a, 15, 0, b('polished_blackstone'))
        if role in 'CB':
            F.put(a, 16, 0, b('lapis_block'))
            F.put(a, 15, 1, b('dark_prismarine_stairs', upside_down_bit=True, weirdo_direction=F.stairs('in')))
            F.put(a, 16, 1, b('dark_prismarine'))
            F.put(a, 16, 2, b('dark_prismarine_stairs', upside_down_bit=True, weirdo_direction=F.stairs('in')))
            F.put(a, 16, 3, b('polished_blackstone_wall'))
        else:
            F.put(a, 16, 0, b('shroomlight'))
            F.put(a, 16, 1, b('waxed_oxidized_copper_trapdoor', open_bit=True, direction=F.trapdoor('in')))
            F.put(a, 16, 3, b('dark_prismarine_slab', **{'minecraft:vertical_half': 'top'}))


SCHEMES = {'A': scheme_a, 'B': scheme_b, 'C': scheme_c}


# ------------------------------------------------------------------ D 綜合：A 的量體＋B 的疊框額枋＋C 的光
def beam(M, F, a, bay, i, w, glow='shroomlight'):
    """額枋一格：箍頭（鏤空板疊色）／找頭（釉陶鏡射）／枋心（紅框發光寶珠），相鄰兩間青綠互換。"""
    b = M.block
    td = lambda name: b(name, open_bit=True, direction=F.trapdoor('in'))
    ends = i in (0, w - 1)
    centre = i == w // 2
    left_half = i < w / 2
    swap = bay % 2 == 1
    if ends:        # 箍頭：上青地金線、下金地綠格（隔間對調）
        top = ('lapis_block', 'bamboo_trapdoor')
        bot = ('raw_gold_block', 'waxed_oxidized_copper_trapdoor')
        if swap:
            top, bot = bot, top
        F.put(a, 14, 0, b(top[0])); F.put(a, 14, 1, td(top[1]))
        F.put(a, 13, 0, b(bot[0])); F.put(a, 13, 1, td(bot[1]))
    elif centre:    # 枋心：上為紅框寶珠（發光）、下為卷草
        F.put(a, 14, 0, b(glow)); F.put(a, 14, 1, td('mangrove_trapdoor'))
        g = 'blue_glazed_terracotta' if swap else 'lime_glazed_terracotta'
        F.put(a, 13, 0, b(g, facing_direction=F.facing_direction('out')))
    else:           # 找頭（只有明間有）：釉陶以枋心為軸鏡射
        d = 'right' if left_half else 'left'
        g1, g2 = ('lime_glazed_terracotta', 'blue_glazed_terracotta') if not swap else ('blue_glazed_terracotta', 'lime_glazed_terracotta')
        F.put(a, 14, 0, b(g1, facing_direction=F.facing_direction(d)))
        F.put(a, 13, 0, b(g2, facing_direction=F.facing_direction(d)))


def bracket(M, F, a, n, tip=None, plate='bamboo_trapdoor'):
    """一攢斗拱：兩層出跳，上下層青綠互換，n 奇偶決定相鄰兩攢對調。"""
    b = M.block
    G, B = 'waxed_oxidized_cut_copper', 'blue_concrete'
    lo, hi = (G, B) if n % 2 == 0 else (B, G)
    st = lambda c: b(c + '_stairs', upside_down_bit=True, weirdo_direction=F.stairs('in'))
    F.put(a, 15, 1, st(lo))
    F.put(a, 16, 0, b('waxed_oxidized_chiseled_copper' if hi == G else 'lapis_block'))
    F.put(a, 16, 1, b(hi))
    F.put(a, 16, 2, st(hi))
    if plate:
        F.put(a, 15, 2, b(plate, upside_down_bit=True))
    if tip:
        F.put(a, 15, 3, b(tip, facing_direction=F.facing_direction('out')))


def scheme_d(M, F, cols, tip=None, uplight=9):
    R = roles(cols)
    a0, a1 = cols[0], cols[-1]
    clear(M, F, a0, a1)
    b = M.block
    n = 0
    for a in range(a0, a1 + 1):
        role, bay, i, w = R[a]
        if role != 'C':
            beam(M, F, a, bay, i, w)
            if i in (0, w - 1):       # 雀替：綠樓梯＋貼在前面的金格
                F.put(a, 12, 0, b('waxed_oxidized_cut_copper_stairs', upside_down_bit=True, weirdo_direction=F.stairs('left' if i == 0 else 'right')))
                F.put(a, 12, 1, b('bamboo_trapdoor', open_bit=True, direction=F.trapdoor('in')))
        F.put(a, 15, 0, b('dark_prismarine'))
        F.put(a, 16, 3, b('warped_slab', **{'minecraft:vertical_half': 'top'}))
        if role in 'CB':
            bracket(M, F, a, n, tip=tip if role == 'C' else None)
            n += 1
        else:
            F.put(a, 16, 0, b('red_glazed_terracotta', facing_direction=F.facing_direction('left' if i < w / 2 else 'right')))
            F.put(a, 16, 2, b('warped_slab', **{'minecraft:vertical_half': 'top'}))
            if uplight:
                F.put(a, 16, 1, b(f'light_block_{uplight}'))


SCHEMES['D'] = scheme_d
SCHEMES['D2'] = lambda M, F, cols: scheme_d(M, F, cols, tip='end_rod', uplight=0)
