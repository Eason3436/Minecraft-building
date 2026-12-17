"""試片：隅棟三種做法，同一視角並排。"""
import importlib
import sys
from PIL import Image

import core
import roof
from closeup_render import montage
outs = []
for st in ('copper', 'tip', 'dark'):
    roof.HIP_STYLE['v'] = st
    core.A[:] = 0
    core.M.secondary[:] = -1
    import build
    for m in build.MODULES:
        if m in sys.modules:
            importlib.reload(sys.modules[m])
    build.run()
    import shots
    sc = shots.scene((55, 25, 30, 110, core.Y - 1, 100))
    o = f'shots/trial_hip_{st}.png'
    shots.shoot(sc, o, (112, 56, 104), (80, 48, 56), fov=45, size=(900, 700), title=f'隅棟：{st}', note=False)
    outs.append(Image.open(o))
montage(outs, 'shots/trial_hip.png', columns=3)
