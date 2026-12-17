"""江戶風日本城：共用核心（模型、座標約定、方塊小工具）。

座標：X 東、Y 上、Z 南。入口（土橋、高麗門）在南面（+Z）。
r(x,z) = 離結構邊界的距離：0..9 外堤、10..25 護城河、26 起本丸石垣。
地面方塊頂 y=GS（站立 y=GS+1）。
"""
import os
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKILL = ROOT / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SKILL))
os.environ.setdefault('MC_TEXTURE_CACHE', str(ROOT / 'work' / '_mc_cache'))
from structure_builder import StructureBuilder  # noqa: E402

VER = (1 << 24) | (26 << 16) | (60 << 8)
META = ROOT / 'work' / 'mojang-blocks.json'
X, Y, Z = 160, 84, 160
GS = 14            # 地面方塊頂
WT = 4             # 護城河水面方塊
BANK = 10          # r < BANK 外堤
WALL = 26          # 本丸石垣底線（r）
TOPR = 30          # 本丸地面從 r=TOPR 開始（石垣頂內緣）
CXM = 80           # 南北中軸 x

M = StructureBuilder((X, Y, Z), META, block_version=VER)
A = M.blocks
R = random.Random(1603)
VAR = {'hafu': 'lattice', 'eave': 'rafter', 'corner': 'up', 'win_deco': 'hood'}   # 試片開關


def B(name, **st):
    return M.block(name, **st)


AIR = 0
WD = {'e': 0, 'w': 1, 's': 2, 'n': 3}                    # 樓梯高側
TDIR = {'e': 1, 'w': 0, 's': 3, 'n': 2}                  # 開啟的活板門板子貼在格子的哪一側
FD = {'d': 0, 'u': 1, 'n': 2, 's': 3, 'w': 4, 'e': 5}    # facing_direction
OPP = {'e': 'w', 'w': 'e', 'n': 's', 's': 'n', 'u': 'd', 'd': 'u'}
VEC = {'e': (1, 0), 'w': (-1, 0), 's': (0, 1), 'n': (0, -1)}
CARD = {'e': 'east', 'w': 'west', 's': 'south', 'n': 'north'}
LEFT = {'n': 'w', 'w': 's', 's': 'e', 'e': 'n'}          # 面朝 d 時的左手邊
RIGHT = {v: k for k, v in LEFT.items()}


def stair(name, high, ud=False):
    """樓梯：high＝高側（實心那半）朝向；ud＝倒置。"""
    return B(name if name.endswith('stairs') else name + '_stairs', weirdo_direction=WD[high], upside_down_bit=ud)


def slab(name, top=False):
    return B(name if name.endswith('slab') else name + '_slab', **{'minecraft:vertical_half': 'top' if top else 'bottom'})


def tdoor(name, side, open=True, top=False):
    """活板門。open=True 時板子立在格子的 side 側；open=False 時平躺（top=True 在上半）。"""
    return B(name, direction=TDIR[side], open_bit=open, upside_down_bit=top)


def log(name, axis='y'):
    return B(name, pillar_axis=axis)


DOOR_SIDE = {'w': 'south', 'n': 'west', 'e': 'north', 's': 'east'}


def door(name, panel, upper=False, open=False, hinge=False):
    return B(name, **{'minecraft:cardinal_direction': DOOR_SIDE[panel], 'upper_block_bit': upper, 'open_bit': open,
                      'door_hinge_bit': hinge})


def put_door(x, y, z, name, panel, open=False, hinge=False):
    put(x, y, z, door(name, panel, False, open, hinge))
    put(x, y + 1, z, door(name, panel, True, open, hinge))


def lantern(hanging=False, name='lantern'):
    return B(name, hanging=hanging)


def inb(x, y, z):
    return 0 <= x < X and 0 <= y < Y and 0 <= z < Z


def put(x, y, z, b, keep=False):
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


def boxf(x0, y0, z0, x1, y1, z1, f):
    """逐格呼叫 f(x,y,z) 取方塊（漸層用）。"""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    for x in range(max(x0, 0), min(x1, X - 1) + 1):
        for y in range(max(y0, 0), min(y1, Y - 1) + 1):
            for z in range(max(z0, 0), min(z1, Z - 1) + 1):
                b = f(x, y, z)
                if b is not None:
                    A[x, y, z] = b


def name_of(k):
    return str(M.palette[int(k)]['name'])[10:] if k > 0 else 'air'


def mix(*pairs, rnd=None):
    rnd = rnd or R
    tot = sum(w for _, w in pairs)
    r = rnd.random() * tot
    for b, w in pairs:
        r -= w
        if r < 0:
            return b
    return pairs[-1][0]


def hrand(*k):
    """座標雜湊 → [0,1)，同一格永遠同一個值（漸層不受建造順序影響）。"""
    h = 2166136261
    for v in k:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5bd1e995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 4294967296.0


def pick(pairs, *k):
    tot = sum(w for _, w in pairs)
    r = hrand(*k) * tot
    for b, w in pairs:
        r -= w
        if r < 0:
            return b
    return pairs[-1][0]


def rdist(x, z):
    return min(x, z, X - 1 - x, Z - 1 - z)


def light(level=1):
    return B('light_block_%d' % level)

# 建築佔用範圍（土塀遇到就讓開）：(x0,z0,x1,z1)
SANJU_SE = (113, 115, 129, 129)
SANJU_NW = (30, 30, 46, 44)
NIJU_SW = (30, 117, 44, 129)
NIJU_NE = (115, 30, 129, 42)
KORAI_GAP = (73, 124, 87, 129)          # 高麗門（南牆中央）
YAGURAMON = (94, 101, 101, 128)         # 櫓門（枡形東側）
MASU_IN = (65, 103, 93, 127)            # 枡形內部
EXCL = [SANJU_SE, SANJU_NW, NIJU_SW, NIJU_NE, KORAI_GAP, YAGURAMON]


def in_rect(x, z, r, m=0):
    return r[0] - m <= x <= r[2] + m and r[1] - m <= z <= r[3] + m
