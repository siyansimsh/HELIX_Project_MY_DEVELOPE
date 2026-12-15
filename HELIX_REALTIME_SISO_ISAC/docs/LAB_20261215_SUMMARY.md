# 2026-12-15 ZCU208 OTA lab 總結

六次開機嘗試，其中三次有發 RF，全部為雙 VERT2450、0 dB 外接衰減、無放大器、QMC ×1。實驗已結束，板卡已斷電。**今天沒有換卡**：卡片仍為 P3PDUA `af817d3b`，K1 仍是 [p3_card_p3pdua_20261214_002/put_K1.json](../results/p3_card_p3pdua_20261214_002/put_K1.json)。離線分析的方法與完整表格見 [lab_20261215_analysis_001/REPORT](../results/lab_20261215_analysis_001/REPORT.md)。

## 1. 結論

| 項目 | 結果 |
|---|---|
| 天線 A/B（同一次開機，垂直→水平→垂直） | 水平時干擾強度**低約 7 dB**，受干擾窗的比例不變（4.3–5.4%），訊號不變（差 0.6 dB） |
| 12/14 的「低約 21 dB」 | **更正為約 7 dB**。21 dB 是不同開機、不同擺位的兩場相比，其餘約 14 dB 無法歸因於擺法 |
| demo BOOT01 | 鏈路比 30 分鐘前弱 5–8 dB，PSS 大量漏檢，FAULT `DRAIN_TERMINAL_COUNT_OR_TIMEOUT` |
| demo BOOT02、BOOT03 | 沒有開到機（記錄器階段 Ctrl-C；UART 等不到開機訊息），沒有 RF |
| demo BOOT04 | gate PASS，OTA 授權題打錯字（`ues`），V3 結束，沒有 RF |
| **demo BOOT04 m1** | 同一次開機改用 demo.py，**跑滿 300 秒：JPEG 110、RD 106、CRC 0/110、DEGRADED 7、未開窗 0%** |
| dashboard 重播 | m1 最後 61 秒的 WebP 動畫（[replay.webp](../results/lab_20261215_analysis_001/replay/replay.webp)） |

## 2. 開機與 BOOT_GATE

| 開機 | 時間 | BOOT_GATE | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| AB01（手動） | 16:08 | PASS | 16／16 | 24.59 dB | 6.80% | 0.31° |
| demo BOOT01 | 16:28 | PASS | 16／16 | 26.26 dB | 5.66% | 0.24° |
| demo BOOT02 | 16:39 | 未進行（記錄器階段 SIGINT） | — | — | — | — |
| demo BOOT03 | 16:42 | 未進行（`UART cold boot`） | — | — | — | — |
| demo BOOT04 | 16:55 | PASS | 16／16 | 28.47 dB | 4.18% | 0.10° |

EVM 與相位取 w1–w15，與 12/14 相同。BOOT02、BOOT03 的 UART 只有表頭、抓包 0 封包，從收據無法判斷板子是否有上電。

## 3. 天線 A/B

開機 AB01，雙 VERT2450 直接接板約 13 cm，每場 120 秒、64 窗，三場都以 `SECONDS_LIMIT` 結束。方法與 12/14 相同，原腳本未修改。

| 場次 | 天線 | 受干擾的窗（95% CI） | 干擾高於雜訊底 | 訊號 | 干擾－訊號 |
|---|---|---|---|---|---|
| ant_v_w64 | 垂直 | 4.28%（2.84–6.04） | 25.0 dB | −13.14 dB | +8.7 dB |
| **ant_h_w64** | **水平** | **4.62%（2.92–6.55）** | **17.8 dB** | **−12.91 dB** | **+1.5 dB** |
| ant_v_w64_r2 | 垂直 | 5.37%（4.02–6.94） | 25.2 dB | −13.55 dB | +9.5 dB |

- 水平比垂直低 7.2–7.5 dB（高於雜訊底），干擾相對訊號低 7.2–8.0 dB；前後兩場垂直只差 0.3／0.8 dB。
- 發生率不變，訊號也不變。路由器照常發射，只是進到接收端的功率變小。
- **擺位本身的變動也有數 dB**：m1 同樣是水平，換線後重新鎖緊過，干擾高於雜訊底只有 9.5 dB（干擾－訊號 −9.1 dB），比 AB01 的水平場又低約 8 dB。12/14 BOOT02 是 7.2 dB。
- **更正 12/14**：[LAB_20261214_SUMMARY](LAB_20261214_SUMMARY.md) §8 的「強度低約 21 dB」，是 BOOT02（水平）與 QMC01（垂直）兩次不同開機的比較，天線重接過、擺位也不同。今天同一次開機只轉天線，量到的是約 7 dB。
- 建議 demo 維持水平；COMM 是否通過，還受擺位與接頭影響。

## 4. demo 各場

### BOOT01（FAULT）

- **鏈路弱**：RX −17.8 dB、直達 tap −21.5／−18.8 dB、DMRS SNR 約 10 dB；30 分鐘前 AB01 的水平場分別是 −12.8、−13.8、16.1 dB。
- **空 burst 全是 PSS 漏檢**：前 9 個 burst 有 7 個空（#2、3、5、6、7、8、9），`missing_iq` 都是 0；Burst 1、4 只開了 8、6 窗。
- **FAULT 的機制和 12/14 A2 不同**：Host 在 0.069 ms 就開始上傳（12/14 是 25.36 ms）。第一個被偵測到的窗在 29.6 ms 才到，晚於韌體 25 ms 的首窗逾時，送出與收到的份數不符而 FAULT。根源是偵測稀疏，與空 burst 相同。
- 系統端正常：conducted gate PASS、上傳時序正常、tcpdump 0 dropped。推論是重接天線後接頭或方向變差，沒有逐項排除。

### BOOT04 與 m1

- BOOT04 gate PASS、換線 yes。之後 OTA 授權題打成 `ues`，V3 以 `initial authorization declined or incomplete` 結束，沒有發 RF。
- **授權題沒有重打機制**：OTA 九題逐題比對 `yes`，打錯就記為 no，問完後整場結束；S4 四題與換線題更嚴格，第一個不是 `yes` 的答案就立刻結束。
- 使用者決定不重新冷開機，在同一次開機直接執行 demo.py，產生 m1。

| | 12/14 BOOT02 | **12/15 m1** |
|---|---|---|
| 天線 | 水平 | 水平，換線後重新鎖緊 |
| JPEG／RD | 101／103 | **110／106** |
| CRC 失敗 | 0/101 | **0/110** |
| DEGRADED | 43 | **7** |
| 影像年齡 平均／p95 | 4.06／4.89 s | 4.19／5.30 s |
| 發布間隔 平均／p95 | 2.87／4.90 s | **2.61／3.35 s** |
| 未開窗 | 6.60% | **0%** |
| 空 burst | 3 | 0 |
| 瀑布圖空白列（最後 60 列） | 24 | **5** |
| 訊號 | −17.8 dB | **−10.6 dB** |

- **DEGRADED 7 全是 SENSE `RD_SKIPPED`**：64 窗都有開，只缺 IQ，7 個 burst 共缺 44 份。瀑布圖全場 7/113 列為灰列，沒有紅列。
- 終因 `SECONDS_LIMIT`，續期答 no；SENSE 113、COMM 111、7,454 grids；`rx_enabled_after=false`、`cleanup_error` 空。
- 摘要由 `demo_summary.py` 計算。同一支腳本重算 12/14 BOOT02，數字與當時的 SUMMARY 相同。
- CRC 沒有失敗過，所以 **OTA demo 的 CRC 容忍路徑仍沒有在實板上觸發過**。
- 整場沒有明顯的移動目標，RD 與瀑布圖大多是暗的。

### m1 偏離 demo-day 手冊（使用者當場決定）

OTA_DEMO.md 的入口只有 `scripts/demo-day`，CHEATSHEET F 節要求重跑時斷電、重新冷開機。這次沒有照做，原因是：

1. BOOT04 的 V3 在授權階段就停了，沒有寫 RF_AUTH、沒有啟動 native；demo.py 只要求 gate PASS、映像與 K1 相符、輸出目錄是新的。
2. 冷開機要接回 conducted 再重接天線；BOOT01 就是重接後鏈路弱了 5–8 dB，BOOT02、BOOT03 也沒開到機。
3. gate 之後在同一次開機用 demo.py 跑 OTA，是 OTA_FAN_FIRST 的既有做法；新的只有「`--ota-demo`＋手動 Serve」這個組合。

**差別**：UART（`uart_m1.tsv`）、tcpdump（`session.pcap`）、Tailscale 8443 Serve 都改為手動。Serve 以 `serve_check.py` 核對，`vacant`、`added`、`restored` 都 PASS，學弟的 443 沒有變動。沒有 demo-day 的 SUMMARY、SHA256SUMS 與 RECORDERS 綁定；摘要與 [M1_SHA256SUMS.txt](../results/lab_20261215_analysis_001/M1_SHA256SUMS.txt) 由離線分析補上。m1 的 tcpdump captured／dropped 計數沒有存檔。

## 5. dashboard 重播

[replay.webp](../results/lab_20261215_analysis_001/replay/replay.webp)：WebP 動畫，1280×720、5 fps、61.2 秒，取 m1 的 237–298 秒、時間軸 1:1，畫面標註「12/15 實板 OTA 重播」。另有 [poster.png](../results/lab_20261215_analysis_001/replay/poster.png)。

- RD 與瀑布圖用 dashboard 自己的程式（`ota_live.Live.view`），配色照 `ota.js`。
- 場次以 `--keep 8` 只保留最後 8 張 JPEG（約最後 20 秒）。之前的影像格顯示「已接收、CRC 通過、JPEG 未保留」，沒有拿其他影像代替。
- 星座圖是離線重算（SENSE 窗 0），畫面已註明。
- 主機沒有 ffmpeg，安裝編碼套件的要求被擋下，所以沒有 MP4。

## 6. 待辦

1. ~~CHEATSHEET：天線鎖緊、提前完成 gate 並停在換線提示等待、授權題沒有重打機制、同一次開機的 demo.py 備援流程，以及 A/B 結果。~~ 已於 12/15 改入 [DEMO_DAY_CHEATSHEET](../runbooks/p3_p0/DEMO_DAY_CHEATSHEET.md)。
2. demo-day 傳 `--keep`，讓 demo 保留全部 JPEG（設計見 6.2，未實作）。
3. A2 映像下，demo-day 在換線提示時自動把 TRACK 設成 ON（設計見 6.1，未實作）。
4. OTA demo 的 CRC 容忍路徑仍未在實板觸發。
5. 12/14 待辦仍有效：路由器改 5 GHz 或關閉、瀑布圖對只缺 1–3 窗的列改用內插、Host 在 READY 前先開檔。

### 6.1 A2：換線提示時自動 set TRACK ON（Host 修改，只列設計）

**現況**：`demo-day --image P3PDUA_A2` 只換 K1 檢查與傳給 demo.py 的 `--image`，不呼叫 [a2_track.py](../runbooks/p3_p0/a2_track.py)。TRACK_CFG 上電是 OFF（K=2），所以照現在的程式跑，A2 卡上的 demo 其實是 OFF。A2_ONBOARD.md 的流程是手動執行 `read --expect off` → `set --mode on`，時間點在 S4 結束、換線之前。

**設計**：只動 `scripts/demo-day`，image 為 `P3PDUA` 時行為完全不變。

1. `swap()`：gate PASS 檢查之後、印出換線提示之前，若 `--image P3PDUA_A2`，依序執行
   `a2_track.py read --expect off --k 2 --output $L/A2_TRACK_OFF_pre.json`，再執行
   `a2_track.py set --mode on --k 2 --output $L/A2_TRACK_ON_set.json`。
   - 兩者都經由 `stage()`／`finish_stage()` 執行，逾時 30 秒。任一失敗就以 `A2_TRACK_FAIL` 結束本場，不重試。此時 RF 已停、沒有 native，TRACK_CFG 在斷電後回到 OFF。
   - 換線提示多一行：`TRACK ON（K=2）已設定並讀回`。
2. V3 結束、`rx_enabled_after=false` 確認之後，在 `remove()` 之前執行 `a2_track.py read --expect on --k 2 --output $L/A2_TRACK_ON_post.json`。讀回失敗只標記在 SUMMARY，不改變 V3 的結果。
3. SUMMARY 多一行 TRACK：pre、set、post 的 verdict，以及 misses／losses／early／late 的前後差值（沿用 `a2_session_judge.py --track-pre/--track-post` 的算法，只報告、不作閘門）。三份收據列入 SHA256SUMS。
4. 新增 `--a2-track {on,off}`，預設 `on`。選 `off` 時不寫暫存器，只做 `read --expect off`，用來在 A2 卡上跑 OFF 對照場。
5. `ota-offline`：a2_track 改用 [a2_shim_dryrun.py](../runbooks/p3_p0/a2_shim_dryrun.py) 的 TRACK_CFG 迴路模型，不碰網路。

**影響**：
- **時序**：a2_track 要 bind UDP 10000，必須在 S4 的 native 結束、V3 的 native 開始之前執行。換線提示正好在這段空檔，也就是 A2_ONBOARD 的手動流程位置。實作時要先確認 S4 退出後 10000 已釋放；沒有釋放就屬於 `A2_TRACK_FAIL`。
- **硬體**：只寫 TRACK_CFG（0xB0009028）。RF 端只在 TX 與封包路徑閒置時才套用，換線時兩者都閒置。
- **授權**：寫暫存器不發 RF，但會改變接收端行為，所以換線題的文字要加上「並設定 A2 TRACK ON」，讓同一個 `yes` 涵蓋它。或者另外加一題，這要由使用者決定。
- **相容性**：P3PDUA 路徑沒有改動；demo.py、native、PL 也都不改。
- **測試**：在 shim 乾跑中加入 A2 的換線，檢查 pre、set、post 三份收據與順序。P3PDUA 的 shim 回歸要維持不變。實板上 A2 的 OTA 模式從來沒有跑過，第一次要按 A2_ONBOARD 的程序，在當次授權下進行。
- **失敗後重來**：TRACK 只能在剛開機的 OFF 狀態下設定。設定失敗、或換線題答錯，都照 F 節重新冷開機。

### 6.2 demo-day 傳 `--keep`（Host 修改，只列設計）

**現況**：demo.py `--keep` 預設 8，作用的對象是 COMM 群組。超過 8 個之後，最舊群組的 `.jpg`、`.tb`、`.bin`、`decode_proof/*.zip` 會一起刪除，並在 `retired/` 留下 SHA-256 紀錄。OTA 模式下 SENSE 全部保留。demo-day 沒有傳這個參數。

**m1 的實際大小**：刪除的 COMM 檔案共 178 MiB，其中 zip 139、IQ bin 38、tb 0.5、jpg 0.4；場次目錄 825 MiB；磁碟上限 2,048 MiB。

**兩個做法**：
- **A. 直接傳 `--keep`**：demo-day 新增 `--keep N`，原樣傳給 demo.py。改動只有兩行。代價是 IQ 與 zip 也會一起保留，每 300 秒多約 180 MiB。單場 300 秒約 1.0 GiB，沒有問題；續期一次到 600 秒約 2.0 GiB，會碰到 2,048 MiB 上限，以 `DISK_LIMIT` 停場。所以要同時把 `--disk-mib` 調大，或限制續期次數。
- **B. 只保留 JPEG**：在 demo.py／storage.py 新增 `--keep-jpeg all`，退休時跳過 `.jpg`，其餘照舊刪除。每 300 秒只多約 0.4 MiB，不影響磁碟上限。缺點是要改 demo.py 與 Retention，並補回歸測試。

**建議**：先做 A，預設值維持 8。展示當天要錄影時傳 `--keep 1000 --disk-mib 4096`，並在 SUMMARY 記下實際用量。若常態需要，再做 B。

兩項都要使用者另行授權，才會修改程式。

## 7. 結果目錄

| 目錄（`results/`） | 內容 |
|---|---|
| `p3_lab_P3PDUA_20261215_AB01` | A/B 開機：BOOT_GATE、UART、抓包 |
| `P3PDUA_20261215_AB01_ant_v_w64`、`_ant_h_w64`、`_ant_v_w64_r2` | 垂直、水平、垂直 |
| `lab_20261215_ab_interference_002` | A/B 干擾分析（採用）；`_001` 是中斷的第一次執行 |
| `p3_lab_20261215_P3PDUA_boot1`、`tdm3_ota_demo_p3_lab_20261215_P3PDUA_boot1_1797323298518576737` | demo BOOT01，**FAULT** |
| `p3_lab_20261215_P3PDUA_boot2`、`_boot3` | 沒有開到機，沒有 RF |
| `p3_lab_20261215_P3PDUA_boot4`、`tdm3_ota_demo_p3_lab_20261215_P3PDUA_boot4_1797324927723050989` | demo BOOT04：gate PASS、授權結束；m1 的 UART、抓包與 Serve 快照也在 boot4 目錄 |
| `P3PDUA_20261215_BOOT04_ota_demo_m1` | m1，300 秒 |
| `lab_20261215_analysis_001` | 本次離線分析、重播動畫 |
