"""上層建築各層的艙室：主甲板層（L1）、01 甲板（L2：官廳、艦長室、軍官艙、航空待命室、機庫）、
02 甲板（L3：戰情中心、通信／電戰室、航空管制室）、03 甲板（L4：駕駛室、海圖室）。"""
from core import *
import hull
import superstructure as S
import interior as I
from interior import (L1F, L2F, L3F, L4F, WI, WO, free, hang, fill_wall, wall_x, wall_z, opening, cabin_door, wt_door, W, LIGHTS)
from rooms import (P, Q, ok, bunk, chair, top, lockers, crate, console, rack, sink, extinguisher, carpet, tank, face,
                   ladder_way, side_rooms, centre_room, passage_fittings, PO, PIPE)


def lamp(x, y, z, name='lantern'):
    """吊燈（上面要有東西可以掛）。"""
    if free(x, y, z) and A[x, y + 1, z] > 0:
        A[x, y, z] = lantern(True, name)
        LIGHTS.append((x, y, z))
        return True
    return False


# ================================================================== 主甲板層
def level1():
    F = L1F
    y = F + 1
    centre_room(F, 50, 53, 'machinery', 1)                    # 防空飛彈裝填間（轉鼓庫正前方）
    centre_room(F, 65, 73, 'office', 1)                       # 艦務辦公室
    centre_room(F, 75, 83, 'dc', -1)                          # 損管中心
    centre_room(F, 98, 99, 'store', 1)
    centre_room(F, 104, 110, 'workshop', 1)                   # 電工間
    centre_room(F, 112, 117, 'workshop', -1)                  # 機工間
    centre_room(F, 137, 146, 'shop', 1)                       # 福利社
    ladder_way(CX + 2, 146, L1F, L4F, 's')                    # 後甲板室的直梯：福利社 → 航空待命室 → 航空管制室 → 機庫頂
    centre_room(F, 151, 158, 'store', -1)                     # 航空器材庫
    centre_room(F, 161, 167, 'office', 1)                     # 軍需辦公室
    centre_room(F, 183, 186, 'dc', 1)                         # 後損管站
    for s in (1, -1):
        port = s < 0
        out = 'e' if s > 0 else 'w'
        side_rooms(F, s, 80, 87, [('heads' if port else 'store', 8)], wall0=True)
        side_rooms(F, s, 93, 99, [('office' if port else 'heads', 7)])
        side_rooms(F, s, 118, 123, [('workshop' if port else 'store', 6)])
        side_rooms(F, s, 129, 139, [('cabin', 5), ('cabin', 5)])
        side_rooms(F, s, 145, 155, [('rec' if port else 'office', 11)])
        side_rooms(F, s, 161, 175, [('berth', 7), ('berth', 7)] if port else [('store', 7), ('workshop', 7)])
        side_rooms(F, s, 181, 189, [('heads' if port else 'store', 9)])
        for z in (64, 66, 74, 76):                            # 寬走廊段：沿外牆的置物櫃
            lockers(CX + 7 * s, y, z, out)
        extinguisher(CX + 7 * s, y, 67)
        for z in (90, 126, 142, 158, 178):                    # 露天門後面的門廳
            hang(CX + 8 * s, F, z)
        hang(CX + 6 * s, F, 68); hang(CX + 6 * s, F, 75)
    for z in (48, 86, 95, 148, 171, 180, 189):
        hang(CX, F, z)
    passage_fittings(F, 50, 189)


# ================================================================== 01 甲板
def ocabin(F, s, za, zb):
    """軍官單人艙（靠舷側三格深）：床沿外牆、書桌椅、置物櫃、地毯。"""
    y = F + 1
    xo, xm, xi = CX + 7 * s, CX + 6 * s, CX + 5 * s
    bunk(xo, y, za, 's', tiers=1)
    top(xo, y, zb); Q(xo, y + 1, zb, candle('white', 1, True))
    chair(xm, y, zb, 'e' if s < 0 else 'w')
    lockers(xi, y, zb, 's')
    for z in range(za + 1, zb):
        carpet(xm, y, z, 'cyan')
    hang(xm, F, (za + zb) // 2) or hang(xi, F, (za + zb) // 2)


def level2():
    F = L2F
    y = F + 1
    # ---- 官廳 z 63–70
    wall_z(71, F, 0, 4)
    cabin_door(CX, F, 71, 's')
    for z in (66, 67, 68, 69):
        top(CX, y, z)
        chair(CX - 1, y, z, 'w'); chair(CX + 1, y, z, 'e')
    Q(CX, y + 1, 67, candle('white', 3, True))
    for s in (1, -1):
        P(CX + 4 * s, y, 66, B('bookshelf')); Q(CX + 4 * s, y + 1, 66, B('bookshelf'))
        P(CX + 4 * s, y, 67, B('barrel', facing_direction=1))
        carpet(CX + 2 * s, y, 67, 'red'); carpet(CX + 2 * s, y, 68, 'red')
        chair(CX + 4 * s, y, 70, 'e' if s > 0 else 'w')
    P(CX - 4, y, 69, B('jukebox'))
    hang(CX, F, 65); hang(CX - 3, F, 69); hang(CX + 3, F, 69)
    # ---- 橫向通道 z 72–73，後面是艦長室（左）與副長室（右），中間一條走道通往軍官起居區
    wall_z(74, F, 0, 4)
    opening(CX, F, 74)
    for z in range(75, 80):
        fill_wall(CX - 1, F, z); fill_wall(CX + 1, F, z)
    for s in (1, -1):
        for x in (CX + 2 * s, CX + 3 * s, CX + 4 * s):
            fill_wall(x, F, 79)
        cabin_door(CX + s, F, 76, 'e' if s > 0 else 'w')
        xo, xm, xi = CX + 4 * s, CX + 3 * s, CX + 2 * s
        bunk(xo, y, 75, 's', tiers=1)
        top(xo, y, 78); Q(xo, y + 1, 78, candle('white', 1, True))
        chair(xm, y, 78, 'e' if s < 0 else 'w')
        P(xi, y, 78, B('bookshelf'))
        carpet(xm, y, 76, 'red' if s < 0 else 'cyan'); carpet(xm, y, 77, 'red' if s < 0 else 'cyan')
        hang(xm, F, 76)
    hang(CX, F, 73); hang(CX, F, 77)
    # ---- 軍官起居區 z 80–97：兩舷單人艙、中間起居室、梯塔、後門廳
    for s in (1, -1):
        xw = CX + 4 * s
        for z in range(80, 98):
            if not 89 <= z <= 91:
                fill_wall(xw, F, z)
        for zc in (84, 88, 92):
            for d in (5, 6, 7):
                fill_wall(CX + s * d, F, zc)
        for zd in (81, 86, 95):
            cabin_door(xw, F, zd, 'e' if s > 0 else 'w')
        ocabin(F, s, 80, 83); ocabin(F, s, 85, 87); ocabin(F, s, 93, 97)
        hang(CX + 6 * s, F, 90)
        P(CX + 3 * s, y, 80, B('bookshelf')); Q(CX + 3 * s, y + 1, 80, B('bookshelf'))
        P(CX + 2 * s, y, 80, B('bookshelf'))
    top(CX, y, 84); top(CX + 1, y, 84)
    chair(CX - 1, y, 84, 'w'); chair(CX + 2, y, 84, 'e'); chair(CX, y, 85, 's'); chair(CX + 1, y, 83, 'n')
    sink(CX - 1, y, 87); P(CX + 2, y, 87, B('barrel', facing_direction=1))
    carpet(CX - 2, y, 83, 'red'); carpet(CX - 2, y, 84, 'red')
    hang(CX, F, 82); hang(CX - 2, F, 86); hang(CX - 3, F, 91); hang(CX + 3, F, 91)
    chair(CX - 3, y, 97, 's'); chair(CX - 2, y, 97, 's')
    extinguisher(CX + 3, y, 97)
    hang(CX, F, 96)
    # ---- 煙囪基座兩側的通風機室
    for s in (1, -1):
        for z in (120, 124, 128, 132):
            tank(CX + 5 * s, y, z, 2)
            Q(CX + 4 * s, y + 2, z, B('polished_basalt', pillar_axis='x'))
        hang(CX + 4 * s, F, 122); hang(CX + 4 * s, F, 130)
    hang(CX, F, 118)
    # ---- 航空待命／簡報室 z 135–146
    for z in (139, 141, 143):
        for x in (10, 11, 12, 16, 17, 18):
            if not (x == 16 and z >= 143):
                chair(x, y, z, 's')
    P(CX, y, 136, face('lectern', 's'))
    P(CX - 2, y, 135, B('cartography_table')); P(CX - 3, y, 135, B('cartography_table'))
    rack(CX + 2, y, 135, 's'); rack(CX + 3, y, 135, 's')
    for x in (8, 9, 19, 20):
        lockers(x, y, 146, 's')
    wt_door(CX - 3, F, 147, lever_dx=-1)                      # 通機庫
    hang(CX, F, 138); hang(CX, F, 144); hang(CX - 5, F, 142); hang(CX + 5, F, 142)
    # ---- 機庫 z 148–162（兩層樓高）
    kit = [B('smithing_table'), B('crafting_table'), face('stonecutter_block', 'e'), face('anvil', 'n'), B('barrel', facing_direction=1), B('iron_block'),
           grind('standing', 0), B('barrel', facing_direction=1)]
    for i, z in enumerate(range(149, 161)):
        if i % 3 != 2:
            P(8, y, z, kit[i % len(kit)])
        Q(20, y + 2, z, tdoor('iron_trapdoor', 'e'))          # 牆上的備用旋翼葉片
    for z in (149, 150, 152, 153, 158, 159):
        crate(20, y, z, R.choice((1, 2)), R.choice(('barrel', 'iron_block')))
    for z in (155, 156):
        P(20, y, z, B('bone_block', pillar_axis='z'))         # 直升機用的魚雷
    Q(CX + 3, y + 1, 148, tdoor('crimson_trapdoor', 'n')); extinguisher(CX + 3, y, 148)
    Q(CX + 4, y + 1, 148, grind('side', 0))
    for z in range(148, 164):
        if A[CX, F, z] > 0:
            A[CX, F, z] = B('yellow_concrete')                # 進機庫的導引線
    for x in range(8, 21):                                    # 天車梁與吊鉤
        Q(x, F + 7, 155, B('polished_basalt', pillar_axis='x'))
    for yy in (F + 6, F + 5):
        Q(CX + 2, yy, 155, chain('y'))
    for x, z in ((10, 151), (18, 151), (10, 160), (18, 160), (CX, 157)):
        lamp(x, F + 7, z) or lamp(x, F + 6, z)


# ================================================================== 02 甲板
def level3():
    F = L3F
    y = F + 1
    # ---- 戰情中心 z 65–83
    wall_z(84, F, 0, 6)
    cabin_door(CX, F, 84, 's')
    for i, x in enumerate(range(CX - 2, CX + 3)):             # 前牆的大螢幕與台
        console(x, y, 65, 'n', 'verdant_froglight' if i == 2 else 'black_stained_glass')
    for z in range(68, 79, 2):
        for s in (1, -1):
            console(CX + 4 * s, y, z, 'e' if s > 0 else 'w', ('black_stained_glass', 'verdant_froglight', 'black_stained_glass')[(z // 2 + (s > 0)) % 3])
            chair(CX + 3 * s, y, z, 'w' if s > 0 else 'e')
    for z in (71, 72, 73):
        P(CX, y, z, B('verdant_froglight'))                   # 態勢標繪桌
    chair(CX - 1, y, 72, 'w'); chair(CX + 1, y, 72, 'e')
    chair(CX, y, 77, 's')                                     # 戰術官席
    for z in (80, 81, 82, 83):
        rack(CX - 6, y, z, 'e'); rack(CX + 6, y, z, 'w')
    for x, z in ((CX - 2, 69), (CX + 2, 76), (CX, 81)):
        hang(x, F, z, 'soul_lantern')
    # ---- 門廳 z 85–88
    for s in (1, -1):
        extinguisher(CX + 6 * s, y, 85)
        hang(CX + 4 * s, F, 86)
    # ---- 通信室（左）與電戰室（右），繞到梯塔後面相通
    for x in range(8, 13):
        fill_wall(x, F, 90)
    for x in range(17, 21):
        fill_wall(x, F, 90)
    cabin_door(10, F, 90, 's'); cabin_door(18, F, 90, 's')
    P(8, y, 91, B('jukebox')); P(8, y, 92, B('noteblock')); top(8, y, 94); chair(9, y, 94, 'e')
    Q(8, y + 1, 94, candle('white', 1, True))
    rack(12, y, 91, 'w'); rack(12, y, 92, 'w')
    for z in (91, 92, 93, 94):
        rack(20, y, z, 'w')
    console(17, y, 91, 'w', 'verdant_froglight'); chair(18, y, 91, 'e')
    lockers(14, y, 95, 's'); lockers(15, y, 95, 's')
    hang(10, F, 92); hang(18, F, 93); hang(14, F, 94)
    # ---- 航空管制室 z 137–146：隔著窗看機庫與飛行甲板
    for x in (11, 12, 13, 14, 15, 17):
        A[x, y + 1, 147] = B('gray_stained_glass_pane')
    for x in (11, 12, 13, 14):
        console(x, y, 145, 's')
        chair(x, y, 144, 'n')
    for x in (11, 12, 13):
        rack(x, y, 137, 's')
    P(17, y, 138, B('cartography_table')); lockers(18, y, 138, 'e')
    hang(CX, F, 141); hang(CX - 3, F, 139)


# ================================================================== 03 甲板：駕駛室與海圖室
def level4():
    F = L4F
    y = F + 1
    for x in (10, 11, 12, 13, 15, 16, 17, 18):                # 前窗下的儀表台
        console(x, y, 67, 'n')
    P(CX, y, 67, B('lodestone'))                              # 羅經
    P(CX, y, 69, grind('standing', 1))                        # 舵輪
    chair(CX + 4, y, 70, 's'); chair(CX - 4, y, 70, 's')      # 艦長席（右）、值更官席（左）
    carpet(CX + 4, y, 71, 'red'); carpet(CX - 4, y, 71, 'gray')
    console(9, y, 75, 'w', 'verdant_froglight'); console(19, y, 75, 'e', 'verdant_froglight')    # 雷達顯示器
    console(9, y, 77, 'w', 'black_stained_glass'); console(19, y, 77, 'e', 'black_stained_glass')
    for z in (79, 80):
        lockers(9, y, z, 'w'); lockers(19, y, z, 'e')
    extinguisher(9, y, 81)
    # 海圖室
    P(11, y, 84, B('cartography_table')); top(11, y, 85); top(11, y, 86)
    Q(11, y + 1, 86, candle('white', 1, True))
    chair(12, y, 85, 'e')
    P(11, y, 87, B('bookshelf')); Q(11, y + 1, 87, B('bookshelf'))
    rack(17, y, 84, 'w'); rack(17, y, 85, 'w')                # 旗箱與航儀
    sink(17, y, 87)
    P(17, y, 86, face('lectern', 'w'))
    hang(CX, F, 74); hang(CX, F, 86); hang(CX - 3, F, 79); hang(CX + 3, F, 79)


def fixes():
    """驗證找到的小毛病：駕駛室側牆的牆腳（比下一層寬一格，底下原本是空的）、門邊拉桿要貼整塊、機庫門邊吊燈的托架。"""
    for s in (1, -1):
        x = CX + 6 * s
        for z in range(66, 80):
            if A[x, L4F, z] == 0 and A[x, L4F + 1, z] > 0:
                A[x, L4F, z] = W()
        A[x, L4F + 2, 73] = W()
        side = 'e' if s > 0 else 'w'                          # 駕駛室側門的上半被窗帶蓋掉了，補回來
        put_door(x, L4F + 1, 72, 'iron_door', side, open=True, hinge=(side == 'w'))
        if name_of(A[x, 31, 164]) == 'lantern' and A[x, 32, 164] == 0:
            A[x, 32, 164] = W()                               # 燈座用整塊：上半磚的底面在半格高，吊燈掛不住
        # 03 甲板梯塔門廳通往兩舷露天走道的水密門：走道上的直梯通艦橋頂與主桅，原本從艙內走不到
        xd = CX + 4 * s
        put_door(xd, L4F + 1, 92, 'iron_door', side, open=True, hinge=(side == 'w'))
        put(xd - s, L4F + 2, 93, lever(OPP[side], on=True))
        # 艦橋頂（04 甲板）：桅座兩側一格寬的窄走道原本被前後兩根欄杆柱封死，從直梯爬上來哪裡都去不了。
        # 拿掉那四根柱子，窄走道外緣補一排立著的鐵活板門當擋板（直梯口那一格留空）。
        for z in (84, 93):
            for y in (D04 + 1, D04 + 2):
                if name_of(A[xd, y, z]) in ('iron_bars', 'iron_chain'):
                    A[xd, y, z] = AIR
        for z in range(84, 94):
            if z != 91 and A[xd + s, D04 + 1, z] == 0:
                A[xd + s, D04 + 1, z] = tdoor('iron_trapdoor', OPP[side], open=True)
    for y in (D04 + 1, D04 + 2):                              # 主桅後側直梯背後的欄杆缺了一格
        if A[CX + 2, y, 94] == 0:
            A[CX + 2, y, 94] = A[CX + 1, y, 94]
    # 機庫頂（03 甲板後段，後桅所在）原本沒有路上去：level1() 裡那道直梯改成一路接到頂板（穿出去就是機庫頂），這裡在艙口旁立一片掀開的艙蓋
    if A[CX + 2, D03 + 1, 145] == 0:
        A[CX + 2, D03 + 1, 145] = tdoor('iron_trapdoor', 's', open=True)


def build():
    fixes()
    level1()
    level2()
    level3()
    level4()
