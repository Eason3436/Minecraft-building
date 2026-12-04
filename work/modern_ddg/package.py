"""現代級飛彈驅逐艦：驗證四個分件 → 打包行為包 → 使用說明 → 交付圖與預覽圖。

    py -3 package.py            → structures/現代級飛彈驅逐艦/
之後再跑（順序固定）：
    py -3 tools/building_placer/register_pack.py structures/現代級飛彈驅逐艦/現代級飛彈驅逐艦.mcpack
    py -3 tools/building_placer/build.py

分件要先用  py -3 build.py --stage all --save  存好；這支會重建一次模型，確認 out/ 裡的檔案和現在的生成器一致。
"""
import hashlib
import io
import json
import shutil
import sys
import uuid
import zipfile
from collections import Counter

import numpy as np

from core import *                      # M, A, W2, X, Y, Z, CX, WL, VER, META, HERE, ROOT …
import mini_nbt                         # core 已把 skill 的 scripts 加進 sys.path
import hull
import lighting
import redcheck
import verify

NAME = '現代級飛彈驅逐艦'
NS = 'ddg138_261204'
FN = 'ddg138'
TICK = 'ddg138_build'
OUT = HERE / 'out'
DEST = ROOT / 'structures' / NAME
VERSION = [1, 0, 0]
ENGINE = [1, 26, 60]
SEA = 62
ORIGIN_Y = SEA - WL                     # 海面水方塊 Y=62 時，結構原點的 Y
START = (CX + 3, 24, 30)                # 艦艏甲板上的出發點（可達性檢查用）
DESC = ('現代級（956EM 型，舷號 138）飛彈驅逐艦，1 公尺約 1.5 格，停在海面上：雙管主砲、前後防空飛彈發射架、兩組四聯裝反艦飛彈筒、'
        '球形雷達罩與高桅、寬煙囪、機庫與直升機甲板；艙內八層都走得進去（駕駛室、戰情中心、官廳、住艙、餐廳、彈藥庫、鍋爐艙、主機艙、舵機艙）。'
        f'原點 Y＝海面 Y−{WL}。')

# 導覽傳送：函式名、說明、站立格（腳的位置）、面向的點
TOUR = [
    ('goto_bow', '艦艏甲板，面向主砲與艦橋', (17, 24, 30), (14, 27, 60)),
    ('goto_bridge', '駕駛室，面向艦艏', (14, 34, 71), (14, 35, 40)),
    ('goto_roof', '艦橋頂（球形雷達罩旁），面向主桅', (14, 38, 80), (14, 45, 89)),
    ('goto_cic', '戰情中心', (14, 30, 75), (14, 31, 66)),
    ('goto_wardroom', '官廳', (14, 26, 64), (14, 27, 70)),
    ('goto_mess', '士兵餐廳', (14, 18, 108), (14, 19, 117)),
    ('goto_magazine', '主砲彈藥庫', (14, 10, 42), (14, 11, 36)),
    ('goto_engine', '前主機艙（艙底）', (14, 6, 109), (10, 7, 107)),
    ('goto_boiler', '一號鍋爐艙（艙底，面向爐前）', (14, 6, 127), (14, 8, 121)),
    ('goto_hangar', '機庫，面向直升機甲板', (14, 26, 155), (14, 27, 175)),
    ('goto_flight', '直升機甲板後端，面向直升機與機庫', (14, 26, 187), (14, 28, 170)),
    ('goto_steering', '舵機艙', (13, 14, 229), (14, 15, 225)),
    ('goto_stern', '艦尾甲板，面向後防空飛彈發射架', (14, 18, 225), (14, 20, 214)),
]
VIEW = ('goto_view', '右舷艦艏上空（和參考照片同一個角度；先進入飛行狀態再用）', (100, 62, -62), (14, 24, 62))

PREVIEWS = [   # (來源, 名稱)
    ('final/右舷正側面.png', '右舷正側面'), ('final/俯視.png', '俯視_前半與後半'), ('final/左後方全景.png', '左後方全景'),
    ('final/艦艏近看.png', '艦艏近看'), ('final/夜景.png', '夜景'), ('lab/inside.png', '艙內實景八張'),
    ('final/甲板平面_y33.png', '甲板平面_03甲板_駕駛室層'), ('final/甲板平面_y29.png', '甲板平面_02甲板_戰情中心層'),
    ('final/甲板平面_y25.png', '甲板平面_01甲板_官廳與機庫'), ('final/甲板平面_y21.png', '甲板平面_主甲板層'),
    ('final/甲板平面_y17.png', '甲板平面_第二甲板_住艙與餐廳'), ('final/甲板平面_y13.png', '甲板平面_第三甲板'),
    ('final/甲板平面_y09.png', '甲板平面_第四甲板_彈藥庫與機艙'), ('final/甲板平面_y05.png', '甲板平面_艙底層'),
    ('lab/trial_number.png', '試片_舷號塗裝'), ('lab/trial_rail.png', '試片_欄杆'), ('lab/trial_window.png', '試片_艦橋窗帶'),
    ('lab/trial_gun.png', '試片_主砲'), ('lab/trial_ssm.png', '試片_反艦飛彈筒'), ('lab/trial_arms.png', '試片_防空飛彈_反潛火箭_近防'),
    ('lab/trial_radar.png', '試片_桅頂雷達'), ('lab/trial_small.png', '試片_甲板小物件'),
]


def rel(v):
    """整數或 .5 → 指令的相對座標寫法（~、~14、~-61.5）。"""
    v = float(v)
    return '~' if v == 0 else ('~' + (str(int(v)) if v == int(v) else str(v)))


# ------------------------------------------------------------------ 驗證
def validate():
    info = {}
    odd, lone = redcheck.main()                     # 這裡會 build.run('all')；之後 A 就是完整模型
    assert not odd and not lone, (odd, lone)
    names, states = verify.tables()
    saved = np.load(OUT / 'model.npz')
    assert np.array_equal(saved['blocks'], A) and np.array_equal(saved['secondary'], W2), \
        'out/ 裡的模型和現在的生成器不一致，先跑 py -3 build.py --stage all --save'
    assert hull.check_watertight() == 0
    assert not lighting.dark_cells().any()

    # 統計
    c = Counter()
    for k, n in zip(*np.unique(A[A > 0], return_counts=True)):
        c[names[int(k)]] += int(n)
    info['lights'] = sum(c.pop(n) for n in [n for n in c if n.startswith('light_block')])
    info['blocks'] = sum(c.values())
    info['kinds'] = len(c)
    info['top'] = c.most_common(6)
    info['count'] = c
    info['void'] = int((A == -1).sum())
    info['top_y'] = int(np.argwhere(A > 0)[:, 1].max())
    assert info['top_y'] == Y - 1, info['top_y']
    assert c['white_concrete'] / info['blocks'] < 0.6
    assert 'water' not in c and 'flowing_water' not in c

    # 次層只放水，而且只在水線以下
    water = [i for i, n in enumerate(names) if n == 'water']
    wl = np.argwhere(W2 >= 0)
    assert len(wl) == 0 or (len(water) == 1 and set(np.unique(W2[W2 >= 0]).tolist()) == {water[0]} and int(wl[:, 1].max()) <= WL)
    info['waterlogged'] = len(wl)
    assert len(M.positions) == 0                    # 不帶方塊實體資料

    # 支撐與可達
    bad = verify.support(names, states)
    assert not bad, bad
    seen, stand = verify.reach(names, states, START)
    info['reach'] = int(seen.sum())
    for fn, label, p, look in TOUR:
        assert seen[p] and stand(*p), (fn, p)
    vx, vy, vz = VIEW[2]
    assert not (0 <= vx < X and 0 <= vz < Z)        # 全景點在結構外的半空中
    info['levers'] = c['lever']
    info['iron_doors'] = c['iron_door'] // 2
    info['wood_doors'] = c['pale_oak_door'] // 2
    info['beds'] = c['bed'] // 2
    info['rods'] = c['waxed_lightning_rod']
    assert c['lightning_rod'] == 0                  # 沒上蠟的會氧化變色

    # 四個分件：重新解析、對官方表、拼回去要等於完整模型
    pieces = json.loads((OUT / 'pieces.json').read_text(encoding='utf-8'))
    assert [p['offset'][2] for p in pieces] == [0, 64, 128, 192]
    back_a = np.full(A.shape, -9, np.int32)
    back_w = np.full(A.shape, -9, np.int32)
    pal0 = None
    info['pieces'] = []
    for p in pieces:
        path = OUT / p['file']
        raw = path.read_bytes()
        root = mini_nbt.load(raw).compound
        size = [int(v) for v in root['size']]
        z0 = p['offset'][2]
        assert int(root['format_version']) == 1 and size == p['size'] == [X, Y, min(64, Z - z0)], size
        assert len(root['structure_world_origin']) == 3
        st = root['structure']
        layers = st['block_indices']
        pal = st['palette']['default']['block_palette']
        assert len(layers) == 2 and all(len(l) == size[0] * size[1] * size[2] for l in layers)
        assert len(st['entities']) == 0 and len(st['palette']['default']['block_position_data']) == 0
        a = np.array([int(v) for v in layers[0]], np.int32).reshape(size)
        w = np.array([int(v) for v in layers[1]], np.int32).reshape(size)
        assert a.min() >= -1 and a.max() < len(pal) and w.min() >= -1 and w.max() < len(pal)
        key = [(str(b['name']), tuple(sorted((k, str(v)) for k, v in b['states'].items())), int(b['version'])) for b in pal]
        assert all(k[2] == VER for k in key)
        if pal0 is None:
            pal0 = key
        assert key == pal0                           # 四件共用同一份 palette，索引可以直接比
        back_a[:, :, z0:z0 + size[2]] = a
        back_w[:, :, z0:z0 + size[2]] = w
        StructureBuilder.load(path, META)            # 每個方塊名稱與 state 逐項對照官方表，不合法會丟例外
        info['pieces'].append(dict(id=f'{NS}:{p["id"]}', file=p['file'], size=size, offset=p['offset'],
                                   sha=hashlib.sha256(raw).hexdigest(), bytes=len(raw)))
    assert np.array_equal(back_a, A) and np.array_equal(back_w, W2), '分件拼回去和完整模型不一樣'
    assert [k[0] for k in pal0] == [str(b['name']) for b in M.palette]
    info['palette'] = len(pal0)
    return info


# ------------------------------------------------------------------ 打包
def functions():
    f = {}
    f['prepare'] = f'tickingarea add ~ ~ ~ ~{X - 1} ~{Y - 1} ~{Z - 1} {TICK} true\n'
    f['build'] = ''.join(f'structure load {NS}:sec_{i} ~ ~ {rel(z0)}\n' for i, z0 in enumerate(range(0, Z, 64), 1)) \
        + f'tickingarea remove {TICK}\n'
    f['cleanup'] = f'tickingarea remove {TICK}\n'
    for fn, label, p, look in TOUR + [VIEW]:
        # align xyz：先把執行位置對齊到方塊格，再加 0.5 站在格子正中間（不會卡進旁邊的牆）
        f[fn] = (f'execute align xyz run tp @s {rel(p[0] + .5)} {rel(p[1])} {rel(p[2] + .5)} '
                 f'facing {rel(look[0] + .5)} {rel(look[1])} {rel(look[2] + .5)}\n')
    return f


def pack(info):
    mp = HERE / 'manifest.json'                      # UUID 存在工作目錄，重跑沿用
    delivered = DEST / f'{NAME}.mcpack'
    if mp.exists():
        manifest = json.loads(mp.read_text(encoding='utf-8'))
    elif delivered.exists():                         # work/ 不進 git：換了機器就從已交付的包取回 UUID，才是「同一個包的新版」
        with zipfile.ZipFile(delivered) as z:
            manifest = json.loads(z.read('manifest.json'))
    else:
        manifest = {'format_version': 2,
                    'header': {'name': NAME, 'description': DESC, 'uuid': str(uuid.uuid4()), 'version': VERSION,
                               'min_engine_version': ENGINE},
                    'modules': [{'type': 'data', 'uuid': str(uuid.uuid4()), 'version': VERSION}]}
    manifest['header'].update(name=NAME, description=DESC, version=VERSION, min_engine_version=ENGINE)
    manifest['modules'] = [m for m in manifest['modules'] if m['type'] == 'data']
    manifest['modules'][0]['version'] = VERSION
    manifest.pop('dependencies', None)
    assert manifest['header']['uuid'] != manifest['modules'][0]['uuid']
    for u in (manifest['header']['uuid'], manifest['modules'][0]['uuid']):
        uuid.UUID(u)
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

    members = {'manifest.json': json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8')}
    for name, text in functions().items():
        members[f'functions/{FN}/{name}.mcfunction'] = text.encode('utf-8')
    for p in info['pieces']:
        members[f'structures/{NS}/{p["file"]}'] = (OUT / p['file']).read_bytes()
    DEST.mkdir(parents=True, exist_ok=True)
    out = DEST / f'{NAME}.mcpack'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(members, key=lambda n: (n != 'manifest.json', n)):
            z.writestr(n, members[n])
    out.write_bytes(buf.getvalue())
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and z.namelist()[0] == 'manifest.json' and set(z.namelist()) == set(members)
        for n, raw in members.items():
            assert z.read(n) == raw
    info['functions'] = sorted(n for n in members if n.startswith('functions/'))
    return out


# ------------------------------------------------------------------ 使用說明
def readme(info):
    c = info['count']
    ox, oz = 100, 200                                # 說明裡的示範原點
    n = lambda v: f'{v:,}'
    piece_lines = '\n'.join(f'  {p["id"]}　{p["size"][0]}×{p["size"][1]}×{p["size"][2]}　偏移 (0, 0, {p["offset"][2]})　{t}'
                            for p, t in zip(info['pieces'], ('艦艏、主砲、前防空飛彈發射架', '艦橋、主桅、前主機艙、一號鍋爐艙',
                                                           '煙囪、二號鍋爐艙、機庫、直升機甲板', '艉段、後防空飛彈發射架、舵機艙')))
    load_lines = '\n'.join(f'  /structure load {p["id"]} {ox} {ORIGIN_Y} {oz + p["offset"][2]}' for p in info['pieces'])
    import final
    labels = len(final.FRONT) + len(final.REAR)      # 剖視圖上的標註數
    tour_lines = '\n'.join(f'  {FN}/{fn}　{label}' for fn, label, p, look in [VIEW] + TOUR)
    sha_lines = '\n'.join(f'  {p["file"]}　{p["sha"]}' for p in info['pieces'])
    text = f'''{NAME}（舷號 138）— Minecraft 基岩版結構行為包（1.0 版）

【簡介】
依一張舷號 138 的現代級（Sovremenny／956EM 型）驅逐艦照片製作的現代軍艦，比例約 1 公尺＝1.5 格，直接設計成停在海面上（錨泊狀態）。
外觀照著照片看得到的右舷前半做，照片看不到的艦舯後段、艦尾、左舷、水下與全部艙內，依同級艦的資料推測補完。
全艦上下八層艙室都走得進去，每一間都有家具、設備與燈。
附圖：{NAME}_整體渲染.png（和參考照片同一個角度）、{NAME}_內部剖視.png（沿中線剖開、標了 {labels} 個艙室與裝備的名稱）；
「預覽圖」資料夾另有正側面、俯視、艦尾、艦艏近看、夜景、八層甲板的平面圖（標了艙室名稱）、艙內實景，以及製作時的試片比較圖。
附圖依方塊資料與 Mojang 官方貼圖繪製，不是遊戲截圖；床在圖上畫成木箱，少數特殊外型是近似繪製。

【尺寸與結構 ID】
寬 {X} × 長 {Z} × 高 {Y} 格（結構方塊 X={X}、Y={Y}、Z={Z}）。超過單一結構的 64 格上限，所以沿長度切成 4 件，放在同一個包裡：
{piece_lines}
實際方塊 {n(info['blocks'])} 個、{info['kinds']} 種（另有 {n(info['lights'])} 個看不見的光源方塊，見【遊戲內行為】）。
行為包版本 1.0.1；宣告最低版本 1.26.60（遊戲裡顯示 26.60）；方塊名稱與狀態依 Mojang 官方 1.26.60 方塊表核對。
可用建築放置台放置。

【這艘船有什麼】
船殼與塗裝
- 白色船身、紅色船底，水線上露出兩格紅帶；艦艏大外飄用倒樓梯一層層收，舷側有一道折角線；兩舷各有黑色舷號 138。
- 艦艏兩舷錨穴裡各有一具錨，右舷的錨已經放下，錨鏈一路垂到結構最底（錨泊中）；水下有聲納罩、舭龍骨、兩具俥葉與舵。
- 右舷舯部放下一道舷梯到水面；全艦甲板邊緣是立柱加兩道鏈索的欄杆。
武器（都是靜態造型）
- 艦艏 AK-130 雙管主砲一座：圓頂砲塔、深色防盾、砲管套筒，下面有揚彈筒通到彈藥庫。
- 單臂防空飛彈發射架兩座（主砲後方、艦尾甲板），發射架下方各有一座兩層樓高的轉鼓彈庫，十二枚飛彈繞著中柱排成一圈。
- 艦橋兩側各一組四聯裝斜置反艦飛彈發射筒（含托架與燃氣導流板）。
- 煙囪後方兩舷各一座近防武器；艉段主甲板兩座反潛火箭發射器；舯部兩舷各一座雙聯裝魚雷管；四座干擾彈發射箱。
- 這艘是 956EM 構型：只有艦艏一座主砲，原本後主砲的位置改成機庫與後防空飛彈發射架，所以艦尾沒有砲是對的。
感測器與上層建築
- 艦橋頂的大球形雷達罩、六具防空飛彈照射雷達、塔狀主桅（多層平台與橫桁）與桅頂的大型平板對空搜索雷達、導航雷達、後桅。
- 艦橋：內縮的深色窗帶加遮陽簷、兩舷翼台（各有羅經複示器）、左紅右綠航行燈。
- 寬大的單煙囪：黑色煙囪帽、進氣格柵、頂上三對排煙管（中間兩處營火會冒煙）；兩舷吊架上各有小艇；救生筏、通風筒、繫纜樁、錨機、消防站、救生圈。
- 機庫（兩層樓高，門已捲起）與直升機甲板：著艦圈與中線標線、兩舷安全網，甲板上停一架艦載直升機。

【艙內導覽】（y 是結構內的高度；每層地板到地板 4 格、淨高 3 格。平面圖在「預覽圖」資料夾）
03 甲板（地板 y=33）駕駛室層：駕駛室（前窗下的儀表台、羅經、舵輪、艦長席與值更官席、雷達顯示器）→ 海圖室 → 前梯塔門廳。
　駕駛室兩側的門通翼台；門廳兩側的門通露天走道，走道牆上的直梯爬上去是艦橋頂（雷達罩、照射雷達），
　艦橋頂後端是主桅：桅座後面有門可進（雷達機房），桅後三段直梯一路爬到桅頂平台（y=63，全艦走得到的最高點）。
02 甲板（y=29）戰情中心層：戰情中心（前牆的大螢幕、中央的態勢標繪桌、兩排顯控台）、通信室（左舷）、電戰室（右舷）；後段是近防武器平台與航空管制室（隔窗看機庫，室內直梯通機庫頂）。
01 甲板（y=25）軍官生活層：官廳、艦長室（左舷）、副長室（右舷）、軍官艙與起居室；後段是通風機室、航空待命室、機庫、直升機甲板。
主甲板層（y=21）：前甲板室（發射架機械室）、辦公室、損管站、福利社、工作間、庫房；兩舷是露天走道，艉段有反潛火箭發射器。
第二甲板（y=17）住艙與餐廳層：帆纜庫、揚彈筒與待用彈架、前轉鼓彈庫、士兵住艙與盥洗室、醫務室、士兵餐廳與廚房、士官艙與休息室、洗衣間、
　航空工作間、反潛火箭彈藥庫、魚雷工作間；最後面走出去是露天的艦尾甲板（y=17，後防空飛彈發射架）。
第三甲板（y=13）：錨鏈艙、砲彈搬運間、聲納控制室、大通舖、損管中心；舯部是兩間主機艙與兩間鍋爐艙的上層走道與控制台；
　後段是柴油發電機間、配電室、糧食庫（冷藏間用冰磚、乾貨間）、後轉鼓彈庫、舵機艙。
第四甲板（y=9）：主砲彈藥庫、聲納機房、庫房、陀螺儀室；機艙與鍋爐艙的中層走道（中間挑空）；輔機艙、備品庫。
艙底層（y=5）：前泵艙、前主機艙（蒸汽渦輪與減速齒輪）、一號與二號鍋爐艙、後主機艙、軸隧（兩根推進軸一路通到艉部）。
上下樓的路
- 前梯塔：x=14–15、z=88–93，兩道交錯的斜梯從艙底一路通到駕駛室層（八層）。
- 後梯塔：x=14–15、z=173–178，從艙底通到主甲板層（五層）。
- 露天甲板進艙的水密門：主甲板層兩舷 z=54、70、90、108、126、142、158、178，後端中線 z=190；01 甲板兩舷 z=72、90、140；
  02 甲板兩舷 z=88、141；03 甲板 z=72（翼台）與 z=92（門廳）。露天甲板之間有斜梯相連，艦艏甲板、兩舷走道、直升機甲板、艦尾甲板都走得到。
- 直梯：主砲揚彈筒內（彈藥庫 ↔ 第二甲板）、各機艙兩舷（艙底 ↔ 第三甲板）、福利社一路到機庫頂（x=16、z=146）等。
- 水密門是開著的鐵門（{info['iron_doors']} 扇），由門邊牆上扳下的拉桿撐住；把拉桿扳回去門就關上。艙室門是淺色木門（{info['wood_doors']} 扇），關著，用手開。
走不進去的地方（設計如此）：雙層底、油水櫃、艏尖艙、舵機艙下方的空艙、煙囪與雷達罩內部、砲塔與飛彈發射架內部、小艇與直升機內部。

【匯入與啟用】
1. 開啟（雙擊）{NAME}.mcpack，用 Minecraft 匯入。手機：下載後用「分享／開啟方式」選 Minecraft。
2. 建立或編輯世界 → 行為包 → 啟用「{NAME}」。
3. 世界要開啟「作弊」（指令），建議創造模式。只需匯入行為包，不需更換 db 或世界檔。

【放在海上：位置與高度】
- 原點是整艘船包圍盒的最小 X/Y/Z 角（左舷艦艏方向的最下角），不是船中心。船會佔滿從原點往東 {X} 格、往南 {Z} 格、往上 {Y} 格。
- 艦艏朝北（−Z）、艦尾朝南（+Z）；船中線在原點往東 {CX} 格，艦艏尖端在原點往南 2 格。
- 水線在結構內 y={WL} 那一格的頂面，所以「原點 Y＝海面水方塊的 Y − {WL}」。主世界海面是 Y={SEA}，原點 Y 就用 {ORIGIN_Y}。
- 請選開闊的深海：水深至少 12 格（海床在 Y={ORIGIN_Y - 1} 以下），{X}×{Z} 的範圍內沒有島和別的建築。

【放置方法一：建築放置台】
啟用本包後，「建築放置台」的選單會自動列出「{NAME}」。放置台是以那個方塊為中心放船的，
「高度偏移」請設成 {ORIGIN_Y} −（放置台方塊的 Y）：例如放置台放在 Y=63，就設 −12，水線才會對齊海面。

【放置方法二：指令（兩步）】
船長 {Z} 格，比一次能載入的範圍長，所以要先預載區域再放。把下面兩行的 {ox} {ORIGIN_Y} {oz} 一起換成你選的原點（Y 保持 {ORIGIN_Y}）：
  /execute positioned {ox} {ORIGIN_Y} {oz} run function {FN}/prepare
等大約 5 秒，再執行：
  /execute positioned {ox} {ORIGIN_Y} {oz} run function {FN}/build
build 會依序載入四件，並移除 prepare 建立的暫時常載區域（名稱 {TICK}）。
如果出現「區域尚未載入」之類的訊息，再執行一次 prepare、多等幾秒再 build。想取消預載：/function {FN}/cleanup
不要站在船中間直接 /function {FN}/build，那樣會把你腳下當成原點。

【放置方法三：手動分件】
四件都不旋轉、不鏡像、完整性 100%，用同一個原點加上各自的偏移（示範原點 {ox} {ORIGIN_Y} {oz}）：
{load_lines}
也可以 /give @s structure_block，放下後切到「載入」模式輸入上面的完整 ID；離得太遠的分件要走近一點再載入。

【導覽傳送】
放好之後，用和放置時相同的原點執行，就會直接傳到那個位置（只適用沒有旋轉、沒有鏡像的放置）：
  /execute positioned {ox} {ORIGIN_Y} {oz} run function {FN}/goto_bridge
{tour_lines}
用建築放置台放的話，沒旋轉時原點＝（放置台 X − {X // 2}，放置台 Y ＋ 高度偏移，放置台 Z − {Z // 2}）。

【空氣、海水與覆蓋範圍】
- 水線以下、船殼外面的空格存成「保留原狀」（-1，共 {n(info['void'])} 格），放進海裡不會把船邊的海水清掉。
- 船殼裡面是空氣，載入時會把原地的海水清掉，所以艙內是乾的。水下船殼做過洪泛檢查，沒有會進水的縫。
- 水下的錨鏈、俥葉、舵、舭龍骨等 {info['waterlogged']} 個非整塊方塊帶著水（含水方塊），不會在水裡留下空氣泡。
- 水線以上、包圍盒內的空格是空氣，會清掉原本在那裡的方塊，所以請放在空曠的海面。不要對這些結構按「儲存」。
- 這是基岩版行為包，不是 Java 版 schematic，也不是世界存檔，不含 db。

【遊戲內行為與已知簡化】
- 全部是靜態造型：砲不會開火、雷達不會轉、船不會開。
- 防生怪：全艦所有「沒有燈照到、怪物站得住」的格子（雙層底、油水櫃、空艙、夜裡的露天甲板與艙頂）各放了一個亮度 1 的隱形光源方塊
  （light_block_1，共 {n(info['lights'])} 個）。亮度 1 肉眼幾乎看不出來，不擋路，也可以直接在上面放方塊；手上拿著「光源方塊」時才看得到它們。
  判定方式是離線計算的，沒有實機驗證；如果仍有地方生怪，在那裡補一盞燈即可。
- 鍋爐的燃燒器用的是「燃燒中的高爐」，沒有燃料，載入後多半會自己熄掉變成一般高爐，外型不變。
- 木桶（{c['barrel']} 個）、漏斗、發射器、熔爐等容器都是空的；床（{info['beds']} 張）沒有附顏色資料，顏色由遊戲決定；講台上沒有書。
  當機櫃用的雕紋書架，書格圖樣寫在方塊狀態裡、沒有附內容物，若遊戲把它重設成空架，外觀會變成空格架。
- 避雷針（{n(info['rods'])} 根，全部上過蠟，不會氧化變綠）被用來當天線、管線與細桿；雷雨時被雷打到會發出一瞬間的紅石訊號，
  旁邊若有鐵活板門會跟著開合一下，不影響結構。防空飛彈發射架旁的四顆石按鈕是裝飾，按了旁邊的艙蓋會掀一下。
- 開著的水密鐵門都靠拉桿撐住；已檢查過每一根拉桿和它貼住的方塊四周，除了那扇門以外沒有別的會被啟動的東西。
- 尚未實機確認朝向的方塊：砂輪（滅火器、絞盤等，{c['grindstone']} 個）、鐘、鐵砧、講台，以及橫放的避雷針與末地燭哪一端是頭。
  方向若和附圖不同，只是那個小零件轉了向。吊掛的燈籠全部掛在整塊方塊下面；蠟燭、拉桿、按鈕、梯子、壓力板、鐵軌都有合法支撐。
- 樓梯在轉角的接合形狀、玻璃片與鐵柵的連接由遊戲載入後自行更新。

【和參考照片的對照】
照著做的：狹長船身與高艦艏、艦艏外飄與折角線、紅色船底露出的紅帶、舷號位置、錨與入水的錨鏈、圓頂雙管主砲、主砲後方甲板室頂的防空飛彈發射架、
艦橋兩側的四聯裝斜置飛彈筒、逐層後退的艦橋與深色窗帶、艦橋頂的大球形雷達罩與周圍的小雷達、高聳的主桅與桅頂平板雷達、全艦欄杆。
簡化或不同的地方：
- 舷號：照片是白字帶黑色陰影；白字在白色船身上遠看會消失（試過，見預覽圖的試片），所以改成黑字。
- 艦艏外飄是一階一階的，不是照片裡平滑的曲面（方塊的限制）。
- 主桅上的天線、信號旗與纜線只做了主要的幾組；救生筏、小艇、甲板機具的數量與位置是依同級艦資料安排的，不是逐件對照。
- 照片看不到的部分（煙囪以後、艦尾、左舷、水下、艙內）是推測補完；艙內配置合理但不是實艦的艙室圖。

【驗證狀態】
格式驗證通過，尚未在遊戲內實測。
已做的檢查：四個分件重新解析 NBT（格式版本、尺寸、兩層索引的長度與範圍、palette 型別）、每個方塊名稱與狀態對照官方方塊表、
四件拼回去和完整模型逐格相同、不含方塊實體與實體；水下船殼洪泛檢查 0 格漏水；需要支撐的方塊逐一檢查支撐面；
從艦艏甲板出發可以走到 {n(info['reach'])} 個站立格（包含上面列的每一個導覽點、艦橋頂、機庫頂與桅頂平台）；
{info['levers']} 根拉桿全部扳下、{info['iron_doors']} 扇鐵門全部有拉桿撐住、拉桿旁沒有其他會被啟動的元件；沒有會生怪的暗格；行為包的 ZIP CRC 與包內檔案逐位元組核對。
結構 SHA-256：
{sha_lines}
'''
    (DEST / f'{NAME}_使用說明.txt').write_text(text, encoding='utf-8-sig')
    return text


# ------------------------------------------------------------------ 圖
def images():
    from PIL import Image
    for src, tag in (('整體渲染', '整體渲染'), ('內部剖視', '內部剖視')):
        im = Image.open(HERE / 'final' / f'{src}.png')
        assert max(im.size) >= 1600
        im.load()
        shutil.copyfile(HERE / 'final' / f'{src}.png', DEST / f'{NAME}_{tag}.png')
    P = DEST / '預覽圖'
    if P.exists():
        shutil.rmtree(P)
    P.mkdir()
    for i, (src, name) in enumerate(PREVIEWS, 1):
        im = Image.open(HERE / src).convert('RGB')
        if im.width > 2000:
            im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
        im.save(P / f'{i:02d}_{name}.jpg', quality=90, optimize=True)
    return sorted(p.name for p in P.iterdir())


if __name__ == '__main__':
    info = validate()
    print({k: info[k] for k in ('blocks', 'kinds', 'lights', 'void', 'waterlogged', 'reach', 'levers', 'iron_doors', 'wood_doors', 'beds', 'palette')})
    out = pack(info)
    readme(info)
    names = images()
    (OUT / 'package.json').write_text(json.dumps({k: v for k, v in info.items() if k != 'count'}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(out, out.stat().st_size)
    for n, t in functions().items():
        print(f'  {n}: {t.strip()}')
    print(sorted(p.name for p in DEST.iterdir()))
    print(len(names), '張預覽圖')
