# 2026-12-21 ZCU208 延後寫入實板 A/B 總結

今天跑了兩種入口：
- **嚴格（現有版本）：** `scripts/demo-day --mode ota`，指令照 [DEMO_DAY_A2_OTA.md](../runbooks/p3_p0/DEMO_DAY_A2_OTA.md)，同時當作 12/23 的保險彩排。
- **延後寫入：** `scripts/demo-day-deferred --mode ota … --deferred-sync`，見 [DEFERRED_SYNC_NOTES.md](../runbooks/p3_p0/DEFERRED_SYNC_NOTES.md)。

**共同條件：**
- 卡片：P3PDUA_A2（BOOT `9a90142c…9334`）。
- K1：三次開機都是 [p3_card_a2_ota_20261215_001/put_K1.json](../results/p3_card_a2_ota_20261215_001/put_K1.json)（SHA `09b701de…`）。
- 今天沒有換卡、沒有寫 SD。
- 天線：雙 VERT2450 直接接板，約 13 cm，水平平放、彼此平行、指向遠離路由器。
- 參數：三場都是 `--seconds 300 --upload-period 1.0 --keep 1000 --renewals 1`。

A/B 的完整量測見 [deferred_sync_board_20261221_001/REPORT.md](../results/deferred_sync_board_20261221_001/REPORT.md)。下文數字都來自收據；與操作者口頭回報不同的地方，另外註明。

**12/23 demo 照舊使用現有的 `scripts/demo-day`。**

## 1. 結論

| 項目 | 結果 |
|---|---|
| BOOT01（嚴格） | gate PASS（26.52 dB），OTA demo 300 秒：JPEG 111、RD 118、CRC 失敗 1／112、DEGRADED 21／234。暖態發布間隔 2.612 s，`SECONDS_LIMIT`，RX 已關，Serve RESTORED，SHA ok（29 檔） |
| BOOT02（延後寫入） | gate PASS（25.63 dB）。手機沒連上（操作者回報），JPEG 0，RF 17.5 秒後操作者按 dashboard 停止（`DASHBOARD_STOP`）。SHA ok（28 檔）。**不列入比較** |
| **BOOT03（延後寫入）** | gate PASS（28.59 dB），OTA demo 300 秒：JPEG 182、RD 189、CRC 失敗 4／186、DEGRADED 42／376。暖態發布間隔 **1.609 s**，`SECONDS_LIMIT`，RX 已關，Serve RESTORED，SHA ok（29 檔）。收尾 `syncfs` PASS（0.053 s） |
| **續期 no** | **首次在實板驗證**：BOOT01 和 BOOT03 都在提示後答 `no`，留下 `authorizations/declined_1.json`（`decision: no`），並在原期限以 `SECONDS_LIMIT` 結束（見 §4） |
| A/B | 和嚴格相比，延後寫入：fsync 每張 JPEG 1,681 → 476 ms，發布間隔 2.612 → 1.609 s，image age 4.110 → 2.536 s，磁碟忙碌度 56.0 → 27.6%。**各場只跑一次、OTA、通道不受控，差異不能歸因到延後寫入**（見 §5） |

## 2. 開機與 BOOT_GATE

| 開機 | UART 開機時間 | BOOT_GATE | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| BOOT01 | 18:48:12 | PASS | 16／16 | 26.52 dB | 5.76% | 0.37° |
| BOOT02 | 19:17:40 | PASS | 16／16 | 25.63 dB | 6.37% | 0.34° |
| BOOT03 | 19:26:43 | PASS | 16／16 | 28.59 dB | 4.29% | 0.22° |

EVM 與相位取 w1–w15，與 12/14–12/16 相同。三次開機的 K1 複本、S4、TRACK、換線收據都在各自的開機目錄裡。

| 開機 | 換線提示 → 答 `yes` | A2 TRACK（pre／set／post） | Δ misses、losses、early、late（set→post，只報告） |
|---|---|---|---|
| BOOT01 | 18:48:47 → 19:03:45（等 898 秒），`rf_operations` 0 | PASS（OFF K=2，DISABLED）／PASS（ON K=2，SEARCH）／PASS（ON K=2，SEARCH） | 63、23、31、115 |
| BOOT02 | 19:17:56 → 19:18:06（等 10.5 秒），`rf_operations` 0 | 同上，三項 PASS | 0、0、26、0 |
| BOOT03 | 19:27:04 → 19:28:08（等 64.8 秒），`rf_operations` 0 | 同上，三項 PASS | 64、9、163、155 |

- 三次開機都沒有 gate FAIL，所以不需要冷卻。
- BOOT02 停止（19:22:49）到 BOOT03 UART 開機（19:26:43）相隔 3 分 54 秒。

## 3. OTA demo

| 項目 | BOOT01 嚴格 | BOOT03 延後寫入 |
|---|---|---|
| 入口 | `scripts/demo-day` | `scripts/demo-day-deferred … --deferred-sync` |
| RF 期間 | 19:06:08 → 19:11:08，300 秒 | 19:28:45 → 19:33:45，300 秒 |
| 用量（上限 300／300／19,800） | SENSE 118、COMM 116、grids 7,784 | SENSE 189、COMM 187、grids 12,470 |
| 終因 | `SECONDS_LIMIT`，`rx_enabled_after` false | `SECONDS_LIMIT`，`rx_enabled_after` false |
| JPEG／RD／DEGRADED／取代 | 111／118／21／178 | 182／189／42／109 |
| COMM CRC | 失敗 1／112（0.89%），連續最大 1；#108 | 失敗 4／186（2.15%），連續最大 1；#39、#231、#341、#349 |
| DEGRADED（分母：SENSE＋COMM 事件） | 21／234（8.97%）：SENSE 16／118、COMM 5／116 | 42／376（11.17%）：SENSE 37／189、COMM 5／187 |
| 發布間隔（全場） | 平均 2.612 s、p95 3.418 s、最大 6.552 s（n=110） | 平均 1.608 s、p95 2.403 s、最大 3.645 s（n=181） |
| 發布間隔（暖態） | 2.612 s（n=109） | 1.609 s（n=180） |
| JPEG ingress → 發布 | 平均 4.110 s、p95 4.939 s、最大 8.252 s（n=111），未配對 0 | 平均 2.536 s、p95 3.323 s、最大 6.172 s（n=182），未配對 0 |
| 磁碟 | 峰值 1,767.7 MiB，占上限 4,354 MiB 的 40.6%；retired 0 | 峰值 2,873.6 MiB，占上限 10,789 MiB 的 26.6%；retired 0 |
| 收尾 | — | `syncfs` PASS 0.053 s；保留的 fsync 16 次（0 失敗），跳過 13,207 次 |
| Serve／SHA | `RESTORED`；開機目錄 `sha256sum -c` 29 檔通過 | `RESTORED`；開機目錄 `sha256sum -c` 29 檔通過 |
| 記錄器退出碼 | uart 0、pcap 0 | uart 0、pcap 0 |

- **DEGRADED 的組成。**
  - SENSE：都是窗數不完整，`missing_iq` 都是 0。
    - BOOT01：有 3 個 burst 各缺 42、47、48 窗，占缺窗 164 中的 137；其餘 13 個缺 1–8 窗。
    - BOOT03：37 個 burst 都只缺 1–10 窗。
  - COMM：
    - BOOT01：PARTIAL_HOLD 4、CRC_GAP_HOLD 1。
    - BOOT03：CRC_GAP_HOLD 4、PARTIAL_HOLD 1。
- **CRC 的分母**是做過 CRC 判定的 COMM（`decoded`），和 SUMMARY 相同。PARTIAL_HOLD 不做 CRC 判定。
- 兩場的 RF 預算都沒有用完。

## 4. 續期路徑：no 首次在實板驗證

| 開機 | 續期提示 | 答 `no` | 收據 | LEASE 寫入（相對期限） | 結束 |
|---|---|---|---|---|---|
| BOOT01 | 19:10:08.472（期限前 60 秒） | 19:10:12.703（提示後 4.2 秒） | `authorizations/declined_1.json`：`decision: no`、`number: 1` | −59.96 s、−55.73 s、+0.05 s | 19:11:08 `SECONDS_LIMIT`，LEASE `EXPIRED` |
| BOOT03 | 19:32:45.275 | 19:33:22.753（提示後 37.5 秒） | 同上 | −59.99 s、−22.48 s、+0.00 s | 19:33:45 `SECONDS_LIMIT`，LEASE `EXPIRED` |

- **兩場的 `authorizations/` 都只有 `initial.json`、`declined_1.json`**，沒有 `renew_*`／`accepted_*`。
  - `declined_1.json` 的 `previous_deadline_ns` 等於原期限。
- **LEASE 的狀態是推得的。** LEASE 在提示後有三次寫入，依時間與 [lease.py](../results/demo_prep_003/lease.py) 判斷依序是 `RENEWAL_DUE`、`DECLINED`、`EXPIRED`。
  - 第二次寫入緊接在 `declined_1` 確認之後。
  - LEASE 只保留最後狀態，所以 `DECLINED` 是推得的。
- **延後寫入模式下，`declined_1.json` 仍是真的 fsync**：記錄在 BOOT03 的 `DURABILITY.json` 保留項目裡。
- **12/16 的待辦 1 完成。** [LAB_20261216_SUMMARY §5](LAB_20261216_SUMMARY.md) 的待辦 1「驗證 decline 路徑」，今天以 `declined_1.json` 完成。
  - 12/16 的場次有一次續期 yes，所以當時預期的檔名是 `declined_2`；今天沒有續期 yes，所以是 `declined_1`。
  - 舊文件不改。

## 5. 延後寫入 A/B

| 項目 | BOOT01 嚴格 | BOOT03 延後寫入 |
|---|---|---|
| 暖態 JPEG 發布間隔 平均／p95 | 2.612／3.426 s | 1.609／2.406 s |
| image age 平均／p95 | 4.110／4.939 s | 2.536／3.323 s |
| fsync 聯集／JPEG（暖態窗） | 1,681 ms（Python 1,359、native 856） | 476 ms（Python 6.8、native 469） |
| 磁碟忙碌度（nvme0n1 整機） | 56.0% | 27.6% |
| 寫入 MB/s、flush/s | 8.0、15.1 | 11.7、7.0 |

- 量測方法和 12/17 loopback 相同（[measure.py](../results/fsync_eval_20261217_001/scripts/measure.py)）。
- **參考：**12/16 BOOT03（實板嚴格）是暖態 2.477 s、fsync 1,608 ms/JPEG、磁碟 56.6%；12/17 loopback 的 C−A 是 −0.842 s。
- **不能歸因：**
  - 各場只跑一次、OTA、通道不受控，兩次開機的 gate SNR 也不同（26.5 vs 28.6 dB）。
  - 所以 CRC、DEGRADED 和計時的差異，**都不能歸因到延後寫入**。
  - fsync 時間是改動直接作用的量，量到的減少和機制相符。
- **native 端仍在序列路徑上：**fsync 每張仍有 469 ms，這是 BOOT03 的間隔還高於手機上傳週期 1.0 s 的原因之一。
- **磁碟模型：**BOOT03 的峰值換算是 9.6 MiB/s，低於 `deferred_disk_budget` 的暫定上界 12.5 MiB/s。這只是一個資料點，不改模型。

## 6. BOOT02：手機沒連上，不列入比較

- **操作者回報：**手機沒有連上。
- **收據：**
  - `ingress/RECEIPT.json` 中相機 `accepted` 為 0，有 16 筆 `CAMERA NO_INPUT_HOLD`，COMM 0。
  - RF 19:22:32 開始，19:22:49.530 dashboard 停止（`STOP_REQUEST.json`，`DASHBOARD_STOP`），共發了 SENSE 17 個 burst、1,088 grids。
  - RX 已關，Serve RESTORED，記錄器退出碼 uart 0、pcap 0。
- **原因不明：**收據無法判斷手機為什麼沒連上。
- **有效紀錄：**
  - 收尾 `syncfs` PASS（0.063 s）。
  - 保留的 fsync 有 9 次，0 次失敗，其中有 `STOP_REQUEST.json`：STOP 的保留規則在實板觸發過一次。
  - 開機目錄 SHA ok，28 檔；比其他兩場少 `REPLACED.jsonl`，因為沒有收到任何 JPEG。

## 7. 待辦

1. **12/23 不變：**照舊用現有的 `scripts/demo-day`，照 DEMO_DAY_A2_OTA.md 執行。
2. **延後寫入是否在之後採用，由使用者決定。** 要歸因的話，需要每種模式各跑多場並交錯執行，或改用 conducted 對照。
3. **手機連線的確認時機：**OTA 九題之前，先確認手機已經連上 dashboard 並顯示「等待本場 READY」。這是 DEMO_DAY_A2_OTA.md §4 原本的順序；BOOT02 的情況要避免重演。
4. **BOOT01 有 3 個 SENSE burst 各缺 42–48 窗，原因沒有追查。** 只報告，不影響本場結論。

## 8. 結果目錄

| 目錄 | 內容 |
|---|---|
| `p3_lab_20261221_P3PDUA_A2_boot1` | BOOT01：開機、K1、gate、TRACK、換線、記錄器、SUMMARY（嚴格） |
| `p3_lab_20261221_P3PDUA_A2_boot2` | BOOT02：同上（延後寫入，手機沒連上） |
| `p3_lab_20261221_P3PDUA_A2_boot3` | BOOT03：同上（延後寫入） |
| `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot1_1797850074145473252` | BOOT01 的 300 秒 OTA demo（V3） |
| `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot2_1797851847051438996` | BOOT02 的 V3（17.5 秒後 `DASHBOARD_STOP`） |
| `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot3_1797852289800172034` | BOOT03 的 300 秒 OTA demo（V3，含 `DURABILITY.json`） |
| `deferred_sync_board_20261221_001` | A/B 報告、分析腳本、METRICS |
