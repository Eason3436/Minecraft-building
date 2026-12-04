# 熔爐城堡＋附魔台神殿　任務書（「方塊變建築」二連作）

## 1. 需求摘要
- 使用者原話：「還原這兩座 mc 建築」＋兩張 Instagram 截圖（guuisworld「What if Minecraft block as architecture」）。
- 圖 1＝把「熔爐」方塊變成城堡；圖 2＝把「附魔台」方塊變成神殿。基岩版，復刻辨識特徵。
- 交付兩座獨立建築，各自一個資料夾：`structures/熔爐城堡/`、`structures/附魔台神殿/`，各含 mcpack、使用說明、整體渲染、內部剖視。
- 圖中看不到的背面與室內由我依風格補完（標示「推測」）。

## 2. 尺寸與座標
| 建築 | 外框 X×Y×Z | namespace:id | function |
|---|---|---|---|
| 熔爐城堡 | 45×31×42 | `blockarch_261204:furnace_castle` | `furnace_castle/build`、`view`、`inside` |
| 附魔台神殿 | 49×52×49 | `blockarch_261204:enchant_shrine` | `enchant_shrine/build`、`view`、`inside` |
- 原點＝最小角（西北下）；Y=0 是地面那一層（草地／菌岩），請讓原點 Y＝地面方塊高度。
- 正面朝南（+Z）；參考圖視角＝東南上空（南面在左、東面在右）。
- 不規則地塊以外的欄位用結構空位（-1），不清除原地形。
- 目標版本 1.26.60；mojang-blocks.json 取自 bedrock-samples tag v1.26.60.5；block_version=(1<<24)|(26<<16)|(60<<8)。

## 3. 拆解決策
兩座互不相干 → 各自一個生成器檔（furnace.py、enchant.py），共用 core.py（World、圓盤/裙邊/NBT）與 render.py（官方貼圖等角渲染）。
每座是單體、室內外互相牽動 → 同一生成器內分 pass：骨架 → 細節 → 室內 → 景觀。

## 4. 模組表
### 熔爐城堡（建築局部座標 u,v=0..26，世界偏移 bx=8,bz=5；中心 (13,13)）
| # | 模組 | 範圍 | 接口 | 函式 | 狀態 |
|---|---|---|---|---|---|
| 1 | 地塊與裙座 | y0 地塊；y1–2 兩階裙座 | 爐床面 y=2（行走 y=3） | ground / plinth | [x] |
| 2 | 四角圓塔 | 圓心 (3|23,3|23)、直徑 7、y1–21；腰箍 y11–13；深色塔冠 y22–26 直徑 9 | 塔冠地板 y=23 | towers | [x] |
| 3 | 主體牆與簷口 | 牆面 u,v=2/24（厚 2）；簷口 y21–22；女兒牆 y22–24 | 屋頂面 y=21 | walls | [x] |
| 4 | 正面（南）爐面 | 火膛拱 u10–16 y3–9；木樑帶 y11–13；上槽口 u9–17 y15–18 | 前階梯 v25–27 | front | [x] |
| 5 | 東側半圓稜堡＋陽台 | 圓心 (24,13) 直徑 9、y1–12；陽台地板 y13；拱門龕 v12–14 y14–17 | 二樓門 (23,14,13) | bastion | [x] |
| 6 | 西／北立面（推測） | 北面正門 u12–14；窗、扶壁 | 北門 (13,3,2) | backsides | [x] |
| 7 | 一樓：火膛＋司爐大廳 | 火膛 u9–17 v18–22；大廳 v4–16 | 樓梯沿北牆 u18→8 上到 y14 | interior1 | [x] |
| 8 | 二樓：冶煉大廳 | 地板 y13；煙道 u12–14 v17–19 | 梯子 (22,14..21,11) 貼東牆上屋頂（原位置 (20,*,4) 出口被東北塔冠擋住，已移位） | interior2 | [x] |
| 9 | 屋頂 | 屋面 y21；排煙口營火 | 上塔階梯 | roof | [x] |
| 10 | 景觀 | 西南煤堆、東南石料、東側小水池、乾草 | — | landscape | [x] |

### 附魔台神殿（局部 u,v=0..26，世界偏移 11,11；中心 (13,13)）
| # | 模組 | 範圍 | 接口 | 函式 | 狀態 |
|---|---|---|---|---|---|
| 1 | 地塊與三階台基 | y0 詭異菌岩地塊；y1–3 台基 | 地板 y=3（行走 y=4） | ground / podium | [x] |
| 2 | 四角圓塔 | 直徑 7、y1–20；塔頂外擴 y19–21 | 塔頂 y=20 | towers | [x] |
| 3 | 塔頂藍水晶燈 | y21–23 玻璃＋鑽石/海燈芯；竹冠 y24–25；尖桿 y26–30 | — | lantern | [x] |
| 4 | 楣樑與拱 | 四邊 y10–20，階梯狀拱腋；藍光飾帶 y19；簷板 y20 | 屋面 y=20 | entablature | [x] |
| 5 | 中央內殿 | 9×9（u,v 9–17）y4–19，四向拱門 | 附魔台 (13,4,13)＋書櫃環 | cella | [x] |
| 6 | 紅布（屋頂＋垂幔） | 屋頂 y21–22；南、北置中，東偏北、西偏南垂下到 y7–8（南面尖端下有石墩） | — | cloth | [x] |
| 7 | 地板與室內 | 紅毯、燭台墊、書櫃堆、講台、青金石 | — | interior | [x] |
| 8 | 浮空巨書 | 中心上方 y25–31，15×11 | — | book | [x] |
| 9 | 浮空藍水晶與光點 | y33–50 | — | crystal | [x] |
| 10 | 景觀 | 菌岩、蕈芽、黑曜石碎塊、青金石堆 | — | landscape | [x] |

## 5. 調色盤
### 熔爐城堡
| 用途 | 方塊 |
|---|---|
| 塔身、裙座 | stone_bricks 主；cracked_stone_bricks、andesite、stone 點綴；stone_brick_stairs/slab/wall |
| 主牆面 | stone（細紋）、andesite 斑塊、coal_ore（熔爐斑點） |
| 簷口 | andesite、andesite_stairs、andesite_slab、polished_andesite |
| 深色塔冠／女兒牆／拱框 | cobbled_deepslate(+stairs/wall)、deepslate_bricks(+slab/wall/stairs)、cracked_deepslate_bricks、polished_blackstone_bricks、deepslate_tiles、blackstone |
| 火 | lava、magma、netherrack＋fire、campfire、iron_chain |
| 木 | spruce_planks/slab/trapdoor/door、dark_oak_log |
| 玻璃 | light_gray_stained_glass_pane（塔的圓角）、yellow/lime/orange/pink/gray stained_glass（爐口彩色玻璃） |
| 室內 | furnace、blast_furnace、smoker、chest、barrel、anvil、cauldron、coal_block、raw_iron_block、lantern、decorated_pot |
| 景觀 | grass_block、coarse_dirt、short_dry_grass、tall_dry_grass、gilded_blackstone、deepslate_coal_ore、water |

### 附魔台神殿
| 用途 | 方塊 |
|---|---|
| 塔身 | cobbled_deepslate 主；deepslate_bricks、cracked_deepslate_bricks、polished_deepslate；deepslate_lapis_ore（藍點）、deepslate_diamond_ore（青點） |
| 楣樑／內殿 | deepslate_bricks、deepslate_tiles、cracked_deepslate_tiles、chiseled_deepslate、polished_blackstone_bricks、deepslate_tile_slab/stairs |
| 藍光 | blue_stained_glass、light_blue_stained_glass、sea_lantern、diamond_block、lapis_block、soul_lantern |
| 紅布 | red_nether_brick(+stairs/slab/wall)、red_stained_glass、nether_wart_block、nether_brick_fence、red_carpet |
| 金冠 | bamboo_planks、bamboo_slab、bamboo_fence_gate、bamboo_fence、jungle_slab、lightning_rod |
| 巨書 | jungle_planks/slab/stairs（封面）、end_bricks/end_stone_brick_slab（書口）、smooth_quartz/smooth_quartz_slab/quartz_slab（書頁）、light_blue_concrete（字行） |
| 室內 | enchanting_table、bookshelf、chiseled_bookshelf、lectern、red_candle、white_candle、anvil、grindstone |
| 景觀 | warped_nylium、nether_sprouts、warped_roots、obsidian、crying_obsidian、amethyst_cluster |

## 6. 細節檢查清單
- [x] 牆面 3 種以上漸層（兩座）
- [x] 圓塔有腰箍／塔冠外擴／垛口
- [x] 裙座兩階（樓梯＋半磚），台基三階
- [x] 熔爐正面三段：上槽口（柱＋鐵鍊）、木樑＋岩漿燈、火膛拱（岩漿、火、鐵鍊柵）
- [x] 煤礦斑點、彩色玻璃、陽台陶罐
- [x] 神殿：塔頂水晶燈＋金冠＋尖桿；紅布垂幔含半透明條；藍光飾帶
- [x] 浮空巨書（V 形封面、分層書頁、字行）＋藍水晶＋光點
- [x] 每個室內空間有家具＋光源＋小物
- [x] auto_connect（牆、玻璃板、鐵柵、柵欄）
- [x] 岩漿周圍 3 格內無可燃物

## 7. 驗收條件
- [x] NBT 重新解析通過（尺寸、索引、palette、state 對照官方表）
- [x] 渲染圖與參考圖並排比對，列差異修正至少一輪
- [x] 熔爐城堡：北門→一樓→樓梯→二樓→陽台、屋頂皆可步行/攀爬（BFS）
- [x] 附魔台神殿：地面→台基→內殿附魔台前可步行（BFS）；附魔台周圍書櫃 ≥15 且中間為空氣
- [x] 岩漿不外流（來源四周封閉或落入岩漿池）
- [x] 各交付目錄只有四個檔案；已向建築放置台報到

## 8. 參考圖觀察清單
### 圖 1 熔爐城堡（work/block_architecture/ref_furnace.jpg；視角：東南上空 30°）
- 類型：把熔爐方塊放大成城堡；正面＝熔爐正面（上方橫槽＋下方火口）。
- 量體：正方主體＋四角圓塔（塔比主體高約 4–5 格），東側中央半圓稜堡到腰部並頂著陽台。
- 層數：外觀三段（火膛／木樑帶／上槽口）＋簷口；平屋頂、深色女兒牆。
- 屋頂：平頂，有一排小拱的排煙構造，冒白煙（營火煙粒子）。
- 開口：正面下方大階梯拱（深色框、內有岩漿與火、前掛鐵鍊）；上方梯形槽口（3 根深色柱＋鐵鍊）；東面陽台後有尖拱門龕（木門）；稜堡有細長窗（一個透橘光、一個深木）。
- 材質：淺灰石（石磚塔身、石頭牆面、安山岩斑塊與簷口）、煤礦斑點、深板岩塔冠、雲杉木樑、岩漿塊燈。
- 標誌性元素：爐口左側一串半透明彩色玻璃塊（黃綠、橘、粉、灰）；陽台上 4 個陶罐；塔身腰箍；塔的圓角有淺色玻璃板。
- 地形：不規則草地塊、乾草；左下深色煤／黑石堆（鑲金黑石閃點）、右下淺色石料堆、右側小水池。
- 比例錨點：塔身直徑 7 格、塔冠直徑 9 格（磚列計數，1 格≈19px）→ 塔心距 20、主體 27×27、牆高約 21、塔高約 26。
- 推測：北／西立面、室內全部。

### 圖 2 附魔台神殿（work/block_architecture/ref_enchant.jpg；視角：東南上空）
- 類型：把附魔台方塊放大成開放式神殿；黑曜石台身＝四塔＋楣樑，鑽石角＝塔頂藍水晶，紅桌布＝屋頂紅布與垂幔，浮空書＝上方巨書。
- 量體：四角圓塔＋塔間厚楣樑（下緣階梯狀斜拱），四面敞開；坐在三階不規則台基上。
- 屋頂：平頂（半透明玻璃面）＋紅布覆蓋中央並從各邊垂下成尖尾長幔。
- 標誌性元素：塔頂水晶燈（淺藍玻璃罩＋鑽石/海燈芯＋深藍上層＋金色竹冠＋長尖桿）；楣樑下緣一條藍光；塔身直條藍點（深板岩青金石礦）；地板紅色燭台墊與紅毯；中央書櫃堆＋紅蠟燭；右側青金石塊；浮空巨書（木封面、米色書口、白書頁有字行）；最上方雙錐藍水晶（上下各有金冠與尖桿）；周圍漂浮的小光條。
- 材質：深板岩圓石／深板岩磚／磚瓦（偏藍黑）、紅地獄磚、紅玻璃、深紅地獄疙瘩。
- 地形：青綠色地塊（詭異菌岩＋蕈芽）。
- 比例錨點：塔直徑 7、塔心距 20、主體 27×27；塔頂 y≈20、水晶燈到 y≈25、尖桿到 y≈30；巨書底 y≈28；水晶 y≈34–50。
- 推測：內殿配置（中央 9×9 內殿＋附魔台與書櫃環）、北與西面的垂幔位置。

## 9. 進度與變更記錄
- 2026-12-04　建立任務書；下載 1.26.60 官方方塊表與 bedrock-samples 材質，寫共用 core.py（World、NBT 讀寫、形狀工具、步行 BFS、液體外流檢查）與貼圖等角渲染 render.py。
- 熔爐城堡：骨架 → 細節（兩層挑簷、塔冠配色、門龕加高）→ 室內 → 景觀。程式檢查後修正三件事：
  1. 上屋頂的梯子出口被東北塔冠壓住（BFS 到不了屋頂）→ 梯子改到東牆內側 (22,*,11)，屋頂與四座塔冠皆可達。
  2. 火膛西側外的煤炭塊距岩漿 2 格（可燃）→ 生成器結尾把岩漿／火 3 格內的煤炭塊換成深板岩煤礦。
  3. 東側小水池原本因超出地塊被略過 → 補上池岸並放在 Y=0 層（液體檢查對最底層只檢查四周）。
- 附魔台神殿：第一版紅布全用紅地獄磚，渲染後太暗太厚；改為紅羊毛／紅混凝土為主、紅地獄磚與地獄疙瘩塊當皺褶，垂幔改成單層並收尖；
  巨書由 17×13 縮成 15×11 並降到 y25；地塊由 43 放大到 49 讓菌岩地面露出；地墊改 3×3 紅地毯圈＋珠光蛙光體。
- 匯出：export.py 重新解析 NBT 逐格比對、渲染整體與四格剖視、打包 mcpack、寫使用說明、向建築放置台報到；build.py 重建放置台清單（71 座）。
- 狀態：全部模組完成；格式與程式檢查通過，尚未在遊戲內實測。

### 與參考圖的差異表（修正一輪後）
| 項目 | 參考圖 | 目前成果 | 處理 |
|---|---|---|---|
| 熔爐：整體色調 | 光影包下偏藍的亮灰 | 原版材質的中性灰 | 保留（材質包差異），說明檔已註明 |
| 熔爐：簷口 | 厚而外挑的淺色簷 | 第一版太薄 | 已修：y20–22 兩層挑簷 |
| 熔爐：門龕 | 高尖拱 | 第一版偏小 | 已修：3 寬、y14–18 |
| 熔爐：屋頂煙霧 | 灰色煙團 | 無法用方塊固定 | 以排煙槽內 3 個營火代替 |
| 熔爐：正面比例 | 相機較正對南面 | 等角圖被東南塔冠擋住一部分 | 幾何相同，僅渲染視角差異 |
| 神殿：紅布亮度 | 亮紅（紅地獄磚＋光影） | 第一版暗紅 | 已修：改紅羊毛／紅混凝土為主 |
| 神殿：垂幔 | 薄、由 5 寬收尖 | 第一版像粗柱 | 已修：單層、12 段收尖、尖端圍牆柱 |
| 神殿：巨書大小 | 約 15×10 | 第一版 17×13 | 已修：15×11，降低高度 |
| 神殿：台基 | 較高、有大階梯與崩落石塊 | 3 階＋碎石裙 | 部分：加了碎石裙與殘垣，高度未加 |
| 神殿：地面紅墊 | 約 2×2 的紅框白心 | 3×3 紅毯圈＋蛙光體 | 近似（原方塊無法辨識） |
| 神殿：草叢 | 高而密的淺色草 | 地獄芽與扭曲菌根 | 近似 |
