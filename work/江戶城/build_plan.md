# 江戶風日本城 任務書

## 1. 需求摘要
- 使用者原話：「做出這種完整的城 一整座完整的」，附 BeanieBuilds 江戶城系列四張圖（三重櫓、櫓門、高麗門、天守）。
- 類型：完整城郭（一整座），不是單棟。原創設計，只取江戶城郭的「構件語彙」，不逐格照抄參考作品。
- 風格關鍵字：江戶城郭、亂石／打込接石垣（反り）、白漆喰、黑木下見板、灰瓦帶青苔、銅綠屋脊與破風、鯱、千鳥破風。
- 交付：江戶風日本城.mcpack＋使用說明＋整體渲染＋內部剖視＋預覽圖/

## 2. 尺寸與座標
- 外框 X=160 × Z=160 × Y=約 80（確切高度建完後定）；切 3×3 分件（64/64/32）。
- 原點最小角。正面（入口）朝南 +Z。
- 地面方塊頂 y=GS=14（站立 y=15）；護城河水 y=1..4、河底 y=0。
- 目標版本 1.26.60；方塊表 bedrock-samples main（1.26.70.3）；block_version=1.26.60 編碼。
- namespace：edojo_261217，分件 id：sec_<i>_<k>。

## 3. 拆解決策
- 單體場景，一個 160×Y×160 陣列建完整模型，存檔時切 9 件。
- 各建築靠「座標約定」連接（城牆線、門洞、地面高度），模組各寫一支檔案：site / walls / gates / yagura / tenshu / grounds，屋頂用共用的高度場屋頂函式 roof.py。

## 4. 模組表
| # | 模組 | 範圍 | 接口 | 檔案 | 狀態 |
|---|---|---|---|---|---|
| 1 | 地形、護城河、外堤 | 全域 0..159 | 河 10..25；城內 ≥26 | site.py | [x] |
| 2 | 本丸石垣（反り、算木積）| 26..133 | 頂 y=14 | site.py | [x] |
| 3 | 土橋、枡形石垣 | 南面 x≈68..92 | 高麗門在南牆 | site.py / gates.py | [x] |
| 4 | 土塀（狹間、瓦頂）| 城牆頂一圈 | 轉角讓給櫓 | walls.py | [x] |
| 5 | 高麗門 | 南牆中央 | 門洞 5 寬 | gates.py | [x] |
| 6 | 櫓門（二層、格子窗）| 枡形東側 | 門洞朝東西 | gates.py | [x] |
| 7 | 三重櫓×2、二重櫓×2 | 四角 | 角落石垣 | yagura.py | [x] |
| 8 | 天守台、五重天守、附櫓與登城石階 | 中央偏北 | 附櫓在南 | tenshu.py | [x] |
| 9 | 本丸御殿（平屋）、井戶、松、石燈籠、步道 | 城內空地 | — | grounds.py | [x] |
| 10 | 室內：天守五層、櫓、櫓門二樓 | 各建築內 | 樓梯連通 | 各模組 interior() | [x] |

## 5. 調色盤（全部對官方表核對）
| 用途 | 方塊 |
|---|---|
| 石垣 | stone_bricks / andesite / polished_andesite / cobblestone / tuff_bricks / tuff / cracked_stone_bricks / mossy_stone_bricks / mossy_cobblestone（漸層：下濕上乾） |
| 算木積角石 | smooth_stone / polished_andesite / calcite 長短交錯 |
| 白漆喰 | calcite / smooth_quartz / white_concrete / white_terracotta |
| 下見板（黑木）| dark_oak_planks / stripped_dark_oak_log / spruce_planks；柱 dark_oak_log |
| 屋瓦 | deepslate_tile_stairs/slab 為主，cobbled_deepslate、polished_deepslate、mossy_cobblestone 斑塊 |
| 屋脊／破風邊 | waxed_oxidized_cut_copper(_stairs/_slab)、waxed_oxidized_copper |
| 破風面 | dark_oak_planks、spruce_planks、gold_block 懸魚點綴 |
| 鯱 | 天守 gold_block/raw_gold_block；櫓 waxed_oxidized_copper |
| 窗 | spruce_trapdoor／dark_oak_trapdoor（格子）、iron_bars（櫓門連子窗） |
| 門 | spruce/dark_oak 原木柱、spruce_trapdoor 門板、iron_bars 格子 |
| 地面 | grass_block、gravel、coarse_dirt、grass_path、packed_mud |
| 植栽 | spruce_leaves/dark_oak_log（松）、cherry_leaves、azalea_leaves、short_grass、fern、bush |
| 燈 | lantern、石燈籠（stone_brick_wall＋lantern＋slab） |

## 6. 細節檢查清單
- [x] 石垣漸層＋反り（下緩上陡）＋算木積轉角＋頂部壓頂石
- [x] 土塀：石基、白壁、瓦頂雙側出挑、狹間（○△□以方孔與柵代表）
- [x] 每座屋頂：出挑 ≥2、下緩上陡、銅綠隅棟、千鳥破風、白色軒裏線
- [x] 天守：下見板＋白帶、各層窗、石落、破風、金鯱
- [x] 櫓門：石垣夾門、粗柱冠木、門扉格子、二樓連子窗
- [x] 高麗門：本柱＋控柱、小屋頂、門扉
- [x] 室內每層：地板、柱、樓梯、燈、陳設
- [x] 非正方形松樹、櫻、草叢、乾草點綴（參考圖地面）
- [x] auto_connect；stats 最大單一方塊（扣地形）≤60%

## 6b. 細節帶設計紀錄
- **屋頂隅棟**（天守、櫓的四角斜脊；從本丸地面與外堤遠看）
  - 意圖：參考圖的隅棟是一道清楚的線，三重櫓是黑色脊加銅綠簷端，天守偏全銅綠。
  - 方案 A 全銅綠（copper）／B 只有簷端兩格銅綠、其餘黑色隆起（tip）／C 全黑隆起（dark）；並排：shots/trial_hip.png
  - 評語：A 的銅綠樓梯在斜線上一格一格錯開，遠看像撒碎片；C 太暗、讀不出脊；B 線條清楚、簷端有銅綠收頭。
  - 定案：B，全城屋頂共用。另把屋面青苔斑裡看起來發黃的 mossy_stone_brick 拿掉，只留 mossy_cobblestone。
- **天守窗**（各層牆面中段；從本丸遠看）
  - 方案 A 雲杉活板門（spruce_trapdoor）／B 鐵柵（iron_bars）／C 鐵柵＋白色窗台；並排：shots/trial_win.png
  - 評語：A 在黑木壁上幾乎消失；B 的直格在暗色窗洞前讀得出「連子窗」；C 的窗台半磚浮在牆外。
  - 定案：B。櫓與櫓門是白壁，仍用雲杉活板門（褐格子在白壁上清楚，和參考圖 2 一致）。
- **室內照明**：一版柱距 4、燈掛在沒有支撐的位置，室內太暗太擠；改柱距 6、燈掛在天花梁下、每 6 格一盞，櫓內加梁掛燈。

## 7. 驗收條件
- [x] 9 分件重新解析、對官方表、拼回等於完整模型
- [x] 渲染：無浮空、無穿模、入口暢通
- [x] 步行可達：土橋→高麗門→枡形→櫓門→本丸→石階→附櫓→天守頂層
- [x] 參考圖差異表
- [x] 玩家視角近景：正面中軸、轉角、背面、夜景
- [x] 交付四檔＋預覽圖

## 8. 參考圖觀察清單
1. 三重櫓：三層逐層略收；白壁、下層有一圈白色腰壁與石落；每層屋頂灰瓦帶青苔斑、白色軒線；一、二層屋頂正面有銅綠千鳥破風（三角面深色木＋銅綠邊、中央紅褐懸魚）；屋脊兩端銅綠鯱；座落在高石垣角。
2. 櫓門：左右石垣（帶青苔斑的淺灰亂石），中間粗木門（冠木、兩扇格子門扉、潛戶），門上一道小瓦簷；上層白壁＋一排木格子窗、白色下緣；入母屋大屋頂，兩端銅綠鯱。
3. 高麗門：兩根本柱＋冠木、小切妻屋頂；門扉是格子木板；兩側土塀＝石基（約 4 層）＋白壁＋瓦頂。
4. 天守：巨大石垣台（打込接，橫向層理），上面第一層幾乎全寬、褐色木壁與一排窗；之上四層逐層後退，每層白帶＋褐木壁，屋頂多個銅綠千鳥破風；頂層入母屋、金鯱；左側低一階的石台與白壁、登城石階與小木門。
- 比例：天守石台高約天守總高的 1/4；櫓第一層高 ≈ 石垣高的 0.6。
- 材質對應：淺灰石垣→stone_bricks/andesite/tuff 混；青苔斑→mossy_stone_bricks/moss；銅綠→waxed_oxidized_*copper；褐木→dark_oak/spruce。

## 9. 進度與變更記錄
- 2026-12-17 任務書建立
- 2026-12-17 地形、石垣、天守、隅櫓、土塀、城門、御殿與景觀完成；試片兩組；步行走查全部通過
- 2026-12-17 9 分件驗證通過，打包交付 structures/江戶風日本城/，向建築放置台報到（1.0.1）
