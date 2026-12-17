"""庭園：池泉（太鼓橋、中島雪見燈籠、護岸石、菖蒲）、枯山水（白砂耙紋＋石組）、竹林、稻荷社（朱鳥居）、飛石。"""
import math

from core import *
from parts import stone_lantern
from roof import Roof, COPPER

Y1 = GS + 1


def clear_above(x, z, h=3):
    for y in range(Y1, Y1 + h):
        n = name_of(get(x, y, z))
        if 'leaves' not in n and 'log' not in n:
            put(x, y, z, AIR)


# ------------------------------------------------------------ 池泉
PC = (45, 61)


def in_pond(x, z):
    dx, dz = (x - PC[0]) / 6.2, (z - PC[1]) / 8.2
    wob = 0.12 * math.sin(x * 0.9 + z * 0.4) + 0.1 * math.cos(z * 0.7)
    return dx * dx + dz * dz < 1 + wob


ISLAND = (48, 65)


def pond():
    cells = [(x, z) for x in range(36, 56) for z in range(50, 74) if in_pond(x, z)]
    S = set(cells)
    for (x, z) in cells:
        isl = (x - ISLAND[0]) ** 2 + (z - ISLAND[1]) ** 2 <= 2
        clear_above(x, z, 4)
        if isl:
            put(x, GS, z, B('grass_block'))
            continue
        edge = any((x + dx, z + dz) not in S for dx, dz in VEC.values())
        deep = 1 if edge else 2
        for y in range(GS - deep, GS + 1):
            put(x, y, z, B('water'))
        put(x, GS - deep - 1, z, B(pick([('mud', 3), ('clay', 2), ('gravel', 2)], x, z, 31)))
        if not edge and hrand(x, z, 32) < 0.10:
            put(x, GS + 1, z, B('waterlily'))
        elif not edge and hrand(x, z, 33) < 0.12:
            put(x, GS - deep, z, B('seagrass'))
            M.secondary[x, GS - deep, z] = B('water')
    # 護岸石：池邊一圈的陸地格，隨機放大小石（1～2 格高）與水邊花
    for x in range(34, 58):
        for z in range(48, 76):
            if (x, z) in S or not any((x + dx, z + dz) in S for dx, dz in VEC.values()):
                continue
            if get(x, Y1, z) != 0 and 'leaves' not in name_of(get(x, Y1, z)):
                put(x, Y1, z, AIR)
            r = hrand(x, z, 34)
            if r < 0.30:
                put(x, GS, z, B(pick([('andesite', 3), ('stone', 2), ('tuff', 2), ('mossy_cobblestone', 1)], x, z, 35)))
                if r < 0.12:
                    put(x, Y1, z, B(pick([('andesite', 3), ('tuff', 2), ('mossy_cobblestone', 2)], x, z, 36)))
                    if hrand(x, z, 37) < 0.5:
                        put(x, Y1 + 1, z, B('moss_carpet'))
            elif r < 0.55:
                put(x, Y1, z, B(pick([('blue_orchid', 3), ('allium', 2), ('fern', 2), ('lily_of_the_valley', 1)], x, z, 38)))
    # 中島：雪見燈籠（矮、寬笠）＋小松
    ix, iz = ISLAND
    put(ix, Y1, iz, B('polished_andesite'))
    put(ix, Y1 + 1, iz, lantern())
    for dx, dz in VEC.values():
        put(ix + dx, Y1 + 1, iz + dz, slab('andesite', top=True))
    put(ix, Y1 + 2, iz, slab('andesite'))
    for (x, z) in ((ix - 1, iz - 1), (ix + 1, iz + 1)):
        put(x, Y1, z, B('moss_carpet'))
    taiko_bridge()


def taiko_bridge():
    """太鼓橋：沿 x 橫跨池的腰，朱色（紅樹林木）拱橋，兩側欄杆。"""
    z0 = 58
    xa, xb = 37, 53
    n = xb - xa
    for i in range(n + 1):
        x = xa + i
        h2 = int(round(5 * math.sin(math.pi * i / n)))
        y = Y1 + h2 // 2 - (0 if h2 % 2 else 1) if h2 else GS
        up = 'e' if i < n / 2 else 'w'
        for z in (z0, z0 + 1):
            clear_above(x, z, 5)
            if h2 == 0:
                put(x, GS, z, B('mangrove_planks'))
            elif h2 % 2:
                put(x, Y1 + h2 // 2, z, stair('mangrove', up))
            else:
                put(x, Y1 + h2 // 2 - 1, z, slab('mangrove', top=True))
        top = Y1 + h2 // 2 + (1 if h2 % 2 else 0)
        for z in (z0 - 1, z0 + 2):
            clear_above(x, z, 5)
            base = top - 1 if h2 else GS
            put(x, base, z, B('mangrove_planks') if h2 else B('mangrove_planks'))
            put(x, base + 1, z, B('mangrove_fence'))
            if i in (0, n):
                put(x, base + 2, z, B('mangrove_fence'))
                put(x, base + 3, z, B('waxed_copper_lantern') if False else lantern())
        # 橋腳
        if i in (2, n - 2, n // 2 - 3, n // 2 + 3):
            for z in (z0 - 1, z0 + 2):
                for y in range(GS - 2, top - 1):
                    put(x, y, z, log('mangrove_log', 'y'))


# ------------------------------------------------------------ 枯山水
KS = (47, 116, 60, 127)


def karesansui():
    x0, z0, x1, z1 = KS
    groups = [(51, 120, 3), (57, 124, 2), (55, 118, 1)]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            clear_above(x, z, 3)
            if x in (x0, x1) or z in (z0, z1):
                put(x, GS, z, B('polished_deepslate'))
                continue
            d = min(math.hypot(x - gx, (z - gz)) - r for gx, gz, r in groups)
            if d < 3.5:
                ring = int(round(d)) % 2
            else:
                ring = (z - z0) % 2                                      # 直線耙紋
            put(x, GS, z, B('white_concrete_powder' if ring else 'light_gray_concrete_powder'))
    # 石組：三尊石（中央高、兩側低）
    for gx, gz, r in groups:
        put(gx, GS, gz, B('stone'))
        for k in range(r + 1):
            put(gx, Y1 + k, gz, B(pick([('andesite', 2), ('tuff', 2), ('stone', 1)], gx, k, 41)))
        put(gx, Y1 + r + 1, gz, B('moss_carpet'))
        for dx, dz in VEC.values():
            if r >= 2:
                put(gx + dx, Y1, gz + dz, B(pick([('tuff', 2), ('mossy_cobblestone', 1), ('andesite', 2)], gx + dx, gz + dz, 42)))
                if hrand(gx + dx, gz + dz, 43) < 0.5:
                    put(gx + dx, Y1 + 1, gz + dz, B('moss_carpet'))
    # 低矮的竹垣（北、東兩邊）
    for x in range(x0, x1 + 1):
        if x not in (49, 50):
            put(x, Y1, z0 - 1, B('bamboo_fence'), keep=True)
    put(x0 - 1, Y1, z0 - 1, B('bamboo_fence'), keep=True)


# ------------------------------------------------------------ 竹林（御殿西側、土塀內）
def bamboo_grove():
    for x in range(32, 35):
        for z in range(78, 101):
            if hrand(x, z, 51) > 0.55 or get(x, Y1, z) != 0 and 'grass' not in name_of(get(x, Y1, z)) and 'fern' not in name_of(get(x, Y1, z)) and 'bush' not in name_of(get(x, Y1, z)):
                continue
            if name_of(get(x, GS, z)) not in ('grass_block', 'moss_block', 'podzol'):
                continue
            put(x, Y1, z, AIR)
            put(x, GS, z, B('podzol'))
            h = 7 + int(hrand(x, z, 52) * 5)
            thick = 'thick' if hrand(x, z, 53) < 0.6 else 'thin'
            for k in range(h):
                leaf = 'large_leaves' if k >= h - 2 else ('small_leaves' if k == h - 3 else 'no_leaves')
                put(x, Y1 + k, z, B('bamboo', bamboo_stalk_thickness=thick, bamboo_leaf_size=leaf, age_bit=False))
    for x in range(32, 37):
        for z in range(77, 102):
            if get(x, Y1, z) == 0 and name_of(get(x, GS, z)) in ('grass_block', 'podzol') and hrand(x, z, 54) < 0.3:
                put(x, Y1, z, B(pick([('fern', 3), ('bamboo_sapling', 1)], x, z, 55)))


# ------------------------------------------------------------ 稻荷社
def shrine():
    tx = 112                      # 鳥居（面向西，參道東西向）
    zc = 86
    # 參道：砂礫＋踏石
    for x in range(108, 125):
        for z in range(zc - 1, zc + 2):
            clear_above(x, z, 6)
            put(x, GS, z, B('gravel' if z != zc or x % 2 else 'smooth_stone'))
    # 鳥居
    for z in (zc - 2, zc + 2):
        put(tx, GS, z, B('stone'))
        for y in range(Y1, Y1 + 5):
            put(tx, y, z, B('red_concrete'))
    for z in range(zc - 3, zc + 4):
        put(tx, Y1 + 3, z, B('red_concrete') if abs(z - zc) <= 2 else slab('mangrove', top=True))   # 貫
    put(tx, Y1 + 4, zc, B('polished_blackstone'))                                                # 額束
    for z in range(zc - 3, zc + 4):
        put(tx, Y1 + 5, z, B('red_concrete'))                                                     # 島木
    for z in range(zc - 4, zc + 5):
        if abs(z - zc) == 4:
            put(tx, Y1 + 6, z, stair('polished_blackstone_brick', 'n' if z < zc else 's'))     # 笠木反り
        else:
            put(tx, Y1 + 6, z, B('polished_blackstone_bricks'))
    # 狐像（左右）與燈籠
    for z in (zc - 2, zc + 2):
        put(118, Y1, z, B('polished_andesite'))
        put(118, Y1 + 1, z, B('calcite'))
        put(118, Y1 + 2, z, stair('smooth_quartz', 'e'))
        put(116, Y1, z + (-1 if z < zc else 1), AIR)
        stone_lantern(115, Y1, z + (-1 if z < zc else 1))
    # 社殿：石台、朱柱、銅板葺切妻（平入，屋脊南北向）
    x0, z0, x1, z1 = 120, zc - 2, 123, zc + 2
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            clear_above(x, z, 8)
            put(x, Y1, z, B('stone_bricks'))
    for z in range(zc - 1, zc + 2):
        put(x0 - 2, Y1, z, stair('stone_brick', 'e'))
    yb = Y1 + 1
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            put(x, yb - 1, z, B('dark_oak_planks') if (x in (x0, x1) or z in (z0, z1)) else B('spruce_planks'))
            edge = x in (x0, x1) or z in (z0, z1)
            corner = x in (x0, x1) and z in (z0, z1)
            for y in range(yb, yb + 4):
                if corner or (x == x0 and z in (z0, z1)):
                    put(x, y, z, B('red_concrete'))
                elif edge and x != x0:
                    put(x, y, z, B('spruce_planks') if y < yb + 3 else B('smooth_quartz'))
            if x == x0 and not corner:
                put(x, yb + 3, z, log('dark_oak_log', 'z'))
    put(x0, yb + 2, zc, B('bell', attachment='hanging', direction=1))                 # 鈴
    put(x0, yb, zc, B('chest', **{'minecraft:cardinal_direction': 'west'}))           # 賽錢箱
    put(x1 - 1, yb, zc, B('gold_block'))                                                # 御神體（鏡）
    put(x1 - 1, yb + 1, zc, B('white_candle', candles=1, lit=True))
    rf = Roof(x0 - 2, z0 - 1, x1 + 1, z1 + 1, yb + 4, wall=(x0, z0, x1, z1), flat=2, tag=81).gable('z')
    rf.build(fill='spruce_planks', tile=[(COPPER, 1)], copper=COPPER)
    # 千木：屋脊兩端交叉的木條
    top = yb + 4 + int(rf.h.max()) // 2
    for z in (z0 - 1, z1 + 1):
        put((x0 + x1) // 2, top + 1, z, B('dark_oak_fence'))
        put((x0 + x1) // 2 - 1, top + 1, z, B('dark_oak_fence'))


def stepping_stones():
    """飛石：大廣間北緣 → 池邊；書院南 → 枯山水。"""
    for i, z in enumerate(range(72, 85)):
        x = 50 + (1 if i % 2 else 0)
        if get(x, Y1, z) not in (0,) and 'leaves' not in name_of(get(x, Y1, z)):
            put(x, Y1, z, AIR)
        if name_of(get(x, GS, z)) in ('grass_block', 'moss_block', 'coarse_dirt', 'gravel'):
            put(x, GS, z, B('smooth_stone' if i % 3 else 'polished_andesite'))
    for i, z in enumerate(range(114, 116)):
        put(49, GS, z, B('smooth_stone'))


def build():
    pond()
    karesansui()
    bamboo_grove()
    shrine()
    stepping_stones()
