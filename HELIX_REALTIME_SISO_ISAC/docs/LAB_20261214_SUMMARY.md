# 2026-12-14 ZCU208 OTA lab 總結

四次開機，全部為雙 VERT2450、0 dB 外接衰減、無放大器。實驗已結束，板卡已斷電。離線分析的方法與完整表格見 [lab_20261214_analysis_001/REPORT](../results/lab_20261214_analysis_001/REPORT.md)。

## 1. 結論

| 項目 | 結果 |
|---|---|
| BOOT_GATE | 四次開機全部 PASS |
| QMC ×2 | `CLAMP_CONFIRMED`，+5.97 dB；只放大、不改善 SNR |
| 30 cm | FAULT `NO_IQ_OR_WINDOWS`，QMC ×2 也救不回來 |
| 風扇換檔 | 雷達與錄音相符：1 檔 88.3／89.4 Hz，4 檔 164.8／164.8 Hz |
| 干擾來源 | 路由器 2.4 GHz ch6，推論經 ADC 交錯鏡像落到 4894.6 MHz |
| OTA demo 第一場（BOOT01） | 第一筆 COMM 就 CRC 失敗停場，因此改了 OTA 的 CRC 政策 |
| A2 OTA | 「±32 抖動＋缺 IQ」由 15.0% 的 burst 降到 0；偵測到人走動 |
| OTA demo 第二場（BOOT02） | 跑滿 300 秒，JPEG 101、RD 103，CRC 101/101 通過 |

## 2. 四次開機與 BOOT_GATE

| 開機 | 映像 | BOOT_GATE 時間 | 開窗／IQ | 導頻 SNR 中位數（≥23 dB） | EVM 最大（≤10%） | 相位偏差最大（≤20°） |
|---|---|---|---|---|---|---|
| QMC01 | P3PDUA `af817d3b` | 18:12 | 16／16 | 25.25 dB | 5.93% | 0.17° |
| P3PDUA BOOT01 | P3PDUA `af817d3b` | 20:18 | 16／16 | 26.24 dB | 6.03% | 0.32° |
| A2 OTA01 | P3PDUA_A2 `9a90142c` | 21:34 | 16／16 | 28.46 dB | 4.62% | 0.25° |
| P3PDUA BOOT02 | P3PDUA `af817d3b` | 22:39 | 16／16 | 25.12 dB | 6.20% | 0.27° |

每次換卡都以 O_DIRECT 讀回核對 12 個檔案。**卡片最後是 P3PDUA `af817d3b`**，不是 P3 基線 `867e2b05`；使用者決定維持，不還原（[put_K1](../results/p3_card_p3pdua_20261214_002/put_K1.json)）。

## 3. QMC A/B 與 30 cm

| 場次 | 增益 | 位準 | SNR | 未開窗率 |
|---|---|---|---|---|
| qmc1_w64 | ×1 | 48.23 dB | 16.8 dB | 0.08% |
| qmc2_w64 | ×2 | 54.21 dB | 16.6 dB | 0.18% |
| qmc1_w64_r2 | ×1 | 48.25 dB | 11.6 dB | 0.10% |

- **判定 `CLAMP_CONFIRMED`**：×2 使位準上升 5.97 dB，理論值 6.02 dB；前後兩場 ×1 的漂移 0.017 dB。沒有回繞。這表示 AGC 已頂在最大增益，沒有把 ×2 抵消掉（[judge](../results/P3PDUA_20261214_QMC01_qmc_judge.json)）。
- 訊號與雜訊一起放大，SNR 沒有變好。qmc1_w64_r2 的 SNR 較低，是因為 judge 的雜訊估計含干擾；扣掉干擾後的雜訊底三場相同（以 ×1 計）。
- **30 cm 失敗**：QMC ×2、RX 經約 2 m SMA 延長線，第一個 burst 送出 64 格、收到 0 窗就停場。距離與延長線損耗同時改變，分不開。
- QMC 已還原為 ×1，讀回 block 0、1 都是 0。

## 4. 風扇換檔

天線約 13 cm，風扇側面距 RX 15 cm，QMC ×1。雷達估計不參考錄音。

| 檔位 | 雷達（95% CI） | 錄音 | 差 |
|---|---|---|---|
| 1 檔 | 88.3 Hz（85.0–90.9） | 89.4 Hz | −1.1 Hz |
| 4 檔 | 164.8 Hz（163.0–167.0） | 164.8 Hz | −0.02 Hz |
| 4 檔第二次 | 166.9 Hz（162.7–170.0） | 沒有錄音 | — |

換檔後頻率跟著改變，且與錄音一致，比 12/10 的證據強。要注意：

- **1 檔的結果來自事後放寬頻帶**。原本的 100–400 Hz 範圍不含 89 Hz，V1 得到雷達 124.1、錄音 214.6 Hz，並不相符；改為 60–400 Hz（V2）後才相符。4 檔在兩個版本都相符。
- 1 檔錄音的 89.4 Hz 只比關風扇高 8.6 dB，門檻是 8 dB；2、3 倍頻都沒有穩定譜線。
- 關風扇時演算法也會回報一個最大值（62 Hz），所以「有峰值」本身不算偵測。1 檔在 93 Hz 比關風扇高約 5 dB，4 檔在 155 Hz 高約 5 dB。
- 今晚的錄音沒有附錄音紀錄（位置、裝置），12/10 有。

## 5. 2.4 GHz 干擾

**不是二次諧波**。ch6 的二次諧波應在 4874 MHz，實際沒有檢出（<0.2%）。干擾能量約 96% 集中在 4894.6 MHz。

**推論是 ADC 交錯鏡像**：2437 MHz 經交錯取樣的鏡像（fs/8＝491.52 MHz 的倍數）落到 4894.6 MHz。依據：

- 載波 4894.574 MHz，與預測差 −26 kHz，約 −11 ppm，在路由器振盪器誤差範圍內；
- −31.04 MHz 處有共軛鏡像，相干度 0.90；平方關係只有 0.23，與對照相同；
- 1.6 ms 長事件與 102.4 ms 信標週期一致。

機制沒有直接量 ADC 輸入驗證。頻譜圖：[interference_spectrum.png](../results/lab_20261214_analysis_001/interference_spectrum.png)。

**影響**：QMC01 八場約 3–5% 的窗受干擾，強度比訊號高約 10 dB；COMM 的第二窗有 46/960（4.8%）解碼失敗。

**建議**：路由器改到 5 GHz ch36–48，或在 RX 前加 4.9 GHz 帶通、2.4 GHz 陷波。**不要只換到 ch8–13**，鏡像仍會落在訊號頻帶內。

## 6. CRC 政策修改

BOOT01 的第一筆 COMM 被干擾蓋住 DMRS，依舊規則整場停止（JPEG 0）。使用者同意後，只在 OTA demo 改為：

- 單筆失敗標 DEGRADED，該 TB 不發布，保留上一張影像；
- 連續 5 筆失敗才停場。

CRC 判定不變，conducted 與 ota_run 仍是一筆失敗就停。離線驗證全部通過（[REPORT](../results/ota_crc_policy_001/REPORT.md)）。BOOT02 沒有任何 CRC 失敗，所以**失敗路徑還沒有在實板上觸發過**。`scripts/test` 全套沒有跑。

## 7. A2 OTA

採用 `_a2_off_w64`、`_a2_walk_w64`、`_a2_off_w64_r3`，三場都跑滿 120 秒。

| 120 SENSE × 64 窗 | 完整 burst | 未開窗 | 有開窗但缺 IQ |
|---|---|---|---|
| P3PDUA 四場（QMC01） | 79.0% | 0.42% | 15.0% 的 burst |
| A2 三場 | **95.8%** | 0.10% | **0** |

- **A2 消掉了缺 IQ 這一類**。未開窗率較低不能歸功於 A2，它不補 PSS 漏檢。
- **人走動偵測成立**：WALK 對 OFF 在 ±31／±62 Hz 為 +8.9 dB（7.3–10.4），對照 +0.8 dB（−0.3–1.7）。單一走動者、每種條件一場。
- **`_a2_off_w64_r2` 是 FAULT，不採用**（`DRAIN_TERMINAL_COUNT_OR_TIMEOUT`）。Host 在 READY 之後 25.36 ms 才送出上傳，韌體 25 ms 就逾時。延遲原因未確認，經使用者同意以 `_r3` 重跑。改進方向是在 READY 前先開檔，需重建 native，尚未做。

## 8. demo BOOT02

> **幾何更正（使用者確認）**：兩支天線實際為**水平平放、彼此平行、指向遠離路由器**，不是收據寫的「垂直」。路由器 ASUS，天線直立，距板約 0.3 m。見 [GEOMETRY_NOTE](../results/p3_lab_20261214_P3PDUA_boot2/GEOMETRY_NOTE.md)。只有這一場是水平；QMC01 全部場次、demo BOOT01、A2 OTA 都是垂直（使用者確認）。

| JPEG | RD | DEGRADED | CRC 失敗 | 影像年齡 平均／p95 | 發布間隔 平均／p95 |
|---|---|---|---|---|---|
| 101 | 103 | 43 | 0/101 | 4.06／4.89 s | 2.87／4.90 s |

- **DEGRADED 43**：SENSE 未滿窗 22（仍有 RD）、SENSE 無 RD 10、COMM 只收到部分 8、COMM 空 burst 3。
- **瀑布圖空白 24/60**：未滿 64 窗的 SENSE 一律畫成灰列，其中多筆只缺 1–3 窗。
- **缺窗 6.60%，主因推論是同步餘裕不足**。位準比 QMC01 低 5–6 dB，與 12/10 BOOK 場相同（當時缺窗 5.2%）。
- **三個空 COMM（#117、#157、#211）都不在路由器信標時段**，沒有證據顯示是信標干擾。
- **比 12/10 A2 conducted 慢**（間隔 2.87 對 2.14 s）。cycle 多出約 420 ms，主要來自 64 窗的收資料與 RD 計算；另有 11 個 COMM 沒發布。

**垂直與水平的干擾比較**：

| | 垂直（QMC01 八場） | 水平（BOOT02） |
|---|---|---|
| 受干擾的窗 | 2.8–5.4% | 3.9% |
| 干擾高於雜訊底 | 約 28 dB | 約 7 dB |
| 干擾相對訊號 | 約 +10 dB | 約 −5 dB |

發生率相同，強度低約 21 dB（**已被 [LAB_20261215_SUMMARY](LAB_20261215_SUMMARY.md) §3 取代**：同一次開機只轉天線的 A/B 為約 7 dB；21 dB 是不同開機、不同擺位的比較），這也解釋了 CRC 為何全過。可作為「交叉極化降低 2.4 GHz 耦合」的**初步證據，但這是單場觀察，沒有做 A/B**。天線軸向零點、重接天線、擺位與路由器流量都可能造成同樣結果。

## 9. 待辦

1. 交叉極化 A/B：同一次開機、路由器不動，只轉天線（垂直／水平），各 2 場交錯。
2. 路由器改 5 GHz 或關閉，重測 CRC 與缺窗。
3. 瀑布圖：考慮讓只缺 1–3 窗的 SENSE 顯示內插結果並標註，不要整列空白。
4. Host 在 READY 前先開檔，避免 25 ms 逾時。

## 10. 結果目錄

| 目錄（`results/`） | 內容 |
|---|---|
| `p3_lab_P3PDUA_20261214_QMC01` | QMC01 開機：BOOT_GATE、增益讀寫、UART、抓包 |
| `P3PDUA_20261214_QMC01_qmc1_w64`、`_qmc2_w64`、`_qmc1_w64_r2` | QMC ×1／×2／×1 |
| `P3PDUA_20261214_QMC01_qmc_judge.json` | QMC 判定 |
| `P3PDUA_20261214_QMC01_dist30_qmc2_w64` | 30 cm，**FAULT** |
| `P3PDUA_20261214_QMC01_fan_off_w64`、`_fan_on_w64`、`_fan_on_g1_w64`、`_fan_off_w64_r2`、`_fan_on_w64_r2` | 風扇：關、4 檔、1 檔、關、4 檔 |
| `P3PDUA_20261214_QMC01_fan_rd2` | 風扇 RD 分析 |
| `P3PDUA_20261214_QMC01_fan_gear_compare`、`_fan_gear_compare_60hz` | 換檔比較 V1（100–400 Hz）、V2（60–400 Hz，採用） |
| `fan_audio_20261214` | 風扇錄音（關、1 檔、4 檔） |
| `fan_gear_compare_20261210_001` | 12/10 資料用 V1 工具重算（12/14 產生） |
| `p3_lab_20261214_P3PDUA_boot1`、`tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403` | demo 第一場，**FAULT** `CRC_FAILURE` |
| `ota_crc_policy_001` | CRC 政策報告與離線驗證 |
| `demo_day_shim_20261214_P3PDUA_boot{1,2,3}`、對應的 `tdm3_ota_demo_demo_day_shim_…`（2 個）與 `tdm3_phone_day_demo_day_shim_…`（1 個） | CRC 政策的離線演練，沒有 RF |
| `p3_card_a2_ota_20261214_001` | 寫入 A2 卡，用完還原成 `867e2b05` |
| `p3_lab_P3PDUA_A2_20261214_OTA01` | A2 開機：BOOT_GATE、TRACK 讀回、UART、抓包 |
| `P3PDUA_A2_20261214_OTA01_a2_off_w64`、`_a2_walk_w64`、`_a2_off_w64_r3` | A2 OTA 三場（採用） |
| `P3PDUA_A2_20261214_OTA01_a2_off_w64_r2` | **FAULT，不採用** |
| `P3PDUA_A2_20261214_OTA01_walk_rd2` | A2 走動分析與缺窗統計 |
| `p3_card_p3pdua_20261214_002` | 寫回 P3PDUA 卡 |
| `p3_lab_20261214_P3PDUA_boot2`、`tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939` | demo 第二場 BOOT02 |
| `lab_20261214_analysis_001` | 本次離線分析 |

## 11. 勘誤與口徑說明（12/15 Codex 審查）

本節為附加，上文不改。論文或簡報引用時以本節口徑為準。每一條都已用所列收據重新核對。

1. **demo BOOT02 的 DEGRADED 43 依下表分類**，總數不變。§8 的「SENSE 無 RD 10」依有沒有未開窗再拆成 8＋2：

   | 類別 | 筆數 | burst |
   |---|---|---|
   | SENSE 未開窗，仍產生 RD | 22 | 已開的窗都有 IQ |
   | SENSE 未開窗，跳過 RD（`RD_SKIPPED`） | 8 | 18、50、62、90、102、116、148、190；其中 7 筆同時缺 IQ，只有 190 不缺（只開 1 窗） |
   | SENSE 只缺 IQ，跳過 RD（`RD_SKIPPED`） | 2 | 8（缺 17 份）、184（缺 2 份），64 窗全開 |
   | COMM 部分接收（`PARTIAL_HOLD`） | 8 | 85、91、111、131、141、167、173、187 |
   | COMM 空 burst（`EMPTY_BURST`） | 3 | 117、157、211 |
   | **合計** | **43** | |

   - 分類規則：只要有未開窗（stamps < requested）就歸「未開窗」；否則有缺 IQ（raw < stamps）才歸「只缺 IQ」。
   - [離線報告 §1](../results/lab_20261214_analysis_001/REPORT.md) 的「9 筆有開窗但缺 IQ」是另一種切法：缺 IQ 的 9 筆中，有 7 筆也有未開窗。兩者不矛盾，引用時用本表。
   - 收據：`results/tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939/events/*.json` 的 `state`／`delivery`；逐 burst 的 requested／stamps／raw 取自 [WINDOW_CENSUS_P3PDUA.json](../results/lab_20261214_analysis_001/WINDOW_CENSUS_P3PDUA.json)。
2. **A2 與缺 IQ：以「觀察到缺 IQ 為 0；PSS 漏檢仍存在」為準。** §1 表「A2 OTA」列與 §7 第一條「A2 消掉了缺 IQ 這一類」都改用這個口徑。
   - A2 三場共 360 個 SENSE burst，有開窗但缺 IQ 的 burst 為 0；P3PDUA 四場為 72/480（15.0%）。
   - 未開窗仍有 22 窗（0.10%），A2 不補 PSS 漏檢。
   - 這是一間實驗室、一種擺位、每種條件一場的觀察。
   - 12/15 兩場 A2 demo 也觀察到缺 IQ 為 0，BOOT02 有 6 窗未開，見 [LAB_20261215_SUMMARY §9](LAB_20261215_SUMMARY.md)。
   - 收據：[離線報告 §4](../results/lab_20261214_analysis_001/REPORT.md)。
