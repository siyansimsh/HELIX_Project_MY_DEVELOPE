# 2026-12-22 ZCU208 兩次開機總結（A2 OTA demo）

2026-12-23 依收據補寫。當天的操作沒有留下口頭回報紀錄，下文只寫收據裡看得到的內容。

**入口：**兩次開機都是 `scripts/demo-day --mode ota --image P3PDUA_A2`，也就是現有的嚴格版本，沒有用 `--deferred-sync`。

**共同條件：**
- 卡片：P3PDUA_A2（BOOT `9a90142c…9334`）。
- K1：兩次都是 [p3_card_a2_ota_20261215_001/put_K1.json](../results/p3_card_a2_ota_20261215_001/put_K1.json)（SHA `09b701de…`）。
- 天線幾何（`--ota-geometry`）：雙 VERT2450 直接接板約 13 cm、水平平放、彼此平行、指向遠離路由器。
- 參數：64 窗、空 burst 連續上限 10、`--keep 1000`、`--renewals 1`，磁碟上限 4,354 MiB。

## 1. 結論

| 開機 | 結果 |
|---|---|
| BOOT01 | **gate FAIL**（導頻 SNR 中位數 13.68 dB，低於 23 dB；EVM 15／15 窗超過 10%）。demo-day 在 S4 停止，沒有換線、沒有 A2 TRACK、沒有 V3。RX 已關，開機目錄 SHA 12 檔通過 |
| BOOT02 | gate PASS（26.57 dB）。OTA demo 300 秒：JPEG 108、RD 121、CRC 失敗 3／111、DEGRADED 24／239。暖態發布間隔 2.549 s，`SECONDS_LIMIT`，RX 已關，Serve RESTORED，開機目錄 SHA 29 檔通過。續期答 `no`，留下 `declined_1.json` |

## 2. 開機與 BOOT_GATE

| 開機 | UART 開機時間（FSBL 第一個位元組） | BOOT_GATE | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| BOOT01 | 18:34:54 | **FAIL**：steady pilot SNR or coverage、EVM | 16／16 | 13.68 dB（各窗 13.06–14.20） | 23.55% | 1.09° |
| BOOT02 | 18:35:46 | PASS | 16／16 | 26.57 dB（各窗 25.96–26.98） | 5.27% | 0.24° |

- EVM 與相位取 w1–w15，與 12/14–12/21 相同。
- 直達 tap：BOOT01 是 5，BOOT02 是 4。
- BOOT01 的 gate 收據時間為 18:35:07。兩次開機 FSBL 起點相隔 52 秒。
  - demo-day 在 gate FAIL 時會提示「斷電並依手冊冷卻後以新場重開」。
  - 實際的斷電時間和冷卻時間沒有收據，無法確認。

| 開機 | 換線提示 → 答 `yes` | A2 TRACK（pre／set／post） | Δ misses、losses、early、late（set→post，只報告） |
|---|---|---|---|
| BOOT02 | 18:36:03 → 18:36:34（等 31.3 秒），`rf_operations` 0 | PASS（OFF K=2，DISABLED）／PASS（ON K=2，SEARCH）／PASS（ON K=2，SEARCH） | 190、78、174、109 |

## 3. BOOT02 OTA demo

| 項目 | BOOT02 |
|---|---|
| V3 | [tdm3_ota_demo_p3_lab_20261222_P3PDUA_A2_boot2_1797935730858547203](../results/tdm3_ota_demo_p3_lab_20261222_P3PDUA_A2_boot2_1797935730858547203/)，native `ota_demo_001/native_a2` |
| RF 期間 | 授權 18:37:41 → 18:42:41（300 秒）；第一個 burst 開始 18:37:43，最後一個 burst 結束 18:42:42 |
| 用量（上限 300／300／19,800） | SENSE 121、COMM 118、grids 7,980；預算沒有用完 |
| 終因 | `SECONDS_LIMIT`，`rx_enabled_after` false |
| JPEG／RD／DEGRADED／取代 | 108／121／24／177 |
| COMM CRC | 失敗 3／111（2.70%），連續最大 1；burst #4、#20、#34 |
| 空 burst | 5 個，都是 COMM：#6、#8、#10、#12、#14，每次連續 1（上限 10） |
| DEGRADED（分母：SENSE＋COMM 事件 239） | SENSE 14／121：都是窗數不完整（缺 1–47 窗，`missing_iq` 都是 0），其中 12 個缺 30 窗以上。COMM 10／118：EMPTY_BURST 5、CRC_GAP_HOLD 3、PARTIAL_HOLD 2 |
| 發布間隔（全場） | 平均 2.565 s、p95 3.529 s、最大 5.032 s（n=107） |
| 發布間隔（暖態） | 平均 2.549 s、p95 3.202 s（n=106） |
| JPEG ingress → 發布 | 平均 4.015 s、p95 4.780 s、最大 6.134 s（n=108），未配對 0 |
| 磁碟 | 峰值 1,735.4 MiB，占上限 4,354 MiB 的 39.9%；retired 0 |
| Serve／SHA | `RESTORED`；開機目錄 `sha256sum -c` 29 檔通過（2026-12-23 重新核對） |
| 記錄器退出碼 | uart 0、pcap 0 |

- **續期：**期限前 40.5 秒（18:42:00.9）答 `no`，收據 `authorizations/declined_1.json`（`decision: no`）。session 在原期限以 `SECONDS_LIMIT` 結束。
- **CRC 的分母**是做過 CRC 判定的 COMM（`decoded`），和 SUMMARY 相同。PARTIAL_HOLD 和 EMPTY_BURST 不做 CRC 判定。

## 4. 沒有記錄或不能判定的項目

- **BOOT01 的 SNR 為什麼偏低：**收據只顯示 gate 指標。接線、天線擺放、溫度等原因沒有紀錄，維持 UNKNOWN。
- **BOOT02 開頭 5 個空 burst 都是 COMM（#6–#14），以及 SENSE 缺窗：**只有一場、OTA、通道不受控，不做歸因。
- **和 12/21 的比較：**12/21 BOOT01 同樣是嚴格入口，暖態間隔 2.612 s；12/22 BOOT02 是 2.549 s。兩者都只有一場，不比較高低。

## 5. 收據位置

- 開機目錄：[p3_lab_20261222_P3PDUA_A2_boot1](../results/p3_lab_20261222_P3PDUA_A2_boot1/)、[p3_lab_20261222_P3PDUA_A2_boot2](../results/p3_lab_20261222_P3PDUA_A2_boot2/)（SUMMARY.md、BOOT_GATE/、SWAP.json、A2_TRACK_*.json、SHA256SUMS.txt）
- V3：見 §3 的連結
- 本文的數字都由收據重算，換算牆上時間時用 uart.tsv 第一列的 CLOCK_MONOTONIC／牆鐘對應。只讀，沒有改任何收據。
