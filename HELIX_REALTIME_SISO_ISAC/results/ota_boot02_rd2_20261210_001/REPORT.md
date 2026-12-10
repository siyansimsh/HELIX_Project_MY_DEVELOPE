# 12/10 第二輪 OTA（P3PDUA_20261210_BOOT02）離線分析

> **更正（12/10 晚，使用者確認）**：BOOT02 用的 SMA 延長線是標準 SMA（不是 RP-SMA），其他人用它做實驗可以正常導通。off_w64（1.56 m）與 off_w64_r2（0.5 m）的 NO_IQ_OR_WINDOWS 因此歸因於直達路徑減弱、PSS 同步失敗；0.5 m 就失敗，表示 OTA 下同步餘裕很小。原先「延長線疑似不導通」的推論與「量導通／確認 RP-SMA」待辦已刪除，見第 1、4 節。

- **範圍：** 只讀 results/ 內 13 場 V3 收據與 raw IQ，沒有連板、寫 SD 或發射 RF。
- **幾何與事件：** 以 [GEOMETRY_NOTE.md](../p3_lab_P3PDUA_20261210_BOOT02/GEOMETRY_NOTE.md) 為準。走動與風扇場次都是 RX 天線直接接板，TX–RX 約 13 cm，外接衰減 0 dB，無放大器。
- **分析工具：** `scripts/ota-fan-rd2`，本次升到 V2，原 `scripts/ota-fan-rd` 未修改。
- **頻率與速度換算：** 64 窗，Doppler bin 為 31.02 Hz；4.9 GHz 時 λ = 6.12 cm，所以 1 bin 對應徑向速度 0.95 m/s。
- **度量單位：** dBc 指相對該 burst 直達 tap 的靜態功率。tap 是每個 burst 自己的直達路徑 tap，原因見[第一輪報告](../ota_fan_rd2_20261210_001/REPORT.md)的更正一節。
- **信賴區間：** 括號內都是 1000 次 burst bootstrap 的 95% 區間，兩邊各自重抽。

## 結論

1. **人走動：OTA 感測鏈驗證通過。**
   - 原方法下，直達 tap 的 ±31 Hz 兩格分別升高 +10.7 dB（+4.6，+13.6）與 +10.5 dB（+4.8，+13.5）。
   - 全 range 的同兩格升高 +2.9 dB（+1.0，+4.6）與 +2.8 dB（+0.9，+4.5）。
   - 對照組維持穩定：OFF→OFF_b 為 +1.1 與 +0.4 dB，OFF 前後半為 +0.4 與 +1.3 dB，兩者的區間都含 0。
   - 換用走動後的 OFF_b 當基準，結果相同（+9.6／+10.2 dB）。第一次走動的 FAULT 場次只用 26 個完整 burst，也得到 +13.1／+12.2 dB。
   - 第一輪要求的新方法（new）會把走動消掉：WALK−OFF 為 −1.4／−0.9 dB，區間含 0。原因見第 2 節。
2. **風扇遮擋：初步證據指向 ±155～186 Hz 譜線經由 RF 路徑、來自風扇。** 數字取 amp_slot 方法下 4 格的合計。
   - 書擋在中間（擋氣流，RF 大致可穿透）時，譜線不降：OFF→BOOK +9.4 dB（+8.1，+11.0），OFF→ON 為 +8.6 dB（+7.3，+10.3）。
   - 不鏽鋼鍋擋在中間（同時擋 RF 與氣流）時，譜線降回對照水準：OFF→METAL +1.5 dB（−0.7，+3.1）、ON→METAL −7.2 dB（−9.1，−6.1）。
   - 這裡的 METAL 只取鍋子移動前的 burst 1–71。
   - 譜線只出現在直達 tap，全 range 合計只變 ±0.1 dB。所以它是直達 tap 上的乘性調變，不是加性干擾。
   - 原方法與 new 下，書場比 ON 低 2～3 dB。可見「書不影響」只對正交成分成立，見第 3 節。
   - 待驗證：量轉速，確認 BPF = 5×RPM/60；換檔位，看譜線是否跟著移動。
3. **系統面發現（列為改進項，本次不實作）：**
   - 感測同步依賴直達路徑；
   - 一個空 burst 就讓整場 FAULT 的規則在 OTA 下過嚴；
   - OTA 授權題寫死「約 13 cm」。

   見第 4 節。

## 1. 場次清單與狀態

「完整」是 ota-fan-rd 載入器接受的 burst 數，條件是：COMPLETE、64 窗齊、無 missing IQ、seq 與 tick 等間隔。時間取 TDM_RECEIPT.json 的檔案修改時間，只作排序參考。每場上限都是 120 個 SENSE burst、120 秒。

| 場次 | 設定 | 狀態 | 結束原因 | 時間（s） | burst（完整／已跑） | 收據時間 | 用途 |
|---|---|---|---|---|---|---|---|
| off_w64 | RX 經約 2 m SMA 延長線，TX–RX 1.56 m | FAULT | NO_IQ_OR_WINDOWS | 77.1 | 0／0（TX 1 次、收 0 窗，native 1.56 s） | 20:25 | 不可分析 |
| off_w64_r2 | 同一條延長線，TX–RX 0.5 m | FAULT | NO_IQ_OR_WINDOWS | 55.0 | 0／0（TX 1 次、收 0 窗，1.63 s） | 20:38 | 不可分析 |
| diag_direct_w64 | 拆延長線、直接接板（13 cm）診斷 | STOPPED | DASHBOARD_STOP（native OPERATOR_STOP） | 46.7 | 8／18 | 20:42 | 只作診斷：直接接板可收到窗 |
| off_w64_direct | 直接接板，無人、靜止 | STOPPED | SECONDS_LIMIT | 154.2 | 69／120 | 20:47 | 走動 OFF 基準 |
| walk_w64_direct | 人走動，過度靠近天線 | FAULT | NO_IQ_OR_WINDOWS | 84.2 | 26／46（另 1 個保留未完成） | 20:50 | 補充（--allow-fault） |
| walk_w64_direct_r2 | 人走動，最近 1.2–1.5 m | STOPPED | SECONDS_LIMIT | 152.6 | 61／120 | 20:55 | 走動主場 |
| off_w64_direct_b | 走動後的 OFF | STOPPED | SECONDS_LIMIT | 150.6 | 70／120 | 20:58 | 走動對照 |
| fan_g4_w64 | 風扇 4 檔，獨立支撐面，扇心距 RX 15 cm | STOPPED | SECONDS_LIMIT | 148.7 | 60／120 | 21:12 | FAN_ON |
| fan_off_w64 | 授權階段 Ctrl-C | STOPPED | CTRL_C（initial authorization declined or incomplete） | 24.2 | 0／0 | 21:14 | **未發射 RF**，無資料 |
| fan_off_w64_r2 | 風扇關 | STOPPED | SECONDS_LIMIT | 153.8 | 77／120 | 21:17 | FAN_OFF 基準 |
| fan_g4_book_w64 | 4 檔，書置於風扇與 RX 之間 | STOPPED | SECONDS_LIMIT | 151.2 | 63／120 | 21:31 | BOOK |
| fan_g4_shield_w64 | 4 檔，不鏽鋼鍋太靠近 RX | FAULT | NO_IQ_OR_WINDOWS | 53.5 | 0／0（TX 1 次、收 0 窗，1.62 s） | 21:32 | 不可分析 |
| fan_g4_shield_w64_r2 | 4 檔，鍋子貼近風扇、離 RX >10 cm；末段鍋子被移近 RX | FAULT | NO_IQ_OR_WINDOWS | 146.9 | 48／89（另 1 個保留未完成） | 21:37 | METAL：只用 burst 1–71（35 個） |

- **RF 停止：** 所有場次結束時 `rx_enabled_after` 都是 false，包含 FAULT 場次。
- **FAULT 場次的 RF 範圍：** 三場零 burst 的 FAULT 都只發射了 1 個 burst，觸發時間約 1.6 s。
- **正常場次也有大量不完整 burst：** 結束原因為 SECONDS_LIMIT 的場次中，36–48% 的 burst 是 PARTIAL，多數只缺 1–3 窗。第一輪 BOOT01 為 23–48%，conducted A2 則是 318／318 全部完整。

## 2. 人走動

輸入：OFF（off_w64_direct，69 個 burst）、WALK（walk_w64_direct_r2，61）、OFF_b（off_w64_direct_b，70）、WALK_r1（walk_w64_direct，26，FAULT 場次）。收據：[walk/ANALYSIS.json](walk/ANALYSIS.json) · [圖](walk/nonzero_doppler_rd2.png)

### 原方法（矩形窗、跨 burst 平均）

直達 tap（dBc 差值）：

| 比較 | −62 Hz | −31 Hz | +31 Hz | +62 Hz | 四格合計 |
|---|---|---|---|---|---|
| OFF 前半 → 後半（對照） | −0.6 (−2.1, +1.0) | +0.4 (−1.0, +1.9) | +1.3 (−0.5, +2.9) | −1.0 (−2.3, +0.6) | +0.0 (−1.1, +1.1) |
| OFF → OFF_b（對照） | −1.3 (−2.3, −0.1) | +1.1 (−0.2, +2.5) | +0.4 (−1.0, +1.7) | −1.1 (−2.2, −0.1) | −0.2 (−1.1, +0.8) |
| **OFF → WALK** | +4.6 (+0.6, +7.2) | **+10.7 (+4.6, +13.6)** | **+10.5 (+4.8, +13.5)** | +4.5 (+0.4, +7.1) | +8.4 (+3.1, +11.3) |
| OFF_b → WALK | +5.8 (+1.9, +8.3) | +9.6 (+3.7, +12.8) | +10.2 (+4.2, +13.2) | +5.7 (+1.8, +8.2) | +8.6 (+3.4, +11.5) |
| OFF → WALK_r1 | +7.2 (+1.4, +10.5) | +13.1 (+6.5, +16.6) | +12.2 (+6.2, +15.4) | +6.2 (+1.2, +9.4) | +10.5 (+4.4, +13.8) |

全 range 加總（dB 差值）：

| 比較 | −62 Hz | −31 Hz | +31 Hz | +62 Hz | 四格合計 |
|---|---|---|---|---|---|
| OFF 前半 → 後半（對照） | +0.2 (−0.2, +0.9) | +0.4 (−0.1, +1.1) | +0.5 (−0.0, +1.2) | +0.3 (−0.2, +1.0) | +0.3 (−0.1, +1.0) |
| OFF → OFF_b（對照） | −0.1 (−0.6, +0.5) | +0.2 (−0.3, +0.8) | +0.1 (−0.4, +0.6) | −0.0 (−0.5, +0.5) | +0.0 (−0.4, +0.6) |
| **OFF → WALK** | +0.8 (−0.1, +1.7) | **+2.9 (+1.0, +4.6)** | **+2.8 (+0.9, +4.5)** | +0.8 (−0.1, +1.7) | +1.9 (+0.5, +3.3) |
| OFF_b → WALK | +0.9 (−0.1, +1.8) | +2.7 (+0.7, +4.4) | +2.7 (+0.9, +4.3) | +0.8 (−0.1, +1.7) | +1.9 (+0.5, +3.2) |
| OFF → WALK_r1 | +1.7 (+0.0, +3.3) | +4.6 (+1.5, +6.8) | +4.2 (+1.6, +6.3) | +1.4 (+0.0, +2.9) | +3.2 (+0.9, +5.1) |

**速度：**
- 超出量集中在第一個非零 Doppler bin（±31 Hz），而且左右對稱。
- ±62 Hz 的 +4.5 dB 是矩形窗的旁瓣洩漏：改用 Hann 窗（hann_mean）後，±62 Hz 變成 −0.4／−0.3 dB，±31 Hz 仍有 +7.3／+7.2 dB。
- 因此「約 0.95 m/s」只是 1 個 bin 的中心值，速度解析度本身就是 0.95 m/s。只能說徑向速度在 1 m/s 量級、不超過約 1.4 m/s。
- 左右對稱表示有接近也有遠離（來回走），或是同一 bin 內的振幅調變。
- 走動者距天線 1.2–1.5 m，TX–RX 只有 13 cm，雙站角約 5°，所以 f ≈ 2v/λ 的換算成立。

### new 方法為何消去同 bin 目標

- **同 bin：** 走動者在 1.2–1.5 m，比一個 range bin（2.87 m）還近，和直達路徑落在同一個 tap。new 從直達 tap ±1 bin 估計每個 slot 的共同相位，估計值裡已經含有目標回波的貢獻，扣除時連目標一起扣掉。
- **逐步拆解：** 下表每次只改原方法的一個步驟（ota-fan-rd2 V2 的診斷方法），看 ±31 Hz 的 WALK−OFF。

| 方法 | 漂移模型／窗／跨 burst | WALK−OFF（−31／+31 Hz） | OFF_b−OFF |
|---|---|---|---|
| original | 無／矩形／平均 | +10.7／+10.5 | +1.1／+0.4 |
| rect_median | 無／矩形／**中位數** | +1.3／+1.6 | +0.1／+0.1 |
| phase_mean | **逐 slot 相位**／矩形／平均 | +3.2／+3.6 | +0.8／+0.8 |
| hann_mean | 無／**Hann**／平均 | +7.3／+7.2 | +0.1／−0.5 |
| phase_hann_mean | 相位＋Hann／平均 | +0.4／+0.6 | −0.2／−0.1 |
| new | 相位＋Hann＋中位數 | −1.4／−0.9 | −0.2／−0.1 |
| amp_slot | 逐 slot 振幅＋Hann＋中位數 | +7.8／+8.2 | −0.5／−1.4 |
| amp_mean | **逐 slot 振幅**／矩形／平均 | **+22.4／+22.3** | +0.2／+0.7 |

- **中位數：** 走動能量集中在少數 burst（WALK 61 個 burst 中，±31 Hz 兩格合計超過 OFF 全場最大值 −44.1 dBc 的只有 12 個，最高 −27.1 dBc），中位數把它們當離群值，只剩 +1.4 dB。只要跨 burst 取中位數，不論漂移模型為何，都會壓掉走過去這類短暫事件。
- **逐 slot 相位扣除：**
  - 單獨使用時讓 ±31 Hz 降約 7 dB。
  - 同 tap 的目標在乘性模型下等於直達路徑的相位與振幅調變，扣相位就拿掉正交那一半。
  - 注入測試裡，回波 −6.2 dB 並在 −f 出現 −6.2 dB 的鏡像；實測降幅略大於 6 dB。
- **Hann：** 單獨使用時降約 3 dB。走動 Doppler 低於一個 bin，Hann 的主瓣把它推向 0 Hz，而 0 Hz 會被扣平均拿掉。
- **三者疊加：** 合起來就完全消失。
- **改扣振幅：**
  - 逐 slot 只扣振幅時，扣的是同 tap 目標的同相那一半，正交那一半會保留。
  - 同時也扣掉約 0.05 dB rms 的逐 slot 振幅抖動，這是 0 Hz 附近底噪的主因，第一輪已確認。
  - 結果 ±31 Hz 兩格合計的 OFF 底噪從 −51.0 降到 −63.5 dBc，走動訊號保留，WALK−OFF 達 +22 dB。
  - 對照組的區間較寬：OFF_b−OFF 為 +0.6（−3.3，+5.4），前後半為 +4.5（−1.6，+9.1）。
- **gain_slot：** 逐 slot 扣複數增益的 gain_slot 也保留了走動（+10.5／+8.4）。可能是因為走動回波的 sub-bin 延遲與直達路徑不同，投影只消掉與直達 profile 同形的部分。
- **建議（只列出）：** 對同 bin、短暫的目標，用「逐 slot 只扣振幅、跨 burst 平均」較合適。

## 3. 風扇遮擋（±155～186 Hz）

輸入：FAN_OFF（fan_off_w64_r2，77 個 burst）、FAN_ON（fan_g4_w64，60）、BOOK（fan_g4_book_w64，63）、METAL（fan_g4_shield_w64_r2 的 burst 1–71，共 35 個），另加走動前後的兩場 OFF 作跨場對照。收據：[fan_block/ANALYSIS.json](fan_block/ANALYSIS.json) · [圖](fan_block/nonzero_doppler_rd2.png)。未截取版：[fan_block_uncut/ANALYSIS.json](fan_block_uncut/ANALYSIS.json)，METAL_all 用全部 48 個 burst。

### amp_slot（逐 slot 只扣振幅、Hann、中位數），直達 tap

| 比較 | −186 Hz | −155 Hz | +155 Hz | +186 Hz | 四格合計 |
|---|---|---|---|---|---|
| FAN_OFF 前半 → 後半（對照） | −0.5 (−3.9, +5.0) | −1.8 (−4.0, +1.3) | −0.4 (−3.3, +2.8) | +1.0 (−2.9, +5.8) | −0.6 (−2.6, +2.6) |
| OFF_direct → OFF_direct_b（跨場對照） | +1.3 (−0.9, +3.5) | +0.7 (−2.2, +2.4) | +0.2 (−1.6, +2.0) | +0.4 (−1.2, +2.8) | +0.5 (−0.9, +2.0) |
| FAN_OFF → OFF_direct（跨場景對照） | +0.5 (−2.9, +3.1) | −0.6 (−1.9, +2.1) | +0.4 (−1.2, +3.1) | +1.4 (−0.9, +3.7) | +0.4 (−1.1, +2.4) |
| **FAN_OFF → FAN_ON** | +8.9 (+6.1, +11.1) | +9.1 (+7.7, +11.0) | +8.2 (+6.5, +10.5) | +8.5 (+6.5, +11.0) | **+8.6 (+7.3, +10.3)** |
| **FAN_OFF → BOOK** | +9.8 (+6.9, +12.0) | +9.8 (+8.6, +11.9) | +9.0 (+7.6, +11.2) | +9.1 (+7.1, +11.5) | **+9.4 (+8.1, +11.0)** |
| **FAN_OFF → METAL** | +1.9 (−1.5, +4.1) | +1.4 (−3.1, +3.7) | +0.9 (−1.4, +3.4) | +1.9 (−0.9, +4.7) | **+1.5 (−0.7, +3.1)** |
| FAN_ON → BOOK | +0.9 (−1.0, +2.3) | +0.8 (−0.5, +1.8) | +0.8 (−0.4, +2.5) | +0.6 (−0.8, +1.8) | +0.8 (−0.2, +1.8) |
| FAN_ON → METAL | −7.0 (−9.5, −5.1) | −7.6 (−12.4, −6.3) | −7.2 (−9.3, −5.5) | −6.5 (−8.6, −4.7) | −7.2 (−9.1, −6.1) |
| FAN_OFF → METAL_all（未截取，48 個） | +1.5 (−1.6, +3.7) | +0.6 (−3.3, +3.2) | +0.9 (−1.7, +3.2) | +2.0 (−0.8, +4.7) | +1.2 (−0.9, +2.9) |

### 原方法（矩形窗、平均），直達 tap

| 比較 | −186 Hz | −155 Hz | +155 Hz | +186 Hz | 四格合計 |
|---|---|---|---|---|---|
| FAN_OFF 前半 → 後半（對照） | +1.4 (−0.3, +3.2) | +2.3 (−0.1, +4.7) | +1.7 (−0.7, +3.9) | +1.1 (−0.7, +3.0) | +1.6 (+0.1, +3.1) |
| OFF_direct → OFF_direct_b（對照） | +0.7 (−0.9, +2.2) | −0.7 (−2.3, +0.8) | −0.3 (−2.1, +1.3) | +0.1 (−1.4, +1.6) | −0.2 (−1.5, +1.0) |
| FAN_OFF → FAN_ON | +3.1 (+1.7, +4.3) | +4.8 (+3.1, +6.4) | +4.5 (+2.9, +6.1) | +2.2 (+0.8, +3.7) | +3.8 (+2.7, +4.9) |
| FAN_OFF → BOOK | +0.9 (−0.6, +2.4) | +3.8 (+2.3, +5.4) | +0.7 (−1.0, +2.2) | −0.4 (−1.9, +1.1) | +1.6 (+0.3, +2.8) |
| FAN_OFF → METAL | +0.1 (−1.3, +1.4) | +0.7 (−1.4, +2.8) | +1.4 (−0.5, +3.2) | −0.5 (−1.9, +1.0) | +0.5 (−0.9, +1.9) |
| FAN_ON → BOOK | −2.2 (−3.7, −0.8) | −1.0 (−2.4, +0.6) | −3.8 (−5.4, −2.2) | −2.6 (−4.2, −1.1) | −2.2 (−3.4, −1.0) |
| FAN_ON → METAL | −3.0 (−4.4, −1.6) | −4.0 (−6.0, −2.1) | −3.1 (−5.0, −1.4) | −2.7 (−4.2, −1.2) | −3.3 (−4.6, −1.9) |

amp_mean 的結果與 amp_slot 一致：ON +6.5、BOOK +7.2、METAL +0.5 dB，ON→METAL −5.9 dB。new 的前後半對照本身就有 +4.0 dB（+0.7，+6.8），不適合拿來判讀。完整數字在 ANALYSIS.json 的 `comparisons[].cells`。

### 解讀（初步證據）

- **頻率：**
  - amp_slot 下，FAN_ON 在 +155 Hz 為 −64.6 dBc、+186 Hz 為 −66.8 dBc，FAN_OFF 分別是 −72.8 與 −75.3 dBc，峰值約在 155～170 Hz。
  - 310～341 Hz 有約 +3.5 dB 的弱成分，疑似二次諧波，未檢定。
  - 第一輪 64 窗（10 cm）看到的 ±155～186 Hz 與這次相同。第一輪 16 窗的 ±124／±248 Hz，也符合一條約 160 Hz 的譜線分散在 124 Hz 的粗 bin 上。
- **乘性、在直達 tap：** 四格的全 range 合計在各比較間只變 −0.1～+0.1 dB（amp_slot）。加性的 RF 干擾或風扇馬達 EMI 會出現在所有 range bin，像 837.6 Hz 的 spur 那樣（每場全 range 突出 9.4～10.3 dB、無鏡像，與風扇無關）。所以這條線是直達 tap 上的調變。
- **路徑：**
  - 書擋住氣流後，正交成分沒有變小（FAN_ON→BOOK +0.8 dB，區間含 0）；換成金屬鍋就降回 OFF 水準。這支持調變經由 RF 路徑、來自風扇，例如扇葉回波或扇葉造成的散射調變，而不是氣流吹動天線或線材。
  - 風扇放在與 RX 不同的支撐面，鍋子也沒有改變這條機械傳遞路徑，所以經支撐面傳來的振動也不太像。
- **書場的保留：**
  - 原方法與 new 下，BOOK 比 ON 低 2～3 dB，區間不含 0。BOOK 的直達 tap 靜態功率也低了 1.7 dB（中位數 −18.3 dB，ON 為 −16.6 dB），逐 slot 振幅抖動也較小（0.044，ON 為 0.063 dB rms）。
  - 書不是完全 RF 透明，也改變了含同相成分的那部分。「擋氣流不影響」只對 amp_slot 保留的正交成分成立。
- **待驗證：**
  1. 量風扇轉速（頻閃、手機慢動作或光學轉速計），確認 BPF = 5×RPM/60。若 BPF 約 155～170 Hz，對應約 1,860～2,040 RPM。
  2. 換檔位，看譜線是否隨轉速移動。
  3. 每種條件重複多場，並打亂順序；目前每種條件只有一場，依時間先後排列。
  4. 加「風扇關、鍋子在」的對照，排除鍋子本身改變了環境。
  5. 鍋子是否碰到風扇，以及它對同相成分的影響，都沒有記錄。

### shield_r2 的截取依據

依據有四項：

- **事件紀錄：** GEOMETRY_NOTE 21:39 記載「鍋子貼近風扇時正常收資料 >60 s；後段操作者將鍋子移近 RX 後 FAULT」。
- **變點：** fan_block_uncut 中，METAL_all 的 `static_tap_changepoint` 對 48 個完整 burst 的 10log10 S_b 依序做最小平方單一變點擬合。變點在 burst 72：−16.99 → −15.53 dB（+1.46 dB），置換檢定 p = 0.002（2000 次）。
- **其他場次穩定：** 本次 session 其他 9 場用同一個檢定，p 全部 ≥ 0.08。
- **能量異常：** `per_burst` 顯示 burst 72 的全 range 非零 Doppler 能量 −35.2 dB 是全場最高，第二高 −37.8 dB，中位數 −40.9 dB。

因此只用 burst 1–71（35 個完整 burst），對應開始後 50.6～118.9 s，約為首個 burst 起 68 s，與紀錄的「>60 s」相符。截取前後結論相同：FAN_OFF→METAL 為 +1.5 與 +1.2 dB，FAN_ON→METAL 為 −7.2 與 −7.5 dB。切點依據原文記錄在 fan_block 的 `burst_range_reason` 與 `runs[METAL].selection`。

## 4. 系統發現（改進項，本次不實作）

1. **感測同步依賴直達路徑。** RX 端的 window 是在偵測到同步後才產生；直達路徑太弱或被擾動時，該 burst 就收不到窗。
   - 遠端：延長線 1.56 m 與 0.5 m 時都是 TX 1 次、收 0 窗，約 1.6 s 就 FAULT。
   - 有東西靠近 RX 時：
     - 人走得過近：walk_w64_direct 在第 47 個 burst FAULT；
     - 鍋子太靠近：shield_w64 立即 FAULT；
     - 鍋子被移近：shield_w64_r2 在第 90 個 burst FAULT。
   - 即使正常場次也有 36–48% 的 burst 缺 1–3 窗，conducted 則全數完整，表示 OTA 下的同步餘裕本來就偏低。
   - 延長線已確認是標準 SMA 且可導通（更正），所以兩次遠距失敗歸因於直達路徑減弱、PSS 同步失敗。TX–RX 從 13 cm 拉到 0.5 m，自由空間損耗約多 12 dB（20·log10(50/13) ≈ 11.7 dB），同步就失敗，表示 13 cm 配置下的同步餘裕小於約 12 dB；延長線本身的插入損耗（約 2 m，4.9 GHz）也算在這段差距內，沒有分開量測。直接接板 13 cm 收資料正常（diag_direct_w64）。
2. **一個空 burst 即整場 FAULT，在 OTA 下過嚴。**
   - 規則位置：[window_census.inc:24](../demo_prep_003/native_ota/window_census.inc) 的 `require(!stamp_list.empty(),"NO_IQ_OR_WINDOWS")` 丟出例外，native 結束；Host 的 `demo_prep_002/demo.py` `wait_for`（第 95 行）把 native 的 `first_error` 改丟成 RuntimeError，整場判為 FAULT。
   - 改進方向（只列出）：OTA 模式下把空 burst 記為 degraded 並跳過，連續 K 個空 burst 或空 burst 比例超過上限才停止。conducted 模式保留原規則。
3. ~~SMA 延長線疑似不導通~~：已更正。延長線是標準 SMA，可正常導通；遠距失敗屬第 1 項（同步依賴直達路徑）。量導通／確認 RP-SMA 的待辦已刪除。
4. **OTA 授權題的「約 13 cm」寫死在程式裡。**
   - 位置：`scripts/p3-session:80` 的 `ota_wiring_same_boot` 提示固定是「目前雙 VERT2450 約 13 cm、外接衰減 0 dB、無放大器」。這次前兩場實際是 1.56 m 與 0.5 m，與作答內容不符；實際幾何以 GEOMETRY_NOTE 為準。
   - 改進方向（只列出）：距離、衰減、放大器改成參數，並寫入授權收據。

## 5. ota-fan-rd2 V2 變更

腳本 SHA-256 見各 ANALYSIS.json 的 `script`。輸出 schema 改為 `OTA_FAN_RD2_V2`。

- **`--allow-fault`：**
  - 原載入器（ota-fan-rd 的 `analyze`）從來不檢查場次的終止狀態，只接受完整 burst。lab 中的 fan_block_rd2 就是這樣直接讀進了 shield_r2 的 48 個 burst，包含鍋子移動後的 13 個。
  - V2 預設拒收 `status == FAULT` 的場次，加這個選項才讀取，而且仍然只用完整 burst。每場記錄 `receipt_status`、`end_reason`、`bursts_seen`、`loader_skipped`（依原因計數）。
- **`--burst-range LABEL=FIRST-LAST`** 與 **`--burst-range-reason`：** 依 burst 序號截取，兩者必須一起給。原方法的自檢在截取前跑。截取結果記在 `selection`，包含保留數與被丟棄的 burst。
- **`--cells HZ…`：** 對 ±HZ 最近的 Doppler 格做逐格與合計比較，有直達 tap 與全 range 兩種口徑，bootstrap 與 band 比較相同。**`--pairs A:B`** 可加任意比較組。
- **診斷方法：** 新增 rect_median、hann_mean、phase_mean、phase_hann_mean、amp_mean，每種只改原方法的一個步驟。
- **逐 burst 記錄：** 新增 `per_burst`（tap、S_b、tap 與全 range 非零能量），以及 `static_tap_changepoint`（S_b 單一變點與置換檢定）。
- **亂數：** bootstrap 改成每個「比較 × 方法」一條獨立亂數流，seed 為 [20261210, 比較序, 方法序]。
- **回歸：**
  - 以 BOOT01 的 w64 兩場重跑 V2，前六種方法的所有指標與已提交的 V1 結果逐值相同（差值 0），比較的點估計也相同。區間會因亂數流改變而有 bootstrap 等級的差異。
  - lab 中以 V1 產生的 walk_rd2、fan_rd2、fan_block_rd2，與本次 V2 在共同場次上的所有指標及比較點估計逐值相同。

## 限制

- 每種條件只有一場，依時間先後排列（OFF_direct → WALK → OFF_b → FAN_ON → FAN_OFF → BOOK → METAL），漂移與順序效應只能用前後半與兩場 OFF 對照粗估。
- 走動者的路徑、速度與距離只有口頭紀錄；速度是 1 個 bin 的解析度。
- 風扇轉速未量，檔位只用 4 檔。
- 書與鍋子的位置只有文字描述。
- METAL 只有 35 個完整 burst。
- 第一輪的 link budget 是針對塑膠扇葉的遠場 RCS 估計，不能直接套到 15 cm 側面放置的情況。

## 重現（repo 根目錄 HELIX_REALTIME_SISO_ISAC）

```bash
PY=/home/lab609/.venv/bin/python3; R=results/P3PDUA_20261210_BOOT02_; O=results/ota_boot02_rd2_20261210_001
$PY scripts/ota-fan-rd2 ${R}off_w64_direct ${R}walk_w64_direct_r2 ${R}off_w64_direct_b ${R}walk_w64_direct \
  --labels OFF WALK OFF_b WALK_r1 --windows 64 --allow-fault --cells 31 62 --pairs OFF_b:WALK --out $O/walk
$PY scripts/ota-fan-rd2 ${R}fan_off_w64_r2 ${R}fan_g4_w64 ${R}fan_g4_book_w64 ${R}fan_g4_shield_w64_r2 \
  --labels FAN_OFF FAN_ON BOOK METAL_all --windows 64 --allow-fault --cells 155 186 \
  --pairs FAN_ON:BOOK FAN_ON:METAL_all --out $O/fan_block_uncut
$PY scripts/ota-fan-rd2 ${R}fan_off_w64_r2 ${R}fan_g4_w64 ${R}fan_g4_book_w64 ${R}fan_g4_shield_w64_r2 \
  ${R}off_w64_direct ${R}off_w64_direct_b --labels FAN_OFF FAN_ON BOOK METAL OFF_direct OFF_direct_b \
  --windows 64 --allow-fault --burst-range METAL=1-71 --burst-range-reason "<見 fan_block/ANALYSIS.json 的 burst_range_reason>" \
  --cells 155 186 --pairs FAN_ON:BOOK FAN_ON:METAL OFF_direct:OFF_direct_b --out $O/fan_block
```

lab 當場產生的分析（`P3PDUA_20261210_BOOT02_{walk_rd,walk_drift_rd,walk_rd2,fan_rd2,fan_block_rd2}`）原樣保留。其中 walk_rd 與 walk_drift_rd 用的是 ota-fan-rd 的固定 bin 9，受第一輪更正所述的 tap 跳動影響。
