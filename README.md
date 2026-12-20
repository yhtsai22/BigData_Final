# Predicting Taipei YouBike Station Availability（G6 期末專題）

NYCU「大數據分析技術與應用」Fall 2026 期末專題，Group 6。
這份 README 是整個專案的總覽：在做什麼、資料、方法、評估、結果、做過的實驗、檔案在哪裡。
更細的資料與特徵說明（含真實範例與數字）在 [docs/notes_full_zh.md](docs/notes_full_zh.md)。

> 所有數字都來自 repo 裡的結果檔（`lgbm/results/`、`lgbm_expA/results/`）。課程規定 AI 幻覺會扣分，回答時只能引用這裡有的數字。

---

## 0. 課程與團隊

| 項目 | 內容 |
|---|---|
| 題目 | Predicting Taipei YouBike Station Availability：預測臺北 YouBike 2.0 各站 +15 / +30 / +60 分鐘後的車數、空位，以及會不會空站（0 車）或滿站（0 空位） |
| 組員 | 413551034 蕭至恆（Hsiao）、314551178 陳鎮成（ST-GNN）、315551063 張斯愷、315551053 許顥勳、314553004 蔡依樺 |
| 本 repo 主人的角色 | **LightGBM（role C）**，不做 GNN（只給建議） |
| 繳交 | 影片＋投影片 2026-12-22 23:55 上傳 E3（`Project_G6.mp4` / `Project_G6.pdf`），不收遲交 |
| 投影片規則 | 英文、16:9、最多 15 頁（不含 references）；第 1 頁要有題目、組別、組員與學號；要有分工頁；影片講的內容都要在投影片上 |
| Demo session | 2026-12-23（週三），G6 排在 11:10–12:00 時段第一組；5 分鐘報告＋5 分鐘問答，自備筆電 |
| 其他規則 | 不能重複 12/2 progress update 講過的內容；AI 生成影片 0 分；AI 幻覺扣分 |
| 老師在 progress update 後的要求 | 不只看 MAE/F1，要評估「用預測去調車（補車）」能帶來多少好處 → 做了 Top-K 調度名單與車隊模擬 |

課程規格：[BigData_FinalProject.pdf](BigData_FinalProject.pdf)、Demo 規則：[BigData_DemoSession.pdf](BigData_DemoSession.pdf)、12/2 progress update 投影片：[Group6.pdf](Group6.pdf)。

---

## 1. 資料

處理好的資料版本 `processed_2026-12-11`（由組員整理，資料本體 1.3 GB 不放進 repo，只放說明文件 [processed_2026-12-11/processed_2026-12-11/docs/](processed_2026-12-11/processed_2026-12-11/docs/)）。期間 2025-11-30 至 2026-11-29，臺北市。

| 表 | 筆數 | 內容 |
|---|---|---|
| `bike_availability` | 297,205,020（53 個週檔） | 每站的車數、空位、營運狀態、更新時間（TDX Historical API） |
| `bike_station` | 2,044 個「站點版本」 | 站名、經緯度、容量（容量會隨時間改，所以有 valid_from / valid_to）、到捷運與各級學校距離 |
| `weather` | 78,840 | CWA CODiS 每小時觀測（臺北 9 個測站），用雨量、溫度、濕度、風速 |
| `weather_forecast` | 702,240 | ECMWF 預報（Open-Meteo 歷史預報） |
| `mrt_station` | 459 | 捷運出口位置 |

### 三個時期的紀錄方式不同（已驗證）

| 期間 | 紀錄方式 | 能不能用 |
|---|---|---|
| 2025-11-30 至 2026-03-14 | 很稀疏，很多變動沒記到（每站每天只 18 次變動，32% 的變動一次跳 3 台以上） | 不用 |
| 2026-03-15 至 08-29 | **有變動才記一筆**（change-only），看起來完整 | 拿來算「站點長期特性」（P 層） |
| 2026-08-30 起 | **每站每分鐘一筆** | 訓練、驗證、測試 |

使用者決定：相信 change-only 期間沒有斷線，所以 3/15 到 11/29 都算可用。

---

## 2. 整體流程（`lgbm/`）

```
processed data ──build_grid.py──▶ 5 分鐘格點 (1,828 站 × 26,496 格)
               ──build_profile.py──▶ 站點長期特性 (3/15–8/29)
               ──build_features.py──▶ 特徵表 (每站每 15 分鐘一列，9/1–11/29，約 1,525 萬列)
               ──train.py──▶ baseline + M0..M5 + FINAL，回歸 + 空站 + 滿站，3 個時距
               ──analyze.py──▶ ablation、leave-one-out、重要度、情境分析、Top-K 調度名單 → results/summary.md
               ──fleet_sim.py──▶ 車隊調度模擬 (40 場)
               ──export_demo.py + export_demo_extra.py──▶ demo/ 網頁資料
```

### 2.1 格點（`build_grid.py`）
- 格點 t 的值 = 更新時間 ≤ t 的最後一筆（**無條件進位**：10:01 的紀錄從 10:05 才能用，避免偷看未來）。
- 往前補值最多 6 格（30 分鐘），超過就留空值，不拿舊狀態冒充現在。8/30 之後正常週 99.87% 的間隔 ≤ 1.5 分鐘；99.6% 被補的格子資料年齡 < 5 分鐘。
- 只有「正常營運」的時段才算。容量用當天有效的站點版本。
- 佔用率 ratio = 車數 ÷ 容量。

### 2.2 特徵（66 個，分 6 層）

每一列 = 某站 × 某決策時間 t（每 15 分鐘一個），所有特徵只用 t 當下已知的資訊。

| 層 | 數量 | 內容 |
|---|---|---|
| A 歷史 | 20 | 現在的 ratio / 車數 / 空位；過去 5–60 分鐘的變化；60 分鐘滾動平均、標準差、最小、最大；過去一小時碰到 0 車 / 0 位的次數；昨天、上週同一時刻（現在與目標時刻各一組） |
| B 日曆 | 10 | 時刻 sin/cos、星期、週末、國定假日（9/25、9/28、10/9、10/26）、休息日、早晚尖峰、目標時刻是否放假 |
| C 地理與捷運 | 11 | 容量、經緯度、最近捷運出口距離、500 m 內捷運站數、到各級學校距離、是否在大學內 |
| D 天氣 | 10 | 過去 1 / 3 小時雨量、溫度、濕度、風速（最近測站）；目標時刻的 ECMWF 預報（只用發布時間 + 6h12m ≤ t 的那一版） |
| E 鄰近站 | 5 | 最近 5 站的平均 ratio、15/60 分鐘變化、空站比例、滿站比例 |
| P 站點長期特性 | 10 | 用 3/15–8/29 算「每站 × 平日/假日 × 時段」的平均 ratio、變化、空站率、滿站率、資料筆數等（和訓練期不重疊，不會洩漏） |

### 2.3 訓練（`train.py`）
- **依時間切分**：train 9/1–11/7（1,164 萬列）、val 11/8–11/14（121 萬列，只用來提早停止和挑分類門檻）、test 11/15–11/29（約 237–239 萬列）。目標時間 t+h 要和 t 在同一段才保留。
- **回歸**：學 ratio(t+h) − ratio(t)，L1 loss（用 L2 時因為大部分變化是 0，early stopping 第 1 輪就停）。
- **分類**：t+h 那一刻是否空站、是否滿站，各一個 binary 模型。
- **參數**：learning_rate 0.1（FINAL 分類 0.05）、num_leaves 255、min_data_in_leaf 500、feature_fraction 0.8、bagging 0.8、lambda_l2 1、seed 0。只用 CPU（pip 版 LightGBM 沒有 GPU 支援）。
- **版本**：M0 = A、M1 = +B、M2 = +C、M3 = +D、M4 = +E、M5 = +P（M0–M5 抽樣 200 萬列訓練）；**FINAL** = M5 的特徵、用全部 1,164 萬列。

---

## 3. 評估方式

### 3.1 指標
- **MAE（主要）/ RMSE，單位「台」**：預測 ratio 截在 [0,1] × t+h 的容量 = 預測車數，和實際車數比，對所有測試列平均。
- **空站 / 滿站分類**：PR-AUC（主要，因為正例少：測試期空站 5.32%、滿站 2.06%）、ROC-AUC、在驗證集挑的最佳 F1 門檻下的 F1 / precision / recall。
- **Baseline**：
  - persistence（未來 = 現在）；分類時現在 0 車就判空，排序用「現在車越少越可能空」。
  - hist_avg：訓練期「每站 × 休息日與否 × 15 分鐘時段」平均。
  - linear：線性模型（`baseline_linear.py`）。

### 3.2 主要結果（測試期 11/15–29）

| 時距 | FINAL MAE | persistence MAE | linear MAE | hist_avg MAE | MAE 改善 | 空站 PR-AUC（FINAL vs persistence） | 滿站 PR-AUC（FINAL vs persistence） |
|---|---|---|---|---|---|---|---|
| +15 | 1.1887 | 1.2655 | 1.3705 | 4.2611 | −6.1% | 0.646 vs 0.461 | 0.606 vs 0.426 |
| +30 | 1.6934 | 1.9219 | 2.0079 | 4.2632 | −11.9% | 0.526 vs 0.342 | 0.474 vs 0.293 |
| +60 | 2.2770 | 2.8392 | 2.8043 | 4.2652 | −19.8% | 0.423 vs 0.240 | 0.352 vs 0.178 |

預測越遠贏 persistence 越多。完整表格在 [lgbm/results/summary.md](lgbm/results/summary.md)。

### 3.3 每層特徵有沒有用（+60 分鐘 MAE）
- 逐層加入：M0 2.5326 → M1（+日曆）2.4784 → M2（+地理）2.4164 → M3（+天氣）2.4229 → M4（+鄰近站）2.4176 → M5（+長期特性）2.3057 → FINAL 2.2770。
- **P 層（站點長期特性）貢獻最大**：+60 MAE 降 0.112（−4.6%）。
- 從 M4 一次拿掉一層：拿掉日曆 +0.103、拿掉地理 +0.042、拿掉鄰近站 +0.005、**拿掉天氣反而好 0.012**。
- 天氣只有在下雨時有用：下雨時段加天氣層，空站 PR-AUC +0.029（測試期只有 11/15、11/24、11/26 三天有雨）。
- FINAL +60 回歸的重要度（gain 佔比）：P 34%、A 28%、C 14%、D 11%、B 9%、E 4%。空站分類：A 62%、E 18%、P 12%。

### 3.4 情境分析（+60）
捷運 500 m 內 vs 外、尖峰 vs 離峰、下雨 vs 乾燥、平日 vs 假日。捷運區和尖峰最難（尖峰 FINAL MAE 3.05，離峰 2.13）。比較情境時看 MAE 和 ROC-AUC，因為 PR-AUC 會隨正例比例變。

### 3.5 調車價值 ①：Top-K 調度名單
- 06:00–23:30 每 30 分鐘，依「60 分鐘後空站機率」排前 K 站；真值 = (t+15, t+60] 內空站的分鐘數（車要 15 分鐘才到得了）；只挑「現在還沒空」的站（提前預警）。
- K = 50：FINAL 涵蓋 22.6% 的空站分鐘，persistence 13.5%（約 1.7 倍），oracle 49.8%；precision@50 0.621 vs 0.421。

### 3.6 調車價值 ②：車隊模擬（`fleet_sim.py`）
- 10 台車 × 每台 20 台腳踏車，每 15 分鐘用 Greedy 派一次（預測 < 20% 的站補車、> 80% 的站載走，目標補到 50%），40 場（15 天 × 早午晚，扣掉缺資料的場次）。
- 空站＋滿站總分鐘數比「不調車」減少：persistence 2.26%、LightGBM +15 2.93%、+30 3.60%、**+60 4.19%（約 1.85 倍）**，40 場贏 persistence 33 場。
- oracle_h60 4.07%，沒有比 LightGBM 好，因為 Greedy 規則本身不是最佳解，oracle 只是參考點不是上限。

---

## 4. 做過但沒有採用的實驗（`lgbm_expA/`，原始結果沒動）

基準 R = 用新流程重跑 M5（200 萬列），和原本的 M5 只差約 0.001 MAE → **差距 ≤ 0.002 視為雜訊**。

### 4.1 方法 A：把 6–8 月也拿來訓練
長期特性改用 3/15–5/31，避免和訓練期重疊。

| 組別 | 訓練期間 | 長期特性 | 訓練列數 | +15 MAE | +30 MAE | +60 MAE | +60 空站 PR-AUC | +60 滿站 PR-AUC |
|---|---|---|---|---|---|---|---|---|
| R | 9/1–11/7 | 3/15–8/29 | 200 萬 | 1.1985 | 1.7135 | 2.3045 | 0.4121 | 0.3348 |
| A0 | 9/1–11/7 | 3/15–5/31 | 200 萬 | 1.2010 | 1.7184 | 2.3108 | 0.4101 | 0.3304 |
| A | 6/1–11/7 | 3/15–5/31 | 200 萬 | 1.2020 | 1.7204 | 2.3170 | 0.4072 | 0.3271 |
| A+ | 6/1–11/7 | 3/15–5/31 | 454 萬 | 1.1980 | 1.7120 | 2.3016 | 0.4105 | 0.3345 |

結論：長期特性期間縮短會變差；同樣列數下加入夏天也變差（季節不同、記錄方式不同）；A+ 只因列數多而略贏 0.1%。**不採用，FINAL 維持只用 9–11 月訓練。**

### 4.2 地理門檻標籤與容量校正（只跑 +60）

| 版本 | 特徵數 | MAE | 空站 PR-AUC | 滿站 PR-AUC |
|---|---|---|---|---|
| R（M5） | 66 | 2.3045 | 0.4121 | 0.3348 |
| G1 拿掉最近距離，只用 3 個門檻標籤（捷運 200 m 內、學校 100 m 內、在學校內） | 61 | 2.3063 | 0.4116 | 0.3345 |
| G2 距離＋標籤 | 69 | 2.3036 | 0.4119 | 0.3354 |
| G3 加附近捷運出口數、學校數、學校面積 | 73 | 2.3050 | 0.4130 | 0.3340 |
| C1 加長期特性期間平均容量、容量比 | 68 | 2.3043 | 0.4122 | 0.3328 |

結論：全部在雜訊內。門檻標籤沒有比距離好（樹模型自己會學門檻）；容量變化不用特別處理（ratio + 當下容量已足夠；119 站容量有變，變動 ≥ 20% 的 46 站佔測試列約 2.6%，它們的誤差並沒有比較大）。

---

## 5. 和組員 Hsiao 版本的比較

Hsiao 的 LightGBM（repo `CH-Joshua-Hsiao/NYCU-BigDataAnalytics-Papers` 的 youbike 資料夾）：11 月 4 週資料、23 個特徵、floor 對齊、沒有驗證集、空站標籤是「(t, t+h] 內任何時候空過」。因為標籤定義不同，他的 PR-AUC（+30 空站 0.821，persistence 0.720）不能和我們的直接比。詳細對照表在 [docs/notes_full_zh.md](docs/notes_full_zh.md) 第 8 節最後。

---

## 6. Demo 與投影片

- **Demo 網頁** [lgbm/demo/index.html](lgbm/demo/index.html)：同一個 FINAL 模型分成兩個分頁，重播測試期 11/24（週二）與 11/28（週六），06:00–23:45 每 15 分鐘。**騎乘者**：輸入出發地與目的地（站名、捷運站離線搜尋，地址用 OpenStreetMap 線上搜尋，或點地圖），推薦借車站與還車站，最近的站可能空或滿時給備援站。**調度中心**：預警名單（+60 空站/滿站機率 Top K）、10 台卡車的任務與路線、本時段少掉的空站分鐘（預測式 vs 看當下車數的反應式）、單站有無卡車對照。兩個分頁都有可收合的「怎麼運作、有多準」說明區。資料由 `export_demo.py` 與 `export_demo_extra.py` 匯出；舊版在 `index_v1.html`。在 `lgbm/demo/` 下跑 `python -m http.server 8000` 再開 http://localhost:8000 ，加 `?preset=0`~`4` 直接進示範場景。
- [index/index.html](index/index.html)：組員做的調度模擬說明頁（「YouBike 調度模擬｜預測多久後的站況最有幫助？」）。
- **投影片（新版，對齊評估）**：[slides/Project_G6.pptx](slides/Project_G6.pptx) / [.pdf](slides/Project_G6.pdf)（錄影用，15 頁＋參考文獻）和 [slides/G6_demo_session.pptx](slides/G6_demo_session.pptx) / [.pdf](slides/G6_demo_session.pdf)，由 [slides/src/build2.js](slides/src/build2.js) 產生（舊版 build.js 的投影片在 git 歷史 ca20996）。
  - 結構：1 封面（每人名字下方寫分工，**除陳鎮成外待填**）· 2 12/2 以來的進展 · 3 資料與共同評估方式 · 4–6 LightGBM（方法、結果、消融表）· 7–9 ST-GNN（方法、結果、消融表）· 10 同一批測試資料正面比較 · 11 兩個模型的特徵分析 · 12 誤差剩在哪 · 13–14 調車（照組員 [SkyUwU/youbike_rebalancing](https://github.com/SkyUwU/youbike_rebalancing) 的模擬器：一頁說明方法，一頁列 不派車／照抄現況／ST-GNN／ST-GNN 集成／LightGBM 的結果）· 15 Demo 與結論 · 16 參考文獻。
  - **目前是暫存版（12/20 晚）**：標「PROVISIONAL NUMBERS」的頁面，LightGBM 數字暫時用舊切分（測試 11/15–29）的結果。新切分（照 ST-GNN：訓練 6/1–9/30、驗證 10 月、測試 11/1–29 每 10 分鐘）在 [lgbm_aligned/](lgbm_aligned/) 整晚執行中，跑完後**直接在投影片檔裡替換數字與圖表資料**，不重新產生整份，組員的修改會保留。
  - 調車：LightGBM 用組員的模擬器、同樣 81 個場次加跑（[rebalancing_lgbm/](rebalancing_lgbm/)）；先核對過「不派車」「照抄現況」81 場全部和組員的 combined.csv 一致。LightGBM 那一列跑完前顯示 pending。
  - 組員可以直接改 pptx 的文字和版面；請不要改標 PROVISIONAL 頁面裡的數字（之後會被替換）。
  - ST-GNN 頁的內容與數字取自 [github.com/chester71206/youbike-gnn](https://github.com/chester71206/youbike-gnn)（gnn/reports/ 12/15 的報告），請陳鎮成確認；特徵群組消融（拿掉捷運、作息、流向、天氣）的結果不在 repo，待補。
---

## 7. 檔案地圖

| 路徑 | 內容 |
|---|---|
| [docs/notes_full_zh.md](docs/notes_full_zh.md) | **最細的筆記（第 1–12 節）**：每張表的欄位與真實範例、三個時期的驗證、格點補值、66 個特徵逐一說明與數值範例、Hsiao 版比較（1–8）；LightGBM 訓練設計（9）；評估方式與成效（10）；沒採用的實驗（11）；Demo 網頁、5 分鐘報告流程與問答準備（12） |
| [lgbm/README.md](lgbm/README.md) | pipeline 技術說明（英文） |
| `lgbm/*.py` | build_grid / build_profile / build_features / train / baseline_linear / analyze / fleet_sim / export_demo / export_demo_extra |
| [lgbm/results/summary.md](lgbm/results/summary.md) | **所有正式結果表**（主結果、ablation、leave-one-out、重要度、情境、Top-K、車隊模擬） |
| `lgbm/results/tables/*.csv`、`figures/*.png` | 結果表與圖（f1 主結果 … f7 車隊模擬） |
| `lgbm/results/metrics*.csv`、`importance_*.csv`、`*_log.txt` | 原始指標、特徵重要度、訓練紀錄 |
| `lgbm_expA/` | 第 4 節的實驗（方法 A、地理標籤、容量校正），結果在 `lgbm_expA/results/` |
| `slides/` | 投影片與產生程式 |
| `processed_2026-12-11/.../README.md`、`docs/` | 資料版本說明與各表欄位文件 |

**沒放進 repo 的（太大）**：原始 / 處理後資料（1.3 GB）、`work/` 中間檔（格點、特徵表）、模型檔 `model_*.txt`（最大 94 MB）、測試期預測 `test_predictions_*.parquet`（每個 80–480 MB）。重新產生要先有 `processed_2026-12-11` 資料，再依序跑 `lgbm/` 的腳本（程式裡的資料路徑是本機絕對路徑，需要改）。

---

## 8. 尚未完成

- ST-GNN 兩頁投影片與分工頁（組員填）、轉成 PDF。
- ST-GNN 應和 LightGBM 用同一個測試期（11/15–29）比較。
- 12/22 23:55 前要用 Google 表單登記組別與題目（Demo session 規定，一組一人填）。
