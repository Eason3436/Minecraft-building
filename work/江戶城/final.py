"""交付圖：python3 final.py overall | cut | night"""
import sys

import numpy as np

import build, finish, shots
from core import *
from closeup_render import Camera, Scene, render

NAME = '江戶風日本城'
OUT = HERE / 'final'
OUT.mkdir(exist_ok=True)
build.run(); finish.fast_connect()
H = int(np.argwhere(A > 0)[:, 1].max()) + 1
SIZE = f'寬 {X} × 深 {Z} × 高 {H} 格'
NOTE = True


def overall(time_='day', tag='整體渲染'):
    sc = shots.scene((0, 0, 0, X - 1, H - 1, Z - 1))
    shots.shoot(sc, str(OUT / f'{tag}.png'), (222, 102, 236), (78, 22, 72), fov=44, size=(2000, 1300), time_=time_, ss=2,
                title=f'{NAME}　{SIZE}' + ('　夜景' if time_ == 'night' else ''))


def cut():
    """剖視：天守與附櫓沿 z=57 剖開（拿掉南半），另把四周的建物也剖到 y<=GS+8 以下，看得到各層樓梯與房間。"""
    r = (50, 10, 30, 110, H - 1, 104)
    x0, y0, z0, x1, y1, z1 = r
    sub = A[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1].copy()
    hidden = np.zeros(sub.shape, bool)
    zz = np.arange(z0, z1 + 1)[None, None, :]
    xx = np.arange(x0, x1 + 1)[:, None, None]
    hidden |= (zz > 57) & (xx >= 60) & (xx <= 100) & np.ones(sub.shape, bool)
    hidden |= (xx > 89) & (zz > 70)
    sc = Scene(sub, shots.palette_of(M), shots.lib(), hidden=hidden)
    cam = Camera((80 - x0 + 34, 44 - y0, 128 - z0), (80 - x0, 44 - y0, 56 - z0), fov=52)
    render(sc, cam, str(OUT / '內部剖視.png'), size=(1800, 1500), ss=2,
           title=f'{NAME}　天守剖視（沿 z=57 剖開南半；附櫓剖開東半）')


if __name__ == '__main__':
    for k in sys.argv[1:]:
        {'overall': overall, 'cut': cut, 'night': lambda: overall('night', '夜景')}[k]()
