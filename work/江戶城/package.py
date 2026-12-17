"""江戶風日本城：驗證 → 打包行為包 → 使用說明 → 交付圖與預覽圖。

    python3 package.py
之後再跑：
    python3 tools/building_placer/register_pack.py structures/江戶風日本城/江戶風日本城.mcpack
    python3 tools/building_placer/build.py
"""
import io
import json
import shutil
import uuid
import zipfile

from PIL import Image

import verify
from core import *

NAME = '江戶風日本城'
NS = 'edojo_261217'
FN = 'edojo'
DEST = ROOT / 'structures' / NAME
OUT = HERE / 'out'
VERSION = [1, 1, 0]
ENGINE = [1, 26, 60]
DESC = ('一整座江戶風日本城（原創設計）：護城河與反り石垣、土橋、高麗門、枡形、櫓門、五重天守（附櫓與登城石階）、'
        '兩座三重櫓與兩座二重櫓、土塀狹間、本丸御殿與書院、土藏、井戶、松櫻石燈籠；破風格子、軒裏椽頭、石落等外觀細節，'
        '天守各層主題陳設，池泉庭園、枯山水、竹林、稻荷社。160×160×74，九件拼接。')
TOUR = [
    ('goto_bridge', '土橋前（外堤），面向高麗門', (80, GS + 1, 152), (80, GS + 4, 128)),
    ('goto_masugata', '枡形裡，面向櫓門', (72, GS + 1, 116), (98, GS + 4, 115)),
    ('goto_honmaru', '櫓門出口，面向天守', (106, GS + 1, 108), (80, 40, 56)),
    ('goto_tenshu1', '天守一層（入口旁的入側）', (89, 28, 68), (89, 29, 56)),
    ('goto_tenshu5', '天守五層（最上層）', (79, 60, 56), (84, 61, 56)),
    ('goto_goten', '本丸御殿前的步道', (62, GS + 1, 99), (48, GS + 3, 91)),
    ('goto_garden', '池泉庭園（太鼓橋旁）', (56, GS + 1, 66), (44, GS + 1, 60)),
    ('goto_shrine', '稻荷社參道（鳥居前）', (108, GS + 1, 86), (121, GS + 3, 86)),
]
PREVIEWS = [('shots/v_approach.png', '外堤上望向土橋與高麗門'), ('shots/v_masu.png', '枡形內望櫓門'),
            ('shots/v_bailey.png', '本丸_從櫓門口望天守'), ('shots/v_stairs.png', '登城石階與附櫓'),
            ('shots/tenshu_now.png', '天守外觀_破風格子與軒裏椽頭'), ('shots/yagura_se.png', '東南三重櫓_石落與翹角'),
            ('shots/v_goten.png', '本丸御殿'), ('shots/v_pond.png', '池泉庭園_太鼓橋與中島'),
            ('shots/v_karesansui.png', '枯山水'), ('shots/v_shrine.png', '稻荷社與朱鳥居'), ('shots/v_bamboo.png', '御殿西側竹林'),
            ('shots/v_t1in.png', '天守一層_入側槍架'), ('shots/v_t2in.png', '天守二層_武者溜'),
            ('shots/v_t3in.png', '天守三層_軍議之間'), ('shots/v_t5in.png', '天守五層_城主座敷'),
            ('shots/v_jodan.png', '大廣間_上段之間'), ('shots/v_shoin.png', '書院_茶室與書齋'),
            ('shots/v_yagura_in.png', '三重櫓一層_武具與砲'), ('shots/v_corner.png', '西北角三重櫓與石垣'),
            ('final/夜景.png', '夜景'),
            ('shots/trial_ext_abc.png', '試片_外觀細節ABC'), ('shots/trial_ext_def.png', '試片_外觀細節DEF'),
            ('shots/trial_hip.png', '試片_隅棟三種做法'), ('shots/trial_win.png', '試片_天守窗三種做法')]


def rel(v):
    v = float(v)
    return '~' if v == 0 else '~' + (str(int(v)) if v == int(v) else str(v))


def functions(info):
    H = info['H']
    f = {}
    f['prepare'] = (f'tickingarea add ~ ~ ~ ~79 ~{H - 1} ~{Z - 1} {FN}_a true\n'
                    f'tickingarea add ~80 ~ ~ ~{X - 1} ~{H - 1} ~{Z - 1} {FN}_b true\n')
    f['build'] = ''.join(f'structure load {NS}:{p["id"]} {rel(p["offset"][0])} ~ {rel(p["offset"][2])}\n' for p in info['pieces'])
    f['cleanup'] = f'tickingarea remove {FN}_a\ntickingarea remove {FN}_b\n'
    for fn, label, p, look in TOUR:
        f[fn] = (f'execute align xyz run tp @s {rel(p[0] + .5)} {rel(p[1])} {rel(p[2] + .5)} '
                 f'facing {rel(look[0] + .5)} {rel(look[1])} {rel(look[2] + .5)}\n')
    return f


def pack(info):
    mp = HERE / 'manifest.json'
    if mp.exists():
        manifest = json.loads(mp.read_text(encoding='utf-8'))
        manifest['header']['version'] = VERSION                 # UUID 沿用，版本與描述跟著更新
        manifest['header']['description'] = DESC
        for m in manifest['modules']:
            m['version'] = VERSION
        mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    else:
        manifest = {'format_version': 2,
                    'header': {'name': NAME, 'description': DESC, 'uuid': str(uuid.uuid4()), 'version': VERSION,
                               'min_engine_version': ENGINE},
                    'modules': [{'type': 'data', 'uuid': str(uuid.uuid4()), 'version': VERSION}]}
        mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    members = {'manifest.json': json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8')}
    for name, text in functions(info).items():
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
        assert z.testzip() is None and set(z.namelist()) == set(members)
        for n, raw in members.items():
            assert z.read(n) == raw
    return out


def readme(info):
    H = info['H']
    c = info['count']
    ox, oy, oz = 100, 50, 200
    piece_lines = '\n'.join(f'  {NS}:{p["id"]}　{p["size"][0]}×{p["size"][1]}×{p["size"][2]}　偏移 ({p["offset"][0]}, 0, {p["offset"][2]})'
                            for p in info['pieces'])
    load_lines = '\n'.join(f'  /structure load {NS}:{p["id"]} {ox + p["offset"][0]} {oy} {oz + p["offset"][2]}' for p in info['pieces'])
    tour = '\n'.join(f'  {FN}/{fn}　{label}' for fn, label, p, look in TOUR)
    sha = '\n'.join(f'  {p["file"]}　{p["sha"]}' for p in info['pieces'])
    n = lambda v: f'{v:,}'
    text = f'''{NAME} — Minecraft 基岩版結構行為包（1.1 版：外觀細節與室內陳設加強）

【簡介】
一整座江戶風的日本城郭，參考使用者提供的四張江戶城建築圖（三重櫓、櫓門、高麗門、天守）的構件語彙重新設計，
不是逐格照抄參考作品。從護城河外的堤岸走過土橋，穿過高麗門、枡形與櫓門進到本丸，
再爬登城石階、經附櫓進天守，一路可以爬到天守最上層。
附圖：{NAME}_整體渲染.png（東南鳥瞰）、{NAME}_內部剖視.png（天守沿中線剖開，看得到五層樓與樓梯）；
「預覽圖」資料夾另有玩家視角近景（外觀細節、各層室內、御殿、庭園）、夜景，以及製作時的試片比較圖。附圖依方塊資料與官方貼圖繪製，不是遊戲截圖。

【尺寸與結構 ID】
寬 {X} × 深 {Z} × 高 {H} 格（X={X}、Y={H}、Z={Z}）。超過單一結構 64 格的上限，切成 3×3 共 9 件，全部在同一個包裡：
{piece_lines}
實際方塊 {n(info['blocks'])} 個（其中地面以上 {n(info['above_blocks'])} 個）、{info['kinds']} 種。
行為包宣告最低版本 1.26.60；方塊名稱與狀態依 Mojang 官方方塊表核對。
可用建築放置台放置。

【城裡有什麼】
- 外堤：一圈松與櫻交錯的散步道、石燈籠；堤岸是野面積的護岸。
- 護城河：寬 16 格，水深 4 格，河底泥、黏土、礫石，有海草與海帶。
- 本丸石垣：從河底砌到地面，高出水面 10 格；下緩上陡的「扇勾配」，轉角是長短石交錯的算木積，頂上一圈壓頂石；
  下段青苔多、上段乾。
- 土塀：石垣頂一圈白壁瓦頂的土塀，雙側出挑的瓦頂、白色軒裏，牆上開方形狹間（高低交錯）。
- 土橋：南面中央，兩側也是反り石垣，頂上砂礫道與石緣，橋頭四座石燈籠。
- 高麗門：2×2 粗本柱＋冠木、陡切妻小屋頂；後面有控柱與小屋頂，兩扇門扉敞開收在兩側。
- 枡形：門內 29×25 的方形廣場，西、北兩面是加高石基的土塀，東面是櫓門——進城要轉 90 度。
- 櫓門：兩側石垣夾著 9 格寬的門洞，粗柱、冠木、敞開的門扉；上面是 8×26 的渡櫓，一排木格子連子窗，入母屋屋頂兩端鯱。
  城內側北段有石階通上二樓。
- 五重天守：天守台高 13 格（反り＋算木積），上面五層逐層後退；黑色下見板加白色上帶、鐵格窗，
  每層屋頂有銅綠的千鳥破風（一重南北各兩個、東西各一；二重南北各一個大的；三重四個小的；四重東西各一），
  最上層入母屋屋頂、兩端金鯱。南側附櫓兩層，接登城石階與冠木門。
  外觀細節：破風（妻面）做成直條的木連格子、底邊一道白色破風腰、頂點掛金色懸魚；破風外框一圈銅綠破風板；
  每層簷下一圈白色軒裏，最外一排黑白交錯的椽頭；四個簷角往上翹、角上一片銅綠鬼瓦；窗上有往外撐的突上戶；
  一層四角有外凸的石落（倒樓梯托架＋側面鐵砲狹間）。
  室內依樓層分主題（樓梯在中央，一層一層交錯往上，每層樓板下都有吊燈）：
  一層「武具庫」——外圈入側掛槍架、砥石、矢箱、砲，中間用襖（白色拉門＋長押＋欄間格子）隔出內室，堆米俵與糧桶、陶罐；
  二層「武者溜」——疊蓆大間、金襖隔間、兩列座布團、矮几、金屏風、行燈，入側擺甲冑櫃與槍架；
  三層「軍議之間」——長矮几兩側座布團、兩張地圖桌、牆上掛軸、南側金屏風；
  四層「望樓前室」——面北窗的腰掛、太鼓、吊鐘；
  五層「城主座敷」——疊蓆、床之間（掛軸、花器、燭台）、金屏風、矮几與座布團、金色腰板。
- 三重櫓（東南、西北）與二重櫓（西南、東北）：白漆喰、一層四角外凸的石落、腰部一圈白線、銅綠破風板與木連格子破風、
  簷下白軒裏與椽頭、翹起的簷角、窗上突上戶、最上層入母屋屋頂兩端銅綠鯱；
  室內每層有樓梯、梁、吊燈，一層擺朝城外的砲、槍架、砥石與木桶，上層擺箱子、陶罐、書架。
- 本丸御殿：大廣間（21×11）與書院（15×9），石礎、架高緣側與欄柱、障子牆、竹蓆；兩棟以有屋頂的渡廊相連。
  大廣間西側是高一階的「上段之間」：床之間（掛軸、花器、燭台、違棚）、城主座布團與脇息、兩側金屏風，
  隔間是金襖＋長押＋欄間；下段兩列座布團面向上段、四角行燈。
  書院西室是茶室（地爐「圍爐裏」、鐵鍊吊的茶釜、座布團），東室是書齋（書架、書見台、矮几）。
- 土藏兩棟（海鼠壁腰、鐵窗、切妻屋頂）：裡面靠牆堆米俵與木桶、上方一層棚架放箱子與陶罐，側牆一排箱子。
- 庭園：天守西側的池泉庭園（自然形的池、朱色太鼓橋、中島上的雪見燈籠、護岸石與青苔、睡蓮、水邊花草），
  書院南庭的枯山水（白砂與灰砂交錯的耙紋圍著三組石組、黑色石緣、竹垣），御殿西側沿土塀的竹林，
  本丸東側的稻荷社（朱色鳥居、狐像、石燈籠、石台上的小社殿、銅板葺屋頂、千木、鈴與賽錢箱），
  大廣間北緣到池邊的飛石；土塀內側每隔幾格有控柱。
- 井戶、本丸內的黑松與櫻、步道與石燈籠、乾草叢。
- 門扉加了黑鐵飾金具帶與鋲。

【匯入與啟用】
1. 開啟（雙擊）{NAME}.mcpack，用 Minecraft 匯入。手機：下載後用「分享／開啟方式」選 Minecraft。
2. 建立或編輯世界 → 行為包 → 啟用「{NAME}」。
3. 世界要開啟「作弊」（指令），建議創造模式。只需要匯入行為包，不需要更換 db 或世界檔。

【位置與高度（重要）】
- 原點是整座城包圍盒的最小 X/Y/Z 角（西北角的最下方），城佔滿從原點往東 {X} 格、往南 {Z} 格、往上 {H} 格。
- 正門（土橋、高麗門）朝南（+Z）。
- 結構裡地面那一層草地在 y={GS}（城的地面比原點高 {GS} 格；護城河挖到 y=0）。
  所以「原點 Y＝你想要的地面草地 Y − {GS}」。例如要讓城的地面和 Y=64 的草地齊平，原點 Y 用 {64 - GS}。
- 超平坦世界的地面太低（草地在 Y=−61，往下 {GS} 格會超出世界底部），請改用一般世界，
  或在超平坦世界把原點 Y 設成 −64 以上（城會變成一座高出地面 {GS} 格的台地）。

【放置方法一：建築放置台】
啟用本包後，「建築放置台」的選單會自動列出「{NAME}」。放置台以那個方塊為中心放城，高度偏移請照上面的原則設定。

【放置方法二：指令（兩步）】
城有 {X}×{Z} 格，比一次能載入的範圍大，所以先預載區域再放。把 {ox} {oy} {oz} 一起換成你選的原點：
  /execute positioned {ox} {oy} {oz} run function {FN}/prepare
等大約 5 秒，再執行：
  /execute positioned {ox} {oy} {oz} run function {FN}/build
build 會依序載入九件。放好以後可以執行 /function {FN}/cleanup 移除預載區域（名稱 {FN}_a、{FN}_b）。
如果出現「區域尚未載入」之類的訊息，再執行一次 prepare、多等幾秒再 build。
不要站在城中間直接 /function {FN}/build，那樣會把你腳下當成原點。

【放置方法三：手動分件】
九件都不旋轉、不鏡像、完整性 100%，用同一個原點加上各自的偏移（示範原點 {ox} {oy} {oz}）：
{load_lines}
也可以 /give @s structure_block，放下後切到「載入」模式輸入上面的完整 ID；離得太遠的分件要走近一點再載入。

【導覽傳送】
放好之後，用和放置時相同的原點執行（只適用沒有旋轉、沒有鏡像的放置）：
  /execute positioned {ox} {oy} {oz} run function {FN}/goto_tenshu5
{tour}

【空氣覆蓋】
- 包圍盒內的空格都是空氣，載入時會清掉原地的方塊與地形，所以請放在空曠的地方；地下部分是實心的石頭與泥土。
- 這是基岩版行為包，不是 Java 版 schematic，也不是世界存檔，不含 db。

【遊戲內行為與已知簡化】
- 全部是靜態建築；門扉是用方塊做的造型，敞開固定。
- 木桶、箱子、裝飾陶罐、書見台都是空的。屋頂內側是實心的木料（剖視圖裡看到的棕色塊），天守台與石垣內部是實心石。
- 書院茶室的圍爐裏是點著的營火（會燙），站上去會受傷；蠟燭是點著的。
- 疊蓆用竹拼花木板與竹木板交錯表現；金屏風、金襖用竹木板與竹活板門；槍架是兩支上蠟避雷針；砲是橫放的磨製玄武岩。
- 室內有吊燈，但本丸的草地、外堤與屋頂在夜裡照不到的地方仍可能生怪，需要的話自己補燈。
- 鯱是三格的造型（銅綠或金色本體＋上翹的尾巴＋避雷針鰭），避雷針都上過蠟，不會變色。
- 樓梯轉角形狀、玻璃片／鐵柵／柵欄／石牆的連接由遊戲載入後自行更新。

【和參考圖的對照】
照著做的：反り石垣與算木積、石垣上的青苔斑、白漆喰土塀與瓦頂、三重櫓的白壁與銅綠千鳥破風與鯱、
櫓門的石垣夾門洞與上方一排木格子窗、高麗門的粗本柱與小屋頂及兩側石基白壁的土塀、
天守的巨大石台與褐色木壁加白帶、多個銅綠破風、金鯱、側面低一階的石台與登城石階和小木門。
簡化或不同的地方：
- 屋瓦用深灰的深板岩瓦（參考圖偏淺灰），隅棟只在簷端一段用銅綠，其他是黑色隆起的脊（試過全銅綠，遠看像撒了碎片）。
- 千鳥破風是直線三角形，沒有做唐破風的曲線；屋頂的反り用「簷口 2:1、上段 1:1」的折線近似。
- 參考圖是單獨的建築，這裡把它們組成一座有護城河、本丸、御殿與庭園的完整城郭；配置是原創的。

【驗證狀態】
格式驗證通過，尚未在遊戲內實測。
已做的檢查：九個分件重新解析 NBT（格式版本、尺寸、兩層索引的長度與範圍、palette 型別）、每個方塊名稱與狀態對照官方方塊表、
九件拼回去和完整模型逐格相同、不含方塊實體與實體；步行走查：從土橋出發可走到 {n(info['reach'])} 個站立格，
包含高麗門、枡形、櫓門二樓、天守一到五層（含一層內室與入側、二層座敷、三層軍議之間）、四座櫓的頂層、
御殿（含上段之間）、書院茶室與土藏；行為包 ZIP CRC 與包內檔案逐位元組核對。
結構 SHA-256：
{sha}
'''
    (DEST / f'{NAME}_使用說明.txt').write_text(text, encoding='utf-8-sig')


def images():
    for src, tag in (('整體渲染', '整體渲染'), ('內部剖視', '內部剖視')):
        im = Image.open(HERE / 'final' / f'{src}.png')
        assert max(im.size) >= 1600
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


if __name__ == '__main__':
    info = verify.main()
    import finish
    seen, stand = finish.reach(finish.START)
    for fn, label, p, look in TOUR:
        assert seen[p], (fn, p)
    out = pack(info)
    readme(info)
    images()
    print(out, out.stat().st_size)
    print(sorted(p.name for p in DEST.iterdir()))
