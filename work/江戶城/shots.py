"""玩家視角／鳥瞰渲染（closeup_render，官方貼圖）。座標一律是結構座標，裁切時自動換算。"""
import sys
import time

import numpy as np

from core import *
from block_textures import TextureLibrary
from closeup_render import Camera, Scene, render

_lib = None


def lib():
    global _lib
    if _lib is None:
        _lib = TextureLibrary()
    return _lib


def palette_of(model):
    from closeup_render import _py
    return [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()}) for p in model.palette]


def scene(region=None, hide_above=None, model=None):
    model = model or M
    x0, y0, z0, x1, y1, z1 = region or (0, 0, 0, X - 1, Y - 1, Z - 1)
    sub = model.blocks[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1].copy()
    hidden = None
    if hide_above is not None:
        hidden = np.zeros(sub.shape, bool)
        hidden[:, max(0, hide_above - y0):, :] = True
    sc = Scene(sub, palette_of(model), lib(), hidden=hidden)
    sc.off = np.array([x0, y0, z0], float)
    return sc


def shoot(sc, out, eye, target, fov=60, size=(1600, 900), time_='day', title=None, ss=2, note=True):
    o = getattr(sc, 'off', np.zeros(3))
    cam = Camera(tuple(np.array(eye, float) - o), tuple(np.array(target, float) - o), fov=fov)
    t = time.time()
    render(sc, cam, out, size=size, ss=ss, time=time_, title=title, note=note)
    print(out, f'{time.time() - t:.1f}s')


if __name__ == '__main__':
    import build
    build.run()
    which = sys.argv[1] if len(sys.argv) > 1 else 'se'
    if which == 'se':
        sc = scene((0, 2, 0, X - 1, Y - 1, Z - 1))
        shoot(sc, 'shots/se.png', (215, 95, 225), (80, 30, 75), fov=48, size=(1600, 1000), title='東南鳥瞰')
    elif which == 'yagura':
        sc = scene((90, 2, 90, X - 1, Y - 1, Z - 1))
        shoot(sc, 'shots/yagura_se.png', (175, 30, 175), (121, 25, 122), fov=50, size=(1400, 1000), title='三重櫓（東南）')
    elif which == 'gate':
        sc = scene((50, 2, 90, 130, Y - 1, Z - 1))
        shoot(sc, 'shots/gate.png', (80, 24, 156), (84, 20, 118), fov=60, size=(1400, 900), title='土橋與高麗門')
        shoot(sc, 'shots/masu.png', (68, 22, 124), (98, 22, 114), fov=65, size=(1400, 900), title='枡形與櫓門')
        shoot(sc, 'shots/mon_in.png', (122, 26, 118), (98, 22, 114), fov=60, size=(1400, 900), title='櫓門（城內側）')
    elif which == 'tenshu':
        sc = scene((40, 10, 20, 120, Y - 1, 120))
        shoot(sc, 'shots/tenshu.png', (125, 45, 130), (80, 42, 56), fov=50, size=(1400, 1000), title='天守')
