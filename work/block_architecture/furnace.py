"""熔爐城堡：把熔爐方塊放大成城堡。建築局部座標 (u,v)=0..26，正面朝南（+v）。"""
from core import *
import numpy as np

SX, SY, SZ = 45, 31, 42
OX, OZ = 8, 5
C = 13                                   # 建築中心
TOWERS = {'nw': (3, 3), 'ne': (23, 3), 'sw': (3, 23), 'se': (23, 23)}


def build():
    W = World((SX, SY, SZ), seed=1204)
    W.ox, W.oz = OX, OZ
    rng = W.rng
    NZ = noise3((SX, SY, SZ), 3.2, 7)
    NZ2 = noise3((SX, SY, SZ), 2.0, 19)
    def nz(u, y, v): return NZ[min(max(u + OX, 0), SX - 1), y, min(max(v + OZ, 0), SZ - 1)]
    def nz2(u, y, v): return NZ2[min(max(u + OX, 0), SX - 1), y, min(max(v + OZ, 0), SZ - 1)]

    B = W.B
    SB, CSB, ST, AN, PAN = B('stone_bricks'), B('cracked_stone_bricks'), B('stone'), B('andesite'), B('polished_andesite')
    SMS, COAL = B('smooth_stone'), B('coal_ore')
    CD, DB, CDB, DT, PBB, BLK = B('cobbled_deepslate'), B('deepslate_bricks'), B('cracked_deepslate_bricks'), B('deepslate_tiles'), B('polished_blackstone_bricks'), B('blackstone')
    MAG, NETH = B('magma'), B('netherrack')
    LAVA, LAVAF = B('lava', liquid_depth=0), B('lava', liquid_depth=8)
    SPR, DOL = B('spruce_planks'), B('dark_oak_log', pillar_axis='x')
    CHAIN = B('iron_chain', pillar_axis='y')
    BARS = B('iron_bars')
    PANE = B('light_gray_stained_glass_pane')
    dark = W.mix((DB, 6), (PBB, 3), (CDB, 1), (DT, 2))
    crown_lo = W.mix((CD, 9), (DB, 1))
    crown_hi = W.mix((DB, 7), (CDB, 2), (CD, 1))

    def tower_block(u, y, v):
        n = nz(u, y, v)
        if y in (8, 9, 10) or y >= 17:
            return AN if n > 0.32 else (ST if n > 0.22 else SB)
        if n > 0.70: return AN
        if n < 0.22: return CSB
        return SB

    def wall_block(u, y, v):
        n = nz(u, y, v); m = nz2(u, y, v)
        if y <= 2: return SB
        if y >= 19:
            return AN if n > 0.42 else (SB if m > 0.5 else ST)
        if n > 0.66: return AN
        if m > 0.72 and y >= 14: return SB
        return ST

    # ============ 地塊 ============
    blob = set()
    gn = noise3((SX, 1, SZ), 4.0, 3)[:, 0, :]
    for x in range(SX):
        for z in range(SZ):
            dx = (x - (C + 1 + OX)) / 21.5; dz = (z - (C + 2 + OZ)) / 20.0
            d = (abs(dx) ** 3 + abs(dz) ** 3) ** (1 / 3)
            if d + (gn[x, z] - 0.5) * 0.30 + ((x + z) % 3 == 0) * 0.03 < 0.97:
                blob.add((x - OX, z - OZ))
    GR, CDIRT, POD = B('grass_block'), B('coarse_dirt'), B('podzol')
    for (u, v) in blob:
        n = nz(u, 0, v)
        W.put(u, 0, v, CDIRT if n > 0.74 else (POD if n < 0.14 else GR))

    # ============ 腳印與裙座 ============
    body = rect(2, 2, 24, 24)
    tdisc = {k: disc(cx, cz, R7) for k, (cx, cz) in TOWERS.items()}
    alltow = set().union(*tdisc.values())
    bast = {c for c in disc(24, C, R9) if c[0] >= 25}
    F = body | alltow | bast
    P1 = dilate(F, 1); P2 = dilate(F, 2)
    for c in P2:
        blob.add(c)
        W.put(c[0], 0, c[1], SB)
    for c in P1: W.put(c[0], 1, c[1], SB)
    for c in P2 - P1:
        d = toward(c, P1)
        W.put(c[0], 1, c[1], W.stairs('stone_brick_stairs', d) if d else W.slab('stone_brick_slab'))
    for c in F: W.put(c[0], 2, c[1], SB)
    for c in P1 - F:
        d = toward(c, F)
        W.put(c[0], 2, c[1], W.stairs('stone_brick_stairs', d) if d else W.slab('stone_brick_slab'))
    for c in F: W.put(c[0], 1, c[1], SB)

    # ============ 主體牆 ============
    band = body - rect(4, 4, 22, 22)
    for (u, v) in band:
        for y in range(3, 22):
            W.put(u, y, v, wall_block(u, y, v))
    # 簷口（兩層出挑）與女兒牆
    for (u, v) in dilate(body, 1) - body:
        if (u, v) in dilate(alltow, 1): continue
        d = toward((u, v), body)
        if d:
            W.put(u, 20, v, W.stairs('andesite_stairs', d, upside=True))
            W.put(u, 21, v, AN if nz(u, 21, v) > 0.35 else PAN)
            W.put(u, 22, v, W.slab('andesite_slab'))
    for (u, v) in edge(body):
        W.put(u, 20, v, AN)
        W.put(u, 21, v, AN if nz(u, 21, v) > 0.3 else PAN)
        W.put(u, 22, v, W.slab('andesite_slab'))
    inner = edge(rect(3, 3, 23, 23))
    for (u, v) in inner:
        W.put(u, 22, v, crown_lo); W.put(u, 23, v, CD if (u + v) % 4 else DB)
        W.put(u, 24, v, DB if (u + v) % 2 == 0 else W.slab('deepslate_brick_slab'))
    # 屋面
    for (u, v) in rect(4, 4, 22, 22):
        n = nz(u, 21, v)
        W.put(u, 21, v, AN if n > 0.62 else (PAN if n < 0.25 else SB))

    # ============ 圓塔 ============
    for k, (cx, cz) in TOWERS.items():
        D7 = tdisc[k]; D9 = disc(cx, cz, R9); ring = D9 - D7
        for (u, v) in D7:
            for y in range(3, 22):
                W.put(u, y, v, tower_block(u, y, v))
        # 腰箍
        for (u, v) in ring:
            if (u, v) in body: continue
            d = toward_center((u, v), cx, cz)
            W.put(u, 11, v, W.stairs('andesite_stairs', d, upside=True))
            W.put(u, 12, v, SB)
            W.put(u, 13, v, W.stairs('stone_brick_stairs', d))
        # 圓角玻璃板
        for sx in (-1, 1):
            for sz in (-1, 1):
                for (du, dv) in ((3, 2), (2, 3)):
                    u, v = cx + sx * du, cz + sz * dv
                    if (u, v) in body: continue
                    for y in list(range(3, 11)) + list(range(14, 22)):
                        W.put(u, y, v, PANE, keep=True)
        # 塔冠
        for (u, v) in ring:
            d = toward_center((u, v), cx, cz)
            W.put(u, 22, v, W.stairs('cobbled_deepslate_stairs', d, upside=True))
            W.put(u, 23, v, crown_lo); W.put(u, 24, v, crown_hi); W.put(u, 25, v, crown_hi)
            a, b = max(abs(u - cx), abs(v - cz)), min(abs(u - cx), abs(v - cz))
            if (a == 4 and b in (0, 2)) or (a == 3 and b == 3):
                W.put(u, 26, v, DB)
        for (u, v) in D7:
            W.put(u, 22, v, CD); W.put(u, 23, v, DT if (u + v) % 2 else CD)
            for y in (24, 25, 26): W.put(u, y, v, 0)

    # ============ 正面（南）爐面 ============
    # 火膛拱：深色框（階梯外形）＋開口
    frame_out = {3: 8, 4: 8, 5: 8, 6: 9, 7: 9, 8: 10, 9: 11, 10: 12}
    open_half = {3: 3, 4: 3, 5: 3, 6: 3, 7: 2, 8: 1, 9: 0}      # 開口半寬（中心 u=13）
    for y, u0 in frame_out.items():
        for u in range(u0, 2 * C - u0 + 1):
            for v in (23, 24):
                W.put(u, y, v, dark)
    for y, h in open_half.items():
        for u in range(C - h, C + h + 1):
            for v in (23, 24): W.put(u, y, v, 0)
        if y >= 7:
            for v in (23, 24):
                W.put(C - h - 1, y, v, W.stairs('deepslate_brick_stairs', 'w', upside=True))
                W.put(C + h + 1, y, v, W.stairs('deepslate_brick_stairs', 'e', upside=True))
    for u in range(10, 17):
        for v in (23, 24): W.put(u, 2, v, CD if (u + v) % 3 else DT)
    for (u, y) in ((19, 3), (19, 4), (18, 6), (7, 3), (19, 7)):
        W.put(u, y, 24, PAN)
    # 火膛前的鐵鍊柵
    for u, top in ((11, 7), (13, 9), (15, 7)):
        W.col(u, 23, 3, top, CHAIN)
    # 前階梯與平台
    for u in range(9, 18):
        W.put(u, 1, 25, SB); W.put(u, 2, 25, CD if 10 <= u <= 16 and u % 2 else SB)
    for u in range(10, 17):
        W.put(u, 1, 26, SB); W.put(u, 2, 26, W.stairs('stone_brick_stairs', 'n'))
        W.put(u, 1, 27, W.stairs('stone_brick_stairs', 'n'))
        W.put(u, 0, 27, SB); W.put(u, 0, 28, SB)
    for u in (9, 17):
        W.put(u, 1, 26, SB); W.put(u, 2, 26, SB); W.put(u, 3, 26, W.slab('stone_brick_slab'))
        W.put(u, 1, 27, SB); W.put(u, 2, 27, W.slab('stone_brick_slab'))
        W.put(u, 1, 28, W.slab('stone_brick_slab')); W.put(u, 3, 25, PAN)
    # 木樑帶（y11–13）與岩漿燈
    for u in range(8, 19):
        W.put(u, 11, 25, W.slab('spruce_slab', top=True))
        W.put(u, 13, 25, W.slab('spruce_slab', top=True))
        W.put(u, 12, 24, MAG if u in (10, 13, 16) else (DOL if u in (9, 12, 15) else (AN if u % 2 else ST)))
    # 窗台＋上槽口（梯形，柱與鐵鍊）
    for u in range(8, 19): W.put(u, 14, 24, SMS if u % 3 else PAN)
    slot = {15: 4, 16: 4, 17: 3, 18: 2}
    for y, h in slot.items():
        for u in range(C - h, C + h + 1):
            W.put(u, y, 24, 0); W.put(u, y, 23, 0)
            W.put(u, y, 23, DB if u in (11, 13, 15) else CHAIN)
    for y in (17, 18):                       # 槽口階梯角的深色襯邊
        h = slot[y]
        for v in (23,): W.put(C - h - 1, y, v, DB); W.put(C + h + 1, y, v, DB)
    # 正面煤礦斑點
    for (u, y) in ((8, 19), (8, 18), (17, 18), (18, 17), (18, 20)):
        W.put(u, y, 24, COAL)
    # 爐口彩色玻璃塊
    G = lambda c: B(c + '_stained_glass')
    for (u, y, v, c) in ((9, 3, 25, 'lime'), (10, 3, 25, 'lime'), (10, 4, 25, 'orange'), (9, 5, 25, 'pink'), (9, 7, 25, 'yellow'), (10, 7, 25, 'lime'),
                         (9, 8, 25, 'orange'), (10, 9, 25, 'pink'), (8, 9, 25, 'gray'), (8, 8, 25, 'light_gray'), (11, 10, 25, 'gray'),
                         (15, 6, 24, 'pink'), (14, 4, 24, 'yellow'), (14, 5, 24, 'orange')):
        W.put(u, y, v, G(c))

    # ============ 東側半圓稜堡＋陽台 ============
    b11 = {c for c in disc(24, C, R11) if c[0] >= 25}
    rim = b11 - bast
    for (u, v) in bast:
        for y in range(3, 13):
            W.put(u, y, v, tower_block(u, y - 3 if y < 11 else 9, v) if y < 11 else (AN if nz(u, y, v) > 0.25 else ST))
        W.put(u, 13, v, SPR)
    for v in (12, 14):                       # 凹板
        for y in range(3, 10): W.put(28, y, v, 0)
        W.put(28, 10, v, W.stairs('stone_brick_stairs', 'w', upside=True))
        W.put(28, 2, v, W.slab('stone_brick_slab', top=True))
    for y in range(4, 9):                    # 細長窗：南側透橘光、東北側深木
        W.put(26, y, 17, 0); W.put(26, y, 16, MAG if y >= 5 else BLK)
        W.put(27, y, 12, B('dark_oak_planks'))
    W.put(26, 9, 17, W.stairs('stone_brick_stairs', 'n', upside=True))
    for (u, v) in rim:
        d = toward_center((u, v), 24, C)
        W.put(u, 12, v, W.stairs('andesite_stairs', d, upside=True))
        W.put(u, 13, v, crown_lo)
        W.put(u, 14, v, CD if (u + v) % 2 == 0 else B('cobbled_deepslate_wall'))
    # 拱門龕與木門（3 寬、尖拱）
    for y in (14, 15, 16, 17):
        for v in (12, 13, 14):
            W.put(24, y, v, 0); W.put(23, y, v, SPR)
    W.put(24, 18, 13, 0); W.put(23, 18, 13, SPR)
    W.put(24, 17, 12, W.stairs('stone_brick_stairs', 'n', upside=True)); W.put(24, 17, 14, W.stairs('stone_brick_stairs', 's', upside=True))
    W.put(24, 18, 12, SB); W.put(24, 18, 14, SB); W.put(24, 19, 13, SB)
    for v in (11, 15):
        for y in (14, 15, 16): W.put(24, y, v, SB)
    W.put(23, 16, 13, W.trapdoor('spruce_trapdoor', 'e', open=True))
    W.door(23, 14, 13, 'spruce_door', 'e')
    for (u, y, v) in ((27, 14, 11), (27, 14, 12), (26, 14, 10), (27, 15, 11)):
        W.put(u, y, v, B('decorated_pot', direction=(u + v) % 4))
    W.put(26, 14, 16, B('barrel', facing_direction=1))
    for (y, v) in ((19, 18), (19, 17), (18, 18), (16, 19), (20, 8), (19, 9)):
        W.put(24, y, v, COAL)

    # ============ 北面（入口）與西面（推測） ============
    for face, fix in (('n', 2), ('w', 2)):
        for t in range(8, 19):                       # 腰線
            u, v = (t, fix - 1) if face == 'n' else (fix - 1, t)
            d = 's' if face == 'n' else 'e'
            W.put(u, 11, v, W.stairs('stone_brick_stairs', d, upside=True)); W.put(u, 12, v, W.slab('stone_brick_slab'))
        for t in (9, 13, 17):                        # 二樓細窗
            for y in (15, 16, 17):
                if face == 'n': W.put(t, y, 2, BARS); W.put(t, y, 3, 0)
                else: W.put(2, y, t, BARS); W.put(3, y, t, 0)
            if face == 'n':
                W.put(t, 14, 1, W.slab('stone_brick_slab', top=True)); W.put(t, 18, 2, W.stairs('stone_brick_stairs', 's', upside=True) if False else SB)
            else:
                W.put(1, 14, t, W.slab('stone_brick_slab', top=True))
    # 北門：3 寬拱門（深色框）
    for u in range(11, 16):
        for y in range(3, 8):
            for v in (2, 3): W.put(u, y, v, dark)
    for u in (12, 13, 14):
        for y in (3, 4, 5):
            for v in (2, 3): W.put(u, y, v, 0)
    for v in (2, 3):
        W.put(13, 6, v, 0)
        W.put(12, 6, v, W.stairs('deepslate_brick_stairs', 'w', upside=True)); W.put(14, 6, v, W.stairs('deepslate_brick_stairs', 'e', upside=True))
    for u in (12, 13, 14):
        W.put(u, 2, 2, DT); W.put(u, 2, 3, DT)
    W.put(11, 8, 1, B('lantern', hanging=True)); W.put(15, 8, 1, B('lantern', hanging=True))
    W.put(11, 9, 1, W.stairs('stone_brick_stairs', 's', upside=True)); W.put(15, 9, 1, W.stairs('stone_brick_stairs', 's', upside=True))
    for (u, y) in ((9, 19), (10, 19), (17, 18), (8, 8), (18, 6), (18, 7)):
        W.put(u, y, 2, COAL)
    # 西面：一樓細窗、投煤口、扶壁
    for v in (8, 18):
        for y in (5, 6, 7):
            W.put(2, y, v, BARS); W.put(3, y, v, 0)
    for y in (3, 4):
        W.put(2, y, 13, 0); W.put(3, y, 13, B('iron_trapdoor', direction=0, open_bit=False, upside_down_bit=(y == 4)) if False else BARS)
    for v in (12, 14):
        for y in (3, 4, 5): W.put(2, y, v, dark)
    for v in (12, 13, 14): W.put(2, 5, v, dark)
    for v in (10, 16):                               # 扶壁
        for y in range(3, 9): W.put(1, y, v, SB)
        W.put(1, 9, v, W.stairs('stone_brick_stairs', 'e')); W.put(0, 3, v, SB); W.put(0, 4, v, W.stairs('stone_brick_stairs', 'e'))
    for (y, v) in ((19, 8), (19, 9), (18, 8), (17, 17), (7, 11), (6, 15)):
        W.put(2, y, v, COAL)

    # ============ 一樓：火膛＋司爐大廳 ============
    for (u, v) in rect(4, 4, 22, 22):
        W.put(u, 2, v, PAN if (u + v) % 2 else SB)
        for y in range(3, 21): W.put(u, y, v, 0)
        W.put(u, 13, v, PAN if (u // 2 + v // 2) % 2 else (SMS if (u + v) % 3 else SB))     # 二樓地板
    # 火膛箱體 u8–18 v17–22
    for u in range(8, 19):
        for v in range(17, 23):
            for y in range(1, 13):
                shell = u in (8, 18) or v == 17 or y >= 10
                if shell:
                    W.put(u, y, v, (MAG if (v == 17 and 9 <= u <= 17 and 3 <= y <= 9 and (u + y) % 3 != 0) else dark) if y <= 10 else SB)
    for u in range(9, 18):
        for v in range(18, 23):
            W.put(u, 1, v, BLK); W.put(u, 2, v, LAVA)
    for (u, v) in ((12, 21), (14, 20), (10, 22), (16, 21), (11, 19), (15, 22)):
        W.put(u, 2, v, MAG)
    for (u, v) in ((13, 21), (11, 20), (15, 20)):
        W.put(u, 2, v, NETH); W.put(u, 3, v, B('fire', age=0))
    for u in range(10, 17):                           # 岩漿簾幕
        W.put(u, 9, 18, LAVA)
        for y in range(3, 9): W.put(u, y, 18, LAVAF)
    for u in (8, 18):                                 # 觀火窗
        for v in (19, 20, 21):
            for y in (4, 5, 6): W.put(u, y, v, BARS)
    # 煙道（穿過二樓到屋頂）
    for u in (12, 13, 14):
        for v in (18, 19, 20):
            for y in range(13, 22):
                W.put(u, y, v, 0 if (u, v) == (13, 19) else (PBB if (u + v + y) % 3 else DB))
    # 大廳背牆上的熔爐（貼著火膛背牆）
    for i, u in enumerate((9, 11, 13, 15, 17)):
        W.put(u, 3, 17, W.facing('blast_furnace' if i % 2 == 0 else 'furnace', 'n'))
        W.put(u, 4, 17, B('chiseled_deepslate'))
    # 樓梯：沿北牆由東往西上（u18→8，y3→13）
    for i, u in enumerate(range(18, 7, -1)):
        y = 3 + i
        for v in (4, 5):
            W.put(u, y, v, W.stairs('stone_brick_stairs', 'w'))
            if u >= 15 or u in (8, 11):
                for yy in range(3, y): W.put(u, yy, v, SB)
            for yy in range(y + 1, 14): W.put(u, yy, v, 0)
    for u in (9, 10):                                 # 樓梯下的儲物凹室
        W.put(u, 3, 4, B('barrel', facing_direction=1)); W.put(u, 3, 5, B('barrel', facing_direction=3))
    W.put(9, 4, 4, B('barrel', facing_direction=3))
    for v in (4, 5): W.put(12, 13, v, 0)
    # 二樓梯口欄杆
    for u in range(9, 14): W.put(u, 14, 6, B('stone_brick_wall'))
    for v in (4, 5): W.put(13, 14, v, B('stone_brick_wall'))
    # 大廳柱
    for (u, v) in ((8, 11), (18, 11)):
        W.col(u, v, 3, 12, SB)
        W.put(u, 3, v, B('chiseled_stone_bricks'))
        for d, (du, dv) in DIRS.items():
            W.put(u + du, 12, v + dv, W.stairs('stone_brick_stairs', OPP[d], upside=True))
    # 大廳家具
    CB = B('coal_block')
    for (u, y, v) in ((5, 3, 8), (5, 3, 9), (6, 3, 8), (5, 4, 8), (4, 3, 8), (4, 3, 9), (4, 4, 9), (6, 3, 9), (4, 3, 10)):
        W.put(u, y, v, CB if (u + y + v) % 4 else B('deepslate_coal_ore'))
    W.put(4, 3, 12, W.facing('chest', 'e')); W.put(4, 3, 13, W.facing('chest', 'e')); W.put(4, 3, 15, B('barrel', facing_direction=5))
    for (u, y, v, n) in ((21, 3, 8, 'raw_iron_block'), (22, 3, 8, 'raw_iron_block'), (22, 4, 8, 'raw_iron_block'), (22, 3, 9, 'raw_copper_block'),
                         (21, 3, 10, 'raw_copper_block'), (22, 3, 10, 'raw_gold_block'), (22, 4, 10, 'raw_copper_block'), (22, 3, 7, 'iron_block')):
        W.put(u, y, v, B(n))
    W.put(22, 3, 13, W.facing('chest', 'w')); W.put(22, 3, 14, W.facing('chest', 'w'))
    for u in (12, 13, 14):                            # 工作長桌
        W.put(u, 3, 10, B('spruce_fence') if u != 13 else 0); W.put(u, 4, 10, W.slab('spruce_slab'))
    W.put(12, 3, 10, B('spruce_fence')); W.put(14, 3, 10, B('spruce_fence'))
    W.put(13, 4, 10, W.slab('spruce_slab')); W.put(12, 5, 10, B('lantern', hanging=False))
    W.put(11, 3, 13, W.facing('anvil', 'e')); W.put(15, 3, 13, B('grindstone', attachment='standing', direction=0))
    W.put(13, 3, 14, B('cauldron', cauldron_liquid='lava', fill_level=6))
    for (u, v) in ((8, 8), (18, 8), (13, 8), (6, 14), (20, 14)):
        W.put(u, 12, v, CHAIN); W.put(u, 11, v, CHAIN); W.put(u, 10, v, B('lantern', hanging=True))
    # 西側煤倉（u4–7 v17–22）與東側水淬間（u19–22 v17–22）
    for (u, y, v) in ((4, 3, 22), (5, 3, 22), (4, 4, 22), (4, 3, 21), (6, 3, 22), (5, 4, 22), (4, 3, 20), (4, 5, 22), (5, 3, 21), (7, 3, 22)):
        W.put(u, y, v, CB if (u + v + y) % 3 else B('deepslate_coal_ore'))
    W.put(4, 3, 18, B('barrel', facing_direction=1)); W.put(6, 5, 17, B('lantern', hanging=False)) if False else None
    W.put(5, 12, 19, CHAIN); W.put(5, 11, 19, B('lantern', hanging=True))
    for v in (20, 21): W.put(22, 3, v, B('cauldron', cauldron_liquid='water', fill_level=6))
    W.put(22, 3, 22, B('cauldron', cauldron_liquid='water', fill_level=3)); W.put(21, 3, 22, W.facing('anvil', 'n'))
    W.put(22, 3, 18, W.facing('smithing_table', 'w') if False else B('smithing_table'))
    W.put(21, 12, 19, CHAIN); W.put(21, 11, 19, B('lantern', hanging=True))

    # ============ 二樓：冶煉大廳（行走 y14） ============
    for i, v in enumerate(range(8, 17)):
        n = ('furnace', 'blast_furnace', 'smoker')[i % 3]
        if v in (9, 13): continue                      # 窗下留空
        W.put(4, 14, v, W.facing(n, 'e'))
        if i % 3 == 1: W.put(4, 15, v, W.facing('furnace', 'e'))
    W.put(4, 14, 9, W.facing('chest', 'e')); W.put(4, 14, 13, W.facing('chest', 'e'))
    for u in (12, 13, 14):
        W.put(u, 14, 18, W.facing('blast_furnace', 'n')); W.put(u, 16, 18, B('chiseled_deepslate'))
    for (v, n) in ((8, 'crafting_table'), (9, 'smithing_table'), (16, 'stonecutter_block'), (17, 'crafting_table')):
        W.put(22, 14, v, W.facing(n, 'w') if n == 'stonecutter_block' else B(n))
    W.put(22, 14, 10, W.facing('chest', 'w')); W.put(22, 14, 15, W.facing('chest', 'w'))
    W.put(22, 14, 18, W.facing('anvil', 'n')); W.put(22, 14, 20, B('grindstone', attachment='standing', direction=1))
    # 中央長桌與陶罐
    for u in range(9, 12):
        for v in (10, 11):
            W.put(u, 14, v, W.slab('spruce_slab', top=True))
    for u in range(15, 18):
        for v in (10, 11):
            W.put(u, 14, v, W.slab('spruce_slab', top=True))
    W.put(9, 15, 10, B('decorated_pot', direction=1)); W.put(11, 15, 11, W.candle('', 3)); W.put(16, 15, 10, B('lantern', hanging=False)); W.put(17, 15, 11, B('decorated_pot', direction=2))
    for (u, y, v, n) in ((5, 14, 20, 'iron_block'), (5, 14, 21, 'iron_block'), (5, 15, 21, 'iron_block'), (6, 14, 21, 'copper_block'), (4, 14, 21, 'gold_block'), (4, 14, 20, 'copper_block'), (4, 15, 21, 'copper_block')):
        W.put(u, y, v, B(n))
    for u in (10, 16):                                 # 槽口內側的地毯走道
        pass
    for u in range(9, 18): W.put(u, 14, 22, B('gray_carpet'))
    for (u, v) in ((8, 9), (18, 9), (8, 15), (18, 15), (13, 12)):
        W.put(u, 20, v, CHAIN); W.put(u, 19, v, B('lantern', hanging=True))
    # 上屋頂的梯子
    for y in range(14, 22): W.put(22, y, 11, W.ladder('w'))
    W.put(21, 14, 4, B('barrel', facing_direction=1))

    # ============ 屋頂 ============
    for u in range(9, 18):                              # 排煙槽（小拱列）＋營火
        for v in (18, 20):
            W.put(u, 22, v, SB if u % 2 else 0)
            W.put(u, 23, v, W.slab('smooth_stone_slab'))
        W.put(u, 21, 19, DT)
    for v in (18, 19, 20):
        for u in (9, 17):
            W.put(u, 22, v, SB); W.put(u, 23, v, W.slab('smooth_stone_slab'))
    for u in (10, 12, 14, 16):
        for v in (18, 20):
            W.put(u, 22, v, W.stairs('stone_brick_stairs', 'w' if u % 4 == 2 else 'e', upside=True))
    for u in (11, 13, 15):
        W.put(u, 22, 19, B('campfire', extinguished=False, cardinal_direction='south'))
        if u != 13: W.put(u, 21, 19, B('hay_block'))
    W.put(13, 21, 19, DT)
    # 上塔的階梯
    for k, (cx, cz) in TOWERS.items():
        sx = 1 if cx < C else -1; sz = 1 if cz < C else -1
        u0 = cx + 4 * sx; v0 = cz + sz
        W.put(u0, 24, v0, 0); W.put(u0, 25, v0, 0); W.put(u0, 26, v0, 0)
        d = 'w' if sx > 0 else 'e'
        W.put(u0 + sx, 23, v0, W.stairs('stone_brick_stairs', d)); W.put(u0 + 2 * sx, 22, v0, W.stairs('stone_brick_stairs', d))
        W.put(u0 + sx, 22, v0, SB)
    W.put(22, 21, 11, W.ladder('w'))
    W.put(6, 22, 16, B('barrel', facing_direction=1)); W.put(6, 22, 15, B('cauldron', cauldron_liquid='water', fill_level=0))

    # ============ 景觀 ============
    GB, DCO = B('gilded_blackstone'), B('deepslate_coal_ore')
    pile = W.mix((CD, 5), (BLK, 3), (DCO, 2), (GB, 2))
    for (u0, v0, w, d, h) in ((-5, 25, 2, 2, 2), (-3, 27, 2, 2, 1), (-1, 28, 2, 2, 2), (-6, 28, 2, 2, 1), (-2, 25, 1, 2, 1), (-4, 30, 2, 1, 1), (1, 30, 1, 1, 1), (-6, 23, 1, 1, 1)):
        for u in range(u0, u0 + w):
            for v in range(v0, v0 + d):
                for y in range(1, 1 + h):
                    if (u, v) in blob: W.put(u, y, v, pile, keep=True)
    W.put(-5, 3, 25, GB); W.put(-1, 3, 28, CD); W.put(-3, 2, 27, GB)
    light = W.mix((ST, 3), (AN, 2), (SMS, 2), (PAN, 1))
    for (u0, v0, w, d, h) in ((20, 29, 2, 1, 1), (22, 30, 2, 2, 1), (24, 29, 1, 1, 2), (19, 31, 1, 1, 1), (26, 28, 2, 1, 1)):
        for u in range(u0, u0 + w):
            for v in range(v0, v0 + d):
                for y in range(1, 1 + h):
                    if (u, v) in blob: W.put(u, y, v, light, keep=True)
    for (u, v) in ((21, 30), (25, 30), (27, 29), (18, 30), (23, 32)):
        if (u, v) in blob: W.put(u, 1, v, W.slab('stone_brick_slab' if (u + v) % 2 else 'smooth_stone_slab'), keep=True)
    # 東側小水池
    pond = {(u, v) for u in range(31, 35) for v in range(15, 21) if (u - 32.6) ** 2 / 3.2 + (v - 17.6) ** 2 / 7 <= 1}
    assert all(-OX <= u < SX - OX and -OZ <= v < SZ - OZ for (u, v) in dilate(pond, 1))
    for c in dilate(pond, 1) - pond:                    # 池岸一定要有地面圍住
        if c not in blob or W.get(c[0], 0, c[1]) == 0:
            blob.add(c); W.put(c[0], 0, c[1], GR if rng.random() < 0.7 else CDIRT)
    for (u, v) in pond:
        blob.add((u, v)); W.put(u, 0, v, B('water', liquid_depth=0))
    # 乾草與短草
    tufts = [(B('short_dry_grass'), 5), (B('tall_dry_grass'), 3), (B('short_grass'), 2), (0, 12)]
    for (u, v) in sorted(blob):
        if W.get(u, 0, v) in (GR, CDIRT, POD) and W.get(u, 1, v) == 0 and (u, v) not in pond:
            t = rng.choices([t[0] for t in tufts], [t[1] for t in tufts])[0]
            if t and W.get(u, 0, v) == GR: W.put(u, 1, v, t)

    # 地塊以外保留原地形
    for x in range(SX):
        for z in range(SZ):
            if (x - OX, z - OZ) not in blob:
                W.void[x, :, z] = True
    # 岩漿與火 3 格內不留可燃的煤炭塊（改成不可燃的深板岩煤礦）
    hot = [i for i, n in enumerate(W.names) if n in ('lava', 'fire')]
    coal = B('coal_block')
    for x, y, z in zip(*[c.tolist() for c in np.nonzero(np.isin(W.a, hot))]):
        sub = W.a[max(x - 3, 0):x + 4, max(y - 1, 0):y + 6, max(z - 3, 0):z + 4]
        sub[sub == coal] = DCO
    W.blob = blob
    return W


if __name__ == '__main__':
    W = build()
    print('connect', W.auto_connect(), 'stairs', W.auto_stairs())
    print(W.stats(skip=('grass_block',)))

CUTS = [('nw', 'nw', None), ('f1', 'se', ('y', 12)), ('f2', 'se', ('y', 20)), ('sec', 'se', ('x', 13))]
