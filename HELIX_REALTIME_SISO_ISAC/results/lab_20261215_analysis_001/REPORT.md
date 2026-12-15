# 2026-12-15 OTA lab 離線分析

依據：本日各場收據與原始 IQ（唯讀）。總結見 [LAB_20261215_SUMMARY](../../docs/LAB_20261215_SUMMARY.md)。板卡已斷電；卡片仍為 P3PDUA `af817d3b`，今天沒有換卡，K1 仍是 `p3_card_p3pdua_20261214_002/put_K1.json`。

## 1. 天線 A/B（同一次開機，只轉天線）

開機 `p3_lab_P3PDUA_20261215_AB01`，QMC ×1，雙 VERT2450 直接接板約 13 cm，順序是垂直 → 水平 → 垂直，每場 120 秒、64 窗。三場都以 `SECONDS_LIMIT` 正常結束。

方法與 12/14 相同（`lab_20261214_analysis_001/scripts/weak.py`＋`interference_table.py`，原檔未改，輸出在 [lab_20261215_ab_interference_002](../lab_20261215_ab_interference_002/INTERFERENCE_RATE.json)）：每個 burst 扣掉自己的中位數窗，比較 k541–795 與 k1100–1360 的殘差；任一 symbol 高出 6 dB 就算受干擾。`_001` 只有 139 B 的 `weak.pkl`，是中斷的第一次執行，不採用。

| 場次 | 天線 | 受干擾的窗（95% CI） | 干擾高於雜訊底 | 訊號 | 干擾－訊號 |
|---|---|---|---|---|---|
| ant_v_w64 | 垂直 | 4.28%（2.84–6.04） | 25.0 dB | −13.14 dB | +8.7 dB |
| **ant_h_w64** | **水平** | **4.62%（2.92–6.55）** | **17.8 dB** | **−12.91 dB** | **+1.5 dB** |
| ant_v_w64_r2 | 垂直 | 5.37%（4.02–6.94） | 25.2 dB | −13.55 dB | +9.5 dB |

- **水平時干擾強度低約 7 dB**：高於雜訊底的值低 7.2–7.5 dB，干擾相對訊號低 7.2–8.0 dB。前後兩場垂直之間只差 0.3 dB 與 0.8 dB，遠小於水平與垂直的差距。
- **比例不變**：三場 4.3–5.4%，CI 互相重疊。路由器的發射時段沒有變，進到接收端的功率變小了。
- **訊號不變**：三場只差 0.6 dB。直達 tap −13.8 到 −14.5 dB，DMRS SNR 15.7–16.2 dB（[LEVEL_TAP.txt](LEVEL_TAP.txt)）。
- 門檻改成 10 dB 時，三場都仍有 4.1–4.6% 的窗受干擾。水平那場的干擾仍比雜訊底高約 18 dB，不像 12/14 BOOT02 那樣低於門檻。

### 更正 12/14 的「低約 21 dB」

12/14 拿 BOOT02（水平，峰值高於雜訊底 7.2 dB）和 QMC01（垂直，27.9 dB）比，得到「低約 21 dB」。那是不同開機、天線重接過、擺位也不同的兩場。今天在同一次開機只轉天線，量到的是**約 7 dB**。21 dB 裡大約只有 7 dB 可以歸因於擺法，其餘約 14 dB 來自擺位、重接與路由器流量等無法分開的因素。

今天也看到擺位本身的變動很大。m1 同樣是水平，但換線後重新鎖緊過，干擾只比雜訊底高 9.5 dB，干擾相對訊號為 −9.1 dB；比 AB01 的水平場又低約 8 dB，與 12/14 BOOT02（7.2 dB、−4.9 dB）接近。所以 7 dB 是同一個擺位下的擺法效果，換個擺位，干擾還可能再差上數 dB。

| 場次（水平） | 干擾高於雜訊底 | 干擾－訊號 | 訊號 |
|---|---|---|---|
| 12/14 BOOT02 | 7.2 dB | −4.9 dB | −17.81 dB |
| 12/15 AB01 ant_h | 17.8 dB | +1.5 dB | −12.91 dB |
| 12/15 m1 | 9.5 dB | −9.1 dB | −10.64 dB |

## 2. demo 各場

| 場次 | 時間 | 結果 | RF |
|---|---|---|---|
| BOOT01 | gate 16:28 | gate PASS（SNR 26.26 dB）。V3 前 9 個 burst 有 7 個是空的，第 10 個 burst 以 `DRAIN_TERMINAL_COUNT_OR_TIMEOUT` FAULT；JPEG 0、RD 2 | 有 |
| BOOT02 | 16:39 | 記錄器階段被 Ctrl-C（`SIGINT`）；UART 只有表頭，抓包 0 封包 | 無 |
| BOOT03 | 16:42 | `UART cold boot`：等不到開機訊息；UART 只有表頭，抓包 0 封包 | 無 |
| BOOT04 | gate 16:55 | gate PASS（SNR 28.47 dB）、換線 yes；OTA 授權題打成 `ues`，V3 以 `initial authorization declined or incomplete` 結束 | 無 |
| BOOT04 m1 | 17:02–17:12 | 同一次開機直接用 demo.py 跑滿 300 秒 | 有 |

### BOOT01 診斷

- **鏈路比 30 分鐘前弱 5–8 dB**：RX −17.8 dB（AB01 水平 −12.8 dB）、直達 tap −21.5／−18.8 dB（−13.8 dB）、DMRS SNR 約 10 dB（16.1 dB）。這只是有開窗的 14 窗，實際更弱（[LEVEL_TAP.txt](LEVEL_TAP.txt)）。
- **空 burst 全是 PSS 漏檢**：9 個 burst 的 `missing_iq` 都是 0；Burst 1、4 只開了 8／64、6／64 窗。
- **FAULT 不是 12/14 A2 那一種**：Host 在 0.069 ms 就開始上傳（12/14 是 25.36 ms）。第一個被偵測到的窗在 29.6 ms 才到，晚於韌體的 25 ms 首窗逾時，韌體回報送出 0 份、Host 收到 1 份，數字不符而 FAULT（[BOOT01_DRAIN_TIMING.txt](BOOT01_DRAIN_TIMING.txt)，第 11 行）。
- **系統端正常**：同一次開機的 conducted gate PASS，上傳時序正常，tcpdump 0 dropped。
- 推論是重接天線後接頭或方向變差。BOOT02 之後的幾何都加註「換線後重新鎖緊」，m1 的訊號是今天最強的（−10.6 dB）。這是推論，沒有逐項排除。

### m1 摘要（與 12/14 BOOT02 同格式）

由 [scripts/demo_summary.py](scripts/demo_summary.py) 計算（[DEMO_SUMMARY.json](DEMO_SUMMARY.json)）。年齡與間隔沿用 `scripts/demo-day` `summary()` 的公式，瀑布圖用 dashboard 的 `ota_live.Live`。同一支腳本對 12/14 BOOT02 重算，DEGRADED 分類、年齡、間隔、瀑布圖 24/60 都與當時的 SUMMARY 相同。

| | 12/14 BOOT02 | **12/15 m1** |
|---|---|---|
| 天線 | 水平 | 水平，換線後重新鎖緊 |
| 終因 | SECONDS_LIMIT | SECONDS_LIMIT（續期答 no） |
| JPEG／RD | 101／103 | **110／106** |
| CRC 失敗 | 0/101 | **0/110** |
| DEGRADED | 43 | **7** |
| 影像年齡 平均／p95 | 4.06／4.89 s | 4.19／5.30 s |
| 發布間隔 平均／p95 | 2.87／4.90 s | **2.61／3.35 s** |
| 未開窗 | 6.60% | **0%**（7232／7232 stamp） |
| 空 burst | 3（COMM） | 0 |
| 瀑布圖空白列（最後 60 列） | 24 | **5**（全場 7/113，都是灰列，沒有紅列） |
| 訊號 | −17.8 dB | **−10.6 dB** |
| 干擾－訊號 | −4.9 dB | −9.1 dB |

- **DEGRADED 7 全是 SENSE `RD_SKIPPED`**：64 窗都有開，只缺 IQ（Burst 17、95、105、121、135、137、171 分別缺 3、6、12、9、3、10、1 份，共 44 份）。這是 A2 可以處理的那一類；未開窗是 0。
- 使用量：SENSE 113、COMM 111、7,454 grids（上限 300／300／19,800）；`rx_enabled_after=false`、`cleanup_error` 空。
- 沒有 CRC 失敗，所以 OTA demo 的 CRC 容忍路徑**仍然沒有在實板上觸發過**。
- 年齡 p95 比 BOOT02 高 0.4 s，原因沒有查。

### m1 偏離 demo-day 手冊的原因

OTA_DEMO.md 的入口只有 `scripts/demo-day`，CHEATSHEET F 節要求重跑時斷電、重新冷開機。m1 沒有照做，而是在 BOOT04 同一次開機直接執行 `results/demo_prep_003/demo.py --boot-dir … --ota --ota-demo`（使用者當場決定）：

1. BOOT04 的 V3 在授權階段就停了：沒有寫 RF_AUTH、沒有啟動 native，板卡停在 gate 剛結束的狀態；demo.py 只要求 gate PASS、映像與 K1 相符、輸出目錄是新的。
2. 冷開機要接回 conducted 再重接天線。BOOT01 就是重接後鏈路弱了 5–8 dB；BOOT02、BOOT03 兩次開機也沒成功。
3. gate 之後在同一次開機用 demo.py 跑 OTA，是 OTA_FAN_FIRST 的既有做法（12/14 QMC01、今天 AB01）；新的只有「`--ota-demo`＋手動 Serve」這個組合。

與 demo-day 的差別及補救：

| demo-day 自動做的 | m1 的做法 |
|---|---|
| UART、tcpdump | 手動開：`uart_m1.tsv`、`session.pcap`（以 `--evidence-log` 計入磁碟預算） |
| Tailscale 8443 Serve 與核對 | 手動加、手動移除，以 `serve_check.py` 核對。重新核對結果：`vacant`、`added` ×2、`restored` 都 PASS（`p3_lab_20261215_P3PDUA_boot4/phone_serve/m1_*.json`） |
| SUMMARY.md、SHA256SUMS | 由本目錄的 `DEMO_SUMMARY.json` 與 [M1_SHA256SUMS.txt](M1_SHA256SUMS.txt) 補上（17 個檔，含 `session.pcap`） |
| RECORDERS 綁定、`.demo-day.lock` | 沒有 |

m1 的 tcpdump captured／dropped 計數沒有存檔。

## 3. dashboard 重播

[replay/replay.webp](replay/replay.webp)（WebP 動畫，1280×720，5 fps，306 幀，61.2 秒）、[poster.png](replay/poster.png)、[REPLAY.json](replay/REPLAY.json)。由 [scripts/replay.py](scripts/replay.py) 產生，畫面標註「12/15 實板 OTA 重播」。

- **區段**：m1 首次發布後 237–298 秒，時間軸 1:1。每一幀顯示當時最新事件的狀態。
- **RD 與瀑布圖**：用 dashboard 的 `ota_live.Live.view`（MTI＋amp_mean、縮放 ±8 bin／±300 Hz），配色與色階照 `ota.js`。
- **接收影像**：場次以 `--keep 8` 只保留最後 8 張 JPEG（frame 271–289，約最後 20 秒）。之前的 COMM 顯示「frame N 已接收，CRC 通過；JPEG 未保留」，沒有拿其他影像代替。每張影像都核對過事件中的 sha256。
- **星座**：原 dashboard 的星座由 V1 程式從窗資料計算。這裡改為離線重算：最新可畫的 SENSE burst 的窗 0、已知 frame101 格點、逐子載波 matched 估計，只畫 QPSK RE。畫面已註明「離線重算」。
- 整場沒有明顯的移動目標：每 15 秒區間的直達 tap 列，扣掉 0 Hz 附近後，最大值多在底噪 +8 到 +14 dB，最高 +27 dB（90–105 秒），低於色階上限，所以 RD 幾乎全暗。這是實際資料，不是重播錯誤。
- **為什麼不是 MP4**：主機沒有 ffmpeg，venv 也沒有影片編碼套件。安裝 `imageio-ffmpeg` 的要求被擋下，所以改用 Pillow 輸出 WebP 動畫。之後若有 ffmpeg，可轉檔：`ffmpeg -i replay.webp -c:v libx264 -pix_fmt yuv420p replay.mp4`（這個指令未測試）。

## 4. 檔案

| 檔案 | 內容 |
|---|---|
| `DEMO_SUMMARY.json` | m1 與 12/14 BOOT02 的摘要 |
| `m1_interference/INTERFERENCE_RATE.json` | m1 干擾，與 A/B 用同一方法（`weak.pkl` 為中間檔） |
| `LEVEL_TAP.txt` | 各場 RX 位準、直達 tap、DMRS SNR |
| `BOOT01_DRAIN_TIMING.txt` | BOOT01 每個 drain 的板子回覆、上傳與 IQ 到達時間 |
| `M1_SHA256SUMS.txt` | m1 關鍵收據的 SHA-256 |
| `replay/` | 重播動畫、poster、manifest |
| `scripts/` | `demo_summary.py`、`replay.py`、`level_tap.py`、`drain_timing.py` |
