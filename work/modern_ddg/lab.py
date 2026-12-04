"""試片台：每個細節帶做幾個方向不同的方案，同一個視角並排，日景＋夜景。

    py -3 lab.py number            # 船殼塗裝與舷號
    py -3 lab.py rail window gun … # 可一次跑多個
輸出在 lab/trial_<名稱>.png；評語與定案寫進 build_plan.md 第 6b 節。
"""
import sys

from core import *
import build
import shots
from closeup_render import montage


def fresh(stage, **var):
    """清空後依 VAR 的方案重建到 stage。"""
    reset()
    VAR.clear()
    VAR.update(var)
    return build.run(stage)


def panel(Mx, eye, target, fov, time_='day', title=None, size=(800, 450), sea=24, zclip=None, hide_above=None):
    hidden = None
    if zclip or hide_above is not None:
        hidden = np.zeros(Mx.blocks.shape, bool)
        if zclip:
            hidden[:, :, :zclip[0]] = True
            hidden[:, :, zclip[1]:] = True
        if hide_above is not None:
            hidden[:, hide_above:, :] = True
    sc = shots.scene_of(Mx, sea=sea, hidden=hidden)
    return shots.shoot(sc, None, eye, target, fov, size=size, ss=1, time_=time_, title=title)


def sheet(name, images, columns):
    out = str(HERE / 'lab' / f'trial_{name}.png')
    montage(images, out, columns=columns)
    print('→', out)


# ------------------------------------------------------------------ 1 船殼塗裝與舷號
def t_number():
    ims = []
    for v, label in (('A', 'A 黑字'), ('B', 'B 亮白字＋黑陰影'), ('C', 'C 深灰字')):
        fresh('hull', number=v, porthole='glass' if v != 'C' else 'button')
        ims.append(panel(M, (58, 24, 8), (16, 17, 34), 34, title=label, zclip=(0, 90)))
        ims.append(panel(M, (30, 15.6, 12), (15, 16.5, 27), 60, title=label + '（小艇上近看）', zclip=(0, 90)))
    sheet('number', ims, 2)


# ------------------------------------------------------------------ 2 欄杆與甲板邊緣
def t_rail():
    ims = []
    for v, label in (('A', 'A 鐵柵連續'), ('B', 'B 立柱＋兩道鏈索'), ('C', 'C 淺灰玻璃片')):
        fresh('deck', rail=v)
        ims.append(panel(M, (CX + 11.5, 23.62, 94), (CX + 12.6, 22.9, 108), 70, title=label + '（主甲板走道）', zclip=(60, 150)))
        ims.append(panel(M, (62, 27, 92), (22, 26, 100), 40, title=label + '（海上 35 格外）', zclip=(50, 150)))
    sheet('rail', ims, 2)


# ------------------------------------------------------------------ 3 艦橋窗帶
def t_window():
    ims = []
    for v, label in (('A', 'A 黑玻璃整塊平貼'), ('B', 'B 玻璃片內縮＋遮陽簷'), ('C', 'C 同 B＋艙內紅色夜燈')):
        fresh('deck', window=v)
        for time_ in ('day', 'night'):
            ims.append(panel(M, (CX + 4.5, 27.62, 50), (CX + 1, 34.5, 66), 62, time_=time_, title=f'{label}（前甲板室頂，{time_}）', zclip=(30, 110)))
        ims.append(panel(M, (58, 40, 28), (15, 33, 72), 26, title=label + '（右舷艏方遠看）', zclip=(30, 110)))
    sheet('window', ims, 3)


# ------------------------------------------------------------------ 4 主砲
def t_gun():
    import weapons
    fresh('hull')
    spots = (('A', 'A 素面八角箱＋末地燭砲管', 66), ('B', 'B 圓頂＋陰影縫＋鏈條砲管', 92), ('C', 'C 內收下緣＋深色防盾＋套筒', 118))
    for v, _, zc in spots:
        weapons.ak130(zc, 22, v)
    ims = []
    for v, label, zc in spots:
        ims.append(panel(M, (CX + 13, 26.5, zc - 15), (CX, 23.5, zc - 2), 50, title=label + '（艏側 20 格）', zclip=(zc - 20, zc + 12), sea=0))
        ims.append(panel(M, (CX + 3.5, 23.62, zc - 19), (CX, 24, zc), 60, title=label + '（甲板上正前方）', zclip=(zc - 20, zc + 12), sea=0))
        ims.append(panel(M, (CX + 13, 26.5, zc - 15), (CX, 23.5, zc - 2), 50, time_='night', title=label + '（夜）', zclip=(zc - 20, zc + 12), sea=0))
    sheet('gun', ims, 3)


# ------------------------------------------------------------------ 5 反艦飛彈筒
def t_ssm():
    import weapons
    fresh('hull')
    spots = (('A', 'A 4×4 白箱階梯抬高', 60), ('B', 'B 2×2 骨塊圓筒＋半磚修順＋鐵柵托架', 86), ('C', 'C 2×2 石英柱＋箍環＋白色托架', 112))
    for v, _, zf in spots:
        weapons.kt190(7, zf, 22, v)
    ims = []
    for v, label, zf in spots:
        ims.append(panel(M, (CX + 22, 27, zf - 8), (CX + 8, 25, zf + 6), 45, title=label + '（右舷艏方）', zclip=(zf - 6, zf + 22), sea=0))
        ims.append(panel(M, (CX + 30, 25, zf + 7), (CX + 8, 25, zf + 7), 45, title=label + '（正側面）', zclip=(zf - 6, zf + 22), sea=0))
    sheet('ssm', ims, 2)


# ------------------------------------------------------------------ 5b 飛彈筒定案＋其他武器的試片台
def t_arms():
    import weapons
    fresh('hull')
    weapons.kt190(7, 60, 22, 'D')
    weapons.shtil(84, 22, 'A'); weapons.shtil(92, 22, 'B')
    weapons.rbu(CX - 4, 22, 102, 'A'); weapons.rbu(CX, 22, 102, 'B'); weapons.rbu(CX + 4, 22, 102, 'C')
    weapons.kashtan(CX, 22, 112, 'e')
    weapons.torpedo(9, 22, 118)
    weapons.decoy(CX + 2, 22, 134, 'e')
    weapons.ak130(150, 22, 'D')
    M.auto_connect()
    ims = [panel(M, (CX + 22, 27, 52), (CX + 8, 25, 66), 45, title='飛彈筒 D（右舷艏方）', sea=0, zclip=(50, 82)),
           panel(M, (CX + 30, 25, 67), (CX + 8, 25, 67), 45, title='飛彈筒 D（正側面）', sea=0, zclip=(50, 82)),
           panel(M, (CX + 7, 23.62, 80), (CX, 24, 88), 55, title='防空發射架 A 直立（左）／B 水平導軌（右）', sea=0, zclip=(78, 98)),
           panel(M, (CX + 1, 23.62, 109), (CX, 23, 102), 60, title='反潛火箭 A 發射器／B 骨塊／C 鏤空書架', sea=0, zclip=(96, 108)),
           panel(M, (CX + 7, 24.5, 107), (CX, 23.5, 112), 50, title='近防系統', sea=0, zclip=(105, 117)),
           panel(M, (CX + 16, 25, 114), (CX + 10, 23, 122), 55, title='雙聯魚雷管', sea=0, zclip=(112, 132)),
           panel(M, (CX + 8, 23.62, 131), (CX + 2, 22.5, 134.5), 50, title='干擾彈發射箱', sea=0, zclip=(128, 140)),
           panel(M, (CX + 13, 26.5, 135), (CX, 23.5, 148), 50, title='主砲 D（定案）', sea=0, zclip=(128, 160))]
    sheet('arms', ims, 2)


# ------------------------------------------------------------------ 6 桅頂平板雷達（裝在真的桅上看）
def t_radar():
    ims = []
    for v, label in (('A', 'A 鐵柵桁架'), ('B', 'B 鐵活板門薄板'), ('C', 'C 樓梯拼的實心斜板'), ('D', 'D 實心斜板＋板面格柵')):
        fresh('sensors', radar=v)
        ims.append(panel(M, (CX + 14, 60, 62), (CX, 66, 88), 34, title=label + '（右舷艏方 30 格）', zclip=(60, 110), sea=0))
        ims.append(panel(M, (CX + 70, 30, 20), (CX, 56, 88), 30, title=label + '（海上 100 格外）', zclip=(40, 130)))
        ims.append(panel(M, (CX + 70, 30, 20), (CX, 56, 88), 30, time_='night', title=label + '（夜）', zclip=(40, 130)))
    sheet('radar', ims, 3)


# ------------------------------------------------------------------ 7 甲板小物件試片台
def t_small():
    import deckgear as G
    fresh('hull')
    y = 22
    xs = (CX - 5, CX, CX + 5)
    for v, x in zip('ABC', xs):
        G.bollard(x, y, 60, 'x', v)
        G.capstan(x, y, 72, v)
        G.raft(x, y, 84, 'x', 2, v)
        G.vent(x, y, 96, v, h=1 if v != 'B' else 2)
        G.hatch(x, y, 108, v)
        G.lamp(x, y, 120, v)
    # 其他不分方案、只確認長相的東西：靠牆的消防站、救生圈、百葉、艙壁燈、置物箱、船鐘
    for x in range(CX - 6, CX + 7):
        for yy in (y, y + 1, y + 2):
            put(x, yy, 133, B('white_concrete'))
    G.fire_station(CX - 4, y, 132, 's', reel_dz=0); put(CX - 3, y + 1, 132, grind('side', 0))
    G.life_ring(CX - 1, y + 1, 132, 's')
    G.louvre(CX + 1, y + 2, 132, 's')
    G.wall_light(CX + 3, y + 2, 133)
    G.locker(CX + 5, y, 132)
    put(CX + 3, y, 131, B('bell', attachment='standing', direction=0))
    M.auto_connect()
    def shot(z, title, time_='day', dist=5.5):
        return panel(M, (CX + 0.5, 24.2, z - dist), (CX + 0.5, 22.6, z), 62, time_=time_, title=title, sea=0, zclip=(z - 9, z + 4), size=(960, 480))
    ims = [shot(60, '繫纜樁 A 牆柱／B 黑蠟燭／C 重核（由右到左）'), shot(72, '絞盤 A 砂輪／B 磁石＋壓板／C 錨機組合（由右到左）'),
           shot(84, '救生筏 A 骨塊／B 石英柱／C 架高骨塊（由右到左）'), shot(96, '通風筒 A 灰蘑菇／B 漏斗／C 白蘑菇（由右到左）'),
           shot(108, '艙口 A 鐵活板門／B 鐵壓板／C 日光感測器（由右到左）'), shot(120, '照明 A 提燈柱／B 末地燭柱／C 蛙明燈（由右到左）'),
           shot(120, '照明（夜）', time_='night', dist=9), shot(133, '艙壁配件：置物箱、艙壁燈、百葉、救生圈、消防站（由左到右）', dist=7)]
    sheet('small', ims, 2)


TRIALS = {k[2:]: v for k, v in list(globals().items()) if k.startswith('t_')}

if __name__ == '__main__':
    for name in sys.argv[1:]:
        TRIALS[name]()
