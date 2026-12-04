"""第三輪：翼角試片（上一輪翼角只做了一版就定案，這一輪用「形狀與狀態」的語彙補做比較）。
用法：python corner_r3.py            → shots/r3_corner_compare.png（現況／A／B／C／D，遠近兩個視角＋夜景）
rebuild.py 會匯入這裡的 corner_extra() 把定案套到四個下簷翼角。

座標：cx,cz 是角柱；sx,sz 是往屋外的方向（±1）；y 是斗拱下層（下簷 15）。
對角線上的格子 d1..d4 = (1,1)…(4,4)：d1 角科根部（y+1 金塊）、d2 第二跳（y 金格升板、y+1 青樓梯）、
d3 挑檐枋轉角（y+1 青綠半磚，下方是空的）、d4 角梁頭（y+2 掛著原有的風鐸）。
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SK = HERE.parents[1] / '.claude/skills/minecraft-bedrock-structure/scripts'
sys.path.insert(0, str(SK))
import numpy as np
from structure_builder import StructureBuilder
from block_textures import TextureLibrary
from closeup_render import Scene, Camera, render, montage, _py

META = HERE.parent / 'mojang-blocks.json'
BASE = HERE / 'out/jinluan_hall_v2.mcstructure'       # 第二輪定案（翼角只有金塊＋金格升板）
LIB = TextureLibrary(HERE.parent / '_mc_cache')

SCHEMES = {
    'now': '現況（第二輪）',
    'A': 'A 量體：對角線上一路實心方塊，讓角梁從下面看得到',
    'B': 'B 垂掛：挑檐枋轉角下吊一根「頭朝下的避雷針」當垂蓮柱',
    'C': 'C 光：同一個位置改吊燈籠，翼角夜裡有一個光點',
    'D1': 'D1 鏈＋燈籠：C 的光往下放一格，用鏈吊著（定案）',
    'D2': 'D2 鏈＋銅燈籠',
    'D3': 'D3 鏈＋頭朝下的避雷針：B 的垂飾加長',
}


def corner_extra(M, cx, cz, sx, sz, y, scheme='D1'):
    b = M.block
    P = lambda dx, dz, yy, blk: M.put(cx + sx * dx, yy, cz + sz * dz, blk)
    if scheme == 'A':
        P(2, 2, y, b('waxed_chiseled_copper'))
        P(3, 3, y + 1, b('gold_block'))
    elif scheme == 'B':
        P(3, 3, y, b('waxed_lightning_rod', facing_direction=0))
    elif scheme == 'C':
        P(3, 3, y, b('lantern', hanging=True))
    elif scheme in ('D1', 'D2', 'D3'):
        air = b('air')
        assert all(int(M.blocks[cx + sx * 3, yy, cz + sz * 3]) == air for yy in (y, y - 1)), '翼角下方不是空的'
        P(3, 3, y, b('iron_chain', pillar_axis='y'))
        P(3, 3, y - 1, {'D1': b('lantern', hanging=True), 'D2': b('waxed_copper_lantern', hanging=True),
                        'D3': b('waxed_lightning_rod', facing_direction=0)}[scheme])


VIEWS = {   # 眼睛、目標、視野角、裁切
    'far': ((4.5, 8.7, 43.5), (11.5, 15.5, 35.5), 62, (0, 4, 20, 30, 30, 50)),
    'near': ((7.5, 8.7, 40.5), (10.6, 15.6, 36.6), 64, (0, 4, 24, 26, 26, 50)),
}


def shot(M, view, title, time='day', size=(700, 460)):
    eye, tgt, fov, crop = VIEWS[view]
    x0, y0, z0, x1, y1, z1 = crop
    pal = [(str(p['name']).split(':')[-1], {k: _py(v) for k, v in p['states'].items()}) for p in M.palette]
    sc = Scene(M.blocks[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1], pal, LIB)
    off = np.array([x0, y0, z0], float)
    return render(sc, Camera(np.array(eye) - off, np.array(tgt) - off, fov), None, size=size, title=title, time=time, note=False)


if __name__ == '__main__':
    names = sys.argv[1:] or ['now', 'A', 'B', 'C', 'D1']
    ims = []
    for nm in names:
        M = StructureBuilder.load(BASE, META)
        if nm != 'now':
            corner_extra(M, 12, 35, -1, 1, 15, nm)
        ims += [shot(M, 'far', SCHEMES[nm]), shot(M, 'near', '近看'), shot(M, 'near', '夜', 'night')]
    out = HERE / 'shots/r3_corner_compare.png'
    montage(ims, out, columns=3)
    print(out)
