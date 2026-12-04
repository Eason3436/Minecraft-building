"""紅石相鄰檢查：拉桿／紅石火把／日光感測器旁邊，有沒有不該被啟動的機械元件；每扇開著的鐵門有沒有被撐住。

    py -3 redcheck.py
規則（docs/紅石犯錯紀錄.md 第 12、18、28 條）：電源會啟動它四周六格的機械元件；被拉桿貼住的實心方塊是強充能，
也會啟動它四周六格的機械元件。這艘船沒有紅石粉、中繼器、比較器，所以只要查「相鄰」。
"""
import collections
import sys

from core import *
import build

N6 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
LEVER_SUPPORT = {'east': (-1, 0, 0), 'west': (1, 0, 0), 'south': (0, 0, -1), 'north': (0, 0, 1),
                 'up_north_south': (0, -1, 0), 'up_east_west': (0, -1, 0), 'down_north_south': (0, 1, 0), 'down_east_west': (0, 1, 0)}
FULL = ('concrete', 'smooth_stone', 'iron_block', 'bone_block', 'quartz_pillar', 'smooth_quartz', 'polished_andesite', 'polished_basalt',
        'polished_deepslate', 'waxed_copper', 'white_wool', 'hay_block', 'target', 'dispenser', 'redstone_lamp', 'noteblock', 'packed_ice', 'blue_ice',
        'lodestone', 'bookshelf', 'chiseled_bookshelf', 'barrel', 'blast_furnace', 'lit_blast_furnace', 'furnace', 'smoker', 'crafting_table',
        'smithing_table', 'cartography_table', 'loom', 'jukebox')


def nm(k):
    return str(M.palette[int(k)]['name']).split(':')[-1] if k > 0 else ('air' if k == 0 else 'void')


def st(k):
    return {a: (bool(b) if type(b).__name__ == 'ByteTag' else (int(b) if type(b).__name__ == 'IntTag' else str(b))) for a, b in M.palette[int(k)]['states'].items()}


def inb(x, y, z):
    return 0 <= x < X and 0 <= y < Y and 0 <= z < Z


def is_mech(n):
    return (n.endswith('_door') or n.endswith('trapdoor') or n in ('piston', 'sticky_piston', 'dispenser', 'dropper', 'hopper', 'redstone_lamp',
            'lit_redstone_lamp', 'noteblock', 'bell', 'tnt') or n.endswith('copper_bulb') or n.endswith('fence_gate'))


def conductive(n):
    return n in FULL or n.endswith('_concrete')


def main():
    build.run('all')
    powered = collections.defaultdict(list)       # 會啟動相鄰機械元件的格子 → 來源說明
    levers = []
    for x, y, z in np.argwhere(A > 0):
        x, y, z = int(x), int(y), int(z)
        n = nm(A[x, y, z])
        if n == 'lever':
            s = st(A[x, y, z])
            d = LEVER_SUPPORT[s['lever_direction']]
            sup = (x + d[0], y + d[1], z + d[2])
            levers.append(((x, y, z), sup, s['open_bit']))
            if s['open_bit']:
                powered[(x, y, z)].append('拉桿')
                if inb(*sup) and conductive(nm(A[sup])):
                    powered[sup].append(f'拉桿{(x, y, z)}貼住的方塊')
        elif n in ('redstone_torch', 'redstone_block'):
            powered[(x, y, z)].append(n)
            if n == 'redstone_torch' and inb(x, y + 1, z) and conductive(nm(A[x, y + 1, z])):
                powered[(x, y + 1, z)].append(f'紅石火把{(x, y, z)}上方的方塊')
        elif n == 'daylight_detector':
            powered[(x, y, z)].append('日光感測器（白天）')
    print('拉桿', len(levers), '其中扳下', sum(1 for l in levers if l[2]))
    # 1. 電源旁邊的機械元件
    hit = collections.Counter()
    odd = []
    held = set()
    for c, why in powered.items():
        for d in N6:
            p = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if not inb(*p) or A[p] <= 0:
                continue
            n = nm(A[p])
            if not is_mech(n) or p in powered:
                continue
            s = st(A[p])
            if n == 'iron_door':
                held.add(p)
                hit['iron_door'] += 1
                if not s.get('open_bit') and not s.get('upper_block_bit'):
                    odd.append((p, n, '鐵門存成關著，卻有電', why))
                continue
            hit[n] += 1
            odd.append((p, n, s, why))
    print('電源旁的機械元件：', dict(hit))
    for o in odd:
        print('  注意', o)
    # 2. 每扇開著的鐵門
    lone = []
    for x, y, z in np.argwhere(A > 0):
        x, y, z = int(x), int(y), int(z)
        if nm(A[x, y, z]) != 'iron_door':
            continue
        s = st(A[x, y, z])
        if s.get('upper_block_bit'):
            continue
        open_ = s.get('open_bit')
        ok = (x, y, z) in held or (x, y + 1, z) in held
        if open_ and not ok:
            lone.append((x, y, z))
    print('開著但沒有被撐住的鐵門：', lone)
    # 3. 一踩一按就會動到別的東西的地方（壓力板、按鈕）
    for x, y, z in np.argwhere(A > 0):
        x, y, z = int(x), int(y), int(z)
        n = nm(A[x, y, z])
        if n.endswith('pressure_plate') or n.endswith('_button'):
            near = []
            cells = [(x, y, z)]
            if n.endswith('pressure_plate'):
                cells.append((x, y - 1, z))
            else:
                fd = st(A[x, y, z]).get('facing_direction')
                off = {0: (0, 1, 0), 1: (0, -1, 0), 2: (0, 0, 1), 3: (0, 0, -1), 4: (1, 0, 0), 5: (-1, 0, 0)}[fd]
                cells.append((x + off[0], y + off[1], z + off[2]))
            for c in cells:
                for d in N6:
                    p = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                    if inb(*p) and A[p] > 0 and is_mech(nm(A[p])):
                        near.append((p, nm(A[p])))
            print(' ', n, (x, y, z), '旁邊的機械元件：', near)
    return odd, lone


if __name__ == '__main__':
    odd, lone = main()
    sys.exit(1 if (odd or lone) else 0)
