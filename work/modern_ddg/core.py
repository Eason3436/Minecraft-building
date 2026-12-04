"""現代級飛彈驅逐艦：共用核心（模型、座標約定、方塊小工具）。

座標：X=寬（船中線 x=CX，右舷＝+X＝東）、Y=高、Z=長（艦艏 −Z＝北、艦尾 +Z＝南）。
所有模組都對同一個 M 操作；方向一律用字母 e/w/s/n/u/d，避免把編號寫反。
"""
import math
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKILL = ROOT / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SKILL))
from structure_builder import Frame, StructureBuilder  # noqa: E402

VER = (1 << 24) | (26 << 16) | (60 << 8)
META = ROOT / 'work' / 'mojang-blocks.json'
X, Y, Z = 29, 73, 239
CX = 14
ZB, ZS = 2, 236            # 艦艏尖端、艦尾板
WL = 11                    # y<=WL 在水下
KEEL = 2
MAIN = 21                  # 艦舯主甲板方塊 y
D01, D02, D03, D04 = 25, 29, 33, 37   # 上層各層甲板方塊 y

M = StructureBuilder((X, Y, Z), META, block_version=VER)
A = M.blocks
W2 = M.secondary
R = random.Random(138)
VAR = {}                   # 試片用的方案開關（lab.py 會改；正式建模用各函式的預設值）


def reset():
    """清空模型（試片要在同一個行程裡重建多次時用）。"""
    A[:] = 0
    W2[:] = -1
    M.positions = type(M.positions)()
    R.seed(138)


def B(name, **st):
    return M.block(name, **st)


AIR = 0
WD = {'e': 0, 'w': 1, 's': 2, 'n': 3}                    # 樓梯高側
TDIR = {'e': 1, 'w': 0, 's': 3, 'n': 2}                  # 開啟的活板門板子貼在格子的哪一側
FD = {'d': 0, 'u': 1, 'n': 2, 's': 3, 'w': 4, 'e': 5}    # facing_direction
OPP = {'e': 'w', 'w': 'e', 'n': 's', 's': 'n', 'u': 'd', 'd': 'u'}
VEC = {'e': (1, 0), 'w': (-1, 0), 's': (0, 1), 'n': (0, -1)}
CARD = {'e': 'east', 'w': 'west', 's': 'south', 'n': 'north'}


def mx(d):
    """左右鏡射方向字母。"""
    return {'e': 'w', 'w': 'e'}.get(d, d)


def stair(name, high, ud=False):
    """樓梯：high＝高側（實心那半）朝向；ud＝倒置（上半全滿）。"""
    return B(name if name.endswith('stairs') else name + '_stairs', weirdo_direction=WD[high], upside_down_bit=ud)


def slab(name, top=False):
    return B(name if name.endswith('slab') else name + '_slab', **{'minecraft:vertical_half': 'top' if top else 'bottom'})


def tdoor(name, side, open=True, top=False):
    """活板門。open=True 時板子立在格子的 side 側；open=False 時平躺（top=True 在上半）。"""
    return B(name, direction=TDIR[side], open_bit=open, upside_down_bit=top)


def rod(name, facing):
    """避雷針／末地燭：facing 是頭的方向。"""
    return B(name, facing_direction=FD[facing])


def chain(axis, name='iron_chain'):
    return B(name, pillar_axis=axis)


def log(name, axis='y'):
    return B(name, pillar_axis=axis)


DOOR_SIDE = {'w': 'south', 'n': 'west', 'e': 'north', 's': 'east'}   # 關著的門板貼在格子的哪一側 → cardinal_direction


def door(name, panel, upper=False, open=False, hinge=False):
    """門的一半。panel＝關著時門板貼在格子的哪一側（e/w/s/n）。"""
    return B(name, **{'minecraft:cardinal_direction': DOOR_SIDE[panel], 'upper_block_bit': upper, 'open_bit': open,
                      'door_hinge_bit': hinge})


def put_door(x, y, z, name, panel, open=False, hinge=False):
    put(x, y, z, door(name, panel, False, open, hinge))
    put(x, y + 1, z, door(name, panel, True, open, hinge))


def ladder(on):
    """梯子：on＝貼著哪一側的方塊。"""
    return B('ladder', facing_direction=FD[OPP[on]])


def button(name, facing):
    """按鈕：facing＝按鈕面朝的方向（貼在反方向那塊上）。"""
    return B(name, facing_direction=FD[facing])


def lever(facing, on=False):
    """拉桿：facing＝面朝方向；'u' 立在地上、'd' 吊在天花板。"""
    d = {'e': 'east', 'w': 'west', 's': 'south', 'n': 'north', 'u': 'up_north_south', 'd': 'down_north_south'}[facing]
    return B('lever', lever_direction=d, open_bit=on)


def grind(att='standing', d=0):
    return B('grindstone', attachment=att, direction=d)


def candle(colour='white', n=1, lit=False):
    return B(colour + '_candle' if colour else 'candle', candles=n - 1, lit=lit)


def lantern(hanging=False, name='lantern'):
    return B(name, hanging=hanging)


def bed(head, foot_to_head):
    """床的一半：foot_to_head＝從床尾指向床頭的方向。"""
    return B('bed', direction={'s': 0, 'w': 1, 'n': 2, 'e': 3}[foot_to_head], head_piece_bit=head)


def inb(x, y, z):
    return 0 <= x < X and 0 <= y < Y and 0 <= z < Z


def put(x, y, z, b, keep=False):
    """keep=True：只在該格目前是空氣時才放。"""
    if inb(x, y, z) and (not keep or A[x, y, z] == 0):
        A[x, y, z] = b


def get(x, y, z):
    return int(A[x, y, z]) if inb(x, y, z) else 0


def box(x0, y0, z0, x1, y1, z1, b, keep=False):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    x0, y0, z0 = max(x0, 0), max(y0, 0), max(z0, 0)
    x1, y1, z1 = min(x1, X - 1), min(y1, Y - 1), min(z1, Z - 1)
    if x0 > x1 or y0 > y1 or z0 > z1:
        return
    if keep:
        v = A[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1]
        v[v == 0] = b
    else:
        A[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1] = b


def sym(dx, y, z, b, keep=False):
    """左右對稱放同一個（無方向）方塊。dx 是離中線的格數。"""
    put(CX + dx, y, z, b, keep)
    if dx:
        put(CX - dx, y, z, b, keep)


def symd(dx, y, z, f, keep=False):
    """左右對稱放有方向的方塊：f(out) 收到外側方向字母（右舷 'e'、左舷 'w'）。"""
    put(CX + dx, y, z, f('e'), keep)
    if dx:
        put(CX - dx, y, z, f('w'), keep)


def boxs(dx0, dx1, y0, y1, z0, z1, b, keep=False):
    """左右對稱的盒：|x-CX| 介於 dx0..dx1。"""
    box(CX + dx0, y0, z0, CX + dx1, y1, z1, b, keep)
    box(CX - dx1, y0, z0, CX - dx0, y1, z1, b, keep)


def wput(x, y, z, b):
    """放一個非整塊的方塊；在水線以下時同格第二層放水（含水方塊），船外的水才不會被挖出空洞。"""
    if not inb(x, y, z):
        return
    A[x, y, z] = b
    if y <= WL:
        W2[x, y, z] = B('water')


def wsym(dx, y, z, b):
    wput(CX + dx, y, z, b)
    if dx:
        wput(CX - dx, y, z, b)


def light(level=9):
    return B('light_block_%d' % level)


def sculpt(fn, x0, y0, z0, x1, y1, z1, name, keep=True):
    """把隱式形狀刻成方塊：fn(x, y, z)->bool（連續座標）。每格取 2×2×2 個樣本，
    全滿放整塊、上／下半滿放半磚、缺一個上（下）角放樓梯；name 是材質基名（需要有 _stairs 與 _slab）。"""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if not inb(x, y, z) or (keep and A[x, y, z] != 0):
                    continue
                o = [[[bool(fn(x + 0.25 + 0.5 * i, y + 0.25 + 0.5 * j, z + 0.25 + 0.5 * k)) for k in (0, 1)]
                      for j in (0, 1)] for i in (0, 1)]
                bot = sum(o[i][0][k] for i in (0, 1) for k in (0, 1))
                top = sum(o[i][1][k] for i in (0, 1) for k in (0, 1))
                n = bot + top
                if n <= 2:
                    continue

                def side(j):
                    """j 層（0 下 1 上）只剩一半時，那一半在哪一側。"""
                    if o[1][j][0] and o[1][j][1]:
                        return 'e'
                    if o[0][j][0] and o[0][j][1]:
                        return 'w'
                    if o[0][j][1] and o[1][j][1]:
                        return 's'
                    if o[0][j][0] and o[1][j][0]:
                        return 'n'
                    return None
                if n == 8 or (n == 7):
                    b = B(name)
                elif bot == 4 and top in (2, 3) and side(1):
                    b = stair(name, side(1))
                elif top == 4 and bot in (2, 3) and side(0):
                    b = stair(name, side(0), ud=True)
                elif bot >= 3 and top <= 1:
                    b = slab(name)
                elif top >= 3 and bot <= 1:
                    b = slab(name, top=True)
                elif n >= 6:
                    b = B(name)
                elif bot >= top:
                    b = slab(name) if bot >= 2 and n <= 4 else B(name)
                else:
                    b = slab(name, top=True) if n <= 4 else B(name)
                A[x, y, z] = b


def ball(cx, cy, cz, r):
    """球（連續座標的球心與半徑）→ 給 sculpt 用的函式。"""
    return lambda x, y, z: (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= r * r


def name_of(k):
    return str(M.palette[int(k)]['name'])[10:] if k > 0 else 'air'


def mix(*pairs):
    """加權隨機挑方塊（固定種子）。pairs=(block, weight)…"""
    tot = sum(w for _, w in pairs)
    r = R.random() * tot
    for b, w in pairs:
        r -= w
        if r < 0:
            return b
    return pairs[-1][0]


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def lerp(a, b, t):
    return a + (b - a) * t
