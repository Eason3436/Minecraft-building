"""簷下細節帶試片：三個方向不同的方案套在同一段前簷上，用真貼圖近景並排比較。
用法：python swatch.py [A B C ...]   → shots/swatch_<名稱>.png 與 shots/swatch_compare.png
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SK))
import numpy as np
from structure_builder import StructureBuilder, Frame
from block_textures import TextureLibrary
from closeup_render import Scene, Camera, render, montage, _py

SRC = HERE / 'src/structures/liuli_261201/jinluan_hall.mcstructure'
META = HERE.parent / 'mojang-blocks.json'
COLS = [12, 16, 20, 24, 28, 34, 38, 42, 46, 50]
LIB = TextureLibrary(HERE.parent / '_mc_cache')


def roles(cols):
    """沿牆每一格的角色：C 柱、B 斗拱、g 拱眼（柱間依寬度安排）。回傳 {a: (role, bay, i, w)}。"""
    out = {}
    for bi, (c0, c1) in enumerate(zip(cols[:-1], cols[1:])):
        out[c0] = ('C', bi, 0, 0)
        w = c1 - c0 - 1
        pat = {3: 'gBg', 4: 'gBBg', 5: 'gBgBg'}[w]
        for i in range(w):
            out[c0 + 1 + i] = (pat[i], bi, i, w)
    out[cols[-1]] = ('C', len(cols) - 1, 0, 0)
    return out


def shot(M, crop, eye, target, fov, title, size=(960, 600), time='day'):
    x0, y0, z0, x1, y1, z1 = crop
    pal = [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()}) for p in M.palette]
    sc = Scene(M.blocks[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1], pal, LIB)
    off = np.array([x0, y0, z0], float)
    return render(sc, Camera(np.array(eye) - off, np.array(target) - off, fov), None, size=size, title=title, time=time, note=False)


CROP = (5, 5, 28, 32, 23, 46)
VIEWS = [((23.5, 8.7, 41.8), (19.5, 14.6, 35.5), 66, '仰視'), ((21.5, 9.4, 49.5), (20, 14.3, 35), 44, '庭院正面'),
         ((23.5, 8.7, 41.8), (19.5, 14.6, 35.5), 66, '夜')]


def run(schemes, names):
    cells = []
    for nm in names:
        M = StructureBuilder.load(SRC, META)
        if nm != '0':
            schemes[nm](M, Frame(M, (0, 0, 35), 'south'), COLS)
            M.auto_connect()
        row = []
        for i, (eye, tgt, fov, lab) in enumerate(VIEWS):
            im = shot(M, CROP, eye, tgt, fov, f'{nm}｜{lab}', time='night' if lab == '夜' else 'day')
            row.append(im)
        montage(row, HERE / f'shots/swatch_{nm}.png', columns=3)
        cells += row
        print(nm, M.usage((8, 12, 35, 31, 16, 39)))
    montage(cells, HERE / 'shots/swatch_compare.png', columns=3)


if __name__ == '__main__':
    import schemes
    run(schemes.SCHEMES, sys.argv[1:] or list(schemes.SCHEMES))
