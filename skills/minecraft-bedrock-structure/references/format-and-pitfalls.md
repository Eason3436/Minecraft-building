# 來源與可重用經驗

- 官方方塊表：https://github.com/Mojang/bedrock-samples/blob/main/metadata/vanilladata_modules/mojang-blocks.json （實作時優先選對應遊戲版本的 tag，不默認 main 是使用者版本。）
- 結構格式：https://github.com/Bedrock-OSS/bedrock-wiki/blob/wiki/docs/nbt/mcstructure.md
- db 工具：https://github.com/Amulet-Team/Amulet-LevelDB （pip 1.x 的模組通常是 leveldb，其他版本可能不同；檢查實際 API。）

## 本次流程學到的修正

1. 61 寬 × 61 深 × 35 高 → NBT [61,35,61]，每層 130235 整數，兩層各自同長。
2. 來源原有 qqqq 為 5³，仍能重建成更大模板。來源有結構方塊自身的 block entity 時，不要一起複製進新寺廟造成誤存。
3. `.mcpack` 是 ZIP 容器但副檔名直接為 mcpack，manifest 在根；不是完整世界，不需 level.dat 或 db。
4. 只读 db 副本也可能更新鎖/日誌，所以不對原檔直接開庫。此 skill 不保留寫回 db 的程式碼。
5. palette version 是遊戲方塊資料版本，不等於 manifest 版本。範例沿用來源的 18168865；變更目標版本時重新確認。
6. 方塊 ID 會改名，例如 chain/iron_chain、weighted pressure plate；依正式表選擇，不用 Java 名稱硬套。不要用自動替換未知方塊為 air 來掩蓋錯誤。
7. 顏色判斷中 `air in name` 也會命中 stairs，導致階梯被畫成白色；air 需完整 ID 比較。
8. 樹葉 persistent、植栽不穿走道、樓梯出口留頭部空間、屋頂與上層牆連續。視覺檢查不能取代實際載入測試。
9. 水上 moss_carpet 與其上蠟燭可能失去支承；用可存活的睡蓮葉與有土壤支承的花瓣島嶼做蓮花意象，別聲稱原版有蓮花方塊。
10. 主要層 air 會清空包圍盒，-1 才保留原地形；次層 -1 不代表主要層也不覆蓋。
11. Empty entities list 應使用 Compound 元素型別；整數資料用 ListTag[IntTag] 而不是 IntArrayTag。
12. 新的專用 namespace 防止世界舊存檔優先於包內同名結構。說明檔需用包內實際 ID。
13. `block_version` 是遊戲版本編碼：`(major<<24)|(minor<<16)|(patch<<8)`，例如 26.50 為 `(1<<24)|(26<<16)|(50<<8)`；本專案既有生成器都用此算法，與 mojang-blocks.json 的版本要一致。
14. 26.x 起樓梯多了 `minecraft:corner` state（`none`/`inner_left`/…）。`StructureBuilder.block()` 預設取第一個值 `none`，遊戲載入後會依鄰接重算，不需要手動填。
15. `chain` 已改名 `iron_chain`，另有 `copper_chain` 系列；橡木活板門/門/按鈕/壓力板是無前綴的 `trapdoor`/`wooden_door`/`wooden_button`/`wooden_pressure_plate`。完整命名例外表在 `block-catalog.md` 第 1 節。
16. 牆、玻璃板、鐵欄、銅欄的連接是 state（`wall_connection_type_*`、`minecraft:connection_*`），結構載入時不一定重算；`save()` 前呼叫 `StructureBuilder.auto_connect()` 依鄰接補上，否則整排玻璃板會是孤立十字。1.26 起柵欄也有 `minecraft:connection_*` state，`auto_connect()` 已一併處理（柵欄只連柵欄／柵欄門與實心方塊）。
17. 全域 Python 可能沒有 numpy/amulet_nbt；本專案 `work/active_mob_tower/vendor/` 有 Python 3.10 的預編譯套件，用 `PYTHONPATH=<vendor> py -3.10` 或在生成器裡 `sys.path.insert` 即可，不要對其他版本盲目編譯。

18. **方向 state 對照（2026-11 薰衣草丘小鎮以 PyMCTranslate bedrock_26_60 核對）**：
    - 門 `minecraft:cardinal_direction` 跟 Java facing 差 90°：south→east、west→south、north→west、east→north。牆沿 X 走（門洞朝南北）時要用 `east` 或 `west`，寫成 `north`/`south` 會讓門板垂直於牆。
    - 活板門 `direction` 0/1/2/3 = Java facing 東/西/南/北；開啟時板子貼在 facing 的反側，所以百葉窗放在牆外一格、`direction` 用牆的外法線方向。
    - 床 `direction` 0/1/2/3 = 床頭朝南/西/北/東；樓梯 `weirdo_direction` 0/1/2/3 = 高側朝東/西/南/北。
    - 火把 `torch_facing_direction`：PyMCTranslate 對照為 `west` → Java 牆火把 facing east（貼在西側方塊上）。這與 block-catalog 舊寫法「貼西牆用 east」相反，尚未遊戲實測；不確定時改用燈籠＋鐵鍊。
19. 大型建築群（超過 64×64）可用「單一大陣列＋地塊表」：每棟一個 `build(p)` 模組、只用地塊局部座標並由 Plot 擋住越界，最後統一 `auto_connect`、切 50×50 分件、function 一鍵載入；可多個子代理平行建造。
20. 水中的柵欄、樓梯、半磚、海草等非實心方塊，次層（第二個 block_indices）要放水，否則載入後周圍會出現空氣泡；tickingarea 每區不可超過 100 區塊，150×150 要拆兩區。
21. **NBT 套件裝不起來不必卡住**：新版 Python（3.13 起）可能沒有 `amulet-nbt` 的預編譯 wheel，編譯又會失敗。`structure_builder.py` 會自動改用同資料夾的純 Python `mini_nbt.py`（介面相同，已驗證讀入再寫出與原檔逐位元組一致）。
22. **修改既有結構不要整棟 `auto_connect()`**：它會重算所有玻璃片與牆，把原本的連接狀態一起改掉（琉璃金鑾殿 v2 曾因此多改了 300 多格不相干的窗與欄杆）。用 `auto_connect(region=…)` 只算動過的範圍；存檔後做差異檢查，確認變動都落在預期範圍。另外 `auto_connect` 現在不再把活板門、門、告示、鐵鍊、避雷針、`light_block` 當成實心。
23. **同一段細節套到四個立面前，先確認四面的構造一樣**：正面是開敞柱廊、背面與側面是封閉牆時，「清掉柱間再放雀替」這種步驟會在牆上鑿洞。套用前用條件判斷（例如下方一格是不是空氣），套完每一面都要看。
24. **腳本不要取和標準函式庫同名**（`inspect.py`、`random.py`、`json.py`、`types.py`…）：同資料夾的其他腳本 import numpy 時會載到你的檔案而崩潰。
25. **`work/` 被 gitignore**：生成腳本與任務書要 `git add -f work/<專案>/*.py work/<專案>/build_plan.md`，否則下次只能從 `.mcstructure` 反推。貼圖快取、解壓的來源、輸出的 `.mcstructure` 與圖不必加。
26. **帶釉陶瓦朝向**：`closeup_render.py` 的旋轉對應取自 Java 版模型（facing 南=0°、西=90°、北=180°、東=270°），基岩版尚未實機驗證。排花紋時用成對鏡射或單格成圖，不要做必須精準對花的拼圖；說明檔照實註明。
27. **渲染器的外型近似**：`closeup_render.py` 對沒有專屬模型的方塊以整塊或近似外型繪製，並在輸出列出「近似繪製」清單；看到清單裡有關鍵構件時，那一處以遊戲內為準。`block_textures.shape_of()` 決定外型分類，新增方塊族群時在那裡補。
28. **樓梯、活板門的左右不要心算**：用 `Frame` 的 `stairs('left'|'right'|'in'|'out')`、`trapdoor('in')`、`facing_direction('out')`。已用近景渲染核對過：面向北方時東在右手邊，樓梯高側與活板門貼附側都正確。
29. **需要支撐的方塊不要放在「看起來可以」的地方**：結構檔什麼都放得進去，但燈籠、鐘、按鈕、拉桿、壓力板、地毯、蠟燭、火把在載入後遇到方塊更新，支撐不合法就會掉成物品。最保險是整塊實心面；吊掛燈籠掛在整塊或鏈下方確定可行，掛在下半磚底面未實機確認，用了要在使用說明寫明。鏈、避雷針、末地燭、砂輪、鍋釜、漏斗不需要支撐。完整規則在 `block-expression.md` 9.4。
30. **半磚上面再放東西會浮半格**：下半磚頂面在半格高，上一格的細桿或小件會懸在空中（琉璃金鑾殿第一版的嘉量，避雷針就浮在石半磚上方，第三輪才從近景圖發現）。用玩家視角近景檢查每個接縫。
31. **水平朝向尚未實機確認的方塊**：鐘、砂輪、鐵砧、頭顱的 `direction`／`cardinal_direction`，以及橫放避雷針、末地燭的 `facing_direction` 哪一端是頭，`closeup_render.py` 是依資料推定的。設計成轉 90° 或頭尾對調仍成立，並寫進使用說明。
32. **基岩版名稱和 Java 不同**：橡木柵欄門 `fence_gate`、橡木活板門 `trapdoor`、鐵鏈 `iron_chain`、物品展示框 `frame`、切石機 `stonecutter_block`。`block_lab.py` 遇到不存在的名稱會列出相近的官方名稱；不要憑記憶寫。
33. **細桿與小件只在近處有效**：避雷針、鏈、蠟燭、按鈕在 10 格外幾乎看不到（琉璃金鑾殿翼角試過「頭朝下的避雷針當垂飾」，從月台仰看只剩一個點，夜裡消失，改用鏈加燈籠）。小件留給門廊、月台、室內。
34. **橫向伸出的零件會佔掉旁邊一格**：橫放的避雷針雖然很細，那一格玩家仍然過不去。放之前確認旁邊不是唯一的走道，並把多佔的格子寫進使用說明。
35. **`block_lab.py shapes` 的幾何是渲染器的模型**：告示、吊牌、頭顱、床等仍是近似外型（輸出會標 ※近似）；橫幅、物品展示框內容、花盆裡的植物需要方塊實體資料，本技能不產生。
36. **大型場景可以不經 `StructureBuilder`、自己寫 NBT**：潮音環線山城用 `struct` 自寫未壓縮 little-endian NBT（整數清單直接用 numpy `<i4` 的 `tobytes()`），每個分件各自壓縮調色盤，再用自寫解析器逐格比對回來。256×128×256 切 16 分件約 10 秒。
37. 檢查程式比對方塊名稱要小心子字串：`'air' in name` 會命中 `stairs`，曾讓步行連通檢查把走不上去的路判成可達。`air` 一律完整比對。
38. 可搭乘的鐵路另見 `railway.md`：動力軌放太疏在渲染圖上看不出來，要用走查腳本量間距。

## 範例適用範圍

temple_example.py 是固定座標的可修改範例，不是任意尺寸參數化生成器。render_example.py 只適用該範例產生的 voxel/palette 檔案及標題；其他建築改用 closeup_render.py（直接讀任何 `.mcstructure`，官方貼圖、玩家視角、夜景、剖視）。花盆、鐘、告示等 block entity 的特殊內容需另外設定，範例不含告示文字。套件格式验证只能證明結構與容器一致，不能證明每版客戶端都正確顯示。
