# OTA 感測下一步：紀錄更正、唯讀調查、小改動與 A2 OTA Host build（2026-12-10 晚）

全程沒有連板、沒有寫 SD、沒有發射 RF，也沒有碰 UDP 10000–10002 或學弟的程序。所有數字都來自已存的 12/10 收據與離線計算。

## 0. 摘要

| 項目 | 結果 |
|---|---|
| A1 紀錄更正 | 延長線是標準 SMA，可正常導通。off_w64（1.56 m）與 off_w64_r2（0.5 m）的 FAULT 改歸因於直達路徑減弱、PSS 同步失敗。已更正 BOOT02 REPORT、GEOMETRY_NOTE、EXPERIMENT_INDEX 與 A2 HANDOFF，並刪除「量導通／確認 RP-SMA」待辦。 |
| B2 AGC | 沒有可由 Host 設定的固定增益或凍結模式。唯一的控制字是 `0xB0016000`：bit31＝使能（0 時直通，等於 ×1），bit[14:0]＝Vref。每窗實際套用的增益不可讀，收據也沒有記錄。用資料域逐 slot 振幅去除（amp_mean）當替代，OFF 底可降 6.7–8.2 dB，降到白雜訊底。 |
| B3 缺窗 | 未開窗（沒有 stamp）就是 PSS 漏檢，占全部窗的 1.3–2.8%（BOOK 5.2%）。全部缺窗有 92% 在 burst 內部，位置均勻，與 burst 位準無關。主因是約 10 MHz 寬、持續 0.7–2 ms 的外部窄頻干擾（第 3.3 節）。A2 補不了這類缺窗。 |
| B4 同步餘裕 | OTA 的 grid 位準比同一開機的 conducted 低 13.9–14.1 dB。推論 AGC 已頂在最大增益，進入 PSS 的數位幅度約 141 codes。RTL 模型的低側失效在 90–100 codes 之間，所以 13 cm 的餘裕約 **3–4 dB**。0.5 m 多出約 11.7 dB 的損耗，遠超過這個餘裕。 |
| B5 改進分類 | 見第 5 節：需改 PL 4 項、只需改 Host 4 項（另列 3 項無效的 Host 選項）、只需離線分析 4 項，各附工作量估計。都沒有實作。 |
| C6 `--ota-geometry` | 已加到 p3-session 與 demo.py，會寫進 RF_AUTH.json。不帶參數時原題目文字不變；conducted 與 OTA 的題目和授權內容逐項相同。 |
| C7 amp_mean | ota-fan-rd2 V3 把 amp_mean 列為正式方法（圖第三列、SUMMARY.tsv）。BOOT02 三份分析重跑後，所有數值 0 差異。 |
| D8 A2 OTA native | `results/a2_host_001/ota`，`decdd573…`。P3PDUA 的 OTA 路徑照原設定重建，逐 byte 相同。A2_ONBOARD.md 新增第 2B 節。OTA shim 乾跑 PASS。 |
| E9 風扇錄音 | 只出現在 ON、位置穩定的峰值在 167.72 Hz，落在雷達 ±155–186 Hz 範圍內，結論：**相符**。 |

## 1. 紀錄更正（A1）

- [BOOT02 REPORT](../ota_boot02_rd2_20261210_001/REPORT.md)：
  - 開頭加更正框；
  - 結論刪去「延長線疑似不導通」；
  - 表格兩列改寫；
  - 第 4 節第 1 項改為直達路徑減弱，第 3 項的待辦刪線。
- [GEOMETRY_NOTE](../p3_lab_P3PDUA_20261210_BOOT02/GEOMETRY_NOTE.md)：20:43 那行改為「直接接板正常」，並加一行更正。
- EXPERIMENT_INDEX：舊敘述刪線，加註「已被 12/10 更正取代」。
- [A2 HANDOFF](../rx_tracking_a2_impl_001/HANDOFF.md)：延長線那一行刪線並加註更正。
- 第 4 節用位準把「0.5 m 就失敗」量化成 dB。

## 2. AGC（B2）

### 2.1 暫存器與 RTL

| 位址 | 內容 | 來源 |
|---|---|---|
| `0xB0016000`（slv_reg0，`control`） | bit31＝使能，0 時 I/Q 直通（`control[31]`）；bit[14:0]＝Vref（800＝0x320）。冷開機為 0，每次 session 由 native 寫 `0x80000320` 並讀回驗證。 | [automatic_gain_control_v1_0.v:123、:179](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v)；agc_S00_AXI.v:401（`assign control=slv_reg0`，路徑見下）；`lib/radio_control.cpp:193` `set_rx_agc_param`；`include/defines.h:63`；`experiments/experiment_runner.cpp:5306`（verify 800\|1<<31）；BOOT02 [cold_csr.tsv](../p3_lab_P3PDUA_20261210_BOOT02/BOOT_GATE/cold_csr.tsv) 讀到 0x00000000 |
| `0xB0016004`／`08`／`0C`（slv_reg1–3） | 可寫、可讀，RTL 沒有使用 | agc_S00_AXI.v:374–376 |
| 套用的增益 gain_b0／gain_b1 | **沒有讀回路徑**，不在任何 CSR 或 stamp 裡 | — |

agc_S00_AXI.v 與 agc.v 的位置：`results/p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/…/ipshared/7a09/src/`。

增益的運作（:132–151）：
- 增益 = Vref ÷（lane 0 最近 64 拍 |I|+|Q| 的平均），帶 8 位小數；
- 鎖定前每拍更新，第一個 PSS trigger 之後鎖定。此後只在 trigger 時取 gain_b0，在 packet TLAST 時才轉成 gain_b1；
- P3PDUA 的修正把上限夾在 `0x7FF`（×7.996，:136）。

所以：
- 「凍結」只以鎖定後只在 trigger 更新、漏窗時保持的形式隱含存在，Host 無法控制；
- 沒有固定增益暫存器。Host 唯一能做的是寫 bit31=0 改成直通（×1）；
- 12/03 的 A/B Host（`p3_session_ab_002`）允許 `0x320`，但只用於單一 burst，V3 native 每場都會寫回 `0x80000320`。

### 2.2 收據有沒有逐窗增益

沒有。逐窗的收據欄位如下，都不含增益：
- `Grid.index.json` rows：ordinal、tx_waveform、raw、capture.complete、pairing、stamp{seq, tick, lost, tick_hz}；
- `WINDOWS.json`：stamps 的 seq／tick；
- `BURST.json`：drain、DONE32、lost 計數與 P3 status raw。

AGC 控制字只出現在 native 的設定讀回比對（run.log：「28 acquisition/streaming registers … AGC」），沒有存成數值。

### 2.3 替代評估：資料域逐 slot 振幅去除

增益不可讀，所以「除回增益」無法直接做。最接近的替代是 amp_mean：從資料估每個 slot 的共同振幅並除掉。凡是逐 slot 的共同增益（包括 AGC）都會被它一併去除，所以它是除回增益能得到的改善上限。數字取自已提交的 BOOT02 分析（[walk](../ota_boot02_rd2_20261210_001/walk/ANALYSIS.json)、[fan_block](../ota_boot02_rd2_20261210_001/fan_block/ANALYSIS.json)），在直達 tap、單位 dBc：

| run | original 底（cell 中位） | amp_mean 底 | 改善 | band energy original → amp_mean | 遠 bin 白底 |
|---|---|---|---|---|---|
| OFF（off_w64_direct） | −68.4 | −76.2 | 7.8 dB | −49.1 → −58.9 | −75.0 |
| OFF_b | −67.4 | −75.6 | 8.2 dB | −48.8 → −58.3 | −74.6 |
| FAN_OFF | −68.0 | −74.7 | 6.7 dB | −48.8 → −57.5 | −74.3 |
| WALK | −64.7 | −67.6 | 目標仍在（不是底） | −45.6 → −48.8 | −74.8 |

去除後，OFF 底降到遠 bin 白雜訊底附近，也就是變成受雜訊限制。

逐 slot 振幅本身的性質（[LEVELS_AND_GAPS.json](LEVELS_AND_GAPS.json) `ota.*.amplitude`）：
- slot 共同部分的標準差為 0.050–0.075 dB；
- slot 內逐 symbol 的部分為 0.040–0.050 dB，與每個 symbol 的估計雜訊相當；
- 相鄰 slot 的相關係數是 0.65–0.79，是緩慢變化。

如果來源是「每個 slot 依 trigger 時 64 拍快照重新鎖存的 AGC」，抖動應該接近白雜訊（相鄰 slot 不相關）。所以這 0.05 dB 的調變**不像** AGC 造成的；第 4 節也推論 OTA 下 AGC 已頂在上限、增益固定。

**結論**：就算之後在 PL 加上增益讀回，OTA 下「除回 AGC 增益」也可能沒有改善。現在有效的做法是資料域的振幅去除（amp_mean／amp_slot），已正式納入 ota-fan-rd2 V3。

## 3. OTA 缺窗（B3）

範圍是 BOOT01、BOOT02 正常結束（STOPPED）、有 SENSE 的 12 場，排除 FAULT 與 0 SENSE 的 CTRL_C 場次。

普查腳本：[missing_windows.py](scripts/missing_windows.py) → [WINDOW_CENSUS.json](WINDOW_CENSUS.json)。

### 3.1 三種缺失分開計

| 類型 | 判定 | 原因 |
|---|---|---|
| 未開窗 | 少了 stamp；stamp 間隔是 SLOT 的整數倍（2、3、4… 個 slot） | P3PDUA 只在偵測到 PSS 時開窗，所以這就是 **PSS 漏檢** |
| 開窗但缺 IQ | stamp 在，raw 少（`AMBIGUOUS_UNTAGGED_IQ`） | 傳輸／配對，不是 PSS |
| ±32 tick 抖動 | 間隔是 123,744／123,808，恰好 ±32 | PSS 候選的時間量化（[RTL 模型](../p3pd_snr_pss_model_001/REPORT.md)「以較晚候選為參考便得到 0/−32 ticks」） |

觀察到的間隔偏差只有 0 與 ±32 兩種（[LEVELS_AND_GAPS.json](LEVELS_AND_GAPS.json) `gaps.*.gap_tick_deviation`）。

缺 IQ 的 burst **全部**同時有 ±32 抖動：12 場都是 `bursts_with_missing_iq == bursts_jitter_and_missing_iq`。

### 3.2 普查結果

| run | N | burst | 未開窗率 | 缺 0／1–3／>3 窗的 burst | 缺 1–3 窗 burst 的內部／邊緣 | 內部缺窗位置（四分位） | 缺 IQ 的 burst | 現況完整 burst | A2 預期完整 burst | 缺窗率：現況 → A2 預期 |
|---|---|---|---|---|---|---|---|---|---|---|
| BOOT01_fan_off | 16 | 120 | 2.0% | 104／14／2 | 23／6 | 10／12／9／2 | 14 | 92（77%） | 104（87%） | 3.8% → 2.0% |
| BOOT01_fan_on | 16 | 120 | 2.1% | 108／9／3 | 13／6 | 4／11／7／3 | 23 | 87（72%） | 108（90%） | 5.4% → 2.1% |
| BOOT01_fan_off2 | 16 | 120 | 2.8% | 102／14／4 | 24／5 | 14／8／15／7 | 15 | 89（74%） | 102（85%） | 4.7% → 2.8% |
| BOOT01_fan_off_10cm_w64 | 64 | 120 | 2.7% | 75／34／11 | 83／10 | 33／59／50／52 | 18 | 63（52%） | 75（62%） | 3.9% → 2.7% |
| BOOT01_fan_on_g4_10cm_w64 | 64 | 119 | 1.3% | 88／28／3 | 57／3 | 23／25／21／23 | 18 | 74（62%） | 88（74%） | 2.5% → 1.3% |
| BOOT02_diag_direct_w64 | 64 | 18 | 2.5% | 8／8／2 | 15／6 | 7／9／1／6 | 2 | 8（44%） | 8（44%） | 3.7% → 2.5% |
| BOOT02_off_w64_direct | 64 | 120 | 1.9% | 76／38／6 | 78／1 | 43／43／27／30 | 20 | 69（58%） | 76（63%） | 3.2% → 1.9% |
| BOOT02_walk_w64_direct_r2 | 64 | 120 | 2.2% | 71／39／10 | 88／5 | 43／43／42／34 | 18 | 61（51%） | 71（59%） | 3.6% → 2.2% |
| BOOT02_off_w64_direct_b | 64 | 120 | 1.8% | 78／35／7 | 82／4 | 24／53／32／20 | 16 | 70（58%） | 78（65%） | 3.1% → 1.8% |
| BOOT02_fan_off_w64_r2 | 64 | 120 | 1.5% | 86／26／8 | 50／4 | 38／18／25／25 | 15 | 77（64%） | 86（72%） | 2.5% → 1.5% |
| BOOT02_fan_g4_w64 | 64 | 120 | 1.7% | 74／39／7 | 79／8 | 27／31／26／40 | 24 | 60（50%） | 74（62%） | 4.0% → 1.7% |
| BOOT02_fan_g4_book_w64 | 64 | 120 | 5.2% | 66／31／23 | 76／7 | 87／108／93／72 | 17 | 63（52%） | 66（55%） | 6.8% → 5.2% |

欄位說明：
- 「現況完整」是 ota-fan-rd 載入器接受的 burst，即 N 窗齊全、無缺 IQ、間隔一致；
- 「邊緣」指缺在第一個 stamp 之前或最後一個之後，收據無法分辨是哪一頭；
- 缺窗率的現況值是未開窗加缺 IQ。

**位置**：12 場合計，全部缺窗有 92% 在 burst 內部。只看缺 1–3 窗的 burst，64 窗場次的內部比例是 89–99%（diag_direct 只有 18 個 burst，為 71%），16 窗場次是 68–83%。四分位分布大致均勻。所以缺窗不是 burst 開頭的擷取問題，也不是結尾的時序問題。

**與直達路徑功率**：同一場內，缺 0、1–3、>3 窗的 burst，grid 位準中位數相差都在 0.15 dB 以內（WINDOW_CENSUS `summary.level_median_db`）；burst 間位準的標準差也只有 0.03–0.54 dB。場內位準幾乎不變，所以**場內缺窗與位準無關**。

場與場之間則有關：
- BOOK 場的位準比 OFF 低 2.1 dB（42.23 vs 44.25–44.39 dB），未開窗率升到 5.2%，約為其他場的 2.5 倍；
- 0.5 m 再低約 11.7 dB，完全收不到窗。

**PSS 偵測指標**：收據沒有 C／T 或任何相關值，無法直接比較。

### 3.3 缺口兩側的窗被汙染：外部窄頻干擾

計算缺口前一窗與後一窗的殘差，即扣除該 burst 中位 grid 乘上逐窗比例之後剩下的部分（[level_and_gaps.py](scripts/level_and_gaps.py)，ORDERED burst）：

- **汙染只出現在缺口兩側**：除 BOOK 外的 7 場，缺口相鄰窗有 51–71% 殘差高於 +3 dB，其他窗只有 0.2–0.7%。
- **時間上剛好跨過缺口**：缺口前的窗只有最後幾個 OFDM symbol 被汙染（例如 off_w64_direct：symbol 11–13 為 +7.8／+15.6／+15.7 dB），缺口後的窗只有最前幾個 symbol 被汙染（+16.7／+8.0／+8.1 dB），中間的 symbol 都在 ±0.5 dB 內。
- **頻率上是窄頻**：受汙染窗的殘差有 90% 集中在約 297–334 個子載波（全頻寬 1740 個，約 10 MHz）。中心落在 index 608–635（7 場的中位數），BOOT01 與 BOOT02 一致。若 index 由低頻往高頻排，約在載波中心 −7.3 MHz。
- **時間尺度**：一次干擾持續約 0.7–2 ms（1–3 個 slot 再加兩側各幾個 symbol）。4 slot 缺口（連續缺 3 窗）與 2 slot 缺口一樣常見，例如 BOOT01 10cm 為 31 比 12。如果漏檢彼此獨立（p≈2%），連續缺 3 窗應該少見上千倍，所以缺窗是成串出現的。
- **沒有固定週期**：多數 burst 只有 0–1 個缺口，每場有 1–2 個 burst 密集出現 9–13 個缺口（間隔 2–4 slot）。
- **BOOK 是例外**：相鄰窗只有 18% 被汙染。BOOK 多出來的缺窗沒有干擾特徵，屬於位準不足造成的漏檢（第 4 節）。

**判斷**：
- 缺窗來自 PSS 漏檢。
- 正常場次的主因是一段持續 0.7–2 ms、約 10 MHz 寬的外部窄頻干擾：它落在接收頻帶內，干擾期間 PSS 偵測失敗。
- 位準不足是次要原因，在 BOOK 場明顯。
- 干擾的來源未知：conducted 不會耦合到空中訊號，所以只有 OTA 看得到。要確認來源，需要在下次 OTA 前後，在同一頻段做 RX-only 的頻譜量測。

### 3.4 A2（tracking ON、K=2）能不能補窗

**不能補 PSS 漏檢的窗。** 依據：
- `a2_packet_sync.vhd:124`、`:131`：A2 的 candidate 就是原本的 PSS 偵測 `syncOut_s and b0_validOut`，門檻相同；
- `a2_tracker.vhd:36`、`:46`：只有 aperture（±32 tick）內出現 candidate 時，`accepted` 才會發布窗；
- `a2_tracker.vhd:105`：沒有 candidate 時只把 `miss_total` 加 1，不發布窗。

A2 可能改善、也可能帶來新問題的部分：

| 項目 | A2 ON 的預期 | 依據 |
|---|---|---|
| ±32 抖動與缺 IQ 的 burst（11–20% 的 burst） | 應該會消失：A2 在固定 slot 格點上發布，±32 落在 aperture 內會被接受，cooldown 擋掉同一 slot 的第二個 PSS | conducted A2 實板 318／318 COMPLETE，間隔全部是 123,776（[A2_JUDGE.json](../p3_lab_20261210_P3PDUA_A2_boot1/A2_JUDGE.json)）。**OTA 未驗證** |
| PSS 漏檢 | 不變：1.3–2.8%，BOOK 5.2% | 同上 |
| 連續漏 3 窗（4 slot 缺口，每場 10–31 次） | K=2 時第 3 次連續 miss 會觸發 loss，下一個 candidate 再重新鎖定，本身不會多掉窗。但重新鎖定的錨點可能落在另一個 ±32 位置，該 burst 後段因此整體位移 32 tick，載入器會判成間隔不一致 | `a2_tracker.vhd:105–110`。改用 K=4（`a2_track.py --k 4`，最大值）就不會在 ≤3 窗的缺口觸發 loss |

**A2 ON 的 OTA 預期缺窗率**：
- 以窗計：等於 PSS 漏檢率，1.3–2.8%（BOOK 5.2%）；P3PDUA 現況是 2.5–6.8%；
- 以 burst 計：完整 64 窗 burst 預期占 59–74%（BOOT02 OFF 63%、WALK 59%）；P3PDUA 現況是 50–64%。

以上是以現有 OTA 資料推算，假設 A2 在 OTA 下行為與 conducted 相同、K=2 的 loss 不造成額外缺窗，並且干擾環境相同。

## 4. 同步餘裕（B4）

位準取自 [LEVELS_AND_GAPS.json](LEVELS_AND_GAPS.json)：frame101 有效 RE 的 burst 平均 grid 功率，在 AGC、降採樣與 FFT 之後量測。

| 條件 | 訊號（dB） | 雜訊（dB） | 每 RE SNR（dB） |
|---|---|---|---|
| conducted S4，BOOT01／BOOT02（同一次開機） | 58.43／58.30 | 33.77／31.62 | 24.7／26.7 |
| 12/03 P3PD conducted，Vref 800（A2、A3、S4） | 57.70–57.92 | 36.7–38.7 | 19.0–21.1 |
| 12/03 P3PD conducted，Vref 512（B1–B3） | 54.51–55.37 | 35.6–37.1 | 17.4–19.7 |
| OTA 13 cm 直接接板（5 場） | 44.22–44.47 | 31.04–31.51 | 12.7–13.3 |
| OTA BOOK | 42.23 | 31.53 | 10.7 |

推論過程：
1. **conducted 下 AGC 有在作用。** Vref 由 800 降到 512，grid 位準跟著降約 3 dB（各輪兩兩相比為 2.3–3.4 dB），理論值是 20log10(800/512)＝3.9 dB。12/03 的 A1 有 6 個反相窗，平均值無效，所以不列入。
2. **OTA 下 AGC 沒有補償。** OTA 比同一開機的 conducted 低 13.9–14.1 dB。AGC 若在範圍內，輸出應該被拉回 Vref 附近；寬頻雜訊最多只能解釋約 1 dB（每 RE SNR 13 dB，寬頻約 6 dB，L1 仍以訊號為主）。所以推論 OTA 下增益頂在 `0x7FF`（×7.996）。增益不可讀，這一點**沒有實測**。
3. **進入 PSS 的數位幅度。** conducted 下 AGC 把 L1 拉到 800，frame101 的複數 RMS 約 708 codes（[RTL 模型報告](../p3pd_snr_pss_model_001/REPORT.md)第 1 節）。OTA 低 14 dB，約 **141 codes**。
4. **PSS 的低側失效。** 同一模型以實際的兩級降採樣 RTL 加 PSS 逐位執行：
   - 90 codes 以下 C=0、T=0，一律失敗；
   - 100–150 codes 時 T=0、C 只有 1–2 LSB，仍能開窗（加 11 dB 雜訊時 128／128）；
   - 所以低側失效落在 90 到 100 codes 之間。這裡的失效來自數位量化，不是 SNR 不足。
5. **13 cm 的餘裕 = 20log10(141/100)～20log10(141/90) ≈ 3.0～3.9 dB。**

用實測對照：

| 情況 | 與 13 cm 的位準差 | 推算幅度 | 預期 | 實測 |
|---|---|---|---|---|
| BOOK | −2.1 dB（實測） | 約 111 codes | 仍可開窗，但只剩約 1–2 dB | 未開窗率 5.2%（其他場 1.3–2.8%）；多出來的缺窗沒有干擾特徵 |
| 0.5 m（經延長線） | −11.7 dB（自由空間 20log10(50/13)，延長線插損另計） | 約 37 codes | 低於 90，全部失敗 | TX 1 次、0 窗，FAULT |
| 1.56 m（經延長線） | −21.6 dB 以上 | 約 12 codes | 全部失敗 | 0 窗，FAULT |

結論：13 cm 距離 PSS 同步失敗約有 **3–4 dB** 的餘裕（模型推算）。BOOK 降 2 dB 時漏檢率已上升約 2.5 倍，0.5 m 多出的約 12 dB 遠超過這個餘裕，三者一致。

這個推算的前提：
- conducted 的 AGC 輸出確實在 Vref 附近；
- 模型的「要求 RMS」對應 AGC 輸出；
- OTA 與 conducted 的 grid 位準比例等於時域比例（降採樣與 FFT 都是固定比例）。

延長線的插損沒有分開量，所以 0.5 m 的實際位準差大於 11.7 dB。

## 5. 改進分類（B5，都沒有實作）

工作量以 A2 的實際經驗估計：從 RTL 到上板約 2 天，含 XSim、route、CDC、BOOT、寫卡與 conducted 驗收。

### 需改 PL（P1 尚未授權，需要另行授權 Vivado 與上板）

| # | 改動 | 預期效果 | 工作量 |
|---|---|---|---|
| P-1 | AGC 增益上限放寬到 16× 或 32×，並在輸出加飽和器（目前只取低 16 位，會回繞） | OTA 位準最多可拉回約 14 dB，同步餘裕由 3–4 dB 提高到十幾 dB，是唯一能直接解決第 4 節問題的作法 | 2–3 天（RTL 與 XSim 0.5 天、route 與 BOOT 0.5–1 天、conducted 加 OTA 驗收 1 天）；要另外驗高位準不回繞 |
| P-2 | 把開窗時的 gain_b1 寫進 stamp FIFO 或 CSR 快照 | 可以實測 AGC 是否頂到上限，也能離線除回增益 | 1.5–2 天，另加 Host 解析 0.5 天 |
| P-3 | A2 flywheel：漏檢時仍在預測時間開窗（最多 K 次） | slow-time 保持等間隔，缺窗變成「有窗但含干擾」，由離線遮罩處理 | 2–3 天；會改變窗的語意，需要新的判準 |
| P-4 | PSS 相關器加寬 C／T 的有效位數 | 降低低位準時的量化失效 | 2–4 天；要大量 XSim 確認誤警 |

### 只需改 Host

| # | 改動 | 預期效果 | 工作量 |
|---|---|---|---|
| H-1 | OTA 時 A2 用 K=4（`a2_track.py set --mode on --k 4`，CLI 已支援） | 連續缺 3 窗的干擾不會觸發 loss 與重新鎖定 | 0.5 天：runbook 與 shim；需要實板確認 |
| H-2 | native 的 FAULT 規則：目前只要一個 burst 沒有任何窗就 `NO_IQ_OR_WINDOWS`（window_census.inc:24）讓整場 FAULT。OTA 可以改成容許 M 個空 burst，並可切換回原行為 | 暫時遮擋（走得太近、鍋子）時不會整場中止 | 1 天：程式、測試與 shim |
| H-3 | 每個 burst 的位準與缺口兩側汙染即時寫進收據與 dashboard | 可以當同步餘裕的即時指標，例如低於 conducted 16 dB 時警告 | 1 天 |
| H-4 | 提高 TX 位準（RFDC DAC VOP 或數位縮放） | 每多 1 dB 就多 1 dB 同步餘裕 | 1 天，加上 RF 授權審查；會改動 P3 的 TX 設定，不建議在未授權下做 |

以下 Host 選項**無效**：
- 改 Vref：增益已頂到上限；
- AGC 直通：×1 比 ×8 低 18 dB，更差；
- DSA：已經是 0 dB 下限。

### 只需離線分析

| # | 改動 | 預期效果 | 工作量 |
|---|---|---|---|
| O-1 | amp_mean 列為正式方法（**本次 C7 已完成**） | OFF 底 −7～−8 dB；同 bin 目標保留 | 已完成 |
| O-2 | 接受未開窗 ≤3 的 burst：缺值 Doppler（把缺窗補零後依遮罩重新正規化視窗，或用最小平方估計） | 64 窗場次中，未開窗 ≤3 的 burst 占 91–97%（BOOK 81%）；現況可用的只有 50–64%。若同時有缺 IQ，要先配合 A2 或 O-4 | 1 天，含合成驗證 |
| O-3 | 干擾遮罩：缺口相鄰窗被汙染的 symbol 與約 330 個子載波直接剔除 | 避免干擾漏進 Doppler 底 | 0.5–1 天 |
| O-4 | ±32 tick burst 的時間對齊（以已知 32 tick 延遲做相位校正）；須與 O-2 合用，因為這些 burst 同時缺 IQ | 再多回收 11–20% 的 burst | 0.5 天 |

## 6. 小改動（C6、C7）

**C6 `--ota-geometry`**：
- `scripts/p3-session authorize` 新增 `--ota-geometry`，只能和 `--ota-boot-gate` 一起用，限一行、200 字元以內。
- 給了參數時，題目改用該文字，並在 RF_AUTH.json 的身分欄位加上 `ota_geometry`；不給時原文字不變，也不寫入這個欄位。
- `results/demo_prep_003/demo.py` 新增 `--ota-geometry`（只能配 `--ota`），並寫進 TDM_CONFIG。
- 測試：`test_ota_auth.py` 6 項 OK（新增 3 項）；`test_policy.py` 的輸出改前改後相同。
- 回歸（[C6_AUTH_REGRESSION.json](C6_AUTH_REGRESSION.json)，PASS）：以同一組輸入在記憶體中呼叫改前與改後的 authorize，conducted 與 OTA 的題目和授權 dict 逐項相同。帶參數時，授權只多出 `ota_geometry` 欄位，題目只有接線那一題不同。

**C7 amp_mean**：
- ota-fan-rd2 V3：docstring 把 amp_mean 列為 FORMAL，並說明它適用於與直達路徑同一個 range bin 的目標；
- `method_notes.amp_mean` 與 `formal_methods` 寫進輸出；
- 圖增加第三列 amp_mean；
- 新增 `SUMMARY.tsv`，列出三個正式方法的所有比較與 cell。
- 回歸：BOOT02 的 walk、fan_block、fan_block_uncut 用相同命令重跑到 [ota_rd2_v3_regression_20261210_001](../ota_rd2_v3_regression_20261210_001/REGRESSION.json)。ANALYSIS.json 逐鍵完全相等（0 差異），只有 schema、script、method_notes、formal_methods 不同。已提交的 BOOT02 輸出沒有改動。

## 7. A2 OTA Host build（D8）

| 項目 | 結果 |
|---|---|
| A2 OTA native | [results/a2_host_001/ota](../a2_host_001/ota/BUILD_RECEIPT.json)，binary `decdd573d98c4e7c92e438899d930148e934c526fd3fcf1115c46abee24adb17`，`physical_mode=PHYSICAL_OTA` |
| 來源差異 | 與 `native_ota` 相比只差 `p3_session_main.cpp` 的 67、201 兩行，即 A2 的兩處修改。映像登錄與 A2 tdm 相同；OTA patch 的內容相同，只有行號位移 |
| 對照重建 | `a2_native.py tdm --ota --control` → `0cc781f7…`，等於 `native_ota`（[regression/ota_control](../a2_host_001/regression/ota_control/BUILD_RECEIPT.json)） |
| P3PDUA OTA 不變 | `build.py --ota --output` 照原設定重建 → `0cc781f7…`，逐 byte 相同（[regression/p3pdua_ota_rebuild](../a2_host_001/regression/p3pdua_ota_rebuild/BUILD_RECEIPT.json)）。A2 tdm 重建也逐 byte 相同（`74912e4d…`）。`native_ota` 的 BUILD_RECEIPT 與 BOOT01、BOOT02 的 TDM_CONFIG 一致 |
| demo.py | `--ota --image P3PDUA_A2` 選用 `a2_host_001/ota`，不帶 `--ota` 時仍用 `a2_host_001/tdm`；原本的拒絕已移除 |
| P3PDUA OTA shim 回歸 | [p3pdua_ota_shim](../a2_host_001/ota_dryrun_001/p3pdua_ota_shim/TDM_CONFIG.json)：build 仍是 `native_ota`，SECONDS_LIMIT，rx false，15 SENSE |
| A2 OTA shim 乾跑 | **PASS**，[A2_OTA_SHIM_DRYRUN.json](../a2_host_001/ota_dryrun_002/A2_OTA_SHIM_DRYRUN.json)，腳本 [a2_ota_shim_dryrun.py](../../runbooks/p3_p0/a2_ota_shim_dryrun.py)（檢查項見下） |
| 第一次乾跑 | ota_dryrun_001 FAIL：shim 開機關卡缺 `receipt` 欄位，`demo.py` 在身分檢查通過後的 `checked(proof['receipt'])` 出現 KeyError。這是乾跑腳本的錯誤，已補欄位後改跑到 002；001 的收據保留 |
| conducted 回歸 | P3PDUA conducted shim（[p3pdua_conducted_shim](../a2_host_001/ota_dryrun_002/p3pdua_conducted_shim/TDM_CONFIG.json)）仍用 `native_final`（BUILD_RECEIPT `556cdbb5…`），SECONDS_LIMIT，15 SENSE；既有的 A2 conducted 乾跑重跑 15 項 PASS（[A2_SHIM_DRYRUN_CONDUCTED.json](../a2_host_001/ota_dryrun_002/A2_SHIM_DRYRUN_CONDUCTED.json)），仍用 `a2_host_001/tdm` |
| 全套 Host 單元測試 | 1131 項，1 FAIL、8 ERROR，與 12/10 的 [a2_host_001 回歸](../a2_host_001/regression/HOST_TESTS.json)逐項相同（cli.py SHA 釘選、python3.10 與 as 身分不符等既有問題），沒有新增失敗（[HOST_TESTS.json](HOST_TESTS.json)） |
| Runbook | [A2_ONBOARD.md](../../runbooks/p3_p0/A2_ONBOARD.md) 第 2B 節，含步驟 1–7 與離線分析，指令都是互動版。30 個 bash 區塊都通過 `bash -n`，沒有 `set -e` |

A2 OTA shim 乾跑的檢查項：
- 換卡鏈從 `p3_card_p3pdua_20261210_001` 開始，15 項 PASS（收據的檢查名稱沿用 card_offline.py 的 `*_1207`，實際起點是 12/10 的目錄）；
- 封存 A2 S4 的離線評分 PASS；
- UDP 1000x 沒有 listener、沒有 native；
- a2_track read OFF、set ON、read ON 都是 PASS；
- `--boot-dir` 接受 A2 開機關卡，P3PDUA 的開機關卡被拒（`current boot gate/K1 mismatch`）；
- 三場 a2_off、a2_walk、a2_off_r2 都使用 A2 OTA native、VERT2450_OTA、`ota_geometry`，以 SECONDS_LIMIT 結束，rx false。

## 8. 風扇錄音（E9）

- 輸入：`results/fan_audio_20261210/`。SHA256SUMS 核對通過。
- 解碼：GStreamer avdec_aac，48 kHz、2 聲道。fan_on 長 31.467 s，fan_off 長 30.528 s。
- 處理：兩聲道平均後做 Welch（nfft 65536、periodic Hann、50% 重疊，ON 45 段、OFF 43 段，解析度 0.732 Hz）。
- 腳本：[scripts/fan-audio-welch](../../scripts/fan-audio-welch)。輸出：[AUDIO_WELCH.json](../fan_audio_welch_20261210_001/AUDIO_WELCH.json)、[圖](../fan_audio_welch_20261210_001/fan_audio_welch.png)。

只在 ON 出現的峰值（突出鄰域 ≥8 dB，且 ON−OFF ≥8 dB）：

| 頻率 | 突出 | ON−OFF | 4 段位置穩定 |
|---|---|---|---|
| **167.72 Hz** | 24.7 dB | 33.0 dB | 是 |
| 67.38 Hz | 10.5 dB | 10.3 dB | 是 |
| 268.80 Hz | 13.1 dB | 19.8 dB | 否 |

與雷達對照：
- 167.72 Hz 是 5.406 個雷達 bin，落在雷達 cell ±155.1／186.1 Hz 的範圍內（含半個 bin：139.6–201.6 Hz）。
- 若是 5 片葉的 BPF，約為 2,013 RPM。
- 雷達 amp_slot 的 FAN_ON−FAN_OFF：155.1 Hz +8.17 dB、186.1 Hz +8.49 dB。
- 依 Hann 推算兩 cell 應差 1.09 dB，實測差 2.21 dB，只作輔助說明。

**結論：相符。**

## 9. 未驗證與待查

- AGC 增益是否頂到上限：推論，沒有實測。需要 P-2，或在 conducted 下做一次 Vref A/B（看 OTA 位準是否跟著變）。
- 外部干擾的來源與頻率：需要做 RX-only 的頻譜量測。子載波 index 與頻率方向的對應尚未核對。
- A2 在 OTA 下的行為：預期是推算，需要第 2B 節的實板結果。
- 第 4 節模型的前提（見該節末）。

## 10. 重現（在 HELIX_REALTIME_SISO_ISAC 執行）

```bash
PY=/home/lab609/.venv/bin/python3; R=results/P3PDUA_20261210_; O=results/ota_next_20261210_001
$PY -B $O/scripts/missing_windows.py ${R}BOOT01_fan_off ${R}BOOT01_fan_on ${R}BOOT01_fan_off2 \
  ${R}BOOT01_fan_off_10cm_w64 ${R}BOOT01_fan_on_g4_10cm_w64 ${R}BOOT02_diag_direct_w64 ${R}BOOT02_off_w64_direct \
  ${R}BOOT02_walk_w64_direct_r2 ${R}BOOT02_off_w64_direct_b ${R}BOOT02_fan_off_w64_r2 ${R}BOOT02_fan_g4_w64 \
  ${R}BOOT02_fan_g4_book_w64 --output <新檔>
$PY -B $O/scripts/level_and_gaps.py --level-runs ${R}BOOT01_fan_off_10cm_w64 ${R}BOOT02_off_w64_direct \
  ${R}BOOT02_walk_w64_direct_r2 ${R}BOOT02_off_w64_direct_b ${R}BOOT02_fan_off_w64_r2 ${R}BOOT02_fan_g4_book_w64 \
  --gap-runs ${R}BOOT01_fan_off_10cm_w64 ${R}BOOT01_fan_on_g4_10cm_w64 ${R}BOOT02_off_w64_direct \
  ${R}BOOT02_walk_w64_direct_r2 ${R}BOOT02_off_w64_direct_b ${R}BOOT02_fan_off_w64_r2 ${R}BOOT02_fan_g4_w64 \
  ${R}BOOT02_fan_g4_book_w64 --output <新檔>
$PY -B runbooks/p3_p0/a2_ota_shim_dryrun.py --output-dir results/a2_host_001/<新目錄> --work <repo 外的 scratch 目錄>
$PY -B scripts/fan-audio-welch --help
```
