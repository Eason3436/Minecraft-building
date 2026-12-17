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
    't1in': dict(region=(60, 26, 40, 100, 36, 74), eye=(65.5, 29.6, 43.5), target=(95, 28.5, 44.5), fov=75, title='天守一層：入側的槍架與砲'),
    't1room': dict(region=(60, 26, 40, 100, 36, 74), eye=(73.5, 29.8, 51.5), target=(68, 28, 46), fov=75, title='天守一層：襖隔間的內室與米俵'),
    't2in': dict(region=(60, 34, 40, 100, 44, 74), eye=(71.5, 37.6, 49.5), target=(89, 36, 63), fov=75, title='天守二層：武者溜（金襖、座布團）'),
    't3in': dict(region=(66, 42, 44, 94, 52, 68), eye=(73.5, 45.6, 62.5), target=(82, 44, 49), fov=75, title='天守三層：軍議之間'),
    't5in': dict(region=(70, 58, 50, 90, 67, 62), eye=(83.5, 61.6, 58.5), target=(79, 61, 53), fov=80, title='天守五層：城主座敷與床之間'),
    'jodan': dict(region=(34, 13, 82, 62, 20, 100), eye=(55.5, 17.8, 91.5), target=(39, 17, 91.5), fov=70, title='大廣間：上段之間（屋頂剖開）'),
    'shoin': dict(region=(38, 13, 100, 60, 20, 116), eye=(50.5, 17.8, 110.5), target=(43, 16, 106), fov=75, title='書院：茶室圍爐裏與書齋（屋頂剖開）'),
    'yagura_in': dict(region=(110, 13, 112, 132, 21, 132), eye=(114.5, 16.6, 116.5), target=(128, 15, 128), fov=75, title='三重櫓一層：武具與砲'),
    'pond': dict(region=(28, 8, 40, 70, Y - 1, 100), eye=(55.5, GS + 4.5, 71.5), target=(43, GS, 59), fov=65, title='池泉庭園：太鼓橋與中島'),
    'karesansui': dict(region=(28, 8, 98, 80, Y - 1, 132), eye=(61.5, GS + 4.5, 126.5), target=(51, GS, 118), fov=65, title='枯山水（書院南庭）'),
    'shrine': dict(region=(96, 8, 70, 132, Y - 1, 110), eye=(109.5, GS + 3.5, 93.5), target=(121, GS + 3, 85), fov=65, title='稻荷社與朱鳥居'),
    'bamboo': dict(region=(30, 8, 70, 70, Y - 1, 110), eye=(36.5, GS + 2.6, 103.5), target=(33, GS + 6, 80), fov=70, title='御殿西側竹林'),
    'corner': dict(region=(0, 2, 0, 80, Y - 1, 80), eye=(14, GS + 6, 3), target=(40, 26, 38), fov=60, title='西北角：三重櫓與石垣'),
    'night': dict(region=(0, 2, 0, X - 1, Y - 1, Z - 1), eye=(150, 40, 175), target=(80, 34, 70), fov=55, title='夜景', time_='night'),
}
for k in (sys.argv[1:] or V):
    v = dict(V[k]); r = v.pop('region')
    sc = shots.scene(r)
    shots.shoot(sc, f'shots/v_{k}.png', v.pop('eye'), v.pop('target'), size=(1400, 860), note=False, **v)
