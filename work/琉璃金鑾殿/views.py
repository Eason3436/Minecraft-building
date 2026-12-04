"""玩家視角真貼圖近景：python views.py <mcstructure> 視角名... [--time night] [--tag 字尾] [--size 1280x800]
輸出到 shots/<視角><字尾>.png。視角定義在 VIEWS（眼睛、目標、視野角、裁切範圍）。
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SK))
import numpy as np
from block_textures import TextureLibrary
from closeup_render import Scene, Camera, render, load_structure

LIB = TextureLibrary(HERE.parent / '_mc_cache')
FULL = (0, 0, 0, 62, 44, 55)
VIEWS = {   # 名稱: (眼睛, 目標, 視野角, 裁切 x0,y0,z0,x1,y1,z1, 標題)
    'front': ((31.5, 8.8, 46.5), (31.5, 16.5, 35), 70, (12, 4, 24, 50, 34, 50), '明間仰視'),
    'bay': ((23.5, 8.7, 41.8), (19.5, 14.6, 35.5), 66, (5, 5, 28, 32, 23, 46), '前簷近看'),
    'corner': ((4.5, 8.7, 43.5), (11.5, 15.5, 35.5), 62, (0, 4, 20, 30, 30, 50), '西南翼角'),
    'west': ((3.5, 8.7, 22.5), (12, 14.8, 25.5), 70, (0, 4, 8, 24, 30, 40), '西側簷下'),
    'upper': ((31.5, 8.8, 53.5), (31.5, 23.5, 32), 46, FULL, '庭院看上簷與匾額'),
    'plaque': ((31.5, 8.8, 54.5), (31.5, 24.6, 32), 24, (14, 0, 22, 48, 44, 55), '匾額'),
    'whole': ((66, 30, 74), (31, 15, 24), 50, FULL, '整體'),
    'back': ((38.5, 8.7, 2.5), (33, 15.5, 13), 66, (20, 4, 0, 56, 30, 24), '後簷'),
}


def shoot(path, name, time='day', size=(1280, 800), out=None, title=None):
    eye, tgt, fov, crop, label = VIEWS[name]
    A, pal = load_structure(path)
    x0, y0, z0, x1, y1, z1 = crop
    sc = Scene(A[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1], pal, LIB)
    off = np.array([x0, y0, z0], float)
    return render(sc, Camera(np.array(eye) - off, np.array(tgt) - off, fov), out, size=size,
                  title=title or label, time=time, note=False)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('structure')
    ap.add_argument('names', nargs='+')
    ap.add_argument('--time', default='day')
    ap.add_argument('--tag', default='')
    ap.add_argument('--size', default='1280x800')
    a = ap.parse_args()
    w, h = map(int, a.size.split('x'))
    for nm in a.names:
        out = HERE / f'shots/{nm}{a.tag}.png'
        shoot(a.structure, nm, a.time, (w, h), out)
        print(out)
