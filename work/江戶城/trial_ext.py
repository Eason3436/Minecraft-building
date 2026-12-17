"""試片：外觀細節三方案並排（三重櫓東南）。"""
import importlib, sys
from PIL import Image
import core
from closeup_render import montage
OPTS2 = [('A 原版（無細節）', dict(hafu='plain', eave='none', corner='none', win_deco='none')),
        ('B 只加破風格子＋軒裏', dict(hafu='lattice', eave='rafter', corner='none', win_deco='none')),
        ('C 全加（翹角＋突上戶＋窗台）', dict(hafu='lattice', eave='rafter', corner='up', win_deco='hood_sill'))]
OPTS = [('D 格子＋軒裏＋翹角', dict(hafu='lattice', eave='rafter', corner='up', win_deco='none')),
        ('E D＋突上戶（只有窗楣）', dict(hafu='lattice', eave='rafter', corner='up', win_deco='hood')),
        ('F D＋白窗台', dict(hafu='lattice', eave='rafter', corner='up', win_deco='sill_white'))]
import sys as _s
if len(_s.argv) > 1 and _s.argv[1] == 'abc':
    OPTS = OPTS2
TAG = 'abc' if OPTS is OPTS2 else 'def'
outs = []
for i, (name, v) in enumerate(OPTS):
    core.A[:] = 0; core.M.secondary[:] = -1
    core.VAR.update(v)
    import build
    for m in build.MODULES:
        if m in sys.modules: importlib.reload(sys.modules[m])
    build.run()
    import shots
    sc = shots.scene((95, 2, 95, core.X - 1, core.Y - 1, core.Z - 1))
    o = f'shots/trial_ext_{TAG}{i}.png'
    shots.shoot(sc, o, (150, 26, 150), (121, 25, 122), fov=50, size=(800, 760), title=name, note=False)
    outs.append(Image.open(o))
montage(outs, f'shots/trial_ext_{TAG}.png', columns=3)
