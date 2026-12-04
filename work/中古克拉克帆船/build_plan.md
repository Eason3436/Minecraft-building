# 任務書：中古克拉克帆船（聖克拉拉號）

## 1. 需求摘要
- 使用者：「調用最新的技能做出一艘中古時期的船艦」。基岩版，可匯入行為包、結構方塊載入。
- 自行決定：15 世紀歐洲克拉克帆船（carrack）——大航海時代前夕的遠洋商戰兩用船。
- 名稱：中古克拉克帆船「聖克拉拉號」；顯示名稱 `中古克拉克帆船`；載入 ID `medieval_261204:carrack`。
- 與既有「海盜船五款」區隔：無骷髏海盜元素；重點是高聳的艏樓／艉樓、紅十字方帆、三角拉丁帆、戰鬥桅盤、盾牌欄、木錨、鞭桿舵等中世紀特徵。

## 2. 風格關鍵字
高艏高艉、圓胖船身、水平護舷木條（wales）、豎向加強材、盾牌列、白帆紅十字、拉丁三角帆、圓形戰鬥桅盤、長三角旗。

## 3. 尺寸與原點
- 結構 X=21（寬）、Y=52（高）、Z=64（長）；NBT size `[21,52,64]`。
- 船首朝北（−Z，船首斜桅尖在 z=0），船尾朝南（+Z）。船中線 x=10。
- 水線：結構本地 Y=5；主世界海面 Y=62 → 載入原點 Y=57。
- 船殼外的空格用索引 -1（保留原有海水），船殼內部空氣保留為 air（避免進水）。

## 4. 拆解決策與 pass 表
室內與外殼互相牽動 → 單一生成器 `gen.py`，分 pass：

| # | pass | 範圍 | 接口 | 函式 | 狀態 |
|---|---|---|---|---|---|
| 1 | 船殼骨架 | z 5..56, y 0..13 | 甲板：貨艙地板 y=2、下甲板 y=6、主甲板 y=10 | hull() | [x] |
| 2 | 艏樓／艉樓 | 艏 z 4..18、艉 z 40..56 | 艏樓甲板 y=14、上艏樓 y=17；後甲板 y=14、艉樓甲板 y=18 | castles() | [x] |
| 3 | 細節 | 船殼外側 | 護舷木、豎材、盾牌、砲門、錨、舵、艉窗 | details() | [x] |
| 4 | 室內 | 各艙 | 艙口梯：z=24、z=36；艉樓梯 | interior() | [x] |
| 5 | 桅杆帆具 | 前桅 z=14、主桅 z=30、後桅 z=46、斜桅 z 0..9 | 戰鬥桅盤 y=34(主)/y=30(前) | rigging() | [x] |
| 6 | 外部空格改 -1、auto_connect、stats、存檔 | — | — | finish() | [x] |

## 5. 調色盤（已用 mojang-blocks.json 核對）
| 用途 | 方塊 | 備註 |
|---|---|---|
| 水下船殼（塗焦油） | dark_oak_planks / stripped_dark_oak_wood / mangrove_planks | 漸層 |
| 水上船殼 | spruce_planks 5 / stripped_spruce_wood 2 / oak_planks 1 | 漸層 |
| 護舷木 | dark_oak_log pillar_axis=z | y=5、8、11 |
| 豎向加強材 | stripped_dark_oak_log pillar_axis=y | 艏艉樓外側 |
| 甲板 | spruce_planks / oak_planks / stripped_oak_wood | 縱向條紋 |
| 欄杆 | spruce_fence / dark_oak_fence | auto_connect |
| 盾牌 | red_wool / white_wool / yellow_wool | 艉樓與艏樓欄 |
| 簷口／收邊 | spruce_stairs、dark_oak_stairs、spruce_slab | 倒置 |
| 帆 | white_wool + red_wool 十字 / 拉丁帆 white_wool | |
| 桅與桁 | stripped_spruce_log / spruce_log / dark_oak_fence 索具 | |
| 艉窗 | glass_pane + spruce_trapdoor + dark_oak_planks 框 | |
| 燈 | lantern + iron_chain | 艉燈三座 |
| 貨物 | barrel / chest / hay_block / white_wool / brown_wool / decorated_pot | |
| 船艙家具 | bed / bookshelf / lectern / cartography_table / spruce_stairs 椅 | |
| 廚房 | smoker / furnace / cauldron / brick_block | |
| 砲 | polished_basalt pillar_axis=x + dark_oak_slab 砲架 | 下甲板 |
| 錨 | iron_chain + iron_bars + dark_oak_log 錨桿 | |

## 6. 細節檢查清單
- [x] 船殼至少 3 種方塊漸層、水上水下兩段配色
- [x] 三道護舷木＋豎向加強材（凹凸層次）
- [x] 艏艉樓外挑＋倒置樓梯簷口
- [x] 盾牌欄、砲門蓋、艉窗、艉燈
- [x] 每個艙室 家具＋光源＋小物
- [x] 帆有鼓起曲面，不是平板
- [x] auto_connect 欄杆／玻璃板
- [x] stats：distinct ≥ 20，最大單一方塊 ≤ 60%

## 7. 驗收條件
- [x] NBT 重新解析通過
- [x] 渲染圖打開檢視：無浮空、帆桅連接、艙口與梯子可通行
- [x] 貨艙、下甲板、艏樓、船長室、艉樓上艙皆可進入
- [x] 交付目錄只有四個檔案

## 8. 參考圖觀察清單
無參考圖。

## 9. 進度與變更記錄
- 2026-12-04 任務書建立。
- 2026-12-04 pass 1–6 完成：船殼、艏艉樓、細節、室內、桅帆索具、外部 -1。stats：57 種方塊、最大占比 spruce_planks 21.8%。
- 2026-12-04 修正：去掉水下紅色 mangrove、舵去鐵塊、床位與廚房重疊、絞盤擋大艙門；加爬桅梯與上艏樓梯子；貨艙中央貨堆。
- 2026-12-04 check.py：NBT 重新解析通過、全船單一連通體、吊燈蠟燭床門支撐無誤；剖視圖改正投影（縱剖＋四層平面）。
- 2026-12-04 打包 structures/中古克拉克帆船（加 function medieval_ship/carrack）、放置台報到 1.0.1、build.py 重建清單、README 更新。完成。

## 1.1 版（使用者要求：貨艙穀物隔間、船員艙房間、船長室加細、牢房）
- [x] rooms.py：貨艙橫向隔艙壁 z22/28/34/40/47/54，正面 x=9/11（下板＋柵欄＋頂梁＋門），八個隔間（穀倉×2、乾糧、酒水、蔬果、貿易貨、布匹、火藥庫）
- [x] 下甲板：看守處、牢房×2（鐵欄、鐵門、走道柱上拉桿 lever_direction east/west，已查 minecraft.wiki）、船員艙×6（含水手長室、木匠室）、廚房（磚灶＋煙囪穿出主甲板）、食堂、砲室（砲門改 z41/45/49）、大副室、船醫室
- [x] 船長室：窗台長椅、大書桌、床鋪角落、書牆、海圖桌、講台、黃邊紅心地毯、寶箱、三盞吊燈
- [x] check.py：單一連通體、支撐、24 扇門兩側可通行、鐵門旁柱子由拉桿充能
- [x] 剖視圖改為放大平面圖並標房間名稱；重新打包 1.1.0（沿用 UUID）→ 報到後 1.1.1
- 2026-12-04 1.1 完成。
