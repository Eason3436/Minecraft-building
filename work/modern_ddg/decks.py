"""各層俯視剖視（把上面的樓層藏起來往下看）：py -3 decks.py 17 13 …  [--seg abc] [--night]
輸出 lab/deck_<y>.png；左邊是艦艏，上方是右舷。"""
import sys

import numpy as np

from core import *
import build
import shots
from closeup_render import montage

SEG = {'a': (18, 102), 'b': (98, 170), 'c': (166, 238), 'u': (44, 104), 'v': (100, 196)}


def deck(F, segs='abc', top=None, time_='day', hgt=38, size=(1500, 640)):
    ims = []
    for k in segs:
        z0, z1 = SEG[k]
        hidden = np.zeros(M.blocks.shape, bool)
        hidden[:, (top or F + 4):, :] = True
        hidden[:, :, :z0] = True
        hidden[:, :, z1:] = True
        sc = shots.scene_of(M, hidden=hidden)
        zc = (z0 + z1) / 2
        ims.append(shots.shoot(sc, None, (CX - 9, F + hgt, zc + 0.01), (CX, F, zc), 60, size=size, time_=time_, title=f'地板 y={F}  z {z0}–{z1}'))
    out = str(HERE / 'lab' / f'deck_{F}{"_night" if time_ == "night" else ""}{"" if segs == "abc" else "_" + segs}.png')
    montage(ims, out, columns=1)
    print('→', out)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    segs = 'abc'
    if '--seg' in sys.argv:
        segs = sys.argv[sys.argv.index('--seg') + 1]
        args = [a for a in args if a != segs]
    build.run('all')
    for a in args:
        deck(int(a), segs, time_='night' if '--night' in sys.argv else 'day')
