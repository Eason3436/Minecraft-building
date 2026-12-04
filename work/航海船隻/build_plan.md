# 任務書：航海船隻原型（方案三：停泊＝方塊、航行＝實體）

## 1. 需求摘要
- 使用者：「如果我想做一個 mc 模組來開這些船呢」→ 選方案三「好，做第三種的原型」。
- 基岩版附加包（BP＋RP），先支援聖克拉拉號（中古克拉克帆船），之後可套用到海盜船五款、戰艦。
- 停泊時是真正的方塊結構（可走進船艙、開箱子）；起錨後整艘船變成一個可騎乘的實體在海上航行；拋錨時再變回方塊。

## 2. 架構
| 部分 | 檔案 | 說明 |
|---|---|---|
| 轉換器 | tools/ship_sailing/convert.py | 讀 .mcpack 內的 mcstructure → 外觀實體模型（只留外面看得到的面、同材質合併）、材質圖集、船體遮罩（script 用） |
| 打包 | tools/ship_sailing/build.py | 產生 RP/BP 生成檔、pack_icon，輸出 addons/航海船隻/航海船隻.mcaddon |
| 行為包 | BP/entities、BP/items、BP/scripts | 航行實體（無重力、無碰撞、8 座位）、船舵物品、腳本 |
| 資源包 | RP/entity、models、textures、animations、texts | 實體外觀、搖晃動畫、船舵圖示、中文名稱 |

## 3. 腳本流程（@minecraft/server 2.0.0）
- 船舵右鍵：
  - 不在船上、附近沒船 → 表單：在前方海面放下新船／登記腳下已放好的船。
  - 站在停泊的船上 → 表單：起錨出航。
  - 騎著航行中的船 → 拋錨。
  - 在航行的船旁邊（掉下船）→ 登船。
- 起錨：structureManager.createFromWorld 存下目前的船（含箱子內容）→ 非船身格設為結構空位 → 生成實體、讓船上的玩家坐上 → 船身格清掉（海平面以下填水、以上填空氣）→ 清掉掉落物。
- 航行：駕駛者 W 加速、S 減速／倒退、A/D 轉向；每 tick clearVelocity＋applyImpulse；前方取樣擱淺檢查。
- 拋錨：航向取最近 90°，算原點 → 檢查船身範圍都是水或空氣 → structureManager.place 旋轉放回 → 檢查探針方塊（磁石）確認旋轉方向，錯了自動校正 → 玩家傳送到甲板。

## 4. 座標約定
- 結構本地：船首 -Z、水線 y=5、船中線 x=10；樞紐（實體原點）= (10, 33)，實體 y = 水面方塊頂（本地 y=6）。
- 模型：x = -(lx+0.5-10.5)…（基岩版幾何 X 與世界相反）、z = lz-33.5、y = ly-6，乘 16。
- 旋轉（假設順時針）：r=0 船首北 yaw 180；r=1 船首東 yaw -90；r=2 船首南 yaw 0；r=3 船首西 yaw 90。
  R1(lx,lz)=(Z-1-lz, lx)；R2=(X-1-lx, Z-1-lz)；R3=(lz, X-1-lx)。實際方向靠探針自動校正。

## 5. 驗收條件
- [x] 轉換器輸出幾何 JSON 可解析、5639 個 cube（外露面 4060＋小物件 1579）、圖集 1024×1024
- [x] 模型預覽渲染（preview.py 依 cube/UV 重畫）外觀正確
- [x] JS 以 node --check 語法通過，API 名稱對照 @minecraft/server 2.0.0 index.d.ts；test/run.sh 模擬世界流程測試通過
- [x] 打包 .mcaddon，manifest UUID 不重複
- [x] 繁中使用說明（含限制與尚未實機測試）

## 6. 進度與變更記錄
- 2026-12-04 任務書建立；查 @minecraft/server 2.0.0：structureManager.createFromWorld/place、Structure.setBlockPermutation(undefined=空位)、fillBlocks、inputInfo.getMovementVector、EntityRideableComponent.addRider、system.runJob 皆存在。實體元件依 Microsoft 文件：physics、rideable（third_person_camera_radius）、body_rotation_always_follows_head（1.21.90）。
- 2026-12-04 convert.py：外部灌水判斷可見面、同貼圖合併 ≤8×8 平面（雙面貼圖，不怕面向命名錯）、小物件（欄杆、鐵欄、鎖鏈、燈籠、鐘、半磚、地毯、活板門）；貼圖取自 bedrock-samples 烘焙成圖集。
- 2026-12-04 main.js：船舵選單、放新船、登記既有船（船鐘＋釀造台＋磚半磚三探針）、起錨（createFromWorld→空位化→生成實體→上船→清船身→清掉落物）、駕駛（W/S/A/D、擱淺帶狀取樣、擱淺後每 tick 檢查防止往前擠）、拋錨（腳印檢查→放回→探針確認旋轉方向自動校正→傳送到甲板）。impulse 推不動時自動改用傳送。
- 2026-12-04 模擬世界測試（test/run.sh）：四個方向 9862 格位置全對、旋轉方向相反時自動校正、薄牆前停下。打包 addons/航海船隻/（mcaddon＋使用說明＋模型預覽）。尚未實機測試。
