"""交付用的圖：整體渲染、內部剖視、玩家視角近景（改造前後、夜景）。python final_shots.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from views import shoot, LIB, VIEWS
from closeup_render import Scene, Camera, render, montage, load_structure

OLD = HERE / 'src/structures/liuli_261201/jinluan_hall.mcstructure'
NEW = HERE / 'out/jinluan_hall.mcstructure'
OUT = HERE / 'final'
big, mid = (1600, 1000), (1280, 800)

A, pal = load_structure(NEW)
eye, tgt, fov = VIEWS['whole'][:3]
render(Scene(A, pal, LIB), Camera(eye, tgt, fov), OUT / '整體渲染.png', size=big,
       title='琉璃金鑾殿 1.3｜63 寬 × 56 深 × 45 高｜整體')
hidden = np.zeros(A.shape, bool); hidden[:, 13:, :] = True
render(Scene(A, pal, LIB, hidden=hidden), Camera((60, 46, 64), (31, 5, 25), 50), OUT / '內部剖視.png', size=big,
       title='琉璃金鑾殿 1.3｜內部剖視（隱藏 y≥13：屋頂、梁枋與上層）')
import sys
if '--only-main' in sys.argv:
    raise SystemExit
for nm in ('bay', 'front'):
    cells = [shoot(OLD, nm, 'day', mid, title='改造前'), shoot(NEW, nm, 'day', mid, title='改造後')]
    montage(cells, OUT / f'{VIEWS[nm][4]}_改造前後.png', columns=2)
shoot(NEW, 'corner', 'day', mid, OUT / '西南翼角.png')
shoot(NEW, 'west', 'day', mid, OUT / '西側簷下.png')
shoot(NEW, 'upper', 'day', mid, OUT / '庭院看上簷與匾額.png')
cells = [shoot(OLD, 'upper', 'night', mid, title='改造前｜夜'), shoot(NEW, 'upper', 'night', mid, title='改造後｜夜'),
         shoot(OLD, 'bay', 'night', mid, title='改造前｜夜'), shoot(NEW, 'bay', 'night', mid, title='改造後｜夜')]
montage(cells, OUT / '夜景_改造前後.png', columns=2)
# 第三輪：月台陳設（改造前＝1.1 版，這一帶 1.2 版沒動）
import corner_r3 as C
import terrace_views  # noqa: F401  （登記視角）
from structure_builder import StructureBuilder
Mo, Mn = StructureBuilder.load(OLD, C.META), StructureBuilder.load(NEW, C.META)
cells = []
for v, label in (('over', '月台西側陳設'), ('measure', '嘉量'), ('dial', '日晷')):
    cells += [C.shot(Mo, v, f'{label}｜改造前', size=mid), C.shot(Mn, v, f'{label}｜改造後', size=mid)]
cells += [C.shot(Mo, 'over', '夜｜改造前', 'night', size=mid), C.shot(Mn, 'over', '夜｜改造後', 'night', size=mid)]
montage(cells, OUT / '月台陳設_改造前後.png', columns=2)
print('done')
