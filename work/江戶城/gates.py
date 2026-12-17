"""高麗門（南牆中央）與櫓門（枡形東側）。"""
from core import *
from land import stone_at
from parts import *
from roof import Roof, eave_band

KZ = Z - 1 - (TOPR + 1)          # 南牆土塀線 z=128
KX0, KX1 = 76, 84                # 高麗門門洞


def post(x, y0, y1, z, mat='stripped_spruce_log'):
    box(x, y0, z, x, y1, z, log(mat, 'y'))


def leaf(x, z0, z1, y0, y1):
    """一扇敞開的門扉（貼著側邊收起來）：木框、木板、中段一排格子。"""
    for z in range(z0, z1 + 1):
        for y in range(y0, y1 + 1):
            edge = z in (z0, z1) or y in (y0, y1)
            if edge:
                b = log('stripped_spruce_log', 'y' if z in (z0, z1) else 'z')
            elif y in (y0 + 1, y1 - 1):
                b = B('polished_blackstone' if z % 2 else 'chiseled_polished_blackstone')    # 黑鐵飾金具帶＋鋲
            elif y == y0 + 2 or y == y1 - 2:
                b = log('stripped_spruce_log', 'z')
            else:
                b = B('spruce_planks')
            put(x, y, z, b)


def koraimon():
    y0 = GS + 1
    # 門洞清空（土塀已讓開）、地面鋪石
    box(KX0 - 3, y0, KZ - 4, KX1 + 3, y0 + 9, KZ + 1, AIR)
    for x in range(KX0, KX1 + 1):
        for z in range(KZ - 4, KZ + 2):
            put(x, GS, z, B(pick([('stone_bricks', 3), ('polished_andesite', 2), ('andesite', 1)], x, z)))
    # 本柱：2×2 粗柱，柱腳石
    for px in ((KX0 - 2, KX0 - 1), (KX1 + 1, KX1 + 2)):
        for x in px:
            for z in (KZ - 1, KZ):
                put(x, y0, z, B('polished_andesite'))
                post(x, y0 + 1, y0 + 7, z)
    # 冠木（兩層）與上面的小屋頂（切妻，屋脊東西向）
    box(KX0 - 3, y0 + 7, KZ - 1, KX1 + 3, y0 + 7, KZ, log('stripped_spruce_log', 'x'))
    box(KX0 - 2, y0 + 8, KZ - 1, KX1 + 2, y0 + 8, KZ, log('dark_oak_log', 'x'))
    rf = Roof(KX0 - 5, KZ - 4, KX1 + 5, KZ + 3, y0 + 9, wall=(KX0 - 3, KZ - 1, KX1 + 3, KZ), flat=2, tag=31).gable('x')
    rf.build(fill='spruce_planks')
    for x in range(KX0 - 5, KX1 + 6):
        put(x, y0 + 8, KZ - 2, slab('smooth_quartz', top=True), keep=True)
        put(x, y0 + 8, KZ + 1, slab('smooth_quartz', top=True), keep=True)
    # 控柱（內側）＋ 連接的橫木、門扉收在兩側
    for x in (KX0 - 2, KX1 + 2):
        put(x, y0, KZ - 5, B('polished_andesite'))
        post(x, y0 + 1, y0 + 5, KZ - 5)
        box(x, y0 + 5, KZ - 4, x, y0 + 5, KZ - 2, log('stripped_spruce_log', 'z'))
        # 控柱上的小屋頂
        for z in range(KZ - 6, KZ - 1):
            put(x - 1, y0 + 6, z, stair('deepslate_tile', 'e'))
            put(x, y0 + 6, z, B('deepslate_tiles'))
            put(x + 1, y0 + 6, z, stair('deepslate_tile', 'w'))
            put(x, y0 + 7, z, slab('deepslate_tile'))
    leaf(KX0, KZ - 5, KZ - 2, y0, y0 + 5)
    leaf(KX1, KZ - 5, KZ - 2, y0, y0 + 5)
    # 門外的高麗門前兩側低石垣與土塀收頭
    for x in (KX0 - 4, KX1 + 4):
        box(x, y0, KZ - 1, x, y0 + 4, KZ, B(pick([('stone_bricks', 2), ('andesite', 1)], x, 0)))


# ------------------------------------------------------------------ 櫓門
YX0, YX1 = 94, 101               # 櫓門進深（東西）
YZ0, YZ1 = 102, 127              # 櫓門長（南北）
GZ0, GZ1 = 111, 119              # 門洞
YFL = GS + 7                     # 二樓樓板 y=21


def yaguramon():
    y0 = GS + 1
    # 兩側石垣：y15..21，外面兩側（東西）略有反り
    for (za, zb) in ((YZ0, GZ0 - 1), (GZ1 + 1, YZ1)):
        for y in range(y0, YFL + 1):
            ins = 1 if y >= YFL - 1 else 0
            for x in range(YX0 - 1 + ins, YX1 + 2 - ins):
                for z in range(za, zb + 1):
                    edge = x in (YX0 - 1 + ins, YX1 + 1 - ins) or z in (za, zb)
                    put(x, y, z, stone_at(x, y, z, low_until=y0 + 1, salt=41) if edge else B('stone'))
        # 角石
        for x in (YX0 - 1, YX1 + 1):
            for z in (za, zb):
                if not (z == YZ0 or z == YZ1) or True:
                    for y in range(y0, YFL - 1):
                        put(x, y, z, B('smooth_stone' if (y + x) % 2 else 'polished_andesite'))
    # 門洞地面、柱、冠木
    for x in range(YX0 - 1, YX1 + 2):
        for z in range(GZ0, GZ1 + 1):
            put(x, GS, z, B(pick([('stone_bricks', 3), ('polished_andesite', 2), ('andesite', 1)], x, z)))
            box(x, y0, z, x, YFL - 1, z, AIR)
    for z in (GZ0, GZ1):
        for x in (YX0 + 2, YX0 + 3, YX1 - 3, YX1 - 2):
            put(x, y0, z, B('polished_andesite'))
            post(x, y0 + 1, YFL - 2, z, 'dark_oak_log')
    for x in range(YX0 - 1, YX1 + 2):
        box(x, YFL - 1, GZ0, x, YFL - 1, GZ1, log('dark_oak_log', 'z'))     # 冠木／梁
    # 門扉（敞開，收在門洞內側兩邊）
    leaf_z = [(GZ0 + 1, GZ0 + 3), (GZ1 - 3, GZ1 - 1)]
    for za, zb in leaf_z:
        for z in range(za, zb + 1):
            for y in range(y0, YFL - 2):
                edge = y in (y0, YFL - 3) or z in (za, zb)
                put(YX0 + 4, y, z, log('dark_oak_log', 'y') if edge else
                    (B('iron_bars') if y == YFL - 5 else B('dark_oak_planks')))
    # 門洞上方內外兩側的小庇
    for z in range(GZ0 - 1, GZ1 + 2):
        put(YX0 - 2, YFL, z, stair('deepslate_tile', 'e'))
        put(YX1 + 2, YFL, z, stair('deepslate_tile', 'w'))
        put(YX0 - 2, YFL - 1, z, slab('smooth_quartz', top=True))
        put(YX1 + 2, YFL - 1, z, slab('smooth_quartz', top=True))
    # 二樓（渡櫓）
    floor(YX0, YZ0, YX1, YZ1, YFL, inner='spruce_planks')
    body(YX0, YZ0, YX1, YZ1, YFL + 1, YFL + 6, white_top=6, lower='plaster', post=0,
         win_rows=None, door=[(YX1, YZ0 + 1)])
    box(YX0 + 1, YFL + 1, YZ0 + 1, YX1 - 1, YFL + 6, YZ1 - 1, AIR)
    # 連子窗：東西兩面中段一排木格子窗（窗框深色、中間格子）
    for x in (YX0, YX1):
        for z in range(YZ0 + 4, YZ1 - 3):
            k = (z - (YZ0 + 4)) % 3
            for y in (YFL + 3, YFL + 4):
                put(x, y, z, log('stripped_dark_oak_log', 'y') if k == 0 else
                    tdoor('spruce_trapdoor', 'w' if x == YX0 else 'e', open=True))
            put(x, YFL + 2, z, log('dark_oak_log', 'z'))
            put(x, YFL + 5, z, log('dark_oak_log', 'z'))
    # 屋頂：入母屋，屋脊南北向，兩端鯱
    o = (YX0 - 3, YZ0 - 3, YX1 + 3, YZ1 + 3)
    rf = Roof(*o, YFL + 7, wall=(YX0, YZ0, YX1, YZ1), flat=4, tag=41).irimoya(5, axis='z')
    rf.build()
    eave_band(YX0, YZ0, YX1, YZ1, YFL + 6)
    ry = YFL + 7 + int(rf.h.max()) // 2
    shachi((YX0 + YX1) // 2, ry, o[1] + 5, 's')
    shachi((YX0 + YX1) // 2, ry, o[3] - 5, 'n')
    # 二樓陳設
    for z in range(YZ0 + 4, YZ1 - 2, 6):
        hang_lantern((YX0 + YX1) // 2, YFL + 6, z, chain=0)
        put(YX0 + 1, YFL + 1, z, B('barrel', facing_direction=1))
    # 上二樓的石階（城內側、北段石垣東面）：x 103..104，z 109→104 往北上，頂上平台 z 102..103
    for i in range(6):
        z = GZ0 - 2 - i
        y = y0 + i
        for x in (YX1 + 2, YX1 + 3):
            box(x, y0, z, x, y - 1, z, B('stone'))
            put(x, y, z, stair('stone_brick', 'n'))
            box(x, y + 1, z, x, y + 3, z, AIR)
        box(YX1 + 4, y0, z, YX1 + 4, y, z, B('stone'))
        put(YX1 + 4, y + 1, z, B(pick([('stone_bricks', 2), ('andesite', 1)], z, y)))
    for z in (YZ0, YZ0 + 1):
        for x in (YX1 + 1, YX1 + 2, YX1 + 3, YX1 + 4):
            box(x, y0, z, x, YFL - 1, z, stone_at(x, 0, z, salt=5) if x == YX1 + 4 or z == YZ0 else B('stone'))
            put(x, YFL, z, B('polished_andesite'))
            box(x, YFL + 1, z, x, YFL + 3, z, AIR) if x > YX1 else None
    put(YX1 + 4, YFL + 1, YZ0, B('stone_brick_wall'))
    put(YX1, YFL + 1, YZ0 + 1, AIR)
    put(YX1, YFL + 2, YZ0 + 1, AIR)


def build():
    koraimon()
    yaguramon()
