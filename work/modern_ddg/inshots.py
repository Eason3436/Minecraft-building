"""艙內玩家視角：py -3 inshots.py [night]  → lab/inside*.png"""
import sys
import numpy as np
from core import *
import build, shots
from closeup_render import montage

VIEWS = [('前主機艙（從控制台往下看）', (CX - 4, 15.6, 101.4), (CX + 4, 8, 113), 80, (96, 122)),
         ('前鍋爐艙爐前', (CX, 7.62, 133.5), (CX, 9.5, 126), 80, (116, 138)),
         ('戰情中心', (CX, 31.62, 82.5), (CX, 31, 66), 80, (62, 86)),
         ('駕駛室', (CX + 2.5, 35.62, 80.5), (CX - 1, 35, 66), 80, (62, 84)),
         ('士兵餐廳', (CX + 5, 19.62, 116.5), (CX - 3, 18.3, 104), 80, (98, 120)),
         ('第三甲板大通舖', (CX + 0.5, 15.62, 67.6), (CX + 0.5, 14.3, 82), 80, (64, 86)),
         ('機庫（往飛行甲板看）', (CX - 3, 27.62, 148.6), (CX + 1, 27.5, 172), 75, (144, 196)),
         ('官廳', (CX + 3.5, 27.62, 70.4), (CX - 1, 26.3, 64), 80, (60, 73))]


def run(time_='day', which=None):
    build.run('all')
    ims = []
    for i, (title, eye, tgt, fov, zc) in enumerate(VIEWS):
        if which and i not in which:
            continue
        hidden = np.zeros(M.blocks.shape, bool)
        hidden[:, :, :zc[0]] = True
        hidden[:, :, zc[1]:] = True
        sc = shots.scene_of(M, hidden=hidden)
        ims.append(shots.shoot(sc, None, eye, tgt, fov, size=(800, 450), time_=time_, title=title))
    out = str(HERE / 'lab' / f'inside{"_night" if time_ == "night" else ""}.png')
    montage(ims, out, columns=2)
    print('→', out)


if __name__ == '__main__':
    run('night' if 'night' in sys.argv else 'day')
