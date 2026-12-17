"""地形、外堤、護城河、本丸石垣（反り＋算木積）、土橋。"""
import numpy as np

from core import *

# 石垣：淺灰亂石，下段濕（青苔多）、上段乾
STONE_LOW = [('stone_bricks', 4), ('andesite', 2), ('cobblestone', 2), ('mossy_stone_bricks', 2.2),
             ('mossy_cobblestone', 1.2), ('tuff_bricks', 1), ('cracked_stone_bricks', 1)]
STONE_HIGH = [('stone_bricks', 5), ('andesite', 2.5), ('polished_andesite', 1.5), ('tuff_bricks', 1.2),
              ('cobblestone', 1), ('cracked_stone_bricks', 1), ('mossy_stone_bricks', 0.8), ('tuff', 0.6)]
CORNER = ['smooth_stone', 'polished_andesite']


def batter(y, top=GS, base=WT + 1):
    """石垣面往內退的格數：下緩上陡（扇の勾配）。y 從水面到頂。"""
    t = y - base
    table = [0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 4]
    if t < 0:
        return 0
    return table[min(t, len(table) - 1)]


def stone_at(x, y, z, low_until=GS - 5, salt=0):
    """石垣面材質：兩格一石（橫向成對），青苔成片。"""
    pool = STONE_LOW if y <= low_until else STONE_HIGH
    moss = hrand(x // 3, y // 2, z // 3, 91 + salt) < (0.16 if y <= low_until else 0.06)
    if moss:
        return B(pick([('mossy_stone_bricks', 3), ('mossy_cobblestone', 2), ('moss_block', 0.4)], x, y, z))
    # 橫向成對：同一顆石頭兩格同材質
    return B(pick(pool, (x + (y % 2)) // 2, y, (z + (y % 2)) // 2, salt))


def terrain():
    """地基：全部先填土石，再挖護城河、鋪地面。"""
    box(0, 0, 0, X - 1, GS - 2, Z - 1, B('stone'))
    box(0, GS - 1, 0, X - 1, GS - 1, Z - 1, B('dirt'))
    grass = B('grass_block')
    box(0, GS, 0, X - 1, GS, Z - 1, grass)
    # 護城河：r 10..25 挖空（石垣稍後蓋回）
    water, air = B('water'), AIR
    rr = np.minimum.reduce(np.meshgrid(np.arange(X), np.arange(Z), indexing='ij'))
    xs, zs = np.meshgrid(np.arange(X), np.arange(Z), indexing='ij')
    rr = np.minimum(np.minimum(xs, zs), np.minimum(X - 1 - xs, Z - 1 - zs))
    moat = (rr >= BANK) & (rr < WALL + 5)
    for y in range(0, GS + 1):
        sl = A[:, y, :]
        if y == 0:
            sl[moat] = B('mud')
        elif y <= WT:
            sl[moat] = water
        else:
            sl[moat] = air
    # 河底：泥、黏土、礫石斑塊
    for x, z in zip(*np.nonzero(moat)):
        A[x, 0, z] = B(pick([('mud', 4), ('clay', 2), ('gravel', 2), ('dirt', 1)], x, z, 3))
        if hrand(x, z, 77) < 0.05:
            A[x, 1, z] = B('seagrass') if hrand(x, z, 78) < 0.7 else B('kelp', kelp_age=3)
            M.secondary[x, 1, z] = water
    return rr


def outer_bank(rr):
    """外堤（r=9 的護岸）：較粗的野面積，近乎垂直。"""
    for x in range(X):
        for z in range(Z):
            r = rr[x, z]
            if r == BANK - 1:
                for y in range(0, GS + 1):
                    b = pick([('cobblestone', 4), ('mossy_cobblestone', 3), ('andesite', 2), ('stone', 1), ('tuff', 1)], x, y, z)
                    A[x, y, z] = B(b)
                A[x, GS, z] = B(pick([('stone_bricks', 3), ('mossy_stone_bricks', 1)], x, z))
            elif r == BANK and hrand(x, z, 5) < 0.25:                 # 護岸腳下的蘆葦叢／石
                A[x, WT + 1, z] = AIR


def ishigaki(rr):
    """本丸石垣：r = WALL + batter(y) 為面，內側填實。"""
    xs, zs = np.meshgrid(np.arange(X), np.arange(Z), indexing='ij')
    corner_cells = []
    for y in range(0, GS + 1):
        face_r = WALL + batter(y)
        inside = rr >= face_r
        sl = A[:, y, :]
        newsolid = inside & (sl != B('stone')) & (sl != B('dirt')) & (sl != B('grass_block'))
        sl[newsolid] = B('stone')
        face = rr == face_r
        for x, z in zip(*np.nonzero(face)):
            dx = min(x, X - 1 - x)
            dz = min(z, Z - 1 - z)
            # 算木積：轉角兩面各露出長短交錯的角石
            if abs(dx - dz) <= 2 and dx >= face_r and dz >= face_r:
                long_side = 'x' if y % 2 else 'z'
                along = dx - face_r if long_side == 'x' else dz - face_r
                if along <= 2 and min(dx, dz) == face_r:
                    A[x, y, z] = B(CORNER[(y // 1) % 2])
                    corner_cells.append((x, y, z))
                    continue
            A[x, y, z] = stone_at(x, y, z)
    # 天端：壓頂石一圈（r = TOPR 那一格頂面）
    for x in range(X):
        for z in range(Z):
            if rr[x, z] == WALL + batter(GS):
                A[x, GS, z] = B(pick([('smooth_stone', 3), ('polished_andesite', 2), ('stone_bricks', 1)], x, z))
    return corner_cells


def ground():
    """本丸地面：草地為底，石垣頂內側一圈砂礫（犬走）。"""
    for x in range(X):
        for z in range(Z):
            r = rdist(x, z)
            if r >= TOPR + 1 and r <= TOPR + 2:
                A[x, GS, z] = B(pick([('gravel', 3), ('coarse_dirt', 1)], x, z))
            elif r >= TOPR + 3:
                A[x, GS, z] = B(pick([('grass_block', 12), ('moss_block', 0.5)], x, z, 9))
            elif r < BANK - 1:
                A[x, GS, z] = B(pick([('grass_block', 12), ('moss_block', 0.4)], x, z, 8))


def bridge(x0=72, x1=88):
    """土橋：南面中央，兩側石垣也帶反り（越往下越寬），頂面砂礫道＋石緣。"""
    zs = range(Z - WALL - 5, Z - BANK + 1)
    for z in zs:
        for y in range(0, GS + 1):
            s = 4 - batter(y)
            lo, hi = x0 - s, x1 + s
            for x in range(lo, hi + 1):
                if x in (lo, hi):
                    A[x, y, z] = stone_at(x, y, z, salt=3)
                elif A[x, y, z] in (AIR, B('water'), B('mud'), B('seagrass')) or y < GS:
                    A[x, y, z] = B('stone') if y < GS - 1 else B('dirt')
    for z in zs:
        for x in range(x0, x1 + 1):
            if x in (x0, x1):
                A[x, GS, z] = B(pick([('smooth_stone', 2), ('polished_andesite', 1)], x, z))
            else:
                A[x, GS, z] = B(pick([('gravel', 6), ('andesite', 1), ('tuff', 0.7), ('coarse_dirt', 0.3)], x, z, 2))
        for x in (x0 - 1, x1 + 1):
            A[x, GS, z] = B(pick([('grass_block', 3), ('coarse_dirt', 1)], x, z))


def build():
    rr = terrain()
    outer_bank(rr)
    corners = ishigaki(rr)
    ground()
    bridge()
    return rr
