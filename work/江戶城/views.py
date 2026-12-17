"""玩家視角近景一批。python3 views.py [name...]"""
import sys
import build, finish, shots
from core import *
build.run(); finish.fast_connect()
V = {
    'approach': dict(region=(20, 2, 60, 140, Y - 1, Z - 1), eye=(80.5, GS + 2.6, 158), target=(80, 30, 100), fov=70, title='外堤上望向土橋與高麗門'),
    'masu': dict(region=(50, 2, 80, 130, Y - 1, Z - 1), eye=(70.5, GS + 2.6, 121), target=(98, 22, 114), fov=70, title='枡形內：櫓門'),
    'bailey': dict(region=(40, 2, 20, 140, Y - 1, 140), eye=(112.5, GS + 2.6, 112), target=(82, 38, 60), fov=70, title='本丸：從櫓門口望天守'),
    'stairs': dict(region=(50, 2, 20, 130, Y - 1, 130), eye=(89.5, GS + 2.6, 101.5), target=(89, 28, 72), fov=72, title='登城石階與附櫓'),
    'goten': dict(region=(20, 2, 70, 80, Y - 1, 130), eye=(63.5, GS + 2.6, 99.5), target=(48, 18, 91), fov=65, title='本丸御殿'),
    't1in': dict(region=(60, 26, 40, 100, 36, 74), eye=(66.5, 29.6, 44.5), target=(90, 29, 66), fov=75, title='天守一層內部'),
    't5in': dict(region=(70, 58, 50, 90, 67, 62), eye=(76.5, 61.6, 54.5), target=(85, 60, 58), fov=80, title='天守五層（最上層）'),
    'corner': dict(region=(0, 2, 0, 80, Y - 1, 80), eye=(14, GS + 6, 3), target=(40, 26, 38), fov=60, title='西北角：三重櫓與石垣'),
    'night': dict(region=(0, 2, 0, X - 1, Y - 1, Z - 1), eye=(150, 40, 175), target=(80, 34, 70), fov=55, title='夜景', time_='night'),
}
for k in (sys.argv[1:] or V):
    v = dict(V[k]); r = v.pop('region')
    sc = shots.scene(r)
    shots.shoot(sc, f'shots/v_{k}.png', v.pop('eye'), v.pop('target'), size=(1400, 860), note=False, **v)
