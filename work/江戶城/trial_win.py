import importlib, sys
from PIL import Image
import core, tenshu
from closeup_render import montage
outs = []
for w in ('spruce_trapdoor', 'iron_bars', 'framed'):
    core.A[:] = 0; core.M.secondary[:] = -1
    import build
    for m in build.MODULES:
        if m in sys.modules: importlib.reload(sys.modules[m])
    sys.modules['tenshu'].WIN['v'] = w
    build.run()
    import shots
    sc = shots.scene((55, 25, 30, 110, core.Y - 1, 100))
    o = f'shots/trial_win_{w}.png'
    shots.shoot(sc, o, (104, 34, 92), (80, 38, 60), fov=50, size=(900, 700), title=f'窗：{w}', note=False)
    outs.append(Image.open(o))
montage(outs, 'shots/trial_win.png', columns=3)
