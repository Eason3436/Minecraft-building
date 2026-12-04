"""附魔台神殿：把附魔台方塊放大成開放式神殿。建築局部座標 (u,v)=0..26，正面朝南（+v）。"""
from core import *

SX, SY, SZ = 49, 52, 49
OX, OZ = 11, 11
C = 13
TOWERS = {'nw': (3, 3), 'ne': (23, 3), 'sw': (3, 23), 'se': (23, 23)}
# 四邊的局部座標系：a＝從外面正對該面時由左到右，b＝由最外線往內的深度
SIDES = {
    's': (lambda a, b: (a, 26 - b), 's', 'e'),
    'e': (lambda a, b: (26 - b, 26 - a), 'e', 'n'),
    'n': (lambda a, b: (26 - a, b), 'n', 'w'),
    'w': (lambda a, b: (b, a), 'w', 's'),
}
DRAPE_A0 = {'s': 11, 'e': 15, 'n': 11, 'w': 15}      # 垂幔左緣（南北置中、東西偏右）


def soffit(a):
    d = min(a - 7, 19 - a)
    return 10 + d if d < 5 else 15


def build():
    W = World((SX, SY, SZ), seed=1205)
    W.ox, W.oz = OX, OZ
    rng = W.rng
    NZ = noise3((SX, SY, SZ), 3.0, 11)
    NZ2 = noise3((SX, SY, SZ), 1.7, 23)
    def nz(u, y, v): return NZ[min(max(u + OX, 0), SX - 1), min(y, SY - 1), min(max(v + OZ, 0), SZ - 1)]
    def nz2(u, y, v): return NZ2[min(max(u + OX, 0), SX - 1), min(y, SY - 1), min(max(v + OZ, 0), SZ - 1)]
    B = W.B
    CD, DB, CDB, DT, CDT = B('cobbled_deepslate'), B('deepslate_bricks'), B('cracked_deepslate_bricks'), B('deepslate_tiles'), B('cracked_deepslate_tiles')
    PD, CH, PBB, PB = B('polished_deepslate'), B('chiseled_deepslate'), B('polished_blackstone_bricks'), B('polished_blackstone')
    OBS, COBS = B('obsidian'), B('crying_obsidian')
    LAP, DIA = B('deepslate_lapis_ore'), B('deepslate_diamond_ore')
    LBG, BG, TG = B('light_blue_stained_glass'), B('blue_stained_glass'), B('tinted_glass')
    SL, DIAB, LAPB = B('sea_lantern'), B('diamond_block'), B('lapis_block')
    RNB, RG, NWB = B('red_nether_brick'), B('red_stained_glass'), B('nether_wart_block')
    RSLAB = W.slab('red_nether_brick_slab')
    BOOK = B('bookshelf')
    beam = W.mix((DB, 6), (CDB, 1), (DT, 2), (PBB, 1))
    tile = W.mix((DT, 7), (CDT, 1), (PBB, 1))
    podium = W.mix((DB, 4), (DT, 3), (CD, 3), (PD, 2), (CDB, 1))

    def tower_block(u, y, v):
        n = nz(u, y, v); m = nz2(u, y, v)
        if y < 9:
            return DB if n > 0.38 else (CDB if m > 0.7 else CD)
        if n > 0.72: return DB
        if m > 0.8: return PD
        return CD

    # ============ 地塊 ============
    blob = set()
    gn = noise3((SX, 1, SZ), 4.0, 5)[:, 0, :]
    for x in range(SX):
        for z in range(SZ):
            dx = (x - (C + OX)) / (SX / 2 - 1.0); dz = (z - (C + OZ)) / (SZ / 2 - 1.0)
            d = (abs(dx) ** 2.6 + abs(dz) ** 2.6) ** (1 / 2.6)
            if d + (gn[x, z] - 0.5) * 0.28 + ((x + z) % 3 == 0) * 0.03 < 0.98:
                blob.add((x - OX, z - OZ))
    NYL = B('warped_nylium')
    for (u, v) in blob: W.put(u, 0, v, NYL)

    # ============ 三階台基 ============
    F0 = rect(0, 0, 26, 26)
    T1 = dilate(F0, 1); T15 = dilate(F0, 2); T2 = dilate(F0, 3); T3 = dilate(F0, 4)
    for c in T3:
        blob.add(c); W.put(c[0], 0, c[1], CD)
    def tier(cells, inner, y, mat):
        for c in cells:
            if c in inner:
                W.put(c[0], y, c[1], mat)
            else:
                d = toward(c, inner)
                r = rng.random()
                if d is None: W.put(c[0], y, c[1], W.slab('deepslate_brick_slab'))
                elif r < 0.10: W.put(c[0], y, c[1], mat)                                   # 厚實的整塊
                else:
                    W.put(c[0], y, c[1], W.stairs(rng.choice(['deepslate_brick_stairs', 'deepslate_tile_stairs', 'cobbled_deepslate_stairs', 'polished_deepslate_stairs']), d))
    tier(T3, T2, 1, podium)
    tier(T2, T15, 2, podium)
    for c in T15: W.put(c[0], 1, c[1], podium)
    tier(T1, F0, 3, podium)
    for c in T1: W.put(c[0], 2, c[1], podium); W.put(c[0], 1, c[1], podium)
    for c in T3 - T2:                                  # 最外階散落黑曜石
        if rng.random() < 0.10: W.put(c[0], 1, c[1], OBS if rng.random() < 0.6 else COBS)

    # 台基外的碎石裙（西南角較寬，像崩落的階梯）
    T5 = dilate(F0, 7)
    for c in T5 - T3:
        u, v = c
        d = max(u - 26, -u, v - 26, -v)                       # 距建築外緣
        bias = 0.22 if (u < 12 and v > 22 and d <= 6) else 0.0
        p = {5: 0.34, 6: 0.12, 7: 0.03}.get(d, 0) + bias
        if rng.random() < p:
            blob.add(c)
            r = rng.random()
            W.put(u, 0, v, CD)
            if r < 0.45: W.put(u, 1, v, W.slab(rng.choice(['cobbled_deepslate_slab', 'deepslate_brick_slab', 'deepslate_tile_slab'])))
            elif r < 0.80: W.put(u, 1, v, rng.choice([CD, DB, DT, B('blackstone')]))
            else: W.put(u, 1, v, OBS if rng.random() < 0.5 else COBS)
            if r > 0.66 and d == 5 and rng.random() < 0.5:
                W.put(u, 1, v, podium); W.put(u, 2, v, W.slab('cobbled_deepslate_slab'))

    # ============ 地板 ============
    for (u, v) in F0:
        n = nz(u, 3, v); m = nz2(u, 3, v)
        W.put(u, 3, v, DT if n > 0.55 else (CD if n < 0.3 else (PD if m > 0.62 else (PB if m < 0.25 else DB))))

    # 地板邊緣的殘垣（靠近四塔處較高）
    for (u, v) in edge(F0):
        dt = min(max(abs(u - cx), abs(v - cz)) for cx, cz in TOWERS.values())
        if dt <= 6 and rng.random() < 0.55:
            W.put(u, 4, v, rng.choice([CD, DB, CDB]) if rng.random() < 0.6 else W.slab('cobbled_deepslate_slab'))
            if dt <= 5 and rng.random() < 0.3 and W.name(u, 4, v) != 'cobbled_deepslate_slab': W.put(u, 5, v, W.slab('deepslate_brick_slab'))

    # ============ 圓塔 ============
    tdisc = {k: disc(cx, cz, R7) for k, (cx, cz) in TOWERS.items()}
    for k, (cx, cz) in TOWERS.items():
        D7 = tdisc[k]; D9 = disc(cx, cz, R9); ring = D9 - D7
        for (u, v) in D7:
            for y in range(1, 21):
                W.put(u, y, v, tower_block(u, y, v))
        for (du, dv) in ((3, 0), (-3, 0), (0, 3), (0, -3)):          # 直條礦點
            for y in range(5, 20):
                if y >= 9 and y % 2 == 1: W.put(cx + du, y, cz + dv, LAP)
                elif y in (5, 7): W.put(cx + du, y, cz + dv, DIA)
        for sx in (-1, 1):                                             # 圓角用牆補成肋
            for sz in (-1, 1):
                for (du, dv) in ((3, 2), (2, 3)):
                    for y in range(4, 19):
                        W.put(cx + sx * du, y, cz + sz * dv, B('cobbled_deepslate_wall'), keep=True)
        for (u, v) in ring:                                            # 塔頂外擴
            d = toward_center((u, v), cx, cz)
            W.put(u, 19, v, W.stairs('cobbled_deepslate_stairs', d, upside=True), keep=True)
            W.put(u, 20, v, CD)
            a, b = max(abs(u - cx), abs(v - cz)), min(abs(u - cx), abs(v - cz))
            if (a == 4 and b in (0, 2)) or (a == 3 and b == 3):
                W.put(u, 21, v, B('cobbled_deepslate_wall') if b == 0 else CD)
        # 水晶燈
        D5 = disc(cx, cz, R5)
        W.put(cx, 20, cz, SL)
        for (u, v) in D5:
            W.put(u, 21, v, LBG); W.put(u, 22, v, LBG)
        for u in range(cx - 1, cx + 2):
            for v in range(cz - 1, cz + 2):
                W.put(u, 23, v, BG)
                W.put(u, 24, v, B('bamboo_planks') if (u == cx or v == cz) else W.slab('bamboo_slab'))
        W.put(cx, 21, cz, DIAB); W.put(cx, 22, cz, SL); W.put(cx, 23, cz, DIAB)
        for d, (du, dv) in DIRS.items():
            W.put(cx + 2 * du, 24, cz + 2 * dv, W.facing('bamboo_fence_gate', d if d in 'ns' else d, in_wall_bit=False, open_bit=False))
            W.put(cx + 2 * du, 23, cz + 2 * dv, BG)
        W.put(cx, 25, cz, W.slab('jungle_slab'))
        W.put(cx, 26, cz, B('bamboo_fence')); W.put(cx, 27, cz, B('bamboo_fence'))
        for y in (28, 29, 30): W.put(cx, y, cz, W.rod('lightning_rod', 'u'))

    # ============ 楣樑與拱腋（四邊） ============
    for s, (T, out, along) in SIDES.items():
        back = OPP[out]; left = OPP[along]
        def P(a, y, b, blk, keep=False):
            u, v = T(a, b); W.put(u, y, v, blk, keep)
        for a in range(7, 20):
            sf = soffit(a)
            for b in (1, 2, 3):
                for y in range(sf, 19):
                    P(a, y, b, beam)
                if sf < 15:                                # 拱腋下緣補倒置樓梯
                    P(a, sf - 1, b, W.stairs('deepslate_brick_stairs', left if a < C else along, upside=True))
            # 飾帶：簷板下的藍光
            P(a, 19, 1, BG); P(a, 19, 2, SL); P(a, 19, 3, DB)
            P(a, 20, 1, PD if a % 3 else DT); P(a, 20, 2, DT); P(a, 20, 3, DT)
            P(a, 20, 0, W.slab('polished_deepslate_slab', top=True))
            if a in (9, 13, 17): P(a, 17, 1, CH)
        for a in (12, 13, 14):                              # 中段齒飾
            P(a, 14, 1, W.stairs('deepslate_tile_stairs', back, upside=True))
        for a in (8, 18):                                   # 兩端托座
            P(a, 17, 0, DT); P(a, 18, 0, PD); P(a, 16, 0, W.stairs('deepslate_tile_stairs', back, upside=True))
        # 塔與楣樑交接處補滿（塔頂高度）
        for a in (5, 6, 20, 21):
            for b in (1, 2, 3):
                for y in (19, 20): P(a, y, b, CD, keep=True)

    # ============ 屋面 ============
    for (u, v) in rect(4, 4, 22, 22):
        W.put(u, 20, v, TG)
    for (u, v) in rect(9, 9, 17, 17) - rect(12, 12, 14, 14):
        W.put(u, 20, v, DT)
    for (u, v) in rect(12, 12, 14, 14):
        W.put(u, 20, v, LBG)

    # ============ 中央內殿 ============
    cella = rect(9, 9, 17, 17); cin = rect(10, 10, 16, 16)
    for (u, v) in cella - cin:
        corner = u in (9, 17) and v in (9, 17)
        for y in range(4, 20):
            W.put(u, y, v, PD if corner else (CH if y == 11 and (u + v) % 2 == 0 else tile))
    for (u, v) in cin:
        for y in range(4, 20): W.put(u, y, v, 0)
        W.put(u, 3, v, PD if (u + v) % 2 else DT)
    for s, (T, out, along) in SIDES.items():                # 四向拱門：a=12..14，b=9
        left = OPP[along]
        for a in (12, 13, 14):
            for y in range(4, 9):
                u, v = T(a, 9); W.put(u, y, v, 0)
        u, v = T(13, 9); W.put(u, 9, v, 0)
        u, v = T(12, 9); W.put(u, 9, v, W.stairs('deepslate_tile_stairs', left, upside=True))
        u, v = T(14, 9); W.put(u, 9, v, W.stairs('deepslate_tile_stairs', along, upside=True))
        u, v = T(13, 8); W.put(u, 11, v, B('soul_lantern', hanging=False)) if False else None
        for a in (11, 15):                                    # 門側壁柱與燈
            u, v = T(a, 8)
            W.put(u, 4, v, B('polished_blackstone_brick_wall')); W.put(u, 5, v, B('polished_blackstone_brick_wall')); W.put(u, 6, v, B('soul_lantern', hanging=False))
    # 附魔台與書櫃環
    W.put(C, 3, C, OBS); W.put(C, 4, C, B('enchanting_table'))
    shelves = [(du, dv) for du in range(-2, 3) for dv in range(-2, 3) if max(abs(du), abs(dv)) == 2 and du != 0 and dv != 0]
    for (du, dv) in shelves:
        W.put(C + du, 4, C + dv, BOOK); W.put(C + du, 5, C + dv, BOOK)
        if abs(du) == 2 and abs(dv) == 2:
            W.put(C + du, 6, C + dv, B('chiseled_bookshelf', books_stored=63, direction=0)); W.put(C + du, 7, C + dv, W.candle('red', 3))
        elif (du + dv) % 2:
            W.put(C + du, 6, C + dv, W.candle('red', 1 + (du + dv) % 3))
    for d, (du, dv) in DIRS.items():                          # 十字紅毯
        for t in (1, 2, 3):
            W.put(C + du * t, 4, C + dv * t, B('red_carpet')) if t >= 2 else None
    for (u, v) in ((10, 10), (16, 10), (10, 16), (16, 16)):   # 內殿四角吊燈
        for y in range(13, 20): W.put(u, y, v, B('iron_chain', pillar_axis='y'))
        W.put(u, 12, v, B('soul_lantern', hanging=True))
    for (u, v) in edge(cin):                                   # 內殿簷線
        if (u, v) in ((10, 10), (16, 10), (10, 16), (16, 16)): continue
        d = toward((u, v), cella - cin)
        if d: W.put(u, 15, v, W.stairs('deepslate_tile_stairs', d, upside=True))

    # ============ 紅布 ============
    RW, RCON = B('red_wool'), B('red_concrete')
    ocu = rect(12, 12, 14, 14)
    def cloth_mat(u, y, v):
        n = nz(u, y, v)
        if (u + 2 * v) % 9 == 0: return NWB                         # 深色皺褶
        if n > 0.70: return RNB
        return RCON if n < 0.30 else RW
    roofc = set()
    for u in range(4, 23):
        for v in range(4, 23):
            r = ((u - C) ** 2 + (v - C) ** 2) ** 0.5
            if r < 5.6 + (nz(u, 30, v) - 0.5) * 3.0: roofc.add((u, v))
    for s, (T, out, along) in SIDES.items():                 # 由中央延伸到四邊的布臂
        a0 = DRAPE_A0[s]
        for i in range(5):
            for b in range(1, 13):
                if i in (0, 4) and b > 2 and nz2(a0 + i, 31, b + ord(s)) > 0.72: continue   # 邊緣不齊
                roofc.add(T(a0 + i, b))
    roofc -= ocu
    for (u, v) in roofc:
        nb = sum(((u + du, v + dv) in roofc) for du, dv in DIRS.values())
        if nb <= 2 and (u, v) not in dilate(ocu, 1): W.put(u, 21, v, RSLAB)
        else: W.put(u, 21, v, cloth_mat(u, 21, v))
    for (u, v) in edge(dilate(ocu, 1)):                       # 天窗周圍翻起的布邊
        d = toward_center((u, v), C, C)
        W.put(u, 21, v, RNB); W.put(u, 22, v, W.stairs('red_nether_brick_stairs', OPP[d]) if d else RSLAB)

    DW = {20: (0, 4), 19: (0, 4), 18: (0, 4), 17: (0, 4), 16: (0, 4), 15: (0, 4), 14: (0, 4), 13: (1, 4), 12: (1, 4), 11: (1, 3), 10: (2, 3), 9: (2, 2)}
    STRIPE = [RW, RW, RCON, RW, RNB]
    for s, (T, out, along) in SIDES.items():
        back = OPP[out]; left = OPP[along]; a0 = DRAPE_A0[s]
        def P(a, y, b, blk, keep=False):
            u, v = T(a, b); W.put(u, y, v, blk, keep)
        for i in range(5):                                     # 翻過簷口
            P(a0 + i, 21, 0, W.stairs('red_nether_brick_stairs', back))
        for y, (i0, i1) in DW.items():                         # 垂幔（最外線 b=0）
            for i in range(i0, i1 + 1):
                m = STRIPE[i]
                if i == 0 and y <= 17: m = RG                  # 左緣半透明的流蘇
                elif m == RW and nz2(a0 + i, y, ord(s)) > 0.70: m = NWB
                P(a0 + i, y, 0, m)
        P(a0 - 1, 15, 0, RG); P(a0 - 1, 14, 0, RG)
        P(a0, 13, 0, W.stairs('red_nether_brick_stairs', along, upside=True))
        P(a0 + 4, 11, 0, W.stairs('red_nether_brick_stairs', left, upside=True))
        P(a0 + 1, 10, 0, W.stairs('red_nether_brick_stairs', along, upside=True))
        P(a0 + 3, 9, 0, W.stairs('red_nether_brick_stairs', left, upside=True))
        P(a0 + 2, 8, 0, B('red_nether_brick_wall'))
        if s == 's':                                           # 南面垂幔尖端下的石墩
            for a in (a0 + 2, a0 + 3):
                for b in (0, 1):
                    for y in range(4, 8): P(a, y, b, tower_block(a, y, 26 - b))
            P(a0 + 3, 7, 0, W.slab('cobbled_deepslate_slab')); P(a0 + 3, 7, 1, W.slab('cobbled_deepslate_slab'))
        else:
            P(a0 + 2, 7, 0, B('nether_brick_fence'))
        # 另一端拱腋下的深紅流蘇
        tas = (8, 9, 10)
        for a, ln in zip(tas, (3, 5, 2)):
            top = soffit(a) - 1
            for j in range(ln):
                P(a, top - j, 2, NWB if j < ln - 1 else RNB)
            P(a, top - ln, 2, B('nether_brick_fence'))

    # ============ 地板裝飾與室內 ============
    for (u, v) in F0 - cella:
        if (u, v) in set().union(*tdisc.values()): continue
        d = ((u - C) ** 2 + (v - 20) ** 2) ** 0.5
        if d < 7.5 and nz2(u, 3, v) > 0.40 + d * 0.035:
            W.put(u, 3, v, RNB)
            if nz(u, 4, v) > 0.5 and W.get(u, 4, v) == 0: W.put(u, 4, v, B('red_carpet'))
    for s, (T, out, along) in SIDES.items():                   # 內殿門外的紅毯走道
        for a in (12, 13, 14):
            for b in range(4, 9):
                u, v = T(a, b)
                if W.get(u, 4, v) == 0 and (a == 13 or b % 2 == 0): W.put(u, 4, v, B('red_carpet'))
    pads = [(8, 23), (17, 24), (23, 16), (24, 9), (18, 2), (9, 3), (2, 10), (3, 17), (12, 20), (20, 13), (6, 13)]
    tall = set().union(*tdisc.values()) | cella
    for (u, v) in pads:
        cells = rect(u - 1, v - 1, u + 1, v + 1)
        if cells & dilate(tall, 1) or not cells <= F0: continue
        if any(W.get(a, 4, b) not in (0, B('red_carpet')) for (a, b) in cells): continue
        for (a, b) in cells: W.put(a, 4, b, B('red_carpet'))
        W.put(u, 4, v, 0); W.put(u, 3, v, B('pearlescent_froglight'))
        W.pads = getattr(W, 'pads', []) + [(u, v)]
    # 內殿東南角外的書櫃堆＋紅蠟燭
    for (u, v, h) in ((18, 18, 3), (19, 18, 2), (18, 19, 2), (19, 19, 1), (20, 18, 1)):
        for y in range(4, 4 + h): W.put(u, y, v, BOOK if (u + y) % 3 else B('chiseled_bookshelf', books_stored=63, direction=2))
        W.put(u, 4 + h, v, W.candle('red', 1 + (u + v) % 3))
    W.put(20, 4, 20, W.facing('lectern', 's')); W.put(21, 4, 19, 0)
    # 其他角落的器具
    W.put(8, 4, 18, W.facing('lectern', 's')); W.put(7, 4, 19, BOOK); W.put(7, 5, 19, W.candle('red', 2))
    W.put(8, 4, 8, W.facing('anvil', 'e')); W.put(7, 4, 7, B('grindstone', attachment='standing', direction=0)); W.put(7, 4, 9, W.facing('chest', 'e'))
    W.put(18, 4, 8, W.facing('chest', 's')); W.put(19, 4, 8, W.facing('chest', 's')); W.put(19, 4, 7, LAPB); W.put(19, 5, 7, W.candle('blue', 2))
    W.put(18, 4, 7, B('brewing_stand')) if False else W.put(18, 4, 7, BOOK)
    W.put(18, 5, 7, W.candle('red', 1))
    # 拱腋下的靈魂燈
    for s, (T, out, along) in SIDES.items():
        for a in ((9, 17) if DRAPE_A0[s] == 11 else ((16,) if False else (11,))):
            u, v = T(a, 2); top = soffit(a) - 2
            if W.get(u, top, v) == 0:
                W.put(u, top, v, B('iron_chain', pillar_axis='y')); W.put(u, top - 1, v, B('soul_lantern', hanging=True))
    # 屋面上的小蠟燭
    for (u, v) in ((5, 21), (21, 5), (22, 20), (4, 6), (20, 22), (6, 20)):
        if W.get(u, 21, v) == 0: W.put(u, 21, v, W.candle('blue' if (u + v) % 2 else 'light_blue', 2))
    # 青金石堆（東南側台基上）
    for (u, y, v) in ((28, 3, 19), (28, 3, 20), (28, 4, 20), (29, 2, 21), (28, 3, 18)):
        W.put(u, y, v, LAPB)

    # ============ 浮空巨書 ============
    Y0 = 26
    hc = [0, 0, 1, 1, 2, 2, 3, 3]
    def H(i, k):
        return hc[abs(i)] + (i + 7) // 5
    def put_half(i, k, lvl, mat_slab):
        """在半格高度 lvl（0＝Y0 的下半）放一片半磚"""
        W.put(C + i, Y0 + lvl // 2, C + k, W.slab(mat_slab, top=bool(lvl % 2)))
    for i in range(-7, 8):
        for k in range(-5, 6):
            h = H(i, k)
            put_half(i, k, h, 'jungle_slab')                                   # 封面
            if abs(i) <= 6 and abs(k) <= 4 and i != 0:
                put_half(i, k, h + 1, 'end_stone_brick_slab')                  # 書口
                if not (abs(i) in (3, 5) and abs(k) <= 3 and (i + k) % 4):     # 字行的凹縫
                    put_half(i, k, h + 2, 'smooth_quartz_slab')
    for i in range(1, 7):                                       # 右頁較厚的一疊
        for k in range(-4, 1):
            put_half(i, k, H(i, k) + 3, 'quartz_slab')
    for i in range(-6, -2):                                     # 左頁的一疊
        for k in range(0, 5):
            put_half(i, k, H(i, k) + 3, 'quartz_slab')
    for i in range(2, 7):                                       # 正在翻的一頁
        for k in range(-4, -1):
            put_half(i, k, H(i, k) + 6, 'smooth_quartz_slab')
    for (i, k) in ((-4, -2), (-2, -3), (2, 3), (4, 2), (-5, 2)):  # 藍色書籤與符文
        W.put(C + i, Y0 + (H(i, k) + 4) // 2 + 1, C + k, B('light_blue_carpet'), keep=True)
    for k in range(-5, 6):                                      # 書脊
        W.put(C, Y0 - 1, C + k, W.slab('jungle_slab', top=True))

    # ============ 浮空藍水晶 ============
    yb = 33
    W.put(C, yb, C, W.rod('lightning_rod', 'd')); W.put(C, yb + 1, C, W.rod('lightning_rod', 'd'))
    W.put(C, yb + 2, C, B('bamboo_fence')); W.put(C, yb + 3, C, B('bamboo_fence'))
    def plate(y, mat):
        for (u, v) in rect(C - 1, C - 1, C + 1, C + 1): W.put(u, y, v, mat)
    for (u, v) in [(C, C)] + [(C + du, C + dv) for du, dv in DIRS.values()]:
        W.put(u, yb + 4, v, W.slab('bamboo_slab', top=True)); W.put(u, yb + 12, v, W.slab('bamboo_slab'))
    plate(yb + 5, LBG); plate(yb + 6, BG)
    for y in (yb + 7, yb + 8, yb + 9):
        for (u, v) in disc(C, C, R5): W.put(u, y, v, LBG)
    plate(yb + 10, BG); plate(yb + 11, LBG)
    W.put(C, yb + 7, C, DIAB); W.put(C, yb + 8, C, SL); W.put(C, yb + 9, C, DIAB)
    W.put(C, yb + 13, C, B('bamboo_fence')); W.put(C, yb + 14, C, B('bamboo_fence'))
    for y in (yb + 15, yb + 16, yb + 17): W.put(C, y, C, W.rod('lightning_rod', 'u'))
    # 漂浮的光條
    LBP, BP, ER = B('light_blue_stained_glass_pane'), B('blue_stained_glass_pane'), W.rod('end_rod', 'u')
    for (du, y, dv, n, kind) in ((-7, 39, -3, 3, LBP), (-7, 37, -3, 1, ER), (3, 48, -3, 2, LBP), (3, 45, -3, 1, ER), (6, 43, 2, 3, BP), (6, 41, 2, 1, ER),
                                 (5, 35, 5, 2, LBP), (5, 33, 5, 1, ER), (8, 36, 1, 2, BP), (8, 34, 1, 1, ER), (-8, 33, 4, 2, LBP), (-3, 35, 6, 1, ER),
                                 (-5, 45, 2, 2, BP), (-5, 43, 2, 1, ER), (2, 40, -7, 2, LBP), (9, 31, -4, 1, ER), (-9, 29, -2, 2, BP)):
        for j in range(n): W.put(C + du, y + j, C + dv, kind)

    # ============ 景觀 ============
    for (u, y, v) in ((-3, 1, 30), (-4, 1, 30), (-3, 2, 30), (30, 1, -3), (31, 1, -4), (-5, 1, -2), (32, 1, 28), (31, 1, 29), (32, 2, 28), (13, 1, -6), (-6, 1, 14)):
        if (u, v) in blob and W.get(u, y, v) == 0: W.put(u, y, v, OBS if (u + y + v) % 3 else COBS)
    for (u, v) in ((-3, 30), (32, 28)):
        if W.get(u, 2, v) == OBS or W.get(u, 2, v) == COBS: W.put(u, 3, v, B('amethyst_cluster', block_face='up'))
    tufts = [(B('nether_sprouts'), 6), (B('warped_roots'), 5), (B('crimson_roots'), 0.3), (B('warped_fungus'), 0.3), (0, 6)]
    for (u, v) in sorted(blob):
        if W.get(u, 0, v) == NYL and W.get(u, 1, v) == 0:
            t = rng.choices([t[0] for t in tufts], [t[1] for t in tufts])[0]
            if t: W.put(u, 1, v, t)

    for x in range(SX):
        for z in range(SZ):
            if (x - OX, z - OZ) not in blob:
                W.void[x, :, z] = W.a[x, :, z] == 0
    W.blob = blob
    return W


CUTS = [('nw', 'nw', None), ('floor', 'se', ('y', 8)), ('roof', 'se', ('y', 24)), ('sec', 'se', ('x', 13))]

if __name__ == '__main__':
    W = build()
    print('connect', W.auto_connect(), 'stairs', W.auto_stairs())
    print(W.stats(skip=('warped_nylium',)))
