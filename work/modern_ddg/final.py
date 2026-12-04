"""最終交付圖：py -3 final.py overall | cut | side | top | extra | night
輸出在 final/；package.py 會把它們複製到交付目錄。"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from core import *
import build
import shots
from block_textures import _font
from closeup_render import Camera, render

NAME = '現代級飛彈驅逐艦'
SIZE = f'寬 {X} × 長 {Z} × 高 {Y} 格'
NOTE = '依方塊資料與官方貼圖繪製的透視圖，非遊戲截圖；方塊實體內容與少數特殊外型已簡化。'
OUT = HERE / 'final'
OUT.mkdir(exist_ok=True)


def overall(time_='day', tag='整體渲染'):
    sc = shots.scene_of(M, sea=44)
    # 和參考照片同一個機位（shots.VIEWS['ref'] 的 eye）；畫面拉高到 2000×1400、鏡頭略抬，
    # 讓桅頂雷達完整落在標題列下方、入水的錨鏈也整條在畫面裡（投影範圍 y≈104…1369）。
    v = dict(eye=shots.VIEWS['ref']['eye'], target=(14, 28, 66), fov=37.4)
    shots.shoot(sc, str(OUT / f'{tag}.png'), v['eye'], v['target'], v['fov'], size=(2000, 1400), ss=1, time_=time_,
                title=f'{NAME}（舷號 138）　{SIZE}' + ('　夜景' if time_ == 'night' else ''), note=True)


# ---------------------------------------------------------------- 剖視圖（有編號標註）
# 標註點用結構座標；x 取中線往左舷兩格（艙內），桅頂與甲板上的東西取實際位置。
FRONT = [
    ('錨鏈艙', (CX - 1, 15, 27)), ('帆纜庫', (CX - 1, 19, 27)), ('AK-130 雙管主砲', (CX + 1, 25.5, 40)), ('揚彈筒', (CX + 1, 17.5, 40)),
    ('主砲彈藥庫', (CX - 2, 11, 45)), ('前防空飛彈發射架', (CX + 1, 29, 54)), ('前轉鼓彈庫', (CX + 1, 21, 58)), ('聲納控制室', (CX - 2, 15, 62)),
    ('聲納機房', (CX - 2, 11, 58)), ('聲納罩', (CX + 1, 1.5, 20)), ('反艦飛彈發射筒（左舷那一組）', (CX - 8, 29, 61)), ('官廳', (CX - 2, 27, 67)),
    ('艦長室與軍官艙', (CX - 2, 27, 80)), ('戰情中心', (CX - 2, 31, 74)), ('駕駛室', (CX - 2, 35, 71)), ('海圖室', (CX - 2, 35, 85)),
    ('球形雷達罩', (CX + 1, 41.5, 75)), ('主桅與對空搜索雷達', (CX + 1, 66, 89)), ('士兵住艙（上下兩層）', (CX - 2, 17, 75)), ('前梯塔（艙底通到駕駛室）', (CX + 1, 23, 91)),
    ('損管中心', (CX - 2, 15, 97)), ('前泵艙', (CX - 2, 7, 95)), ('士兵餐廳與廚房', (CX - 2, 19, 109)), ('前主機艙（蒸汽渦輪、減速齒輪）', (CX - 2, 9, 109)),
    ('油水櫃（不進人）', (CX - 2, 7, 60)),
]
REAR = [
    ('一號鍋爐艙', (CX - 2, 9, 127)), ('煙道與煙囪', (CX + 1, 38, 126)), ('二號鍋爐艙', (CX - 2, 9, 144)), ('住艙層（鍋爐艙上方）', (CX - 2, 19, 144)),
    ('航空待命室', (CX - 2, 27, 140)), ('航空管制室', (CX - 2, 31, 141)), ('後桅', (CX + 1, 47, 140)), ('機庫（兩層樓高）', (CX - 2, 29, 155)),
    ('後主機艙', (CX - 2, 9, 160)), ('直升機甲板與艦載直升機', (CX + 1, 30.5, 176)), ('後梯塔', (CX + 1, 15, 176)), ('柴油發電機間、配電室', (CX - 2, 15, 183)),
    ('軸隧', (CX - 2, 7, 192)), ('糧食庫（冷藏、乾貨）', (CX - 2, 15, 196)), ('反潛火箭彈藥庫', (CX - 2, 19, 196)), ('反潛火箭發射器', (CX - 5, 23.5, 199)),
    ('後防空飛彈發射架', (CX + 1, 21.5, 214)), ('後轉鼓彈庫', (CX + 1, 13, 214)), ('舵機艙', (CX - 2, 15, 229)), ('俥葉與舵', (CX - 5, 5, 227)),
]


def project(cam, size, p):
    w, h = size
    focal = (h / 2) / math.tan(math.radians(cam.fov) / 2)
    rel = np.array(p, float) - cam.eye
    zc = rel @ cam.f
    return w / 2 + focal * (rel @ cam.r) / zc, h / 2 - focal * (rel @ cam.u) / zc


def badge(d, cx, cy, n, r=17):
    d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(255, 255, 255, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(196, 40, 40, 255))
    f = _font(int(r * 1.25))
    t = str(n)
    box = d.textbbox((0, 0), t, font=f)
    d.text((cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2), t, font=f, fill=(255, 255, 255, 255))


def annotated(im, cam, title, labels):
    """在渲染圖上畫編號，圖下方接一條圖例。"""
    w, h = im.size
    d = ImageDraw.Draw(im, 'RGBA')
    f = _font(38)
    box = d.textbbox((0, 0), title, font=f)
    d.rectangle([0, 0, w, box[3] + 30], fill=(0, 0, 0, 130))
    d.text((20, 12), title, font=f, fill=(255, 255, 255, 255))
    pts = []
    for i, (_, p) in enumerate(labels, 1):
        x, y = project(cam, (w, h), np.array(p, float) + (0.0, 0.5, 0.5))
        for _ in range(8):                                   # 兩個編號太近就把後畫的往上推
            hit = [q for q in pts if abs(q[0] - x) < 38 and abs(q[1] - y) < 38]
            if not hit:
                break
            y -= 20
        pts.append((x, y))
        badge(d, x, y, i)
    # 圖例
    fl = _font(27)
    rows, row, xcur = [], [], 24
    for i, (text, _) in enumerate(labels, 1):
        tw = d.textbbox((0, 0), text, font=fl)[2] + 44 + 34
        if xcur + tw > w - 16 and row:
            rows.append(row); row, xcur = [], 24
        row.append((xcur, i, text)); xcur += tw
    rows.append(row)
    lh = 46
    strip = Image.new('RGB', (w, len(rows) * lh + 22), (24, 28, 38))
    ds = ImageDraw.Draw(strip, 'RGBA')
    for r, row in enumerate(rows):
        for x0, i, text in row:
            cy = 11 + r * lh + lh // 2
            badge(ds, x0 + 16, cy, i, r=15)
            ds.text((x0 + 40, cy - 19), text, font=fl, fill=(236, 238, 244, 255))
    out = Image.new('RGB', (w, h + strip.size[1]), (24, 28, 38))
    out.paste(im, (0, 0)); out.paste(strip, (0, h))
    return out


def cut():
    """縱剖：把右舷半邊拿掉，從右舷看進去；前後兩段上下排，艙間編號對照下方圖例。"""
    ims = []
    # 兩段用同一個比例（焦距 2290 像素）：後半沒有高桅，畫面矮一點
    for label, zc, zr, labels, size, fov, ty in (('前半（艦艏～前主機艙）', 62, (0, 128), FRONT, (2000, 1270), 31.0, 38.0),
                                                 ('後半（鍋爐艙～艦艉）', 178, (114, 239), REAR, (2000, 1090), 26.8, 30.0)):
        hidden = np.zeros(M.blocks.shape, bool)
        hidden[CX + 1:, :, :] = True
        hidden[:, :, :zr[0]] = True
        hidden[:, :, zr[1]:] = True
        sc = shots.scene_of(M, hidden=hidden)
        cam = Camera((CX + 150, 62, zc), (CX, ty, zc), fov=fov)
        im = render(sc, cam, None, size=size, ss=1, title=None, note=False)
        ims.append(annotated(im, cam, f'{NAME}　內部剖視・{label}　沿中線剖開，移除右舷半邊，由右舷看向左舷', labels))
    w = ims[0].size[0]
    fn = _font(24)
    hn = 44
    total = Image.new('RGB', (w, sum(i.size[1] for i in ims) + 12 + hn), (24, 28, 38))
    y = 0
    for im in ims:
        total.paste(im, (0, y)); y += im.size[1] + 12
    ImageDraw.Draw(total).text((24, y - 6), NOTE + '　床在圖上畫成木箱。', font=fn, fill=(200, 204, 214))
    total.save(OUT / '內部剖視.png')
    print('內部剖視', total.size)


def side():
    """右舷正側面長條全景。"""
    sc = shots.scene_of(M, sea=44)
    shots.shoot(sc, str(OUT / '右舷正側面.png'), (CX + 300, 44, 119), (CX, 31, 119), 19.8, size=(2000, 760), ss=1,
                title=f'{NAME}　右舷正側面　{SIZE}', note=True)


def top():
    """俯視：前後兩段上下排（艦艏朝右、左舷在上）。"""
    sc = shots.scene_of(M, sea=44)
    ims = []
    for label, zc in (('前半', 62), ('後半', 177)):
        ims.append(shots.shoot(sc, None, (CX + 0.3, 330, zc), (CX, 22, zc), 7.7, size=(2000, 620), ss=1,
                               title=f'{NAME}　俯視・{label}（艦艏朝右）', note=len(ims) == 1))
    w, h = ims[0].size
    total = Image.new('RGB', (w, h * 2 + 10), (24, 28, 38))
    total.paste(ims[0], (0, 0)); total.paste(ims[1], (0, h + 10))
    total.save(OUT / '俯視.png')


# ---------------------------------------------------------------- 各層甲板平面（把上面的樓層藏起來往下看）
SEG = {'a': (18, 102), 'b': (98, 170), 'c': (166, 238), 'u': (44, 104), 'v': (100, 196)}
DECKS = [
    (33, '03 甲板（地板 y=33）　駕駛室層', 'u', {'u': '駕駛室（儀表台、羅經、舵輪、艦長席；兩側門通翼台）→ 海圖室 → 梯塔門廳（兩側門通露天走道，走道上的直梯通艦橋頂與主桅）'}),
    (29, '02 甲板（地板 y=29）　戰情中心層', 'uv', {'u': '戰情中心 → 門廳與前梯塔 → 通信室（左舷）、電戰室（右舷）',
                                                 'v': '煙囪 → 近防武器平台（兩舷）→ 航空管制室（隔窗看機庫；直梯通機庫頂）→ 機庫上半、起重梁'}),
    (25, '01 甲板（地板 y=25）　軍官生活層、機庫與直升機甲板', 'uv', {'u': '前防空飛彈發射架（露天）→ 官廳 → 艦長室（左舷）、副長室（右舷）→ 軍官艙、起居室、前梯塔',
                                                                'v': '通風機室（煙囪兩側）→ 航空待命室 → 機庫 → 直升機甲板'}),
    (21, '主甲板層（地板 y=21）　上層建築第一層，兩舷是露天走道', 'uv', {'u': '主砲後方的前甲板室（發射架機械室）→ 辦公室 → 損管站 → 兩舷艙室、前梯塔',
                                                                   'v': '工作間 → 煙囪基座 → 福利社 → 庫房、辦公室 → 後梯塔、損管站 → 反潛火箭發射器（露天）'}),
    (17, '第二甲板（地板 y=17）　住艙與餐廳層', 'abc', {'a': '帆纜庫 → 揚彈筒與待用彈架 → 前轉鼓彈庫 → 士兵住艙、盥洗室 → 醫務室、辦公室、庫房、前梯塔',
                                                   'b': '士兵餐廳與廚房 → 住艙（煙道兩側）→ 士官艙、休息室、盥洗室 → 住艙、洗衣間',
                                                   'c': '航空工作間、庫房、損管站、後梯塔 → 反潛火箭彈藥庫、魚雷工作間 → 後甲板（露天，後防空飛彈發射架）'}),
    (13, '第三甲板（地板 y=13）　住艙、損管與機艙上層走道', 'abc', {'a': '錨鏈艙 → 砲彈搬運間 → 聲納控制室、士官長舖位 → 大通舖 → 損管中心、電工器材、前梯塔',
                                                            'b': '前主機艙上層走道與控制台 → 一號鍋爐艙 → 二號鍋爐艙 → 後主機艙上層走道',
                                                            'c': '柴油發電機間、配電室、後梯塔 → 糧食庫（冷藏、乾貨）→ 後轉鼓彈庫（備彈架）→ 舵機艙'}),
    (9, '第四甲板（地板 y=9）　彈藥庫、機房與機艙中層走道', 'abc', {'a': '主砲彈藥庫 → 聲納機房 → 庫房 → 陀螺儀室、內部通訊配電、前梯塔',
                                                           'b': '前主機艙 → 一號鍋爐艙 → 二號鍋爐艙 → 後主機艙（兩舷走道，中間挑空）',
                                                           'c': '輔機艙（穩定鰭、燃油泵）、後梯塔 → 備品庫 → 後轉鼓彈庫下層'}),
    (5, '艙底層（地板 y=5）　機艙底層、泵艙與軸隧', 'abc', {'a': '油水櫃（不進人）→ 前泵艙、前梯塔底',
                                                     'b': '前主機艙（渦輪、齒輪箱）→ 一號鍋爐艙 → 二號鍋爐艙 → 後主機艙',
                                                     'c': '後梯塔底 → 軸隧（兩根推進軸）'}),
]


def plans(only=None):
    """每層一張：由上往下看、略偏右舷；艦艏朝右、左舷在上（和俯視圖同方向）。"""
    for F, name, segs, cap in DECKS:
        if only and F not in only:
            continue
        ims = []
        size = (1800, 700)
        for k in segs:
            z0, z1 = SEG[k]
            hidden = np.zeros(M.blocks.shape, bool)
            hidden[:, F + 4:, :] = True
            hidden[:, :, :z0] = True
            hidden[:, :, z1:] = True
            sc = shots.scene_of(M, hidden=hidden)
            zc = (z0 + z1) / 2
            dist = 154.0
            vt = max(((z1 - z0) / 2 + 3) / dist / (size[0] / size[1]), 18.5 / dist)
            ims.append(shots.shoot(sc, None, (CX + 35, F + 150, zc), (CX, F + 1, zc), 2 * math.degrees(math.atan(vt)), size=size, ss=1,
                                   title=f'z {z0}–{z1}　由右到左：{cap[k]}', note=False))
        w = size[0]
        f1, f2 = _font(40), _font(24)
        head = Image.new('RGB', (w, 104), (24, 28, 38))
        d = ImageDraw.Draw(head)
        d.text((22, 10), f'{NAME}　{name}', font=f1, fill=(255, 255, 255))
        d.text((24, 64), '把上面的樓層移開往下看；艦艏朝右、左舷在上。' + NOTE, font=f2, fill=(200, 204, 214))
        total = Image.new('RGB', (w, head.size[1] + sum(i.size[1] + 8 for i in ims)), (24, 28, 38))
        total.paste(head, (0, 0))
        y = head.size[1]
        for im in ims:
            total.paste(im, (0, y)); y += im.size[1] + 8
        total.save(OUT / f'甲板平面_y{F:02d}.png')
        print('甲板平面', F, total.size)


def extra():
    sc = shots.scene_of(M, sea=44)
    for key, name in (('sternq', '左後方全景'), ('bowq', '艦艏近看')):
        v = shots.VIEWS[key]
        shots.shoot(sc, str(OUT / f'{name}.png'), v['eye'], v['target'], v['fov'], size=(1800, 1012), ss=1, title=f'{NAME}　{name}', note=True)


if __name__ == '__main__':
    build.run('all')
    for a in sys.argv[1:]:
        if a == 'night':
            overall('night', '夜景')
        elif a.startswith('plans'):
            plans([int(v) for v in a.split(':')[1].split(',')] if ':' in a else None)
        else:
            globals()[a]()
