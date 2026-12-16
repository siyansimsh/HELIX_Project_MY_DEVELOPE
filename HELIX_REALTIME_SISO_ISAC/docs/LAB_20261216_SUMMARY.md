# 2026-12-16 ZCU208 demo-day 彩排總結

用 A2 卡彩排 `scripts/demo-day --mode ota`，指令照 [DEMO_DAY_A2_OTA.md](../runbooks/p3_p0/DEMO_DAY_A2_OTA.md)。卡片是 P3PDUA_A2（BOOT `9a90142c…9334`），三次開機的 K1 都是 [p3_card_a2_ota_20261215_001/put_K1.json](../results/p3_card_a2_ota_20261215_001/put_K1.json)（SHA `09b701de…`）。今天沒有換卡、沒有寫 SD。天線為雙 VERT2450 直接接板，約 13 cm，水平平放、彼此平行、指向遠離路由器。

下文數字都來自收據；與操作者口頭回報不同的地方，另外註明。

## 1. 結論

| 項目 | 結果 |
|---|---|
| BOOT01 | gate **FAIL**：導頻 SNR 中位數 12.50 dB、EVM 最大 29.37%。和 12/03 P3PDU BOOT03（12.31 dB、36.48%）屬同一型低品質開機。斷電冷卻後重開 |
| BOOT02 | S4 授權被拒（`PROCEDURE_STOP`），**沒有 RF** |
| **BOOT03** | gate PASS（25.48 dB），A2 TRACK ON，OTA demo **600 秒**：JPEG 239、RD 240、CRC 失敗 0/239、DEGRADED 2，發布間隔 2.474 s，`SECONDS_LIMIT`，RX 已關，Serve RESTORED，SHA ok |
| **續期** | **yes 路徑首次在實板驗證**：第 1 次提示答 `yes`，53 ms 後板端確認，期限延長到 600 秒。第 2 次提示有出現，但**收據沒有 `no` 的紀錄**，場次在原期限正常結束（見 §4） |

## 2. 開機與 BOOT_GATE

| 開機 | UART 開機時間 | BOOT_GATE | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| BOOT01 | 21:48:22 | **FAIL**（SNR／覆蓋、EVM） | 16／16 | 12.50 dB | 29.37% | 1.12° |
| BOOT02 | 21:58:50 | `PROCEDURE_STOP`（S4 authorization declined） | — | — | — | — |
| BOOT03 | 22:00:46 | PASS | 16／16 | 25.48 dB | 6.18% | 0.21° |

EVM 與相位取 w1–w15，與 12/14、12/15 相同。

- **BOOT01**：16 窗全收且都配對到，但每一窗的 SNR 都在 12.1–13.0 dB 之間，EVM 也超標，屬於整次開機的品質問題，不是個別窗。S4 是 conducted、16 grids；之後 RX 為 `False`，Serve 沒有加上（`NOT_ADDED`）。
  - **冷卻時間沒有收據**：gate FAIL 的收據寫於 21:48:32，BOOT02 的 UART 開機在 21:58:50，兩者相隔 10 分 18 秒。實際斷電時刻沒有記錄，所以只能說斷電冷卻最多 10 分 18 秒，無法確認是否達到「至少 5 分鐘」。
- **BOOT02**：UART 開機 4 秒後，收據記下 `S4 authorization declined`（`AUTH_DECLINED.json`）。沒有 S4 目錄、沒有 S4_AUTH，`control.pcap` 只有 24 bytes 的檔頭、0 封包，**確認沒有 RF**。
  - **與口頭回報的差異**：操作者回報第一題打成 `tes`。收據只記錄「被拒」，沒有記下輸入內容和題號，所以 `tes` 與「第一題」無法由收據核對，只能列為操作者回報。
  - S4 拒答不是品質 FAIL，所以不需要冷卻。BOOT03 在 1 分 56 秒後開機。
- **BOOT03**：K1 複本、S4、TRACK 和換線收據都在開機目錄裡。

## 3. BOOT03 OTA demo

| 項目 | 值 |
|---|---|
| 換線 | 提示 22:01:12，答 `yes` 22:01:52（等 39.6 秒），`rf_operations` 0 |
| A2 TRACK | 授權 `yes`；pre PASS（OFF K=2，DISABLED）、set PASS（ON K=2，SEARCH）、post PASS（ON K=2，SEARCH）。Δ misses 2、losses 0、early 169、late 191（set→post，只報告） |
| RF 期間 | 22:02:27 → 22:12:27，600.45 秒；授權 300 秒＋續期 300 秒 |
| 用量 | SENSE 240、COMM 239、grids 15,838（上限 600／600／39,600） |
| 終因 | `SECONDS_LIMIT`，`rx_enabled_after` false，`cleanup_error`、`first_error` 皆空 |
| JPEG／RD／DEGRADED／取代 | 239／240／2／356 |
| COMM CRC | 失敗 0／239，連續最大 0 |
| 發布間隔 | 全場平均 **2.474 s**、p95 3.120 s、最大 4.040 s（n=238）；暖態 2.477 s（n=237） |
| JPEG ingress → 發布 | 平均 3.948 s、p95 4.734 s、最大 8.310 s（n=239），未配對 0 |
| 磁碟 | 峰值 3,684.6 MiB，占上限 4,354 MiB 的 84.6%；retired 0 |
| Serve／SHA | `RESTORED`；開機目錄 `sha256sum -c` 29 檔通過 |
| 記錄器退出碼 | uart 0、pcap 0 |

- **DEGRADED 2** 都是 SENSE 未開窗：burst 16、110 各開 63／64 窗，缺 IQ 0。2 窗剛好等於 TRACK Δ misses 2。COMM 239 筆全部 `FRAME_COMPLETE`。
- **發布間隔只有一種口徑**：本場沒有 CRC 失敗，沒有跨 CRC 保留的間隔，全場平均即一般間隔平均（口徑說明見 [LAB_20261215_SUMMARY §9](LAB_20261215_SUMMARY.md)）。12/15 A2 BOOT02 為 2.52 s。
- **磁碟餘裕**：`--keep 1000 --renewals 1` 下 600 秒用掉 84.6%。這次第二次續期沒有生效；若生效，現行上限不夠再撐 300 秒，會以 `DISK_LIMIT` 停場。

## 4. 續期路徑：yes 首次在實板驗證，no 沒有紀錄

OTA demo-day 的續期由終端機回答，邏輯在 [lease.py](../results/demo_prep_003/lease.py)。程式每次寫入 LEASE.json 都會 fsync，並記在 `HOST_TIMES.jsonl`，可由此重建狀態時間線：

| 時間 | 距最終期限 | 事件 | 收據 |
|---|---|---|---|
| 22:02:27.745 | −599.9 s | 初始授權 300 秒 | `authorizations/initial.json` |
| 22:06:27.682 | −360.0 s | **第 1 次續期提示**（第一個期限前 60 秒） | LEASE `RENEWAL_DUE` |
| 22:06:43.008 | −344.6 s | 操作者答 `yes`（提示後 15.3 秒） | `authorizations/renew_1.json`（`decision: yes`、`cumulative_authorized_seconds: 600`） |
| 22:06:43.337 | −344.3 s | native 確認，續期生效（距答覆 53 ms） | `authorizations/accepted_1.json`；LEASE `ACTIVE` |
| 22:11:27.648 | −60.0 s | **第 2 次續期提示** | LEASE `RENEWAL_DUE` |
| 22:12:27.705 | +0.06 s | 期限到，正常結束 | LEASE `EXPIRED`；USAGE `SECONDS_LIMIT` |

- **yes 路徑已驗證**：提示時點、答覆、native 確認、期限延長、用量上限加倍（600／600／39,600），以及最後在延長後的期限準時結束，都有收據。這是 OTA demo-day 續期第一次在實板生效。
- **no 沒有紀錄**：程式收到 `no` 時，會寫出 `authorizations/declined_2.json`，並把 LEASE 設為 `DECLINED`。但這兩樣都不存在：在第 2 次提示到期限之間，LEASE 只有 `EXPIRED` 一次寫入。可能的原因有：在提示出現前就打了字（會被清掉）、按 Enter 前期限已到、打成 `yes`／`no` 以外的字（程式會要求重打），或沒有送出。收據無法區分這幾種情況。
- **結果與答 no 相同**：沒有生效的續期，就在原期限以 `SECONDS_LIMIT` 結束，RX 已關、Serve 已還原。所以「不續期也能正常收尾」這一點成立，但**「答 no 並留下 declined 收據」這條路徑還沒在實板驗證**。
- 收據路徑：
  - `results/tdm3_ota_demo_p3_lab_20261216_P3PDUA_A2_boot3_1797429635156173760/authorizations/`（initial、renew_1、accepted_1）
  - 同目錄的 `LEASE.json`、`USAGE.json`、`HOST_TIMES.jsonl`
  - 開機目錄 [SUMMARY](../results/p3_lab_20261216_P3PDUA_A2_boot3/SUMMARY.md)

## 5. 待辦

1. **12/22 彩排驗證 decline 路徑**：第 2 次續期提示出現後，**看到提示再輸入 `no`**，並確認 `authorizations/declined_2.json` 存在、LEASE 曾進入 `DECLINED`。在此之前不改程式（使用者 12/16 決定）。
2. 若需要真的續期兩次，`--renewals` 要設為 2，讓磁碟上限跟著放大；以 `--renewals 1` 跑滿 600 秒已用 84.6%。
3. gate FAIL 之後，把實際斷電時刻記在 BOOT_NOTES，才能核對冷卻時間。

## 6. 結果目錄

| 目錄 | 內容 |
|---|---|
| `p3_lab_20261216_P3PDUA_A2_boot1` | BOOT01：gate FAIL（12.50 dB） |
| `p3_lab_20261216_P3PDUA_A2_boot2` | BOOT02：S4 拒答，`PROCEDURE_STOP`，沒有 RF |
| `p3_lab_20261216_P3PDUA_A2_boot3` | BOOT03：開機、K1、gate、TRACK、換線、記錄器、SUMMARY |
| `tdm3_ota_demo_p3_lab_20261216_P3PDUA_A2_boot3_1797429635156173760` | BOOT03 的 600 秒 OTA demo（V3） |
