import sys; sys.path.insert(0,'.')
import build, core, shots
build.run()
which = sys.argv[1:] or ['t', 'y']
if 't' in which:
    sc = shots.scene((40, 2, 20, 130, core.Y - 1, 130))
    shots.shoot(sc, 'shots/tenshu_now.png', (118, 40, 118), (80, 45, 58), fov=55, size=(1400, 1260), title='天守：破風格子、軒裏椽頭、翹角、石落', note=False, ss=2)
if 'y' in which:
    sc = shots.scene((95, 2, 95, core.X - 1, core.Y - 1, core.Z - 1))
    shots.shoot(sc, 'shots/yagura_now.png', (150, 26, 150), (121, 25, 122), fov=50, size=(900, 800), title='三重櫓', note=False, ss=1)
