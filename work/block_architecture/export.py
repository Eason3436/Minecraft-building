"""最終輸出：建置 → 連接狀態 → 程式檢查 → 序列化並重新解析驗證 → 渲染 → 打包 mcpack 與使用說明。
用法：python export.py            （兩座都做）
      python export.py furnace    （只做其中一座）"""
import hashlib, io, json, subprocess, sys, time, uuid, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from core import *
import render as R
import checks, furnace, enchant

ROOT = HERE.parents[1]
OUTDIR = HERE / 'out'
MIN_ENGINE = [1, 26, 60]
VERSION = [1, 0, 0]
NOTES = {'furnace': '依方塊資料繪製，非遊戲截圖；光影與部分細小方塊形狀有簡化，岩漿、火焰與營火的煙在遊戲中才會動。',
         'enchant': '依方塊資料繪製，非遊戲截圖；光影與部分細小方塊形狀有簡化，玻璃內的發光核心與蠟燭火光在遊戲中才會發亮。'}


def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'https://minecraft-building.local/' + '/'.join(parts)))


SPECS = {
    'furnace': dict(
        mod=furnace, name='熔爐城堡', id='furnace_castle', fn='furnace_castle', skip=('grass_block', 'dirt'),
        desc='把「熔爐」方塊放大成一座灰石城堡：四角圓塔與深色垛口塔冠；正面是階梯狀深色石框的爐口拱門，門內有鐵鍊簾、岩漿簾幕與爐火，'
             '上方是雲杉橫樑、發光的岩漿塊飾帶與深板岩柱的梯形通風槽；東側半圓稜堡陽台、北面入口拱門、西側扶壁與運煤口。'
             '室內一樓爐膛大廳、儲煤間與淬火間，二樓冶煉工坊（熔爐、高爐、各式工作台），屋頂排煙槽與營火煙囪，可登上四座塔冠。',
        view='tp @s ~50 ~30 ~50 facing ~22 ~10 ~18',
        inside=(13, 3, 9, 13, 5, 16),
        cuts=[('一樓：爐膛大廳、儲煤間與淬火間（Y≤12 剖切）', 'se', ('y', 12)), ('二樓：冶煉工坊與陽台（Y≤20 剖切）', 'se', ('y', 20)),
              ('中軸剖面（沿 X 中線切開，看向西半部）：爐膛、煙道與樓層', 'se', ('x', 13)), ('背面：北入口拱門、腰線、窄窗與屋頂排煙槽（由西北看）', 'nw', None)],
    ),
    'enchant': dict(
        mod=enchant, name='附魔台神殿', id='enchant_shrine', fn='enchant_shrine', skip=('warped_nylium',),
        desc='把「附魔台」方塊放大成一座開放式神殿：深板岩三階台基、四根圓塔柱（青金石與鑽石礦點綴的直條）、塔頂淡藍玻璃水晶燈與竹冠尖頂；'
             '塔間是帶拱腋的楣樑與藍光飾帶，屋頂披著紅布並由四面垂下收尖的垂幔與深紅流蘇；'
             '中央內殿放著真的附魔台與 24 個有效書櫃，地面有紅毯、發光紅墊與蠟燭；屋頂上方漂浮一本攤開的巨書與雙錐藍水晶。',
        view='tp @s ~58 ~36 ~58 facing ~24 ~16 ~24',
        inside=(13, 4, 15, 13, 5, 13),
        cuts=[('地面層：迴廊、發光紅墊與中央內殿的附魔台、書櫃（Y≤8 剖切）', 'se', ('y', 8)), ('屋頂：紅布、天窗與四座水晶燈（移除巨書與水晶，Y≤24）', 'se', ('y', 24)),
              ('中軸剖面（沿 X 中線切開，看向西半部）：內殿、楣樑、巨書與水晶', 'se', ('x', 13)), ('背面（由西北看）', 'nw', None)],
    ),
}


# ---------------------------------------------------------------- 驗證
def validate(raw, W):
    """重新解析輸出的位元組，逐項核對。回傳摘要 dict。"""
    root = parse_nbt(raw)
    X, Y, Z = W.size
    assert root['format_version'] == 1
    assert list(root['size']) == [X, Y, Z], root['size']
    st = root['structure']
    bi = st['block_indices']
    assert len(bi) == 2 and all(len(l) == X * Y * Z for l in bi)
    pal = st['palette']['default']['block_palette']
    prim, sec = (np.asarray(l) for l in bi)
    assert prim.min() >= -1 and prim.max() < len(pal) and sec.min() >= -1 and sec.max() < len(pal)
    assert st['entities'] == [] and st['palette']['default']['block_position_data'] == {}
    assert len(root['structure_world_origin']) == 3
    for e in pal:
        assert e['name'] in DEFS, e['name']
        assert e['version'] == BLOCK_VERSION
        allowed = {p['name'] for p in DEFS[e['name']]['properties']}
        assert set(e['states']) == allowed, (e['name'], set(e['states']) ^ allowed)
        for k, v in e['states'].items():
            ok = [a['value'] for a in PROPS[k]['values']]
            if isinstance(v, tuple):                       # byte → bool
                assert isinstance(ok[0], bool) and v[1] in (0, 1), (e['name'], k, v)
            else:
                assert v in ok and type(v) is type(ok[0]), (e['name'], k, v)
    # 逐格比對（確認索引順序 x*(Y*Z)+y*Z+z）
    names = np.array([e['name'][10:] for e in pal] + ['<void>'])
    got = names[prim.reshape(X, Y, Z)]
    exp = np.array(W.names)[W.a]
    exp = np.where(W.void & (W.a == 0), '<void>', exp)
    assert (got == exp).all(), '方塊索引順序或內容不符'
    used = np.unique(prim[prim >= 0])
    assert len(used) == len(pal) or (len(used) == len(pal) - 1), '調色盤有未使用項'
    return dict(size=[X, Y, Z], palette=len(pal), void=int((prim == -1).sum()), air=int((got == 'air').sum()),
                blocks=int(((got != 'air') & (got != '<void>')).sum()), second_layer=int((sec >= 0).sum()), bytes=len(raw))


# ---------------------------------------------------------------- 渲染
def cutter(mod, cut):
    if cut is None:
        return None
    k, n = cut
    def f(a):
        if k == 'y': a[:, n + 1:, :] = 0
        elif k == 'x': a[n + mod.OX + 1:, :, :] = 0
        else: a[:, :, n + mod.OZ + 1:] = 0
        return a
    return f


def renders(spec, W, out_dir):
    name = spec['name']; X, Y, Z = W.size; NOTE = NOTES[spec['key']]
    title = f'{name}　寬 {X} × 深 {Z} × 高 {Y} 格'
    p1 = out_dir / f'{name}_整體渲染.png'
    im = R.render(W.a, W.pal, p1, view='se', U=24, title=title + '（由東南方俯視，正面朝南）', notes=NOTE)
    panels = [(R.render(W.a, W.pal, None, view=v, U=20, cut=cutter(spec['mod'], c)), cap) for cap, v, c in spec['cuts']]
    p2 = out_dir / f'{name}_內部剖視.png'
    size2 = R.montage(panels, p2, f'{name}　內部與結構剖視', NOTE)
    for p in (p1, p2):
        with Image.open(p) as t:
            t.load(); assert max(t.size) >= 1600, t.size
    return im.size, size2, dict(R.FLAT)


# ---------------------------------------------------------------- 打包
def package(spec, raw, out_dir):
    name, sid, fn = spec['name'], spec['id'], spec['fn']
    manifest = {
        'format_version': 2,
        'header': {'name': name, 'description': spec['desc'], 'uuid': uid(sid, 'header'), 'version': VERSION, 'min_engine_version': MIN_ENGINE},
        'modules': [{'type': 'data', 'uuid': uid(sid, 'data'), 'version': VERSION}],
    }
    files = {
        'manifest.json': json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf8'),
        f'functions/{fn}/build.mcfunction': f'structure load {NAMESPACE}:{sid} ~ ~ ~\n'.encode(),
        f'functions/{fn}/view.mcfunction': (spec['view'] + '\n').encode(),
        f'functions/{fn}/inside.mcfunction': (spec['inside_cmd'] + '\n').encode(),
        f'structures/{NAMESPACE}/{sid}.mcstructure': raw,
    }
    path = out_dir / f'{name}.mcpack'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(zipfile.ZipInfo(k, date_time=(2026, 12, 4, 12, 0, 0)), v, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert z.read(f'structures/{NAMESPACE}/{sid}.mcstructure') == raw
        m = json.loads(z.read('manifest.json'))
        assert m['header']['uuid'] != m['modules'][0]['uuid']
        assert all(not n.startswith('/') and '..' not in n for n in z.namelist())
    return path


# ---------------------------------------------------------------- 使用說明
def usage_furnace(spec, W, info, chk):
    X, Y, Z = W.size; ox, oz = furnace.OX, furnace.OZ
    return f'''熔爐城堡 — Minecraft 基岩版結構行為包

內容：{spec['desc']}
附圖：熔爐城堡_整體渲染.png、熔爐城堡_內部剖視.png
附圖依建築方塊資料繪製，非遊戲截圖；材質或局部方塊形狀可能簡化。
尺寸：寬 {X} × 深 {Z} × 高 {Y} 格（結構方塊 X={X}、Y={Y}、Z={Z}），單一結構、不分件。
行為包宣告最低版本：1.26.60；此宣告不代表已在該版本實測。

使用方法
1. 開啟 熔爐城堡.mcpack，用 Minecraft 匯入。
2. 在目標世界設定中，啟用剛匯入的行為包。
3. 在允許指令的世界取得結構方塊：/give @s structure_block
4. 放置結構方塊，切換成「載入」，輸入：{NAMESPACE}:{spec['id']}
5. 載入預覽並確認位置，再放置建築。
也可執行 /structure load {NAMESPACE}:{spec['id']} 100 64 100
這是示例座標，請換成自己的空地位置。
或站在預定的西北角執行 /function {spec['fn']}/build（以你腳的位置為原點放置）。
放好後可在同一位置執行 /function {spec['fn']}/view（飛到東南上空看全景）或 /function {spec['fn']}/inside（傳到一樓大廳，面向爐膛）。
可用建築放置台放置：啟用本包後，「建築放置台」選單會自動列出「熔爐城堡」。

擺放：原點為結構最小 X/Y/Z 角（西北角）；Y=0 是草地那一層。
想讓草地與周圍地面齊平，請把原點 Y 設成地面方塊的高度（例如地面方塊在 Y=64，原點就用 Y=64）；
用 function 時可改成 /execute positioned ~ ~-1 ~ run function {spec['fn']}/build。
正面（爐口）朝南（+Z）。城堡本體在 X={ox}..{ox + 26}、Z={oz}..{oz + 26}，四座圓塔在本體四角。
爐口拱門在南面 X={ox + 10}..{ox + 16}，門前台階在 Z={oz + 25}..{oz + 28}；爐口內是岩漿與火，不能穿越，請走北面入口。
北面入口拱門在 X={ox + 12}..{ox + 14}；一樓行走高度 Y=3，沿北牆的樓梯上二樓（行走高度 Y=14）。
東側陽台由二樓東牆的雲杉門出去（X={ox + 23}、Z={oz + 13}）；上屋頂的梯子在二樓東牆內側（X={ox + 22}、Z={oz + 11}），屋頂行走高度 Y=22，四角各有階梯上塔冠（Y=24）。
請預留 {X} × {Z} × {Y} 格空間。地塊是不規則的圓角形：地塊以外的角落使用結構空位（索引 -1），會保留原有地形；地塊以內的空氣會清空原有方塊。
不要按儲存來覆蓋已有結構。只需匯入行為包，不需更換 db 或世界檔。
此檔為基岩版行為包，不是 Java 版 schematic，也不是完整世界。

岩漿與火：爐膛內有岩漿池、由頂部落下的岩漿簾幕，以及地獄岩上的火。岩漿四周與下方都有方塊圍住（程式檢查無外流），
岩漿與火周圍 3 格內沒有木頭、羊毛、煤炭塊等可燃方塊；正面橫樑下的紅光是岩漿塊，不會點火。
屋頂排煙槽內是點燃的營火（會冒煙）。若世界開著火勢蔓延，建議先在遠處試放一次觀察。
東側小水池的水在 Y=0 那一層，靠放置處的原地形承接；若把建築懸空放置，水會往下流。

復刻辨識特徵：四角圓塔與外擴的深色垛口塔冠、灰石牆面的淺色轉角肋、正面階梯狀深色爐口與鐵柵、爐火與岩漿、
爐口左側的彩色玻璃堆、雲杉橫樑與上方的梯形格柵槽、兩層挑簷、東側半圓陽台與陶罐、尖拱門龕、西南角的煤與黑石堆、東南角的淺色石塊、東側小水池、枯草地。
已簡化之處：原圖沒有提供背面與室內，北面、西面與室內配置是依風格補完；原圖屋頂的煙霧改用營火；
原作使用光影材質包，原版光照下顏色會較暗；比例依圖估算（塔徑 7、本體 27×27），不是逐格複製。

驗證：已重新解析 NBT、檢查尺寸與索引、逐格比對索引順序、每個方塊名稱與 state 對照 1.26.60 官方方塊表、驗證包內結構一致及 ZIP CRC；
並以程式檢查：從北門外可步行到一樓大廳、二樓、陽台、屋頂與四座塔冠；岩漿無外流；岩漿與火 3 格內無可燃方塊。
共 {info['blocks']} 個方塊、{chk['distinct']} 種方塊（{info['palette']} 個調色盤項）。
尚未在 Minecraft 客戶端實際載入測試。門、活板門、樓梯、梯子的朝向依本專案先前核對過的對照表設定；
熔爐、箱子、陶罐等未附方塊實體資料，由遊戲載入時自行補上（熔爐內沒有燃料，載入後會是熄火狀態）。
結構 SHA-256：{info['sha256']}
'''


def usage_enchant(spec, W, info, chk):
    X, Y, Z = W.size; ox, oz = enchant.OX, enchant.OZ; c = 13
    return f'''附魔台神殿 — Minecraft 基岩版結構行為包

內容：{spec['desc']}
附圖：附魔台神殿_整體渲染.png、附魔台神殿_內部剖視.png
附圖依建築方塊資料繪製，非遊戲截圖；材質或局部方塊形狀可能簡化。
尺寸：寬 {X} × 深 {Z} × 高 {Y} 格（結構方塊 X={X}、Y={Y}、Z={Z}），單一結構、不分件。
行為包宣告最低版本：1.26.60；此宣告不代表已在該版本實測。

使用方法
1. 開啟 附魔台神殿.mcpack，用 Minecraft 匯入。
2. 在目標世界設定中，啟用剛匯入的行為包。
3. 在允許指令的世界取得結構方塊：/give @s structure_block
4. 放置結構方塊，切換成「載入」，輸入：{NAMESPACE}:{spec['id']}
5. 載入預覽並確認位置，再放置建築。
也可執行 /structure load {NAMESPACE}:{spec['id']} 100 64 100
這是示例座標，請換成自己的空地位置。
或站在預定的西北角執行 /function {spec['fn']}/build（以你腳的位置為原點放置）。
放好後可在同一位置執行 /function {spec['fn']}/view（飛到東南上空看全景）或 /function {spec['fn']}/inside（傳到內殿，面向附魔台）。
可用建築放置台放置：啟用本包後，「建築放置台」選單會自動列出「附魔台神殿」。

擺放：原點為結構最小 X/Y/Z 角（西北角）；Y=0 是扭曲菌岩地面那一層。
想讓地面與周圍齊平，請把原點 Y 設成地面方塊的高度（例如地面方塊在 Y=64，原點就用 Y=64）；
用 function 時可改成 /execute positioned ~ ~-1 ~ run function {spec['fn']}/build。
正面朝南（+Z），四面都開放可進出。神殿本體在 X={ox}..{ox + 26}、Z={oz}..{oz + 26}；四座圓塔中心在 ({ox + 3},{oz + 3})、({ox + 23},{oz + 3})、({ox + 3},{oz + 23})、({ox + 23},{oz + 23})。
三階台基四面都能走上去，大殿地面行走高度 Y=4。中央內殿在 X={ox + 9}..{ox + 17}、Z={oz + 9}..{oz + 17}，四面各有一道 3 格寬的拱門。
附魔台在 X={ox + c}、Y=4、Z={oz + c}，周圍兩圈高的書櫃共 {chk['bookshelves_effective']} 個有效（達到 30 級附魔需要 15 個），書櫃與附魔台之間保持淨空。
屋頂（Y=20..22）、巨書（Y=26..31）與藍水晶（Y=33..50）是造景，沒有設樓梯，創造模式可飛上去看。
請預留 {X} × {Z} × {Y} 格空間。地塊是不規則的圓角形：地塊以外的角落使用結構空位（索引 -1），會保留原有地形；地塊以內的空氣會清空原有方塊。
不要按儲存來覆蓋已有結構。只需匯入行為包，不需更換 db 或世界檔。
此檔為基岩版行為包，不是 Java 版 schematic，也不是完整世界。

照明：塔頂與水晶內是海燈籠，簷下藍光飾帶是藍玻璃後藏海燈籠，地面紅墊中央是珠光蛙光體，另有靈魂燈籠與點燃的蠟燭；本建築沒有岩漿與明火方塊。
漂浮物：巨書、藍水晶與周圍的光條（玻璃片、終界燭、避雷針）都是懸空放置的一般方塊，不需要支撐也不會掉落。

復刻辨識特徵：四根圓塔柱與塔身的藍色礦點直條、塔頂淡藍玻璃水晶燈＋竹製冠與尖頂、塔間帶拱腋的楣樑與簷下藍光、
屋頂紅布與四面收尖的垂幔（南北置中、東西偏向一側）、垂幔尖端下的石墩、拱腋下的深紅流蘇、地面的發光紅墊與大片紅毯、
內殿外的書櫃堆與紅蠟燭、台基上的青金石塊堆、漂浮的攤開巨書（叢林木封面、白色書頁）與雙錐藍水晶、周圍漂浮的光條、藍綠色的扭曲菌岩地面。
已簡化之處：原圖只有一個角度，背面兩側依對稱補完；原圖紅布主要是紅地獄磚，原版光照下很暗，這裡改用紅羊毛、紅混凝土搭配紅地獄磚與地獄疙瘩塊表現亮暗皺褶；
地面紅墊原圖無法辨識確切方塊，改用紅地毯圈＋珠光蛙光體；台基比原圖略低（3 階）；比例依圖估算（塔徑 7、本體 27×27），不是逐格複製。

驗證：已重新解析 NBT、檢查尺寸與索引、逐格比對索引順序、每個方塊名稱與 state 對照 1.26.60 官方方塊表、驗證包內結構一致及 ZIP CRC；
並以程式檢查：從地塊南側可步行登上台基、進入四面迴廊與內殿並走到附魔台四周；書櫃有效數 {chk['bookshelves_effective']}、被遮擋 {chk['bookshelves_blocked']}。
共 {info['blocks']} 個方塊、{chk['distinct']} 種方塊（{info['palette']} 個調色盤項）。
尚未在 Minecraft 客戶端實際載入測試。樓梯、柵欄門、避雷針的朝向依本專案先前核對過的對照表設定；
附魔台、浮雕書櫃、講台、箱子等未附方塊實體資料，由遊戲載入時自行補上（浮雕書櫃外觀有書但取不出書）。
結構 SHA-256：{info['sha256']}
'''


# ---------------------------------------------------------------- 主流程
def run(key):
    t0 = time.time()
    spec = SPECS[key]; spec['key'] = key; mod = spec['mod']; name = spec['name']
    W = mod.build()
    conn = W.auto_connect(); st = W.auto_stairs()
    stats = W.stats(skip=spec['skip'])
    assert stats['distinct'] >= 20 and stats['top'][0][2] <= 0.60, stats
    if key == 'furnace':
        chk = checks.check_furnace(W)
        assert not chk['lava_leaks'] and not chk['water_leaks'] and not chk['flammable_near_heat'], chk
        need = {'北門內': 3, '大廳中央': 3, '二樓中央': 14, '陽台': 14, '屋頂': 22, '西北塔': 24, '東北塔': 24, '西南塔': 24, '東南塔': 24}
    else:
        chk = checks.check_enchant(W)
        assert chk['bookshelves_effective'] >= 15 and chk['bookshelves_blocked'] == 0 and chk['table'] == 'enchanting_table', chk
        need = {k: 4 for k in chk['reach_pts']}
    for k, y in need.items():
        assert y in chk['reach_pts'][k], ('走不到', k, chk['reach_pts'][k])
    # 導覽傳送點必須站得住
    u, y, v, fu, fy, fv = spec['inside']
    assert W.name(u, y, v) in ('air', 'red_carpet') and W.name(u, y + 1, v) == 'air' and W.name(u, y - 1, v) != 'air', (W.name(u, y - 1, v), W.name(u, y, v))
    spec['inside_cmd'] = f'tp @s ~{u + mod.OX} ~{y} ~{v + mod.OZ} facing ~{fu + mod.OX} ~{fy} ~{fv + mod.OZ}'
    chk['distinct'] = stats['distinct']

    raw, size, pal = W.to_bytes()
    info = validate(raw, W)
    info['sha256'] = hashlib.sha256(raw).hexdigest()
    OUTDIR.mkdir(exist_ok=True)
    (OUTDIR / f"{spec['id']}.mcstructure").write_bytes(raw)

    out_dir = ROOT / 'structures' / name
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.iterdir():
        old.unlink()
    s1, s2, flat = renders(spec, W, out_dir)
    pack = package(spec, raw, out_dir)
    txt = (usage_furnace if key == 'furnace' else usage_enchant)(spec, W, info, chk)
    (out_dir / f'{name}_使用說明.txt').write_text(txt, encoding='utf-8-sig')
    assert sorted(p.name for p in out_dir.iterdir()) == sorted([f'{name}.mcpack', f'{name}_使用說明.txt', f'{name}_整體渲染.png', f'{name}_內部剖視.png'])
    report = dict(name=name, id=f"{NAMESPACE}:{spec['id']}", auto_connect=conn, auto_stairs=st, stats=stats, checks=chk, nbt=info,
                  render=dict(overall=s1, interior=s2, flat_fallback=flat), seconds=round(time.time() - t0, 1))
    (OUTDIR / f'{key}_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding='utf8')
    print(name, info, 'render', s1, s2, 'flat', flat, round(time.time() - t0, 1), 's')
    return pack


if __name__ == '__main__':
    keys = sys.argv[1:] or list(SPECS)
    packs = [run(k) for k in keys]
    # 向建築放置台報到（會在包內加 script 模組並把版本最後一碼 +1）
    subprocess.run([sys.executable, str(ROOT / 'tools/building_placer/register_pack.py')] + [str(p) for p in packs], check=True, cwd=ROOT)
