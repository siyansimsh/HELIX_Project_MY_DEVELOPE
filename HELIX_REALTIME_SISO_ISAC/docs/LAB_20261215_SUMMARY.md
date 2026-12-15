# 2026-12-15 ZCU208 OTA lab 總結

白天的 P3PDUA 天線 A/B 與 demo 詳見 [第一份離線報告](../results/lab_20261215_analysis_001/REPORT.md)。晚間另有 **A2 首次 demo-day 實板**，詳見 [§8](#8-a2-demo-day-首次實板)。兩場 300 秒 demo 都使用雙 VERT2450 水平直連約 13 cm。

**晚間卡片維持 P3PDUA_A2，今晚不換回**。依操作者回報與 [P3PDUA restore](../results/p3_card_p3pdua_20261214_002/restore_K1.json)、[A2 put K1](../results/p3_card_a2_ota_20261215_001/put_K1.json) 更新。A2 的 BOOT SHA-256 為 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`。第一份報告的卡片狀態只適用於白天。本次分析只讀既有收據，沒有現場讀卡或確認電源。

## 1. 結論

| 項目 | 結果 |
|---|---|
| 天線 A/B（同一次開機，垂直→水平→垂直） | 水平時干擾強度**低約 7 dB**，受干擾窗的比例不變（4.3–5.4%），訊號不變（差 0.6 dB） |
| 12/14 的「低約 21 dB」 | **更正為約 7 dB**。21 dB 是不同開機、不同擺位的兩場相比，其餘約 14 dB 無法歸因於擺法 |
| demo BOOT01 | 鏈路比 30 分鐘前弱 5–8 dB，PSS 大量漏檢，FAULT `DRAIN_TERMINAL_COUNT_OR_TIMEOUT` |
| demo BOOT02、BOOT03 | 沒有開到機（記錄器階段 Ctrl-C；UART 等不到開機訊息），沒有 RF |
| demo BOOT04 | gate PASS，OTA 授權題打錯字（`ues`），V3 結束，沒有 RF |
| **demo BOOT04 m1** | 同一次開機改用 demo.py，**跑滿 300 秒：JPEG 110、RD 106、CRC 0/110、DEGRADED 7、未開窗 0%** |
| **A2 demo-day BOOT01** | 300 秒，JPEG 83、RD 83、CRC 失敗 0/83、DEGRADED 0、缺 IQ 0、TRACK 三步 PASS。發布較 m1 慢 0.898 s，主要差在檔案同步等待 |
| dashboard 重播 | m1 最後 61 秒的 WebP 動畫（[replay.webp](../results/lab_20261215_analysis_001/replay/replay.webp)） |

## 2. 開機與 BOOT_GATE

| 開機 | 時間 | BOOT_GATE | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| AB01（手動） | 16:08 | PASS | 16／16 | 24.59 dB | 6.80% | 0.31° |
| demo BOOT01 | 16:28 | PASS | 16／16 | 26.26 dB | 5.66% | 0.24° |
| demo BOOT02 | 16:39 | 未進行（記錄器階段 SIGINT） | — | — | — | — |
| demo BOOT03 | 16:42 | 未進行（`UART cold boot`） | — | — | — | — |
| demo BOOT04 | 16:55 | PASS | 16／16 | 28.47 dB | 4.18% | 0.10° |
| A2 demo BOOT01 | 19:56 | PASS | 16／16 | 25.16 dB | 5.92% | 0.36° |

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
2. demo-day 傳 `--keep`（做法 A，另加 `--renewals`）。[離線驗證](../results/a2_track_demo_day_001/REPORT.md) 後，晚間實板保留 83/83 張 JPEG。未驗證續期。
3. A2 在換線前另問一題授權，設定 TRACK ON，沒有加 `--a2-track off`。晚間實板 pre、set、post 均 PASS，見 §8。
4. OTA demo 的 CRC 容忍路徑仍未在實板觸發。
5. 12/14 待辦仍有效：路由器改 5 GHz 或關閉、瀑布圖對只缺 1–3 窗的列改用內插、Host 在 READY 前先開檔。

### 6.1 A2 換線前自動 set TRACK ON（白天原始提案）

以下 6.1、6.2 保留修改前的設計討論，其中「現況」指修改前。實際介面、順序與逾時以 [Host 修改紀錄](../results/a2_track_demo_day_001/REPORT.md) 為準，晚間結果以 §8 為準。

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

上述兩項後來已獲授權。實作採 `--keep` 和 `--renewals` 自動計算磁碟上限，見 [OTA_DEMO](../runbooks/p3_p0/OTA_DEMO.md)。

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
| `a2_track_demo_day_001` | demo-day Host 修改與離線測試收據 |
| `p3_lab_20261215_P3PDUA_A2_boot1` | A2 開機、K1、gate、TRACK 與記錄器 |
| `tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot1_1797335800934605094` | A2 OTA demo-day，300 秒 |
| `lab_20261215_a2_analysis_001` | m1 與 A2 的離線比較、逐檔白名單 |

## 8. A2 demo-day 首次實板

**展示建議沿用 A2、TRACK ON K=2**。若展示以雷達瀑布圖和影像同時連續呈現為主，這場 A2 沒有空白列，且保留完整 JPEG，卡片也已在 A2。代價是這場影像平均慢 0.90 s、影像年齡多 1.27 s，300 秒內有效 RD 也少 23 張。若首要目標是每分鐘更多畫面與 RD 更新，m1 的 P3PDUA 實績較好。兩次開機、天線重接、Host 狀態、入口與保留設定都不同，單場不能證明 TRACK 消除了缺 IQ，也不能保證換回 P3PDUA 就恢復 2.61 s。

### 8.1 場次與收據

- [A2 外層 SUMMARY](../results/p3_lab_20261215_P3PDUA_A2_boot1/SUMMARY.md) 及同目錄 `BOOT_NOTES.txt`、`BOOT_GATE/BOOT_GATE.json`、`K1_COPY.json`、`A2_TRACK_*.json`、`pcap.log`。conducted gate 16/16，穩態指標取 w1–15。啟動前讀到 OFF K=2，授權設定後與結束後的 applied 都是 ON K=2，三份 verdict 均 PASS。set → post 模 65536 差值為 early +74、late +134、misses 0、losses 0。兩次 ON 快照均為 SEARCH，計數只供觀察，無法推得全程鎖定比例。抓包 147,682，kernel dropped 0。
- [A2 TDM](../results/tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot1_1797335800934605094/TDM_RECEIPT.json) 與 [m1 TDM](../results/P3PDUA_20261215_BOOT04_ota_demo_m1/TDM_RECEIPT.json) 分別對照同目錄 `TDM_CONFIG.json`、`p3_run/P3_SESSION_RECEIPT.json`。兩場均為 300 秒授權、`SECONDS_LIMIT`、RX 關閉、cleanup_error 空。A2 完成 SENSE 83、COMM 83，共 5,478 grids。m1 的 7,454 是預算用量，原生收據完成 7,408 grids。兩場皆未觸發 CRC 失敗容忍路徑。
- [比對程式](../results/lab_20261215_a2_analysis_001/compare.py) 核對 TDM 設定綁定的 K1、gate、build、binary、有效來源及 native 收據 SHA-256。m1 為 `af817d3b…`／`native_p3pdua`（binary `d551b068…`），A2 為 `9a90142c…`／`native_a2`（`0d2d9499…`）。這是既有檔案與當場收據的一致性檢查。

### 8.2 開窗、IQ 與畫面

[逐場統計 RADIO.json](../results/lab_20261215_a2_analysis_001/RADIO.json) 沿用 [demo_summary.py](../results/lab_20261215_analysis_001/scripts/demo_summary.py#L31-L80) 及 [ota_live.Live](../results/demo_prep_003/ota_live.py#L139-L200) 判定。開窗率取各角色已落盤的 `p3_run/Burst_*/WINDOWS.json` 中 stamp_count／requested，未開窗為兩者的差，缺 IQ 為 stamp_count 減 raw_count。m1 有 111 個 COMM 用量，僅 110 份完成的 COMM 窗口收據，最後一個名額不列為未開窗或 CRC 失敗。

| 指標 | P3PDUA m1 | A2 |
|---|---:|---:|
| SENSE 開窗 | 7,232/7,232（100%） | 5,312/5,312（100%） |
| SENSE 未開窗／缺 IQ | 0／44（0.61%） | 0／0 |
| COMM 開窗／缺 IQ | 220/220／0 | 166/166／0 |
| 空 burst／DEGRADED | 0／7 | 0／0 |
| 瀑布圖空白列，全場／末 60 列 | 7/113（6.19%）／5/60 | 0/83／0/60 |
| SENSE 訊號中位數（p10 至 p90） | −10.64（−10.73 至 −10.55）dB | −11.36（−11.61 至 −11.03）dB |
| JPEG／有效 RD／CRC 失敗 | 110／106／0/110 | 83／83／0/83 |
| 取用前被新影像取代 | 182 | 212 |
| JPEG ingress 至發布，平均／p95 | 4.186／5.302 s | 5.455／6.247 s |
| 全場發布間隔，平均／p95 | 2.614／3.348 s | 3.512／4.148 s |
| 暖態發布間隔，平均／p95 | 2.612／3.351 s | 3.510／4.153 s |

m1 的 7 列全是 `RD_SKIPPED`／`INCOMPLETE_APERTURE`，事件號 19、97、107、123、137、139、173 分別缺 3、6、12、9、3、10、1 份 IQ。兩場都沒有空 burst 紅列。訊號依 [weak.py 第 8–17 行](../results/lab_20261214_analysis_001/scripts/weak.py#L8-L17) 將每個 SENSE burst 的已存 IQ 除以 1024，對各格 I、Q 分別取跨窗中位數，再算平均功率的 dB 值，最後取全場 burst 中位數。A2 低 0.72 dB。這是接收網格相對位準，沒有換算成 dBm。

### 8.3 每次 JPEG 更新慢在哪裡

[時間拆解 TIMING.json](../results/lab_20261215_a2_analysis_001/TIMING.json) 以 `PUBLICATIONS.json` 的相鄰 `FRAME_COMPLETE` 發布時刻相減。用 `events/*.json` 的 receipt 取得實際 burst 編號，再對 `HOST_TIMES.jsonl`、`native_sync.tsv`、`BURST.json`。m1 開頭兩個 CAMERA hold 使事件號與 burst 編號不同。全場各有 109、82 個間隔，每個都含一次 SENSE 及一次 COMM，第一張之前的啟動時間另計。去掉第一段也與各場 `TIMING.json` 的暖態陣列一致。

| 每個間隔的互斥區段，平均 ms | m1 | A2 | A2 減 m1 |
|---|---:|---:|---:|
| SENSE native 交接（含 JOB、等候收據） | 841.2 | 1,104.9 | +263.7 |
| RD 驗證、運算與存檔準備，跳過記 0 | 477.7 | 537.0 | +59.3 |
| SENSE 地圖批次同步 | 113.9 | 144.5 | +30.6 |
| COMM native 交接 | 373.9 | 493.4 | +119.5 |
| 解碼 slot 準備與發布 | 108.1 | 166.2 | +58.1 |
| 解碼等待、驗證及 ACK（含 MATLAB） | 220.3 | 210.6 | −9.7 |
| COMM 證據核對及批次持久化 | 240.5 | 225.2 | −15.3 |
| 兩次 event.persist 與 LATEST 更新 | 188.2 | 586.3 | +398.1 |
| 來源核對、JPEG、封存、encoder join 與其餘間隙 | 49.7 | 43.6 | −6.1 |
| **合計** | **2,613.5** | **3,511.7** | **+898.2** |

- MATLAB 用 worker 自己的 `job.begin → job.end` 算時長，平均／p95 為 149.6／206.2 → 147.6／200.9 ms，已含在等待段。encoder 在背景重疊，主線 join 平均兩場都約 0.01 ms。僅比較有 RD 的 102／82 個間隔，RD 本段 510.5 → 537.0 ms，整體仍差 876.1 ms。從授權計時起到首張為 13.42 → 12.93 s。其後 109 × 2.614 s 與 82 × 3.512 s 解釋了 110 與 83 張的差距，A2 最後一張在 deadline 後約 0.89 s 才發布。
- **主要差額落在 Host 同步寫入。** 將主線各段內的 Python／native fsync 時間取聯集，裁掉超出該段的部分，排除背景 encoder、相機和退休工作。每個間隔覆蓋 1,600.8 → 2,479.5 ms，增加 **878.7 ms**，約為淨差的 98%。其餘時間 1,012.8 → 1,032.3 ms。這是同時段觀測，無法直接當成可省時間。兩次發布中，SENSE 的 event＋LATEST 多 220.4 ms，COMM 多 177.7 ms。單看 COMM 證據批次會漏掉主要差額。
- **native 交接增加 383.2 ms**，其中同步覆蓋增加 409.6 ms。扣掉同步覆蓋，SENSE 217.3 → 191.3 ms，COMM 15.0 → 14.6 ms。每輪 native 同步呼叫數同為 SENSE 10、COMM 3。單是 COMM 的 Host JOB 暫存檔同步已從 21.2 增至 143.0 ms。兩套 [native_p3pdua](../results/ota_demo_001/native_p3pdua/BUILD_RECEIPT.json) 和 [native_a2](../results/ota_demo_001/native_a2/BUILD_RECEIPT.json) 的 burst、drain、TDM、window census 來源雜湊相同，A2 多 BOOT profile header，兩份 `p3_session_main.cpp` 的差異限於第 67、208 行附近的映像資格判斷。沒有觀察到能解釋 0.9 s 的 A2 額外處理。
- **同步變慢在首個 burst 前就出現。** native 計時起點前兩場各 47 次 Python fsync，中位數 23.4 → 136.5 ms。首末 JPEG 之間，`SYSTEM.jsonl` 的 nvme0n1 io_ticks 增量／經過時間約 59.6% → 88.0%，寫完成數 119.8 → 120.1 次/s。這是全機計數，沒有辨識出底層磁碟、檔案系統或其他負載的個別影響。沒有根據將慢速歸給特定程序。
- **同機錄影（操作者補充）**。12/15 A2 場次有在實驗主機上螢幕錄影，12/15 P3PDUA m1 與 12/14 BOOT02 都沒有。錄影若與實驗資料寫入同一顆 NVMe，可能增加 I/O 競爭、拉長 fsync 等待。這項推論仍待驗證。下次 A2 場次關閉主機錄影，維持相同的 TRACK、keep 與窗數，比較首個 burst 前的 fsync、發布過程的同步等待及 JPEG 間隔。

### 8.4 keep 的影響與展示設定

- [demo.py 第 368–415 行](../results/demo_prep_003/demo.py#L368-L415) 先 admit、交接、等退休工作完成，再發布、retain。[storage.py 第 49–137 行](../results/demo_prep_003/storage.py#L49-L137) 每次 admit 掃目錄，COMM 超過 keep 後才由背景工作雜湊、寫退休清單並刪除到期檔。OTA SENSE 全留。[COMM group](../results/demo_prep_002d/comm_group.py#L36-L57) 與 [event／LATEST](../results/demo_prep_002b/controller.py#L132-L147) 在兩場都要持久化。
- m1 保留末 8 張，退休 102 組、816 個檔案。204 次退休清單同步合計 22.72 s，與主線重疊，不能再加回主線。A2 留 83 張、退休 0 組。兩次 native 交接前的間隙合計 39.9 → 33.3 ms，交接結束到 product 開始合計約 1.0 → 0.5 ms。目錄掃描、retain、barrier 無獨立計時，這些間隙包含其他工作。decoder.slot_retire 為 worker slot 回收，平均 7.8 → 8.1 ms，和 COMM 群組保留分開。
- 兩場尚未超過 8 張的前 7 個間隔已是 2.669 → 3.780 s，末 7 個為 2.542 → 3.709 s。**不支持 keep 1000 是主因**。有全程重播需求時沿用 `--keep 1000 --renewals 1`，本場計入外部記錄的用量峰值 1,276.6 MiB，上限 4,354 MiB。只看即時畫面且不需要完整留檔可用預設 8。縮小 keep 會丟掉較早的畫面及關聯證據，沒有量測支持可恢復 2.61 s。後續優先檢視 JOB、兩次事件發布和目錄同步，保留 CRC、SHA 與發布前證據完整性。

### 8.5 離線重算與提交範圍

[逐檔白名單](../results/lab_20261215_a2_analysis_001/commit_whitelist.txt) 以 repo 根目錄為基準，548 檔已提交於 `8fa2d6415d`。可按以下範圍審閱。

| 行號 | 範圍 |
|---|---|
| 1–5 | `scripts/demo-day`、兩份操作手冊、DECISIONS 與 EXPERIMENT_INDEX 的既有晚間修改 |
| 6–13 | `a2_track_demo_day_001` 報告、dryrun driver 和六份 JSON。A2 normal／decline／UDP busy、P3PDUA default r2 與舊版回歸 PASS。保留 default 初次因 driver 比對過寬而 FAIL 的收據。conducted offline 三項只有報告記載 |
| 14–32 | P3PDUA restore、A2 put 各兩份收據，A2 外層 15 份開機、gate、TRACK 及結束證據 |
| 33–45 | A2 的 11 份場次與時間紀錄、補入 m1 的 HOST_TIMES.jsonl 及 SYSTEM.jsonl |
| 46–543 | A2 共 166 組 event、BURST、WINDOWS，逐檔列出 |
| 544–548 | 本頁、compare.py、兩份 JSON 及清單本身 |

- 排除憑證、RF_AUTH、phone_serve、原始抓包、UART 原始記錄、相片、IQ、proof zip、SD 備份、整包 shim 場次及另外的 `scripts/test-p3pd-live-rd`、`src/helix_isac/capture/p3/rd_loop.py` 修改。原始 SHA 清單仍包含未列入的檔名。白名單供審閱，完整重算需原始場次、已綁定的 native 檔與本機 IQ。
- [compare.py](../results/lab_20261215_a2_analysis_001/compare.py) 的 `radio` 與 `timing` 分別輸出上述兩份 JSON，單 CPU、nice 19 離線重算。§6 保留原始提案。[CHEATSHEET G 節](../runbooks/p3_p0/DEMO_DAY_CHEATSHEET.md#g-a2-卡p3pdua_a2)、[OTA_DEMO](../runbooks/p3_p0/OTA_DEMO.md) 與 [DECISIONS](DECISIONS.md) 已補記首次實板通過。今晚只驗證了這次正常結束的實板流程，未實測續期、寫入失敗或 CRC 連敗。
