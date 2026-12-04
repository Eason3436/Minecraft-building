"""玩家視角／整體透視渲染（官方貼圖）。

    py -3 shots.py --stage hull --view bowq [--time night] [--size 1280x720] [--ss 1]
    py -3 shots.py --stage all --eye x,y,z --target x,y,z --fov 50 --out lab/a.png
視角名稱在 VIEWS；座標是結構座標（船中線 x=14，艦艏 z=2，水線 y=11 頂面）。
"""
import argparse
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ.setdefault('MC_TEXTURE_CACHE', str(ROOT / 'work' / '_mc_cache'))
sys.path.insert(0, str(ROOT / '.claude/skills/minecraft-bedrock-structure/scripts'))

VIEWS = {
    # 參考照片的角度：右舷艦艏前上方
    'ref': dict(eye=(100, 62, -62), target=(14, 24, 62), fov=30),
    'bowq': dict(eye=(62, 44, -34), target=(14, 22, 34), fov=42),
    'bow_low': dict(eye=(40, 16, -22), target=(14, 20, 20), fov=50),
    'side': dict(eye=(190, 40, 119), target=(14, 26, 119), fov=62),
    'sternq': dict(eye=(80, 55, 300), target=(14, 24, 180), fov=38),
    'topdown': dict(eye=(14.01, 250, 119), target=(14, 20, 119.01), fov=52),
    'portq': dict(eye=(-80, 60, -50), target=(14, 24, 70), fov=32),
}


PAD = (0, 0)      # 加海面時 x、z 各向外擴的格數（相機座標會自動平移）


def scene_of(M, sea=0, hidden=None, **kw):
    """sea>0：在船外 y=水線 那一層鋪水，四周各擴 sea 格（只為了渲染好看，不會寫進結構）。"""
    import numpy as np
    from block_textures import TextureLibrary
    from closeup_render import Scene, _py
    global _LIB, PAD
    try:
        _LIB
    except NameError:
        _LIB = TextureLibrary()
    palette = [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()}) for p in M.palette]
    A = M.blocks
    if sea:
        from core import WL
        px, pz = sea, sea
        X, Y, Z = A.shape
        big = np.zeros((X + 2 * px, Y, Z + 2 * pz), np.int32)
        big[px:px + X, :, pz:pz + Z] = np.where(A < 0, 0, A)
        water = len(palette)
        palette.append(('water', {'liquid_depth': 0}))
        layer = big[:, WL, :]
        ext = np.ones(layer.shape, bool)
        ext[px:px + X, pz:pz + Z] = A[:, WL, :] == -1
        layer[ext & (layer == 0)] = water
        if hidden is not None:
            h = np.zeros(big.shape, bool); h[px:px + X, :, pz:pz + Z] = hidden; hidden = h
        A = big
        PAD = (px, pz)
    else:
        PAD = (0, 0)
    return Scene(A, palette, _LIB, hidden=hidden, **kw)


def shoot(scene, out, eye, target, fov=60, size=(1280, 720), ss=1, time_='day', title=None, note=False):
    from closeup_render import Camera, render
    eye = (eye[0] + PAD[0], eye[1], eye[2] + PAD[1]); target = (target[0] + PAD[0], target[1], target[2] + PAD[1])
    return render(scene, Camera(eye, target, fov=fov), out, size=size, ss=ss, time=time_, title=title, note=note)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', default='all')
    ap.add_argument('--view', nargs='*', default=[])
    ap.add_argument('--eye'); ap.add_argument('--target'); ap.add_argument('--fov', type=float, default=60)
    ap.add_argument('--out'); ap.add_argument('--out-dir', default='lab')
    ap.add_argument('--size', default='1280x720'); ap.add_argument('--ss', type=int, default=1)
    ap.add_argument('--time', default='day')
    ap.add_argument('--hide-above', type=int)
    ap.add_argument('--zclip', help='只保留 z0:z1 範圍（加速近景）')
    ap.add_argument('--tag', default='')
    ap.add_argument('--sea', type=int, default=0)
    a = ap.parse_args()
    import numpy as np
    import build
    M = build.run(a.stage)
    hidden = None
    if a.hide_above is not None:
        hidden = np.zeros(M.blocks.shape, bool); hidden[:, a.hide_above:, :] = True
    if a.zclip:
        z0, z1 = [int(v) for v in a.zclip.split(':')]
        hidden = np.zeros(M.blocks.shape, bool) if hidden is None else hidden
        hidden[:, :, :z0] = True; hidden[:, :, z1:] = True
    t0 = time.time()
    sc = scene_of(M, sea=a.sea, hidden=hidden)
    print(f'scene {time.time() - t0:.1f}s  quads={len(sc.q_tex)}  approx={sorted(sc.approx)}')
    size = tuple(int(v) for v in a.size.split('x'))
    jobs = [(v, VIEWS[v]) for v in a.view]
    if a.eye:
        jobs.append((Path(a.out).stem if a.out else 'custom', dict(eye=[float(v) for v in a.eye.split(',')], target=[float(v) for v in a.target.split(',')], fov=a.fov)))
    for name, v in jobs:
        t0 = time.time()
        out = a.out if (a.eye and name == (Path(a.out).stem if a.out else 'custom') and a.out) else str(Path(a.out_dir) / f'{name}{a.tag}{"_night" if a.time == "night" else ""}.png')
        shoot(sc, out, v['eye'], v['target'], v['fov'], size=size, ss=a.ss, time_=a.time)
        print(f'{out}  {time.time() - t0:.1f}s')
