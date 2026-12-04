"""把 v2 結構裝回原行為包（沿用 UUID、function 與放置台腳本），並產生使用說明與交付圖。

    python package.py          → structures/琉璃金鑾殿/
之後再跑 tools/building_placer/register_pack.py 與 build.py。
"""
import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / '.claude/skills/minecraft-bedrock-structure/scripts'))
import numpy as np
from structure_builder import StructureBuilder
import mini_nbt

NAME = '琉璃金鑾殿'
SID = 'liuli_261201:jinluan_hall'
SPATH = 'structures/liuli_261201/jinluan_hall.mcstructure'
OLD_PACK = HERE / 'src_pack.mcpack'            # v1 的包（第一次執行時從交付目錄備份）
NEW = HERE / 'out/jinluan_hall.mcstructure'
OLD = HERE / 'src' / SPATH
META = HERE.parent / 'mojang-blocks.json'
DEST = ROOT / 'structures' / NAME
VERSION = [1, 3, 0]

OLD_PHRASES = [('兩層青綠金彩畫額枋與雀替、三跳斗拱與椽飛',
                '青綠相間的疊框彩畫額枋（鏤空金格與銅綠格疊在青地、金地前，枋心紅框內藏發光寶珠）、銅綠雀替、青綠互換的兩跳斗拱與金格升板、四角角科、上簷一圈金格燈帶、椽飛'),
               ('金框豎匾', '金框黑地金字匾')]


def validate():
    data = NEW.read_bytes()
    root = mini_nbt.load(data).compound
    size = [int(v) for v in root['size']]
    assert size == [63, 45, 56], size
    layers = root['structure']['block_indices']
    pal = root['structure']['palette']['default']['block_palette']
    assert len(layers) == 2 and all(len(l) == 63 * 45 * 56 for l in layers)
    assert max(int(v) for v in layers[0]) < len(pal) and min(int(v) for v in layers[0]) >= -1
    assert int(root['format_version']) == 1
    M = StructureBuilder.load(NEW, META)        # 逐一對照官方方塊表重建 palette，名稱或 state 不合法會丟例外
    O = StructureBuilder.load(OLD, META)
    key = lambda S, k: (str(S.palette[int(k)]['name']), tuple(sorted((a, str(b)) for a, b in S.palette[int(k)]['states'].items())))
    ka = np.array([hash(key(O, k)) for k in range(len(O.palette))])[O.blocks]
    kb = np.array([hash(key(M, k)) for k in range(len(M.palette))])[M.blocks]
    d = np.argwhere(ka != kb)
    inside = 0
    from terrace_r3 import SITES                 # 第三輪：月台陳設各自的那一柱（含龜首伸出的一格）
    terrace = {(sx + dx * inw, sy + dy, sz) for _, sx, sy, sz, inw in SITES for dy in range(4) for dx in (0, 1)}
    for x, y, z in d:
        if (int(x), int(y), int(z)) in terrace:
            inside += 1
            continue
        lower = 12 <= y <= 16 and 9 <= x <= 53 and 10 <= z <= 38 and not (13 <= x <= 49 and 14 <= z <= 34)
        upper = 23 <= y <= 28 and 13 <= x <= 49 and 14 <= z <= 34 and not (17 <= x <= 45 and 18 <= z <= 30)
        inside += bool(lower or upper)
    assert inside == len(d), f'{len(d) - inside} 格變動落在細節帶之外'
    low = [tuple(int(v) for v in c) for c in d if c[1] < 12]
    assert all(c in terrace for c in low), '月台陳設以外有 Y<12 的變動'
    return dict(size=size, palette=len(pal), changed=len(d), sha=hashlib.sha256(data).hexdigest(),
                stats=M.stats(), usage=M.usage())


def pack(info):
    if not OLD_PACK.exists():
        shutil.copy(DEST / f'{NAME}.mcpack', OLD_PACK)
    buf = io.BytesIO()
    with zipfile.ZipFile(OLD_PACK) as zin, zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == SPATH:
                data = NEW.read_bytes()
            elif item.filename == 'manifest.json':
                m = json.loads(data)
                m['header']['version'] = VERSION
                for a, b in OLD_PHRASES:
                    m['header']['description'] = m['header']['description'].replace(a, b)
                for mod in m['modules']:
                    if mod['type'] == 'data':
                        mod['version'] = VERSION
                data = json.dumps(m, ensure_ascii=False, indent=2).encode('utf8')
                info['description'] = m['header']['description']
            zout.writestr(item.filename, data)
    out = DEST / f'{NAME}.mcpack'
    out.write_bytes(buf.getvalue())
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert z.read(SPATH) == NEW.read_bytes()
        assert z.namelist()[0] == 'manifest.json'
    return out


def readme(info):
    text = f'''{NAME} — Minecraft 基岩版結構行為包（1.3 版：簷下細節重做＋月台陳設重做）

內容：{info['description']}
附圖：{NAME}_整體渲染.png、{NAME}_內部剖視.png；「預覽圖」資料夾另有玩家視角近景（改造前後對照、翼角、夜景、月台陳設、試片比較）。
附圖依建築方塊資料與 Mojang 官方貼圖繪製，非遊戲截圖；少數特殊外型為近似繪製。
尺寸：寬 63 × 深 56 × 高 45 格（結構方塊 X=63、Y=45、Z=56），單一結構、不分件。
行為包宣告最低版本：1.26.60；此宣告不代表已在該版本實測。

1.3 版改了什麼（在 1.2 版之上；這一輪練的是「方塊的形狀與狀態」，不是換貼圖）
- 月台陳設：原本都是整塊方塊疊起來的，改用外型特殊的方塊重做，每件仍只佔 1 格地面。
  燈柱（6 座）：牆柱上改成「吊掛狀態的燈籠」，上面蓋一片銅半磚當燈頂；原本是雕紋銅塊，不會亮，現在夜裡月台有光。
  銅龜（2 座）：銅半磚當殼，旁邊一格放一根「橫放的避雷針」當伸出的頸與頭，頭朝中軸。
  銅鶴（2 座）：石座上先放一段直立的鏈當腳，再放樓梯當身體、直立避雷針當頸與頭，比原本高一格。
  日晷：石柱上的雕紋銅塊換成砂輪（圓石盤加中軸，就是晷面與晷針）。
  嘉量：石座上放一座立式的鐘（兩根石柱加橫梁像一座小亭，金鐘當量器），上蓋石半磚；原本浮在半空的避雷針拿掉了。
  銅缸沿用原本的裝水鍋釜。
- 翼角：下簷四個角的挑檐枋轉角下各吊一段鐵鏈加一盞燈籠，夜裡四個角各有一個光點。
- 其餘與 1.2 版相同。

1.2 版改了什麼（量體、屋頂、台基、室內、景觀都沒動，只重做會被近看的細節帶）
- 額枋：由一層平貼的帶釉陶瓦，改成「實色底＋貼在前面的鏤空活板門」兩層。兩端箍頭是青金石上疊金色竹格、粗金上疊銅綠格，相鄰開間上下對調；
  中央枋心是紅樹活板門的圓孔後面藏一顆菌光體，看起來像紅框裡的發光寶珠；明間多一組成對鏡射的卷草找頭。
- 斗拱：由一整片深色倒樓梯，改成兩跳出挑、上下層青（藍混凝土）綠（氧化切製銅）互換的斗拱；柱頭科與柱間的平身科顏色對調，柱頭科多墊一片金格升板。
  開間寬 3 格放一攢、5 格放兩攢，側面 4 格寬的開間放一攢雙倍寬的，並用雙寶珠。斗拱之間的拱眼壁是紅色雲紋。
- 雀替：前廊柱邊改為銅綠倒樓梯外貼一片銅綠鏤空板。前廊原本掛在柱間的吊燈拿掉了，光改由枋心寶珠與拱眼裡的隱形光源提供。
- 翼角：四個角各加一組角科，兩面的出跳繞過轉角相接，對角線上是金塊與金格升板。原有的角梁、風鐸不變。
- 上簷：同一套語彙，但拱眼改成「金格後面藏光源」，從庭院看是簷下一整圈金色燈帶，夜裡很明顯。
- 匾額：金框不變，字心由青金石改為鍍金黑石（黑底金斑，遠看像金字）。

使用方法
1. 開啟 {NAME}.mcpack，用 Minecraft 匯入。已經匯入過 1.1 或 1.2 版的話，這份版本號較新，直接匯入即可取代。
2. 在目標世界設定中，啟用剛匯入的行為包。
3. 在允許指令的世界取得結構方塊：/give @s structure_block
4. 放置結構方塊，切換成「載入」，輸入：{SID}
5. 載入預覽並確認位置，再放置建築。
也可執行 /structure load {SID} 100 70 100
這是示例座標，請換成自己的空地位置。
或站在預定的西北角地面上執行 /function jinluan/build（以你腳下為原點放置）。
放好後可在同一位置執行 /function jinluan/view（飛到東南上空看全景）或 /function jinluan/throne（傳到寶座前）。
可用建築放置台放置：啟用本包後，「建築放置台」選單會自動列出「{NAME}」。
注意：世界裡若已經放過舊版，舊建築不會自己更新，要在原位置重新載入一次。

擺放：原點為結構最小 X/Y/Z 角（西北角）；Y=0 是庭院鋪地那一層，請讓原點 Y 等於地面方塊的高度（例如地面方塊在 Y=64，原點就用 Y=64）。
正面朝南（+Z）；中軸在 X=31。御路台階在 X=24..38、Z=41..48，庭院在 Z=49..55。
台基三層，頂面行走高度為結構 Y=7；大殿柱網 X=12..50、Z=13..35，前廊在 Z=32..34，正門在 Z=31 的中央三間（X=25..27、29..33、35..37，共 11 扇門）。
殿內玻璃地板在 Y=6，浮雕在其下 Y=3..5（範圍 X=13..49、Z=14..30）；寶座台在 X=26..36、Z=18..23；正脊最高點約 Y=43。
下簷的額枋在 Y=13..14、斗拱在 Y=15..16；上簷的額枋在 Y=25..26、斗拱在 Y=27..28；匾額在 X=29..33、Y=23..26、Z=32。
請預留 63 × 56 × 45 格空間。結構中的空氣會清空原有方塊；索引 -1 才保留原地形（本結構未使用 -1）。
不要按儲存來覆蓋已有結構。只需匯入行為包，不需更換 db 或世界檔。
此檔為基岩版行為包，不是 Java 版 schematic，也不是完整世界。

看細節的小提示
- 簷下：站在前廊或庭院抬頭看；晚上看得到每一間枋心的寶珠與上簷的燈帶。
- 月台陳設：在台基頂層（Y=7）大殿前面一排，由西到東是 日晷、銅缸、燈柱、銅龜、銅鶴 ｜ 銅鶴、銅龜、燈柱、銅缸、嘉量；另外四座燈柱在下兩層台階的欄杆邊。
- 下簷斗拱之間放了隱形的光源方塊（light_block，亮度 9），手持「光源方塊」時才看得到。
- 浮雕：浮雕坑內放了隱形光源與發光方塊，白天晚上都看得清楚；走在玻璃上低頭看即可。想拿掉玻璃近看，可在創造模式直接敲掉。

驗證：已重新解析 NBT、檢查尺寸與索引、每個方塊名稱與 state 對照 1.26.60 官方方塊表、驗證包內結構一致及 ZIP CRC。
與 1.1 版逐格比對：共 {info['changed']} 格不同，全部落在兩圈簷下、匾額（Y=12..16 與 Y=23..28）與 12 件月台陳設各自的那一柱。
Y=11 以下只動了陳設本身，以及兩隻銅龜朝中軸那一側各多佔一格（X=20 與 X=42、Y=8、Z=38，龜首），不在走道上；
其餘行走空間沒有變動，沿用 1.1 版「從庭院走台階進殿、到寶座前、兩側廊與後廊皆可步行到達」的檢查結果。玻璃片、欄杆與燈柱牆柱的連接狀態未改動。
尚未在 Minecraft 客戶端實際載入測試。門、活板門、樓梯的朝向依本專案先前核對過的對照表設定，並以近景渲染確認左右無誤；
帶釉陶瓦的花紋朝向是依 Java 版模型推定，基岩版尚未實機確認，因此花紋都排成轉了方向也成立的樣子（成對鏡射或單格成圖）。
樓梯在轉角的接合形狀由遊戲載入時自行決定。陶罐、鐘未附方塊實體資料，由遊戲載入時自行補上。
1.3 版新用到的鐘（立式）、砂輪、橫放避雷針，其水平朝向的編號是依方塊資料推定、未實機確認：轉 90° 或頭尾對調時外觀仍成立
（鐘與砂輪從哪一面看都是同一件東西；避雷針頭尾對調只是龜首的圓頭換到靠身體那端）。翼角的燈籠掛在鐵鏈下方；燈柱的燈籠掛在下半磚的底面，依方塊支撐規則應可成立但未實機確認，若載入後燈籠掉落，把上方的銅半磚換成整塊切製銅即可。
結構 SHA-256：{info['sha']}
'''
    (DEST / f'{NAME}_使用說明.txt').write_text(text, encoding='utf-8-sig')


def images():
    from PIL import Image
    F = HERE / 'final'
    shutil.copy(F / '整體渲染.png', DEST / f'{NAME}_整體渲染.png')
    shutil.copy(F / '內部剖視.png', DEST / f'{NAME}_內部剖視.png')
    P = DEST / '預覽圖'
    if P.exists():
        shutil.rmtree(P)
    P.mkdir()
    for i, (src, name) in enumerate([('前簷近看_改造前後.png', '前簷近看_改造前後'), ('明間仰視_改造前後.png', '明間仰視_改造前後'),
                                     ('夜景_改造前後.png', '夜景_改造前後'), ('西南翼角.png', '西南翼角'),
                                     ('西側簷下.png', '西側簷下'), ('庭院看上簷與匾額.png', '庭院看上簷與匾額'),
                                     ('月台陳設_改造前後.png', '月台陳設_改造前後')], 1):
        im = Image.open(F / src).convert('RGB')
        if im.width > 2000:                     # 並排圖縮到寬 2000，存 JPEG 省空間
            im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
            im.save(P / f'{i:02d}_{name}.jpg', quality=90)
        else:
            im.save(P / f'{i:02d}_{name}.png', optimize=True)
    im = Image.open(HERE / 'shots/swatch_compare.png').convert('RGB')
    im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
    im.save(P / '08_下簷試片比較_現況與ABCD方案.jpg', quality=88)
    for i, (src, name) in enumerate([('r3_bench.png', '月台陳設試片_各件的現況與候選'), ('r3_corner_compare.png', '翼角試片_現況與ABCD方案')], 9):
        im = Image.open(HERE / 'shots' / src).convert('RGB')
        if im.width > 2000:
            im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
        im.save(P / f'{i:02d}_{name}.jpg', quality=88)


if __name__ == '__main__':
    info = validate()
    print({k: info[k] for k in ('size', 'palette', 'changed', 'sha')})
    print(pack(info))
    readme(info)
    images()
    print(sorted(p.name for p in DEST.rglob('*') if p.is_file()))
