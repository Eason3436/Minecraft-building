"""依 blocks.npy / palette.json 繪製整體圖與剖視圖（依方塊資料繪製，非遊戲截圖）。"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import render as R

HERE = Path(__file__).resolve().parent
R.COL[:0] = [
    ('iron_chain', (70, 76, 90)), ('brown_wool', (114, 72, 40)), ('light_gray_wool', (150, 150, 146)), ('red_wool', (170, 40, 36)),
    ('white_wool', (240, 240, 236)), ('yellow_wool', (246, 196, 40)), ('red_carpet', (170, 40, 36)), ('blue_carpet', (54, 64, 160)),
    ('tnt', (200, 60, 50)), ('target', (230, 210, 200)), ('lodestone', (150, 150, 156)), ('fletching', (200, 180, 130)),
    ('smithing', (60, 60, 70)), ('cartography', (150, 120, 90)), ('mangrove_planks', (120, 54, 50)), ('stripped_dark_oak', (82, 62, 40)),
    ('dark_oak_log', (58, 44, 28)), ('polished_basalt', (60, 60, 66)), ('iron_block', (205, 205, 205)), ('coal_block', (25, 25, 25)),
    ('bell', (240, 200, 60)), ('gravel', (130, 124, 120)),
]
for k in ('fence', 'chain', 'bars'):
    pass

FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'


def load():
    a = np.load(HERE / 'blocks.npy')
    a = np.where(a < 0, 0, a)
    names = json.loads((HERE / 'palette.json').read_text(encoding='utf8'))['names']
    return a, names


def label(img, title, notes, bg=(236, 240, 244)):
    f1 = ImageFont.truetype(FONT, 46); f2 = ImageFont.truetype(FONT, 26)
    w, h = img.size
    c = Image.new('RGB', (w, h + 190), bg); c.paste(img, (0, 110))
    d = ImageDraw.Draw(c)
    d.text((36, 26), title, fill=(30, 40, 60), font=f1)
    yy = h + 120
    for line in notes:
        d.text((36, yy), line, fill=(70, 80, 90), font=f2); yy += 34
    return c


def main(tag=''):
    a, names = load()
    # 整體：兩個視角並排
    R.render(a, names, HERE / '_v1.png', view='ne', scale=8)
    R.render(a, names, HERE / '_v2.png', view='sw', scale=8)
    i1 = Image.open(HERE / '_v1.png'); i2 = Image.open(HERE / '_v2.png')
    W = i1.width + i2.width + 40; Hh = max(i1.height, i2.height)
    im = Image.new('RGB', (W, Hh), (236, 240, 244)); im.paste(i1, (0, 0)); im.paste(i2, (i1.width + 40, 0))
    out = label(im, '中古克拉克帆船「聖克拉拉號」　寬 21 × 長 64 × 高 52 格',
                ['左：右舷前方（東北）視角　右：左舷後方（西南）視角。船首朝北（-Z），水線在結構 Y=5。',
                 '依方塊資料繪製，非遊戲截圖；欄杆、燈籠、旗等小物件以簡化方塊表示，海水未畫出。'])
    out.save(HERE / f'overall{tag}.png')
    for p in ('_v1', '_v2'):
        (HERE / f'{p}.png').unlink()
    print(out.size)
    interior_sheet(tag)
    side_check()


CX = 10
X_MAX = 20


def colors(names):
    col, kind, opaque = R.classify(names)
    return col, kind


def ortho_side(a, names, x_from, x_to, px, y_max=None):
    """從 x_from 往 x_to 掃描（相機在 x_from 那側），畫 (z 橫, y 縱)。"""
    col, kind = colors(names)
    Xn, Yn, Zn = a.shape
    y_max = Yn if y_max is None else y_max
    img = np.zeros((y_max * px, Zn * px, 3), np.float32); img[:] = (236, 240, 244)
    step = -1 if x_to < x_from else 1
    for z in range(Zn):
        for y in range(y_max):
            for i, x in enumerate(range(x_from, x_to + step, step)):
                k = a[x, y, z]
                if k:
                    c = col[k] * (1.0 - 0.045 * i) * (0.85 if kind[k] == 2 else 1.0)
                    yy = (y_max - 1 - y) * px; zz = z * px
                    if kind[k] == 2:
                        img[yy + px // 4:yy + px, zz + px // 3:zz + px - px // 3] = c
                    elif kind[k] == 1:
                        img[yy + px - px // 4:yy + px, zz:zz + px] = c
                    else:
                        img[yy:yy + px, zz:zz + px] = c
                        img[yy:yy + px, zz + px - 1] *= 0.8; img[yy + px - 1, zz:zz + px] *= 0.8
                    break
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def ortho_plan(a, names, y_top, y_bot, px):
    """俯視：(z 橫, x 縱)，從 y_top 往下找第一個方塊。"""
    col, kind = colors(names)
    Xn, Yn, Zn = a.shape
    img = np.zeros((Xn * px, Zn * px, 3), np.float32); img[:] = (236, 240, 244)
    for z in range(Zn):
        for x in range(Xn):
            for i, y in enumerate(range(y_top, y_bot - 1, -1)):
                k = a[x, y, z]
                if k:
                    c = col[k] * (1.0 - 0.07 * i)
                    if y == y_bot and kind[k] == 3:
                        c = c * 0.25 + np.array((222, 208, 180)) * 0.75
                    xx = (Xn - 1 - x) * px; zz = z * px
                    if kind[k] == 2:
                        img[xx:xx + px, zz:zz + px] = col[a[x, y - 1, z]] * (1.0 - 0.07 * (i + 1)) if y - 1 >= 0 and a[x, y - 1, z] else (236, 240, 244)
                        img[xx + px // 4:xx + px - px // 4, zz + px // 4:zz + px - px // 4] = c
                    else:
                        img[xx:xx + px, zz:zz + px] = c
                        img[xx:xx + px, zz + px - 1] *= 0.82; img[xx + px - 1, zz:zz + px] *= 0.82
                    break
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


LABELS = {
    'main': [('艏樓倉庫', 10, 17), ('小艇', 10, 28), ('艙口', 10, 39), ('餐室', 10, 48), ('船長室', 10, 55)],
    'upper': [('弓弩手室', 10, 11), ('船鐘', 10, 46), ('領航員艙', 10, 56)],
    'lower': [('看守', 10, 14), ('牢房', 6, 19), ('牢房', 14, 19), ('船員艙', 6, 24), ('船員艙', 14, 24), ('船員艙', 6, 28),
              ('船員艙', 14, 28), ('水手長', 6, 32), ('木匠', 14, 32), ('廚房', 6, 37), ('食堂', 14, 37), ('砲室', 10, 45),
              ('大副室', 6, 55), ('船醫室', 14, 55)],
    'hold': [('纜繩', 10, 18), ('穀倉', 6, 25), ('乾糧', 14, 25), ('酒水', 6, 31), ('蔬果', 14, 31), ('泵房梯井', 10, 37),
             ('貿易貨', 6, 43), ('布匹', 14, 43), ('穀倉', 6, 50), ('火藥庫', 14, 50), ('儲藏', 10, 56)],
}


def annotate(im, labels, px, font):
    im = im.convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for text, x, z in labels:
        cx = z * px + px // 2; cy = (X_MAX - x) * px + px // 2
        w = d.textlength(text, font=font); h = font.size
        d.rounded_rectangle([cx - w / 2 - 6, cy - h / 2 - 4, cx + w / 2 + 6, cy + h / 2 + 6], 6, fill=(255, 255, 255, 205), outline=(60, 60, 70, 255))
        d.text((cx - w / 2, cy - h / 2 - 1), text, fill=(20, 24, 36, 255), font=font)
    return Image.alpha_composite(im, ov).convert('RGB')


def interior_sheet(tag=''):
    a, names = load()
    f2 = ImageFont.truetype(FONT, 28); f3 = ImageFont.truetype(FONT, 28); fl = ImageFont.truetype(FONT, 22)
    side = ortho_side(a, names, CX, X_MAX, 26, y_max=24)
    PX = 25
    plans = [('貨艙 Y3–5：左右各四個隔間（穀倉、乾糧、酒水、蔬果、貿易貨、布匹、火藥庫），中央一格走道', 5, 2, 'hold'),
             ('下甲板 Y7–9：牢房兩間（鐵門＋走道拉桿）、船員艙六間、廚房與食堂、砲室、大副室與船醫室', 9, 6, 'lower'),
             ('主甲板層 Y11–13：艏樓倉庫、小艇、格柵艙口、絞盤、軍官餐室、船長室（書桌、床、書牆、窗台長椅）', 13, 10, 'main'),
             ('上層 Y15–17：上艏樓弓弩手室、後甲板船鐘、領航員艙', 17, 14, 'upper')]
    pims = [(t, annotate(ortho_plan(a, names, yt, yb, PX), LABELS[k], PX, fl)) for t, yt, yb, k in plans]
    pw, ph = pims[0][1].size
    W = max(side.width, pw) + 72
    Hh = 170 + side.height + 50 + len(pims) * (ph + 60) + 90
    c = Image.new('RGB', (W, Hh), (236, 240, 244)); d = ImageDraw.Draw(c)
    d.text((36, 26), '聖克拉拉號　內部剖視', fill=(30, 40, 60), font=ImageFont.truetype(FONT, 46))
    d.text((36, 120), '沿船中線縱剖（拿掉左舷半邊，從左舷看進去；只畫到 Y=23）　← 船首（北）　　船尾（南）→', fill=(50, 60, 80), font=f2)
    c.paste(side, (36, 170))
    y0 = 170 + side.height + 50
    for i, (t, im) in enumerate(pims):
        cy = y0 + i * (ph + 60)
        d.text((36, cy), t, fill=(50, 60, 80), font=f3)
        c.paste(im, (36, cy + 42))
    d.text((36, Hh - 60), '平面圖：左側為船首、上方為右舷（東）；地板以淺色表示以突顯家具。依方塊資料繪製，非遊戲截圖；小物件以縮小方格表示。', fill=(70, 80, 90), font=f2)
    c.save(HERE / f'interior{tag}.png')
    print('interior', c.size)


def side_check():
    a, names = load()
    ortho_side(a, names, 0, 20, 12).save(HERE / 'side_check.png')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
