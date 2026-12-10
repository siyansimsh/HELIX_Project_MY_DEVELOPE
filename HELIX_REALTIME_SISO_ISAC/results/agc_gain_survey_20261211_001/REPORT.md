# AGC／接收增益現況調查

2026-12-11。唯讀調查：沒有改 RTL、沒有開 Vivado、沒有連板，也沒有發射 RF。對象是 P3PDUA（BOOT `af817d3b…`）的 RX AGC、RFDC ADC tile 2，以及 XM655 前端。數字由 [scripts/estimate.py](scripts/estimate.py) 從已提交的位準收據重算，輸出在 [ESTIMATE.json](ESTIMATE.json)。所有讀過的來源檔與 SHA-256 列在 [SOURCES.json](SOURCES.json)。

## 0. 結論

| 問題 | 結論 |
|---|---|
| Q1 RTL | 增益是 Vref ÷（lane 0 最近 64 拍的 \|I\|+\|Q\| 平均），以 Q8 表示。上限 `0x7FF`（×7.996，+18.06 dB）寫死在 RTL，Host 不能設定；下限是 0。Vref 是 L1 的**目標值**，不是上限。輸出取乘積的低 16 位，沒有飽和器。I/Q 路徑只有 1 級 pipeline：gain_b1 暫存器經組合乘法直接進輸出暫存器。估計器從輸入到商約 30 拍。 |
| Q2 OTA 是否頂到上限 | **幾乎確定是**。conducted 估計所需增益 8.0–8.9 倍，已在上限附近；OTA 所需 39–45 倍，超出上限 13.9–15.0 dB。五項獨立證據方向一致，但沒有直接讀回增益。要直接確認，需要在開窗時鎖存未夾值的商 `agc_out`（24 bit）。不改 PL 也能確認：在 OTA 做 Vref 800→400→200 的階梯測試，若位準不變就代表頂到上限。 |
| Q3a 調高 Vref | **0 dB**。增益已在上限時輸出只跟著輸入走，Vref 不起作用。 |
| Q3b DSA | **0 dB**。12/03 實讀 raw `0x1B`，等於 0 dB 衰減，已是最小值。app 與 Host 都不呼叫 SetDSA，0x1B 是 RFDC reset 預設值。 |
| Q3c XM655 | **沒有可調增益**。4–5 GHz（HFB）路徑只有被動 balun BD3150N50100AHF，插損約 0.7 dB。要加類比增益只能外接 LNA，屬硬體變更，需另行授權。 |
| 新發現：QMC 數位增益 | 板上 app 已有 `setQMCsettings` 指令（ELF 內有 1 個呼叫點），Host 目前沒有使用。RFDC QMC 增益可設 0 到不足 2 倍，最多 +6.02 dB。AGC 頂在上限時，這 6 dB 會 1:1 傳到 PSS 入口：13 cm 的餘裕由 2.0–4.1 dB 提高到 8.0–10.1 dB。不必改 BOOT、PL 或韌體，只要改 Host。 |
| Q4 PL 最小改法 | 增益改為 16 bit 無號 Q8（上限 ×256）；新增 MAX_GAIN 暫存器（slv_reg1，寫 0 時等同現行 `0x7FF`）；輸出加 16 bit 飽和；DSP 內部加 3 級暫存器，延遲 +3 拍。建議同時把 `agc_out` 鎖存到 slv_reg2 供讀回。預估 DSP +0、LUT +80–150、FF +150–250。AGC 本身的時序應很寬裕，但全板基線 WNS 只有 +0.004 ns（最差路徑在 ILA），重繞後能否收斂要實跑才知道。 |
| Q5 順序 | ① 每個 session 讀回 DSA，確認 raw 0x1B（守門用，不增加增益）→ ② OTA Vref 階梯測試，實測是否頂到上限 → ③ QMC ×2（只改 Host，+6 dB）→ ④ 外接 LNA（硬體授權）→ ⑤ PL：MAX_GAIN、飽和與讀回。 |

## 1. RTL 現況（Q1）

來源：P3PDUA 頂層 [automatic_gain_control_v1_0.v](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v)（`3cdb053e…`）；估計器 [agc.v](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7a09/src/agc.v) 與 AXI 模組 [agc_S00_AXI.v](../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7a09/src/agc_S00_AXI.v)，P3PDUA 沿用未改；除法器設定取自 div_gen_0.xci（路徑見 SOURCES.json）。

### 1.1 資料流與位寬

AGC 位在 RFDC ADC tile 2 輸出之後，在兩級降採樣（HBF）與 PSS 之前。它在 245.76 MHz 下每拍處理 2 個 lane（491.52 MS/s 複數）。

| 級 | 內容 | 位寬／格式 | 行號 |
|---|---|---|---|
| 量測 | 只取 lane 0 的 \|I\|+\|Q\| | 16 bit 無號；\|I\|+\|Q\|>65535 時會回繞 | agc.v:37–57 |
| 平均 | 64 拍滑動和（移位暫存器加 comb），acc 小於 0 時歸零，再右移 6 位 | acc 為 24 bit signed；divisor 17 bit | agc.v:59–100 |
| 除法 | Vref ÷ L1；div_gen Radix-2、無號、延遲 25 拍、8 位小數、不偵測除零 | 商 24 bit = {0, 整數 15 bit, 小數 8 bit}，最大 32767.996 | agc.v:106–118 |
| 夾值與鎖存 | 偵測到 slot 時 `gain_b0 = min(q, 0x7FF)`；slot 結束時 `gain_b1 = gain_b0` | signed 12 bit Q8，範圍 0 到 +7.996 | :68、:132–141 |
| lock | 第一個 `slot_detected` 之後一直為 1，直到 reset。未 lock 時兩級每拍都更新 | 1 bit | :145–154 |
| 乘法 | `data × gain_b1`，四個分量，組合邏輯 | 16×12 → 28 bit，右移 8 位後取 [15:0]，**沒有飽和** | :157–166、:179–183 |
| 輸出 | `control[31]=1` 用乘積，`=0` 直通（等於 ×1） | 16 bit；經 1 級暫存器 | :168–191 |

- **增益格式**：Q8。`0x100` 是 ×1，`0x7FF` 是 ×7.996（+18.06 dB）。
- **上下限**：上限 `0x7FF` 是常數（:136–137），不能設定。下限是 0：L1 大於 256×Vref 時商為 0，輸出全為 0；在 Vref 800 時達不到，但 Vref 低於約 128 且輸入接近滿幅時可能發生。除數為 0（全零輸入）時商未定義，P3PDUA 會把它夾成 `0x7FF`。
- **Vref**：`control[14:0]`，範圍 0–32767。它是 L1（\|I\|+\|Q\|）平均的**目標值**，不是上限：增益在範圍內時，輸出 L1 會等於 Vref（對應複數 RMS 約 708 codes），超過上限時則比 Vref 低。增益依開窗那一刻 64 拍（約 260 ns）的快照計算，之後整個 slot 固定不變，所以 slot 內其他時段的輸出 L1 可以高於 Vref。
- **AXI**：4 個暫存器中只有 slv_reg0（`control`）有接線（agc_S00_AXI.v:401）。slv_reg1–3 可讀寫，但沒有接到邏輯；讀回只是寫入的值（:373–377），沒有任何狀態可讀。reset 值是 0（直通、Vref 0）；每個 session 由 native 寫入 `0x80000320`。

### 1.2 對照 P3PDUA 的極性修正

| 商 q（Q8） | P3PD（修正前） | P3PDUA |
|---|---|---|
| 0–2047 | q（正） | q（正） |
| 2048–2303（整數部分等於 8） | 取 `agc_out[11:0]` → q−4096，即 −8.0 到 −7.004（**反相**） | 2047（+7.996） |
| ≥ 2304（整數部分大於 8） | `8<<<8` 落在 12 bit 是 `0x800` → −8.0（**反相**） | 2047（+7.996） |

修正只有 2 行（[AGC.diff](../p3pduA_agc_fix_001/AGC.diff)）。q 低於 2048 時兩版完全相同。乘積取低 16 位的回繞問題在兩版都還在。

### 1.3 增益更新到乘法之間的 pipeline

- **估計器**：abs → abs_sum → filter_out → acc → divisor_in 共 5 拍，加上除法 25 拍，取樣到商約 30 拍（PSS 模型用 30 拍對齊，並已和 vendor divider 逐拍核對）。
- **增益生效**：開窗瞬間由 `gain_b0` 抓商；這個 packet 送出 TLAST 時（`slot_finished`）傳到 `gain_b1`，之後的樣點才乘新增益。觸發來自下游，所以從 AGC 輸入的角度看，增益切換點落在下一個 slot 的中段。12/03 P3PD 看到的「窗內反相」正是這個機制。在 OTA 下增益固定在上限，這一點不影響。
- **乘法**：`gain_b1` 與輸入直接做組合乘法、右移、截位，進 1 級輸出暫存器，**0 級中間 pipeline**。I/Q 路徑延遲 1 拍。
- **資源**：AGC 用 674 LUT、1,631 FF、4 個 DSP48E2（四個乘法），沒有 BRAM（[agc_util.rpt](../p3pduA_agc_fix_001/agc_util.rpt)）。

## 2. OTA 下 AGC 是否頂到上限（Q2）

位準為 frame101 有效 RE 的平均 grid 功率（AGC、降採樣、FFT 之後），來自 [LEVELS_AND_GAPS.json](../ota_next_20261210_001/LEVELS_AND_GAPS.json)。Vref 800 的理論 L1 對應複數 RMS 約 708 codes；PSS 的低側失效在 90–100 codes 之間，依據是 [PSS 模型 §1–2](../p3pd_snr_pss_model_001/REPORT.md)。

| 證據 | 數字 | 判讀 |
|---|---|---|
| E1：12/03 同一開機的 Vref A/B（P3PD） | 800 對 512 實測差 2.33–3.41 dB，理論 3.88 dB，短少 0.47–1.55 dB | Vref 800 時增益已受限，輸出達不到目標。P3PD 在商 ≥ 2048 時的增益絕對值是 7.0–8.0，同樣會壓低輸出 |
| E2：12/10 P3PDUA conducted（BOOT01／02 S4） | 58.30／58.43 dB；用 Vref 512 外推、增益未受限時的 Vref 800 應為 58.38–59.25 dB | 短少 −0.04 到 +0.95 dB，所需增益 7.996–8.92 倍：**conducted 本身就在上限附近** |
| E3：12/03 A1 的反相窗（P3PD，conducted） | 6 窗反相（[p3pd_boot_variation_001](../p3pd_boot_variation_001/REPORT.md)） | P3PD 只有在 q ≥ 2048（所需增益 ≥ 8）時才會反相，直接證明 conducted 有時越過 8 倍 |
| E4：12/03 BOOT01 與 BOOT02（同一卡、同 10 dB） | BOOT01 的平滑 CFR 功率低 15.39 dB，AGC 沒有補回（同一報告） | 若增益還有空間，AGC 應會把位準拉回 Vref；沒有拉回，代表增益已到上限 |
| E5：OTA 對同一開機的 conducted | 訊號低 13.8–14.2 dB；比 E2 的外推值低 13.9–15.0 dB。in-band 雜訊底 OTA 為 31.0–31.5 dB，conducted 為 31.6–33.8 dB | 訊號跟著輸入 1:1 下降，而雜訊底不變，代表兩者乘的是同一個增益，也就是上限 |

**推估**：conducted 所需增益 8.0–8.9 倍；OTA 所需 39–45 倍，超出上限 13.9–15.0 dB。PSS 入口約 126–144 codes，餘裕 2.0–4.1 dB。這與前一份報告的 141 codes、3–4 dB 相符，本次改用兩種參考位準取範圍。BOOK 約 100–111 codes，餘裕 0.0–1.8 dB；0.5 m 約 33–37 codes，已低於失效線 7.6–9.7 dB。

**限制**：E1／E3／E4 是 12/03 的 P3PD，E2／E5 是 12/10 的 P3PDUA，兩天的開機、映像和接線都不同；12/03 BOOT01 與 BOOT02 本身就差了 15 dB。在這種變異下，「conducted 正好在上限附近」只能算是當天的狀態。OTA 的結論則較穩：就算 conducted 時增益還有 1 dB 空間，OTA 仍超出上限 13 dB 以上。

**要直接判定，需要可讀回的訊號**：

1. **`agc_out`（未夾值的 24 bit 商），在 `slot_detected` 時鎖存**。這是唯一能看出「超出上限多少」的量。`gain_b1` 在頂到上限時永遠讀到 `0x7FF`，只能確認有頂到，量不出差距。
2. 另加 `lock`、夾值累計次數，以及 `divisor_in`（L1）。
3. 現有兩個 ILA 都在 OFDM demod 前後（[INPUT_PROBES.tsv](../p3pduA_agc_fix_001/INPUT_PROBES.tsv)、`frequency_ila.tcl`），看不到 AGC 內部。
4. **不改 PL 的替代方案**：在 OTA 以 Vref 800 → 400 → 200 各跑一次 N=16 或 64，看 grid 位準。輸出 L1 = min(Vref, 7.996×L1_in)，轉折點約在 Vref = 800×7.996／所需增益 ≈ 142–161。若推論正確，這三輪位準應相同（±0.3 dB），開窗率也不變；若 400 時位準降了約 6 dB，就推翻推論。Vref 經由 `p3-session-ab --agc-word` 已能設定並雙讀（[AGC_AB.md](../../runbooks/p3_p0/AGC_AB.md)），但這份 runbook 目前只寫了 conducted，用在 OTA 需要另外補授權題目。

## 3. 不改 PL 的選項（Q3）

### (a) 調高 Vref：0 dB

在上限時輸出 = 7.996 × 輸入，與 Vref 無關，所以 OTA 下把 Vref 從 800 調到最大 32767 也是 0 dB。conducted 只有在增益還沒頂到時，Vref 才有作用。調低 Vref 只會讓轉折點下移；低於約 150 會開始降低 PSS 入口位準。

### (b) RFDC ADC DSA：0 dB

| 項目 | 結果 |
|---|---|
| IP 設定 | RFDC XCI 沒有 DSA 參數，`ADC_DSA_RTS = false`。tile 2 為 3.93216 GS/s、8 倍降採樣、I/Q 輸出、fine mixer、dither 開 |
| app（`75bc63fc…`） | 有連結 `XRFdc_SetDSA`，但**沒有呼叫點**（[SOURCES.json](SOURCES.json) `_app_call_sites`：SetDSA 0、SetQMCSettings 1、SetDACVOP 0），也沒有 DSA 指令。FSBL 不呼叫 RFDC |
| Host | `lib/radio_control.cpp` 不設 DSA。`p3-session-ab` 可經 writeReg 寫 `0xB00DC244／248／254`（tile 2 DSA 的 stage 與 update）並雙讀 |
| 實讀 | 12/03 兩次讀到 raw 27（`0x1B`）；Gen3 量產版的換算是 27 − raw = **0 dB 衰減**（[DSA_PROVENANCE.json](../p3pd_snr_pss_model_001/DSA_PROVENANCE.json)） |

DSA 已經在最小衰減，沒有空間再增加增益；它只能往上加衰減，範圍 0–27 dB、每階 1 dB。建議每個 session 讀回確認仍是 0x1B，作為守門。

### (c) XM655 前端：沒有可調增益

4.9 GHz 走 HFB（4–5 GHz）路徑，只有被動 balun BD3150N50100AHF，插損約 0.7 dB（[PSS 模型報告「電平與參考面」段](../p3pd_snr_pss_model_001/REPORT.md)，引用 UG1410 的 XM655 附錄）。沒有主動放大器，也沒有任何控制線。要增加類比增益只能在 RX 端外接 LNA：OTA 的位準可一次補足 15–20 dB，但這是硬體變更，依 CLAUDE.md 需要另行授權，而且接 conducted 前一定要拆掉。

### (d) 新增：RFDC QMC 增益，最多 +6.02 dB

| 項目 | 內容 |
|---|---|
| 介面 | 板上 app 有 `setQMCsettings <type> <tile> <block> <enableGain> <gain>` 指令（ELF 字串與 1 個 `bl XRFdc_SetQMCSettings` 呼叫點）。Host 目前沒有送這個指令（12/03 pcap 的指令統計裡沒有它） |
| 範圍 | `GainCorrectionFactor` ∈ [0, 2.0)，14 bit 暫存器；×1.0 = 8192，最大 16383 ≈ ×1.99988，即 **+6.02 dB**。作用在 ADC 數位路徑、AGC 之前 |
| 效果 | AGC 在上限時，PSS 入口 1:1 增加 6 dB。13 cm：126–144 → 251–288 codes，餘裕 8.0–10.1 dB；BOOK：餘裕 6.0–7.9 dB；0.5 m：65–75 codes，**仍然失敗** |
| SNR | 訊號、雜訊、干擾一起放大，SNR 不變。現在的失效是 PSS 相關器的數位截位，不是 SNR 不足，所以有效 |
| conducted | 所需增益降到約 4–4.5 倍，AGC 會自行補回，輸出位準不變；ADC 輸出約 85 codes RMS，放大成 170，離滿幅還很遠 |
| app 的缺陷 | ① `PhaseCorrectionFactor` 沒有初始化（反組譯：stack `sp+48` 沒有寫入），驅動卻仍會檢查它是否在 ±26.5 之內，可能隨機回傳失敗；② `OffsetCorrectionFactor` 寫死為 −5（LSB 級的 DC 偏移）；③ EventSource 寫死為 TILE，再觸發 tile event。只要讀回 QMC gain 與 config 暫存器就能驗證 |
| 需要的改動 | Host（native）在 session 開始時送 `setQMCsettings 0 2 <block> 1 1.9998`，block 與既有的 setNCOfreq 相同，接著讀回；session 結束時送 `... 1 1.0` 或 `0` 還原，再讀回。不改 BOOT、PL 或韌體，符合 P0 範圍。需先在 localhost shim 乾跑 |
| 待驗證 | 板上實際回傳值、暫存器讀回、閒置時的假觸發率（雜訊也放大 2 倍） |

### 另外：TX 端（不在本次 RX 範圍，只列出）

- DAC VOP：`XRFdc_SetDACVOP` 有連結但沒有呼叫點，app 也沒有對應指令；[STAGE1 Q5](../a1_plan_001/STAGE1_QUESTIONS_001.md) 已決定不寫 VOP。
- TX 數位位準：frame101 的峰值為 −4.96 dBFS，數位上約有 4.9 dB 空間，但 TX 升採樣 FIR 會不會溢位尚未驗證。

這兩項同樣會 1:1 提高 PSS 入口位準，但會改變 conducted 的已驗證條件。

## 4. 若需改 PL：最小改法（Q4，不實作）

只改 `automatic_gain_control_v1_0.v` 與 `agc_S00_AXI.v` 的讀取多工器；`agc.v` 與除法器不動，因為商已有 15 bit 整數，足以表示到 32767 倍。

| 改動 | 內容 | 理由 |
|---|---|---|
| 增益位寬 | `gain_b0／b1` 改為 16 bit 無號 Q8，最大 255.996（+48.2 dB）；乘法時補成 17 bit signed `{1'b0, gain}` | OTA 13 cm 需要 39–45 倍，0.5 m 需要 151–173 倍 |
| MAX_GAIN 暫存器 | `slv_reg1[15:0]`；`gain_b0 = (q > max) ? max : q[15:0]`；**寫 0 時等同 `0x07FF`**，所以不寫這個暫存器的 Host 行為與 P3PDUA 逐 bit 相同。AXI 與資料同在 `aclk`，不需要 CDC | 依幾何設定上限：conducted 維持現值，OTA 設 32–64 |
| 輸出飽和 | 右移 8 位後的 25 bit 結果夾到 [−32768, 32767]；直通路徑不變 | 高增益下若遇到強輸入（conducted、強干擾）會回繞反相。PSS 模型已顯示回繞路徑在 RMS ≥ 30,444 時失效 |
| 讀回（P-2） | 讀 `slv_reg2` 得 {lock, 夾值旗標, 在 slot_detected 時鎖存的 `agc_out[23:0]`}；讀 `slv_reg3` 得夾值累計次數 | 直接回答 Q2，也能離線除回增益 |
| pipeline | DSP48E2 開 AREG／BREG、MREG、PREG，飽和比較另加 1 級 fabric 暫存器：I/Q 延遲由 1 拍變 4 拍（+3）。直通路徑也延遲 3 拍，切換使能時資料流不會錯位 | 現在是組合乘法直接進暫存器；再把飽和比較放進同一拍，4.069 ns 會很緊 |

**延遲 +3 拍的影響**：HBF、PSS、packet_sync、OFDM 都在 AGC 下游，整條資料流一起延後 12 ns。SSB delay（10392）是下游內部的相對值，不受影響。增益回授仍由 `slot_detected` 與 `slot_finished` 觸發，只是晚 3 拍，相對於 slot 長度可忽略。估計器讀的是 AGC 輸入而非輸出，屬前饋，擴大增益不會影響迴路穩定。

**資源估計**：16×17 仍放得進 DSP48E2 的 27×18，**DSP +0**（維持 4 個；全板 947／4272）。LUT 約 +80–150（4 路飽和、24 bit 比較、讀回多工器）；FF 約 +150–250（4×16 bit 的 pipeline、讀回鎖存、計數器）。全板 LUT 77,237（18.2%）、FF 116,562（13.7%），增量都在 0.2% 以內。

**時序**：AGC 跑在 245.76 MHz（4.069 ns）。基線 P3PDUA 的 WNS +0.004 ns、WHS +0.009 ns，最差 setup 在 `u_ila_ofdm_input` 的 trace memory，最差 hold 在 TX UPS FIR，兩者都不在 AGC（[ROUTE.json](../p3pduA_agc_fix_001/ROUTE.json)）。DSP 全部加暫存器後，AGC 本身的路徑預期有 1 ns 以上的餘量（推估，未實跑）。真正的風險在全板：WNS 只有 4 ps，即使 AGC 只改一小塊，重新 place／route 也可能讓 ILA 路徑轉負。做法是沿用 P3PDUA 的增量流程（[build.tcl](../../src/rtl/p3pdua/build.tcl)，上次重用率 cells 99.98%）；若仍失敗，是否移除診斷用 ILA 要由使用者決定。結果標為 **UNKNOWN**，直到 route 完成。

**附帶風險**：增益上限放寬後，閒置雜訊也會被放大。現在 90 codes 以下的截位等於免費的靜噪，放寬後 PSS 的判斷改由 C 與 T 的比值決定，閒置假觸發率要重新量。B 線曾做過 AGC 暫存器邊界與 PREG 的實驗（例如 `ps_board_024_agc_preg_003`、`ps_board_083_agc_dsp_routed_001`），B 線已凍結，只能作參考，要帶回 P3 線前須逐項評估。

**工作量**：與前一份報告的 P-1 加 P-2 相同，約 2.5–3.5 天（RTL 與 XSim 0.5–1 天、route 與 BOOT 0.5–1 天、conducted 加 OTA 驗收 1 天）。需要 P1 授權與 Vivado。

### 各方案的 PSS 入口位準（ESTIMATE.json `scenarios`）

失效線取 90–100 codes；增益在範圍內時上限為 708 codes（Vref 800）。

| 情境 | 現況 | QMC ×2 | 上限 16 | 上限 32 | 上限 64 | 上限 256 |
|---|---|---|---|---|---|---|
| 13 cm（所需 39–45 倍） | 126–144 codes／2.0–4.1 dB | 251–288／8.0–10.1 | 251–288／8.0–10.1 | 503–577／14.0–16.1 | 708／17.0–17.9 | 708／17.0–17.9 |
| BOOK（所需 51–57 倍） | 100–111／0.0–1.8 | 200–223／6.0–7.9 | 同左 | 399–446／12.0–13.9 | 708／17.0–17.9 | 708 |
| 0.5 m（所需 151–173 倍） | 33–37／**−9.7 到 −7.6** | 65–75／**−3.7 到 −1.6** | 同左 | 131–150／2.3–4.4 | 261–300／8.3–10.5 | 708／17.0–17.9 |

QMC ×2 與 PL 上限的效果可以相乘：例如 QMC ×2 加上限 32，所需增益減半，0.5 m 約 261–300 codes。0.5 m 的每 RE SNR 約 1.3 dB，數位位準補足之後，PSS 偵測與解碼是否成立仍屬 UNKNOWN。

## 5. 建議順序（Q5）

| 順序 | 動作 | 改動層級 | 預期 | 前提 |
|---|---|---|---|---|
| 1 | 每個 session 讀回 DSA（raw 0x1B）與 AGC 控制字 | Host，讀取 | 0 dB；守門 | 現有 writeReg／readReg |
| 2 | OTA Vref 階梯 800 → 400 → 200 | Host，現有 `--agc-word` | 實測是否頂到上限。預期三輪位準相同，轉折點約 150 | RF 授權；OTA 授權題目需補上 |
| 3 | QMC ×1.9998（ADC tile 2），session 結束時還原 1.0 | Host（native 加指令並讀回） | PSS 入口 +6.0 dB；13 cm 餘裕 8–10 dB；0.5 m 仍失敗 | 先 shim 乾跑；上板驗證 app 回傳值與暫存器讀回；conducted 也跑一次確認 AGC 有補回 |
| 4 | RX 外接 LNA（只用於 OTA） | 硬體 | +15–20 dB | 使用者另行授權；conducted 一律不接 |
| 5 | PL：MAX_GAIN 暫存器、16 bit 增益、飽和、`agc_out` 讀回 | PL／BOOT | 上限 64 時 13 cm 到 Vref；0.5 m 8–10 dB 餘裕 | P1 授權、Vivado、時序收斂 |

調高 Vref 與 DSA 都已確認無效（Q3a、Q3b）。第 1、2 項的用途是確認現況，不是增加增益。第一個真正能增加增益又不改 PL 的是第 3 項 QMC。

## 6. 未驗證與限制

- 「OTA 頂到上限」是推論，沒有讀回增益；第 2 節的五項證據跨了兩天、兩個映像。
- QMC 指令在板上能否成功（未初始化的 PhaseCorrectionFactor）、實際 DSP 位寬、閒置假觸發率：都還沒上板。
- PL 改法的時序與資源只是估計，沒有跑 synth、route 或 XSim。
- 0.5 m 補足數位位準之後，SNR 是否仍夠：UNKNOWN。
- 外部窄頻干擾（子載波約 627）與本次增益問題分開；QMC 與 LNA 都會把干擾一起放大。

## 7. 收據

- [ESTIMATE.json](ESTIMATE.json)：A/B 短少量、conducted 與 OTA 所需增益、各方案的 PSS 入口與餘裕；由 [scripts/estimate.py](scripts/estimate.py) 產生。
- [SOURCES.json](SOURCES.json)：讀過的 RTL、XCI、app ELF、Host 原始碼、收據的 SHA-256，以及 app 的 RFDC 呼叫點計數；由 [scripts/sources.py](scripts/sources.py) 產生。
