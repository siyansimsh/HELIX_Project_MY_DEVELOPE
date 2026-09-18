# HELIX 專案方向重設：Conducted Reproducibility 與 RX 可觀測性

> 用途：直接交給 Codex 作為新的專案主規格。  
> 日期：2026-08-06 會議後。  
> 本文件取代先前「P0 → MP4 → sensing」作為近期工作的優先順序，但不刪除既有成果與程式碼。

> **2026-08-31 carrier-policy addendum：** 未來所有新的 HELIX live-RF 實驗固定為 exact **4.900 GHz（4900 MHz）**。本文件內規劃的新 2.4 GHz live regression、2.4 → 4.9 live bridge及 4.95／5.25 GHz fallback 已由 [`HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](HELIX_CARRIER_FREQUENCY_POLICY_20260831.md) 取代；既有結果與歷史敘述保留，conducted reproducibility 與 RX observability 的核心目標不變。

---

## 0. Codex 必須先理解的最高優先原則

這不是一般的待辦事項調整，而是整個研究方法與驗收標準的重設。

1. **目前唯一最高優先工作是：建立可重現、可解釋、可逐層除錯的 Direct-RF conducted baseline。**
2. **在 conducted 尚未 reproducible 之前，停止 OTA、P0／MP4 demo、sensing、Range-Doppler、micro-Doppler 等工作。**
3. 一次成功、歷史上曾成功、best run、59/60、5/5 once，都不能稱為 baseline 或 reproducible。
4. `transient` 只能描述現象，不能當作 root cause。若宣稱 transient，必須指出：
   - 最早在哪個 RX stage 出現；
   - 對應的原始或中間資料證據；
   - 在固定條件下如何被重現；
   - 哪個 controlled contrast 支持該判斷。
5. Codex 不得只顯示最後 BER／CRC／packet count。每次實驗都要保存足夠的中間輸出，讓使用者可人工檢查。
6. 不得為了「讓結果成功」而同時改頻率、衰減、split、MSS、IFG、接線、waveform、priming 或 detector 參數。必須一次只改一個變因。
7. 不得丟棄失敗 run、不得覆寫舊結果、不得自動重跑到成功後只保留成功結果。
8. 未經使用者明確同意，不得修改 FPGA RTL、Vivado design、bitstream、RFSoC ARM／FreeRTOS、BOOT.bin 或 RFDC mixer mode。
9. 在任何 live RF transmission 前，先完成 host-only audit、實驗 manifest、接線與 ADC 安全 preflight，並停下來等待使用者確認。

---

## 1. 專案背景與目前證據狀態

### 1.1 平台

- Hardware：ZCU208 RFSoC + XM655。
- HELIX 已完成 Direct-RF runtime bring-up：single real-RF DAC output 與 single real-RF ADC input 已可運作。
- Host 透過 10GbE UDP control／data／side-info planes 與 RFSoC 溝通。
- 目前主要通信路徑為 Direct-RF conducted loopback。

### 1.2 目前不能再使用的舊結論

以下敘述必須撤回或降級，不能再作為已完成 gate：

- 「2.4 GHz conducted baseline 已 reproducible」：現有結果為 20/20、20/20、19/20，總計 59/60，因此不符合 reproducible 定義。
- 「5.25 GHz conducted baseline 已建立」：曾有一次 G03 5/5、CRC 5/5、BER 0，但後續相同類型 control 回到 0/5，因此只是成功證據，不是可重現 baseline。
- 「下一步是 P0／MP4／sensing」：近期 roadmap 已暫停，必須先通過 conducted reproducibility gate。
- 「host silent byte loss 已排除，所以 RF transient 已定位」：現有 host instrumentation 只能大幅縮小 host truncation／short receive 的可能性，不能單獨證明同步器、detector、gated export 或 RF path 的 root cause。

### 1.3 新的頻段定位

- **2.4 GHz**：保留為既有 reference 與除錯對照，但必須重新通過 strict reproducibility，不得因為 59/60 而稱 baseline。
- **4.9 GHz**：後續高頻段的主要目標頻段。先只做 conducted；OTA 仍凍結。
- **5.25 GHz**：保留全部歷史資料，作為高頻路徑與 detector／synchronization 除錯債的 secondary diagnostic band，不得丟棄，但不再搶先於 4.9 GHz 成為主 baseline。

---

## 2. Reproducible 與 Strict PASS 的操作定義

老師的核心定義是：**固定相同參數、相同 input pattern 與相同實驗條件，重複多次的結果必須相同。**

Codex 執行時，至少必須把下列條件全部凍結並寫入 manifest：

- BOOT image／bitstream identity 與 hash；
- git commit、工作樹狀態與 executable hash；
- RF center frequency、Nyquist zone／NCO／converter mapping；
- XM655 DAC／ADC 實體 port；
- cable、DC block、attenuator 組合與總衰減；
- BW mode／SCS、`n_re`、modulation、LDPC code rate；
- TX split、RX split；
- TX waveform／input pattern SHA-256；
- packet count、inter-packet timing、RX prearm、priming policy；
- MSS、IFG、MTU、socket buffer、CPU governor；
- cold boot／warm run 狀態；
- 所有 command line 與環境變數。

### 2.1 Primary communication run 的 Strict PASS

對 primary profile（原則上 TX7.2x／RX6）而言，一次 run 只有在全部成立時才是 Strict PASS：

1. 預期的 measured packets 全部取得，沒有 timeout、partial receive、duplicate、stale fragment 或額外封包。
2. 每個 packet 的 wire size／payload size 完全符合 contract。
3. 每個 RX6 packet 的 code-block／transport-block CRC 全部通過。
4. 每個 measured packet BER = 0；aggregate BER = 0。
5. socket／NIC counter 沒有新增與本次 run 對應的 drop、overflow、truncation 或 receive error。
6. manifest、raw capture、stdout／stderr、counter snapshot 與分析輸出完整存在。
7. 不得透過事後刪除 first packet 或把 failed packet 改稱 priming 來取得 PASS。

### 2.2 建議的工程驗收層級

此數量是目前的工程化操作標準，不宣稱是老師指定的唯一數字：

- **Diagnostic gate**：同一條件至少 3 個獨立 run × 每 run 20 個 measured packets。
- **Confirmation gate**：選定條件至少 5 個獨立 run × 每 run 20 個 measured packets，且至少包含：
  - 1 次 cold boot 後的 run；
  - 1 次不重開機的 warm repeat；
  - first measured packet 明確列出，不得隱藏。

任何一個 packet 失敗，該條件就不能稱為 reproducible baseline；必須進入 root-cause localization。

---

## 3. Scope 與 Out-of-Scope

### 3.1 本階段 In Scope

- repo／歷史實驗 evidence audit；
- TX／RX function-block diagram；
- software knobs、boot-time／FPGA-fixed parameters、physical variables、environmental variables 分層；
- conducted-only runner 與 reproducibility protocol；
- RX stage observability、plots、metrics 與 raw evidence preservation；
- 2.4 GHz conducted regression；
- 4.9 GHz conducted baseline 與 ADC-side attenuation controlled sweep；
- 5.25 GHz 歷史與必要 secondary diagnostic；
- 每兩週 advisor report package。

### 3.2 本階段 Out of Scope

- OTA、天線測試、無線距離 sweep；
- P0 arbitrary bytes、MP4 framing／reassembly／playback；
- sensing、CFR slow-time collection、EWD、Range-Doppler、micro-Doppler；
- modulation／code-rate 廣泛 campaign；
- 未經核准的 FPGA／ARM／BOOT 修改；
- 未經設計的「try every parameter」式自動窮舉。

既有 MP4／sensing 程式碼與文件不得刪除，只能標記為 `PAUSED_PENDING_CONDUCTED_GATE`。

---

## 4. Codex 的工作方式

1. **Evidence-first**：每個判斷都要連到 raw file、log、plot、metric 或 source code location。
2. **One factor at a time**：比較組之間只能變更 manifest 中明確指定的一個 independent variable。
3. **No hidden retry**：若自動重試，必須把每次 attempt 全部保存並納入結果；不得只顯示最後一次。
4. **No cherry-picking**：best run 只能稱 best run，不能代表 baseline。
5. **No unsupported root cause**：結論只能使用 `supports`、`contradicts`、`undetermined`，直到證據足以定位第一個失真 stage。
6. **SNR* 限制**：SNR* 是 estimator-derived normalized metric，不是 calibrated RF SNR，不能單獨用來判定過載或 link budget。
7. **Priming 透明化**：priming 若存在，必須是明確的實驗因子；必須另外報告 cold-start first packet，不能用 priming 隱藏 startup failure。
8. **安全順序**：ADC-side attenuation sweep 必須由高衰減往低衰減執行；0 dB 只有在輸入功率安全 preflight 通過後才允許。

---

## 5. Work Package A：Repository 與歷史證據 Audit

先不要修改 code，也不要 RF transmission。完成下列項目：

1. 找出目前 active runner、primary executable、config files、analyzers、MATLAB／Python scripts、waveform catalog、historical result directories。
2. 確認目前 Direct-RF BOOT／bitstream、converter tile／block、NCO／Nyquist-zone handling 與 XM655 port mapping 的證據來源。
3. 建立歷史 evidence index，至少包含：
   - 2.4 GHz 20/20、20/20、19/20；
   - 5.25 GHz G03 5/5 與後續 0/5；
   - 4.9 GHz 既有 conducted failure；
   - host transport audit 與 raw-grid／equalization transient evidence。
4. 對每項歷史結果標記：
   - `PASS_ONCE`、`FAIL`、`NON_REPRODUCIBLE`、`DIAGNOSTIC_ONLY`、`CLAIM_REVOKED`；
   - exact source path；
   - 是否有完整 raw capture；
   - 是否能重建 manifest。
5. 產出：
   - `docs/20260806_DIRECTION_PIVOT.md`
   - `docs/HISTORICAL_EVIDENCE_INDEX.md`

Audit 完成後先回報，不得直接進入 live experiment。

---

## 6. Work Package B：Function Block 與參數分層圖

老師指出原本把不同層級的參數放在同一張表，外部讀者無法立即理解。請改成「資料流 block + 每層可調參數」的表達方式。

### 6.1 必須畫出的 TX data path

至少包含：

```text
Application / fixed input pattern
→ Host TX7.2x grid preparation or upper-PHY processing
→ 10GbE UDP data plane / Stream Manager
→ OFDM modulation / filtering
→ RFDC I/Q-to-Real / NCO / DAC
→ XM655 DAC port
→ cable / attenuator / DC block
```

### 6.2 必須畫出的 RX data path

依 HELIX RX 架構，至少包含：

```text
XM655 ADC port
→ RFDC Real-to-I/Q / DDC / ADC-adjacent samples
→ CFO correction
→ optional downsampling / bandwidth path
→ SSB / PSS synchronization and CFO estimation
→ OFDM demodulation
→ DM-RS channel estimation
→ MMSE equalization
→ PTRS / phase tracking
→ QAM demapper / LLR
→ LDPC / rate recovery / CRC
→ RX6 decoded output
→ 10GbE UDP / Host capture
```

### 6.3 參數必須分為至少四層

1. **Host runtime software knobs**：split、BW mode、`n_re`、modulation、code rate、packet sequence、MSS／IFG、trigger timing 等。
2. **Board runtime／control-plane parameters**：NCO、converter selection、RX enable／prearm、stream manager registers 等；必須標明是否真的可 runtime 改。
3. **FPGA／BOOT-time fixed configuration**：sample rate、mixer mode、RFDC datapath、fixed PSS support、quantization、hardwired block behavior 等。
4. **Physical／non-software variables**：frequency path、XM655 port、cable、attenuation、DC block、connector、board power-cycle、conducted／OTA、environmental interference、host load。

每個 parameter row 必須包含：

- parameter name；
- 所屬 block／layer；
- source code／API／register／physical location；
- allowed values；
- current value；
- 是否在本 campaign 固定；
- 對哪個 observable 造成主要影響；
- 修改是否需要 rebuild／reboot／rewire；
- manifest field name。

產出：

- `docs/HELIX_TX_RX_FUNCTION_BLOCK_MAP.md`
- `docs/HELIX_PARAMETER_OWNERSHIP_MATRIX.csv`
- Mermaid 或 Graphviz 圖，能直接轉成下一次簡報使用。

---

## 7. Work Package C：RX Observability Matrix

使用者要求能人工查看每一級輸出，不接受只看到最終 BER。請先 audit 現有 HELIX split 與 side-info 真正能取得哪些資料，不得假裝所有 FPGA internal node 都可直接讀取。

### 7.1 重要限制

- 優先使用 **同一次 RX6 run 可取得的 side-info**。
- RX8／RX7.2x／RX7.3 diagnostic captures 若需要切換 split，必須標明它們是「相同 RF／PHY 條件下的重現 run」，不是同一次封包的 simultaneous taps。
- 若某 stage 沒有 export path，請列為 `OBSERVABILITY_GAP`，提出最小修改方案，但本階段不要自行改 FPGA。

### 7.2 每個 stage 至少要定義

- 可取得的原始檔案或 API；
- expected shape／byte count／dtype；
- plot；
- scalar metrics；
- 正常 signature；
- overload／underdrive／sync failure／gating failure 的預期 signature；
- pass/fail run 的 paired comparison 方法。

### 7.3 最低必要圖與指標

在資料可取得的前提下，至少包含：

1. **RX8／time-domain I/Q**
   - I/Q waveform；magnitude；peak／RMS；crest factor；
   - clipping／near-full-scale ratio；
   - histogram；
   - FFT／PSD；
   - packet or slot time boundary。

2. **SSB／PSS synchronization**
   - PSS correlation trace；dynamic threshold；
   - peak value、peak-to-threshold ratio、peak-to-sidelobe ratio；
   - detected index／sync point；
   - CFO estimate；
   - detector state／valid event timeline（若可取得）。

3. **OFDM demodulated grid（RX7.2x）**
   - subcarrier × symbol power heatmap；
   - per-symbol mean／median power；
   - symbol truncation／gated symbols；
   - SSB、DM-RS、PTRS、PDSCH regions 的 power／correlation。

4. **DM-RS channel estimation**
   - DM-RS correlation；
   - LS estimate 與 interpolated CFR magnitude／phase；
   - noise variance estimate；
   - deep fades／outlier subcarriers。

5. **MMSE equalization／phase tracking**
   - equalized constellation；
   - EVM overall／per-symbol／per-subcarrier；
   - equalized power；
   - CPE／PTRS residual phase by symbol。

6. **Demapper／LLR（若 RX7.3 可取得）**
   - LLR histogram；sign balance；saturation ratio；
   - coded BER against reference（若格式允許）。

7. **LDPC／RX6**
   - CB CRC／TB CRC；iterations／early termination（若可取得）；
   - packet BER；aggregate BER；
   - first differing bit／byte position。

8. **Host transport**
   - expected／actual datagram count and size；
   - receive timestamp；source endpoint；MSG_TRUNC；partial timeout；
   - socket／NIC counters before and after；
   - fragment assembly timeline。

產出：

- `docs/RX_OBSERVABILITY_MATRIX.md`
- `tools/analyze_rx_pipeline.*`
- 一個 host-only fixture test，能在不 TX 的情況下驗證 parser、plot 與 report generation。

---

## 8. Work Package D：Experiment Runner 與 Evidence Package

每次 run 必須產生不可覆寫的獨立目錄，例如：

```text
results/conducted_repro/
  202608xx_HHMMSS_f4900_att20_profileP01_run03/
```

每個 run 最少包含：

```text
manifest.json
command.txt
git_status.txt
git_diff.patch
software_hashes.json
boot_bitstream_identity.txt
hardware_setup.md
stdout.log
stderr.log
uart.log                  # 若當次有保存
network_before.json
network_after.json
raw/
side_info/
analysis/
plots/
summary.json
summary.md
SHA256SUMS
```

### 8.1 Manifest 必填欄位

- run ID、date／time、operator；
- frequency、BW mode、SCS、`n_re`、modulation、rate；
- TX／RX split；
- waveform／input SHA-256；
- expected TX／RX byte counts；
- packet count、priming policy、RX prearm、IFS；
- MSS、IFG、MTU、rmem／wmem；
- DAC／ADC tile／block／XM655 port；
- cable／DC block／attenuator chain；
- total attenuation；
- cold／warm state；
- board and host IP；
- exact executable and commit；
- user-confirmed hardware setup flag。

### 8.2 失敗時的規則

- fail-stop，但保存已取得的全部 raw evidence；
- 不覆寫、不刪除；
- summary 必須寫出「最早可確認異常的 stage」與「仍無法觀測的 gap」；
- 不得只回報 `RX timeout`。

---

## 9. Work Package E：2.4 GHz Conducted Regression

### 9.1 Reference candidate profile

先以現有最熟悉的 profile 作為測試架構與 instrumentation 的 reference candidate：

- 2.4 GHz；
- BW_HIGH／SCS 240 kHz；
- `n_re = 145`；
- QPSK；
- code rate 490/1024；
- TX7.2x／RX6；
- 既有 conducted cable path；
- historical setting 為 20 dB attenuation，但必須由 audit 確認 exact chain；
- exact same canonical waveform／input pattern。

### 9.2 任務

1. 重建 20/20、20/20、19/20 的 exact historical configuration；無法重建的欄位要明確標記。
2. 先做 host-only dry-run／fixture validation。
3. 取得使用者確認後，做 instrumented 3 × 20 diagnostic campaign。
4. 若出現任一失敗 packet：
   - 保存該 run；
   - 與最近的 PASS run 做 stage-by-stage paired comparison；
   - 不得立刻改參數；
   - 先定位第一個 divergence stage。
5. 只有 diagnostic gate 全過後，才做 5 × 20 confirmation gate。

### 9.3 重要要求

- 不能把 59/60 稱為 reproducible。
- 不能用額外 priming 隱藏 first-packet failure；若要研究 priming，另開明確 campaign。
- 不做 OTA。

---

## 10. Work Package F：4.9 GHz Primary Conducted Baseline

4.9 GHz 是之後的主要高頻段，但現階段只做 conducted。

### 10.1 Preflight

Codex 必須先 audit 並回報：

- 4.9 GHz 所需 RFDC／NCO／Nyquist-zone configuration；
- exact XM655 DAC／ADC path；
- cable／DC block requirement；
- 0 dB direct-coupling 的 ADC safety；
- 與 2.4 GHz reference 相比，除了 frequency／physical path 外還有哪些 unavoidable differences。

不得猜 port，不得在資訊不完整時 TX。

### 10.2 Controlled attenuation sweep

目標是區分：

- RX overload／direct coupling／saturation；
- link-budget insufficient／underdrive；
- synchronization／PSS detector state；
- gated RX slot export／first UDP datagram。

固定以下項目不變：

- conducted topology；
- PHY profile；
- TX waveform／input pattern；
- split；
- boot／software；
- cable／ports；
- packet count／timing；
- host network settings。

唯一 independent variable 為 ADC 前總衰減：

```text
30 dB → 20 dB → 10 dB → 0 dB
```

安全規則：

- 由高衰減往低衰減；
- 0 dB 只有在輸入功率／ADC full-scale 安全證據成立時才執行；
- 若出現 clipping、異常功率或硬體風險，立即停止，不進入更低衰減。

每個 attenuation point：

- 先做 3 × 20 diagnostic runs；
- 不得以一次 5/5 作結論；
- 保存所有 stage plots 與 transport logs；
- candidate point 再做 5 × 20 confirmation。

### 10.3 Hypothesis evidence matrix

Codex 最終必須依下列形式判讀，不得只看 packet count：

| Hypothesis | 支持證據的預測 | 反對證據的預測 |
|---|---|---|
| RX overload / saturation | 低衰減時 peak／clipping 高、PSS／EVM 惡化；增加中等衰減後 acquisition 與 decoding 恢復 | raw level 未接近 full-scale，且增加衰減只讓 PSS metric 單調變差 |
| Link budget insufficient | 0 dB 最佳；增加衰減使 raw power、PSS metric、DM-RS correlation 單調下降 | 中等衰減反而恢復同步／CRC |
| Synchronization / detector state | raw energy 足夠但 PSS correlation／threshold／detected index 不穩；衰減無法穩定解決 | PSS 每次穩定，異常首次出現在後級 |
| Gated RX export / timing | PSS／grid／CE 已成立，但 export event／first UDP datagram 缺失或 slot 被截斷 | 異常在 PSS 前已發生 |
| Host transport | board-side export 證據成立，但 datagram／counter／fragment assembly 出錯 | transport 完整，raw grid 或 equalization 已失真 |

報告每個 hypothesis 為：`SUPPORTED`、`CONTRADICTED` 或 `UNDETERMINED`，並附 evidence path。

---

## 11. Work Package G：5.25 GHz Debug Debt

只有在 2.4 instrumentation flow 已驗證、4.9 primary campaign 已有明確進度後，才回到 5.25 GHz。

要求：

1. 重建 G03 的 exact 5/5 configuration 與後續 0/5 control。
2. 對比所有 manifest 差異，找出是否真的是「相同條件」。
3. 使用相同 RX observability 與 attenuation protocol。
4. 5.25 GHz 結果只能標示為 secondary diagnostic，不得取代 4.9 GHz primary baseline。

---

## 12. Root Cause Claim 的最低門檻

Codex 不能因為某一個參數改動後成功，就直接宣稱 root cause。正式 root-cause claim 至少要有：

1. **Controlled contrast**：除了單一變因外，其餘條件相同。
2. **Repeatability**：成功／失敗 pattern 可重複。
3. **Stage localization**：pass 與 fail 最早在哪個 RX block output 分岔。
4. **Mechanism consistency**：觀測現象符合該 hypothesis 的物理／演算法預測。
5. **Counter-evidence check**：列出哪些結果反對該 hypothesis。
6. **No alternative equally plausible explanation**，或明確承認仍有 competing hypotheses。

「調了之後好了」只能稱為 correlation，不等於 causation。

---

## 13. 每兩週 Advisor Report Package

請建立：

- `docs/BIWEEKLY_HELIX_REPORT_TEMPLATE.md`

固定章節：

1. 本期唯一問題定義；
2. 固定條件與唯一變因；
3. function-block 圖與本期觀測點；
4. experiment matrix；
5. PASS／FAIL 原始結果，不只 best run；
6. 第一個 divergence stage；
7. hypothesis evidence table；
8. 已排除／未排除事項；
9. 下一個最小 controlled experiment；
10. 需要老師決策的問題。

每兩週的報告必須可以直接讓老師看到「問題是否縮小」，而不是只看到又多跑了幾組參數。

---

## 14. 最終 Deliverables

至少交付：

1. `docs/20260806_DIRECTION_PIVOT.md`
2. `docs/HISTORICAL_EVIDENCE_INDEX.md`
3. `docs/HELIX_TX_RX_FUNCTION_BLOCK_MAP.md`
4. `docs/HELIX_PARAMETER_OWNERSHIP_MATRIX.csv`
5. `docs/RX_OBSERVABILITY_MATRIX.md`
6. `docs/CONDUCTED_REPRODUCIBILITY_PROTOCOL.md`
7. `docs/BIWEEKLY_HELIX_REPORT_TEMPLATE.md`
8. host-only analyzer／plot fixture tests
9. non-overwriting conducted runner／manifest updates
10. `docs/CONDUCTED_ROOT_CAUSE_REPORT_<date>.md`

所有 code change 必須附：

- modified files；
- reason；
- test command；
- test result；
- 是否改變既有 waveform／protocol semantics；
- rollback method。

---

## 15. Gate 順序

```text
G0  Repository / evidence audit complete
 ↓
G1  Function-block map + parameter ownership complete
 ↓
G2  RX observability + host-only analyzer validation complete
 ↓
G3  2.4 GHz conducted strict reproducibility established
 ↓
G4  4.9 GHz conducted fault boundary localized
 ↓
G5  4.9 GHz conducted strict reproducibility established
 ↓
Advisor review / explicit approval
 ↓
OTA (future, not current scope)
 ↓
P0 / MP4 (future, not current scope)
 ↓
Sensing (future, not current scope)
```

不得跳 gate。

---

## 16. Codex 的第一則回覆格式

收到本規格後，Codex **先不要修改 code、不要跑 live RF**。第一則回覆必須只包含：

1. 用自己的話重述新的 project objective；
2. 列出已被撤回／暫停的舊 claim 與 roadmap；
3. 列出預計先閱讀的 repo paths／documents／historical results；
4. 列出目前已知與未知的 hardware／port／BOOT／profile facts；
5. 提出 G0 audit 的具體步驟與輸出檔名；
6. 指出所有需要使用者確認後才能 TX 的安全事項；
7. 明確寫出：`STOP BEFORE LIVE RF TRANSMISSION`。

只有使用者確認 G0 plan 後，才能開始修改或執行下一階段。
