# HELIX RX6 × MathWorks NR HDL reference implementation 深度技術研究

**日期：** 2026-09-04  
**本機基準：** MATLAB R2025b Update 4；HELIX branch `checkpoint/2026-09-04-helix-state`  
**研究邊界：** 全程離線；未修改 frozen HELIX tracked files、未產生或覆蓋 bitstream/XSA/BOOT/checkpoint、未接觸 ZCU208、未執行 live RF。所有新檔案均位於本研究目錄。  
**判讀規則：** 「已證實」只用於本機檔案、實跑結果或官方原始文件直接支持的敘述；「推論」與「未知」分開標示。

## 1. Executive conclusion

### 1.1 直接答案

1. **MathWorks 確實提供可生成 HDL 的 NR receiver implementation，不只是 MATLAB 演算法參考。** 官方套件同時包含：浮點 MATLAB golden/hardware reference、HDL-optimized fixed-point Simulink implementation models、model references、data dictionary、verification scripts 與 testbench workflow。官方 [NR HDL Reference Applications Overview](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-reference-applications-overview.html) 明確區分三層：MATLAB golden reference、不可直接產生 HDL 的 hardware-friendly MATLAB reference，以及可產生 HDL 的 fixed-point Simulink implementation models。

2. **本機能取得模型，且已實際產生與模擬 VHDL。** R2025b 安裝含 5G Toolbox、Wireless HDL Toolbox、HDL Coder、HDL Verifier、SoC Blockset、Fixed-Point Designer。已成功：

   - 從 `nrhdlSSBDetectionFR1Core` 產生 200 個 VHDL 檔；
   - 從完整 Cell Search subsystem 產生 261 個 VHDL 檔及 vector testbench；Vivado Simulator compile/elaborate 通過，testbench **連續兩次 PASS**；
   - 從完整 MIB Recovery subsystem 產生 433 個 VHDL 檔及 positive-control testbench；compile/elaborate/simulation **PASS**；
   - 從 `nrhdlSSBDetectionFR1Core` 實際產生 200 個 SystemVerilog 檔。

   官方 `makehdl` / `makehdltb` API 目前支援 VHDL、Verilog、SystemVerilog。這次實跑覆蓋 VHDL RTL+TB 與 SystemVerilog RTL；**沒有另外實跑 Verilog，也沒有實跑 SystemVerilog TB**，故不得把後兩項寫成已在此機驗證。詳見第 4 節。

3. **本機未安裝 AMD FPGA and SoC support package。** 這會阻擋 MathWorks board/deployment workflow，卻不阻擋本次 standalone `makehdl`、`makehdltb` 與 xsim。HDL Verifier 對 cosimulation/FIL/SystemVerilog DPI 有用，不是上述普通 RTL/vector-TB 生成的必要條件。

4. **HELIX 與 MathWorks 的關係是「局部直接血緣 + 大量重新實作/自製整合」，證據很強，但不是整個 RX6 的一對一複製。** HELIX `SSB_v3_5G_IP/src` 中 39 個檔案帶有 MATLAB 9.10 / HDL Coder 3.18 signature；其中 36 個 `Source Path` 直接指向 `nrhdlSSBDetectionFR1Core/.../Frequency Correction and DDC/DDC/FR1/Stage 2–4`。這是 R2021a 世代 MathWorks NR HDL code lineage 的直接證據。另一方面，PSS peak/threshold、CP/CFO、packet synchronization、2048-FFT wrapper、PDSCH channel estimation/MMSE/demapper/LDPC 等多數 RX6 block 是 HELIX hand-written RTL、另一個自製 Simulink model 的 HDL Coder output、獨立 MathWorks FFT example output或 AMD/Xilinx IP。

5. **這條路對 reproducibility diagnosis 有高價值，但目前價值是 shadow/differential receiver，不是替換 RX6。** 同一 RX8 capture、同一 scaling、同一 fresh model lifecycle 的兩次 MathWorks fixed-point simulation，其 22 個輸出變數與 diagnostics 全部 bit-exact 相同。這證實「固定輸入條件下的 model determinism」，但 RX8 是 PSS-gated、slot-aligned export，不是 free-running ADC capture，因此不能反推 live RF→ADC→startup→PSS gate 的 end-to-end reproducibility。

6. **目前最值得優先檢驗的 HELIX mechanisms 位於 demapper/LDPC 之前。** 靜態 code evidence 顯示：多個長 history/valid/FSM state 沒有被 soft reset 清除、CFO estimate 可能跨 run 累加、packet RAM 的 I/Q valid/read/write lifecycle 不對稱、同步點以 real sample LSB 傳遞、AXIS wrappers 宣稱 ready 卻不執行 backpressure，以及 32-bit controls 被逐 bit CDC。這些是可重現性風險，不等於已證實 root cause。

### 1.2 決策摘要

| 問題 | 結論 | 證據強度 |
|---|---|---|
| MathWorks 有沒有 HDL-capable model？ | 有；fixed-point Simulink implementation 與 scripts/model references/data dictionary 都在本機。 | 高，官方文件 + 本機檔案 + 實跑 |
| 本機能不能產生 VHDL？ | 能；Cell Search 與 MIB RTL/TB 均生成並在 xsim PASS。 | 很高，artifact + log |
| SystemVerilog 呢？ | generic API 支援；本機 NR FR1 core RTL 已生成成功。 | 高；TB 尚未實跑 |
| HELIX 是否直接使用 MathWorks code？ | DDC Stage 2–4 是直接 generated-code lineage；完整 RX6 不是。 | 高 |
| 作者用哪版 MathWorks？ | 直接 lineage 指向 MATLAB 9.10/HDL Coder 3.18（R2021a），FFT 指向 MATLAB 9.11/HDL Coder 3.19（R2021b）。論文 2024-11-22 access date 只證明當時最新 release 可為 R2024b，不能證明作者使用 R2024b。 | code-header 部分高；整體 author toolchain 未決 |
| 是否可直接替換 RX6？ | 現階段不可合理宣稱；介面、sample rate、FFT size、framing、PSS coverage與 payload chain不同。 | 高 |
| 是否能幫助 reproducibility？ | 能，最佳用途是 immutable-IQ differential replay、reset matrix、block-level trace comparison。 | 高 |

## 2. 研究方法、範圍與證據分級

本研究採四條相互獨立的證據鏈：

1. 官方 MathWorks current/archived documentation 與 release notes；
2. `/usr/local/MATLAB/R2025b` 的實際安裝內容、模型 metadata、data dictionary 與 helper code；
3. 隔離 scratch 中執行 `makehdl`、`makehdltb`、Vivado Simulator 與 deterministic replay；
4. HELIX paper、RTL source headers、block-design Tcl、IP metadata 與 Git history。

信心定義：**高**＝直接原始證據且沒有實質矛盾；**中**＝多個證據一致，但缺少目標版本或完整介面重播；**低/未決**＝合理推論，需新 capture、舊版 MathWorks 或 HELIX RTL simulation 才能確認。

完整逐 claim ledger 見 [`claim-source-ledger.md`](claim-source-ledger.md)，矛盾與缺口見 [`evidence/gap-matrix.md`](evidence/gap-matrix.md)，生成物清單與 hashes 見 [`evidence/artifact-manifest.md`](evidence/artifact-manifest.md)。

### 2.1 Evidence table（核心摘要）

| Claim | Source / URL / repository path | File / model / line or subsystem | Confidence | Interpretation |
|---|---|---|---|---|
| MathWorks fixed-point Simulink models可產HDL | [5G Reference Applications](https://www.mathworks.com/help/wireless-hdl/5g-reference-applications.html) | overview / fixed-point designs | 高 | MATLAB-only reference與HDL model是不同層 |
| Cell Search assets包含top、FR1 detector/DDC refs、dictionary與scripts | [NR HDL Cell Search](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-cell-search.html) | File Structure / SSB Detection subsystem | 高 | 不是只有方程式或圖片 |
| MIB assets再含SSB decoder、polar chain與integrated model | [NR HDL MIB Recovery](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-mib-recovery.html) | File Structure / MIB Recovery Model | 高 | 可生成完整PBCH/MIB shadow DUT |
| 本機具備R2025b models/tools | `logs/matlab_environment_probe.log`; `logs/matlab_model_inspection.log` | 1–118；1–77 | 高 | 本機asset與product inventory已直接確認 |
| FR1、Cell、MIB VHDL與TB確實生成 | `logs/makehdl_fr1_core_vhdl.log`; two `makehdl_makehdltb_*_retry.log` | SUCCESS markers | 高 | 不是由文件推測 |
| Cell TB兩次、MIB TB一次在xsim PASS | `logs/xsim_run_escalated*.log`; `logs/xsim_mib_run_escalated.log` | line 28 | 高 | generated RTL與captured expected vectors一致 |
| HELIX有直接MathWorks NR DDC lineage | `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/Stage_2.vhd` | header / Source Path 1–55 | 高 | 直接generated-code evidence |
| HELIX完整RX6不是MathWorks整體複製 | `fpga/HELIX.tcl`及各IP headers | 1089–1215；PSS/CP/FFT/vendor files | 高 | 架構是hybrid |
| HELIX PSS peak state與多個history未soft-reset | `PSS_TH_COMPARE.vhd`; `PSS_THRESHOLD.vhd`; `CP_correlation_CFO.vhd` | 67–128；38–135；93–252 | 高 | 是determinism mechanism，尚非root cause |
| HELIX packet sync存在I/Q valid不對稱且用real LSB傳trigger | `packet_sync.vhd`; `OFDM_demod_TOP_v3_wrp.vhd` | 115–214；277–317 | 高 | 可直接用simulation assertions驗證 |
| 同一RX8 input的MW replay兩次22/22 outputs bit-exact | `evidence/rx8_mathworks_replay/summary.json`; `evidence/rx8_mathworks_fr1fr2_replay/summary.json` | equality fields | 高 | 證明input-conditioned determinism |
| RX8 capture不是free-running ADC | same summaries | `scope` field | 高 | 不能由此排除gate前RF/ADC/startup差異 |

完整46條claim、精確路徑與限制在獨立ledger，避免主文表格過度膨脹。

## 3. MathWorks reference application 實際提供什麼

### 3.1 官方與本機 assets

[NR HDL Cell Search](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-cell-search.html) 列出的核心組合是：

| 類型 | 本機 R2025b asset | 功能 |
|---|---|---|
| Top simulation model | `nrhdlSSBDetection.slx` | workspace stimulus/response harness；內含 `SSB Detection` DUT subsystem |
| FR1 model reference | `nrhdlSSBDetectionFR1Core.slx` | fixed-point PSS search、CP-CFO、timing、OFDM/SSS |
| FR1 DDC model reference | `nrhdlDDCFR1Core.slx` | coarse CFO NCO、filter/decimate、SSB stream |
| FR1+FR2 variants | `nrhdlSSBDetectionCore.slx`, `nrhdlDDCCore.slx` | 491.52 MS/s/vectorized path |
| Data dictionary | `nrhdlReceiverData.sldd` | 20 個 Design Data entries，包括 control/report/diagnostic buses 與 rates |
| Run scripts | `runNRSSBDetectionModelSearch.m`, `runNRSSBDetectionModelDemod.m` | waveform generation、floating vs fixed verification、plots/metrics |
| MATLAB namespace | `+nrhdlexamples/` | waveform、DDC、PSS/SSS、CP-CFO、OFDM、MIB helper/reference functions |

[NR HDL MIB Recovery](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-mib-recovery.html) 再加入：

| 類型 | 本機 R2025b asset | 功能 |
|---|---|---|
| Integrated model | `nrhdlMIBRecovery.slx` | Cell Search + SSB decoder + PBCH/BCH/MIB |
| SSB decoder harness/core | `nrhdlSSBDecoding.slx`, `nrhdlSSBDecodingCore.slx` | 4-symbol grid buffer、8-way DMRS search、channel estimation/equalization、PBCH |
| Polar chain | `nrhdlPolarDecodingChainCore.slx` | QPSK demod/descramble/rate recovery/polar/CRC |
| Run scripts | `runNRSSBDecodingModel.m`, `runNRMIBRecoveryModel.m` | reference-vector generation與功能驗證 |

本機 data dictionary probe 確認 20 個 objects：`samplecontrol`, `ssbDetectionReportBus`, `polarDecodeChainInBus`, `polarDecodeChainOutBus`, `polarDecodeChainDiagBus`, `ssbDecodingDiagBus`, `MIBBus`, `coreset0OccasionBus`, `coreset0ResourcesBus`, `ldpcDecodeChainDiagBus`, `ssbDetectionParamBus`, `ssbDetectionDiagBus`, `rxOversample`, `gridDemodParamBus`, `rxSamplesPerClock`, `rxClockRate`, `ddrWL`, `ddrSamplesPerClock`, `Ts_proc`, `Ts_procSIB1`。證據：`logs/matlab_model_inspection.log:12-36`。

### 3.2 三層 reference 不應混為一談

| 層 | 目的 | data type / execution | HDL generation |
|---|---|---|---|
| 5G Toolbox golden | 通訊演算法真值與標準功能 | 浮點、較抽象 | 否 |
| `+nrhdlexamples` hardware reference | 模擬硬體資料流、rates、形成 test vectors | 多為向量/矩陣浮點 | 官方明示不支援直接 HDL |
| `.slx` fixed-point implementation | 硬體友善 streaming/control/quantization | fixed-point Simulink/model references | **是** |

所以「MathWorks MATLAB reference 不能產 HDL」本身可以是正確敘述，但不能推導成「MathWorks 沒有可產 HDL 的 NR model」。

## 4. 本機環境與實際 HDL/TB 生成

### 4.1 安裝與 license 判定

`ver` 實際列出 5G Toolbox、Wireless HDL Toolbox、HDL Coder、HDL Verifier、SoC Blockset、Fixed-Point Designer、DSP HDL Toolbox 等，詳見 `logs/matlab_environment_probe.log:1-118`。`makehdl`、`makehdltb`、`hdlset_param`、`hdlcoder.WorkflowConfig` 可解析，見同 log `:134-144`。

需注意 `license('test', featureName)` 對 `5G_Toolbox`、`Wireless_HDL_Toolbox` 回傳 0，也對 `HDL_Coder` 回傳 0；但 `Simulink_HDL_Coder` 回傳 1，而且後續 5G waveform、NR fixed-point simulation、HDL/TB generation 全部成功。因此這些猜測的 feature strings **不是可靠的 license checkout 判據**；功能實跑是更強證據。

`matlab.addons.installedAddons` 與 support-package query 都是空集合，故沒有 AMD FPGA and SoC support package。官方 board example（[5G NR MIB Recovery Using AD9361/AD9364](https://www.mathworks.com/help/soc/ug/5g-nr-mib-recovery-using-analog-devices-ad9361-ad9364.html)）屬另一層部署需求。

### 4.2 實跑結果

| DUT | 實際命令 | 語言/TB | 結果 | 產物 |
|---|---|---|---|---|
| `nrhdlSSBDetectionFR1Core` | `makehdl('nrhdlSSBDetectionFR1Core','TargetLanguage','VHDL','TargetDirectory',targetDir)` | VHDL RTL | 0 errors；成功 | 536 files / 200 VHDL / 14 MiB |
| `nrhdlSSBDetection/SSB Detection` | `makehdl(dut,...)`; `makehdltb(dut,...)` | VHDL RTL + vector TB | generate、xvhdl、xelab成功；xsim兩次 PASS | 658 files / 261 VHDL / 16 MiB |
| `nrhdlMIBRecovery/MIB Recovery` | `makehdl(dut,...)`; `makehdltb(dut,...)` | VHDL RTL + positive-control TB | generate、xvhdl、xelab、xsim PASS | 894 files / 433 VHDL / 29 MiB |
| `nrhdlSSBDetectionFR1Core` | `makehdl(...,'TargetLanguage','SystemVerilog',...)` | SystemVerilog RTL | 0 errors；成功 | 536 files / 200 SV / 14 MiB |

FR1 core-only generation各有1個warning：model開啟Adaptive Pipelining/LUT-to-RAM相關設定，但未指定synthesis tool。這不阻止RTL產生；它同時表示本次不能把codegen成功解讀為已對ZCU208最佳化或已timing-closed。完整Cell/MIB subsystem checks則回報0 errors，詳見logs。

關鍵 logs：

- `logs/makehdl_fr1_core_vhdl.log:2-7,225-227`
- `logs/makehdl_makehdltb_fr1_harness_vhdl_retry.log:14-27,348-355,411`
- `logs/makehdl_makehdltb_mib_harness_vhdl_retry.log:14-25,542-555,631`
- `logs/probe_simulink_systemverilog_retry.log:1-17,221-223`
- `logs/xsim_run_escalated.log:28`, `logs/xsim_run_escalated_repeat2.log:28`, `logs/xsim_mib_run_escalated.log:28`

Cell Search TB 的 4096 zero samples 是 **codegen/TB infrastructure probe**，不是 functional detection test。MIB TB 使用 installed `SimCase 1` positive control、61,440 samples、30 kHz SCS、約 5 kHz CFO；它才是功能性 positive-control TB。

官方 current [`makehdl`](https://www.mathworks.com/help/hdlcoder/ref/makehdl.html) 與 [`makehdltb`](https://www.mathworks.com/help/hdlcoder/ref/makehdltb.html) 都列出 VHDL/Verilog/SystemVerilog；SystemVerilog model generation 是 R2023b 新增，一般 SystemVerilog DPI TB 則是 R2024b 的另一項能力，不應混稱。

### 4.3 生成介面（R2025b，不能回推 R2021a）

Cell Search wrapper `SSB_Detection.vhd:56-85`：

- scalar complex `sfix14_En13` input，`validIn`；
- 32-bit NCO frequency offset；2-bit SCS/mode/NCellID2；21-bit timing；3-bit timeout；`start`/`stopDemod`；
- PSS/SSS reports、32-bit Q8.24-like correlation/threshold、16-bit Q1.15 grid。

其 DDC 轉為 Q1.15，接 `nrhdlSSBDetectionFR1Core`，見 `SSB_Detection.vhd:92-142`。MIB wrapper 再加入 `Lmax`、PBCH/BCH status、SSB index與32-bit payload，見 `MIB_Recovery.vhd:63-99`。

## 5. Release evolution 與 HELIX 作者版本判定

| Release/日期 | 官方或 code evidence | 對比意義 |
|---|---|---|
| R2021a | HELIX direct DDC files標示 MATLAB 9.10 / HDL Coder 3.18；[Wireless HDL release note](https://www.mathworks.com/help/wireless-hdl/release-notes.md)新增 FR2 MIB、cache files、HDL generation | **HELIX SSB DDC lineage 的最強版本證據** |
| R2021b | HELIX FFT標示 MATLAB 9.11 / HDL Coder 3.19；官方新增 SIB1，MATLAB reference 名稱擴充為 Downlink Receiver | FFT與SSB code可能由不同時點/模型取得 |
| R2023a | [官方 release note](https://www.mathworks.com/help/wireless-hdl/release-notes.md)加入 repeat demodulation與timing tracking | current lifecycle/FSM不可回推早期版本 |
| R2023b | [archived Wireless HDL guide](https://www.mathworks.com/help/releases/r2023b/pdf_doc/wireless-hdl/whdl_ug.pdf)已列 FR1Core/Core、DDC、SSB decoder、dictionary；HDL Coder新增SystemVerilog | 至少此時 artifact family已成熟；SV不是R2021能力 |
| R2024b，2024-09-12 | [MathWorks發布公告](https://www.mathworks.com/company/newsroom/mathworks-announces-release-2024b-of-matlab-and-simulink.html)早於論文reference access 2024-11-22 | 只界定「可取得」，不證明作者實用版本 |
| R2025b | 本機實測版本 | 本報告 codegen/replay基準，不等於論文版本 |
| R2026a | 使用者提供的是 product-group overview | 導覽頁不能代替 model-specific/version-specific證據 |

MathWorks 的 [previous releases matrix](https://www.mathworks.com/support/requirements/previous-releases.html) 將 MATLAB 9.10對應R2021a、9.11對應R2021b；HDL Coder user-guide revision history亦將3.18/3.19對應這兩版。HELIX paper 的措辭是 SSB design “based on [24]”，並稱 2048 FFT “designed with the help of HDL-coder”；paper footnote明載目前只支援三個 PSS之一。這與 RTL 的混合來源吻合。Git 對相關 source 只看到 2025-12-23 `Initial import`，因此 repository history 無法復原論文開發期的逐步演進；generated headers 比 Git dates 更有來源辨識力。

**結論：** 不應用 2024-11-22 access date 鎖定 release。最合理的可證實敘述是：HELIX repository 內直接重用的 SSB DDC code 來自 R2021a generation toolchain，而獨立 FFT code來自 R2021b toolchain；作者是否也在較晚 release 開啟/參考模型仍未知。

## 6. HELIX RX6 implementation provenance

### 6.1 RX6 path

`fpga/HELIX.tcl:1089-1111,1162-1215` 建立/連接：

`ADC → AGC → CFO correction → FILTER_DS_x8 → SSB/packet sync → OFDM → channel estimation → MMSE/PTRS → demapper → LDPC → host/packetizer`

前 LDPC streaming path 主要共用 ADC clock；LDPC 另有 `coreClk`。控制與 status 另透過 AXI/control paths。

### 6.2 類型判定

| Block / source | 類型 | 證據與判定 |
|---|---|---|
| `SSB_v3_5G_IP/src/Stage_2..4` 等 | **MathWorks NR model直接 HDL Coder output** | header直接給 `nrhdlSSBDetectionFR1Core/.../DDC/FR1`；MATLAB 9.10/HDL Coder 3.18 |
| `FILTER_DS_x8_v3_1.0/hdl/*` | **自製 Simulink model 的 HDL Coder output** | `Source Path: HBF_64_test_simulink/...`，不是 NR reference model |
| `FFT_HDL_Optimized_Streaming*` | **獨立 MathWorks FFT example 的 generated HDL** | `FFTHDLOptimizedExample_Streaming`；MATLAB 9.11/HDL Coder 3.19 |
| `PSS_DETECTION_TOP`, `PSS_THRESHOLD`, `PSS_TH_COMPARE` | **hand-written/custom RTL** | 無 HDL Coder header；PSS1/2被註解；custom state/threshold |
| `CP_correlation_CFO`, `packet_sync`, OFDM control/wrappers | **hand-written/custom RTL** | custom processes、RAM/trigger/latency conventions |
| FIR, BRAM/FIFO, CORDIC, divider, SD-FEC | **AMD/Xilinx vendor IP** | `.xci` component/version metadata |
| `CE`, `MMSE`, `PTRS`, `demapper` | **custom RTL，混有generated tables/vendor arithmetic** | 實例與source signatures |
| `nrPDSCH`, `txBuildGrid` | **Vitis HLS output，但非 instantiated RX6 receive chain** | Vitis HLS header存在於其他 IP；不可泛化成 RX6 是 HLS-generated |

因此，HELIX「參考 MathWorks」不是模糊的論文引用：DDC 子樹有直接 machine-generated lineage；但也沒有證據支持「整個 RX6 是 MathWorks MIB receiver copy」。

## 7. HELIX RX6 ↔ MathWorks block mapping

| HELIX RX6 | MathWorks R2025b最近對應 | 等價程度 | 關鍵差異 |
|---|---|---:|---|
| AGC | reference範圍之外/board controller | 無 | MathWorks Cell Search假設已適當conditioned input |
| `CFO_correction_TOP` | `nrhdlDDCFR1Core` NCO/coarse CFO | 部分 | HELIX feedback angle累加；MathWorks input是明確32-bit NCO increment |
| `FILTER_DS_x8` | 前端 rate adaptation/DDC | 功能類似 | HELIX custom `HBF_64_test_simulink`；非同一 generated lineage |
| `HBF_DS8` Stage2–4 | `nrhdlSSBDetectionFR1Core/.../DDC/FR1` fragments | **直接 lineage** | HELIX只嵌入子集，外部control/clock/quantization不同 |
| PSS prefilter/correlator | `SSB Search/PSS Detection` | 數學相近 | HELIX只有PSS0；current MW並行三序列並序列化同時結果 |
| `PSS_THRESHOLD`/`PSS_TH_COMPARE` | energy/threshold/5-point peak | 部分 | accumulation、hard floor、reset/valid alignment不同 |
| `CP_correlation_CFO` + CORDIC | `Cyclic Prefix Correlation` + `CP Correlation to Frequency` | 高數學相似；RTL非同源 | 皆為delay256、CP18、4×274；state/reset與units需逐 bit校準 |
| `SSB_TOP_v3` 822-cycle history | PSS/CP Alignment + Report Creation | 功能類似 | HELIX hard-coded taps且註解有未解3 cycles；MW explicit timing references |
| `packet_sync` RAM | `OFDM Data Synchronization` | 功能類似 | HELIX dynamic RAM delay與LSB marker；MW event/timing-ref interface |
| `OFDM_demod_TOP_v3` | SSB OFDM Demodulation | 僅概念相關 | HELIX PDSCH NFFT=2048 SSR2；MW SSB NFFT=256、240×4 grid |
| `CE_5G_NR_v2`/MMSE | SSB decoder channel estimation/equalization | 僅概念相關 | HELIX PDSCH DMRS/kernel/MMSE；MW PBCH DMRS/phase EQ |
| PTRS | 無直接對應 | 無 | MIB chain不含HELIX payload PTRS tracking |
| custom demapper + SD-FEC | QPSK + polar/CRC chain | 非等價 | HELIX PDSCH LDPC；MathWorks MIB PBCH polar |
| packetizer/UDP/host | reference範圍之外 | 無 | transport variability不能由MIB model排除 |

## 8. 實作層比較

| 維度 | MathWorks R2025b generated/reference | HELIX RX6 | Reproducibility 含義 |
|---|---|---|---|
| Reset polarity/style | top port active-high；多數 generated processes為 `PROCESS(clk,reset)`、reset優先；但少數長 history只宣告初始化且沒有reset branch | 多為active-low；多個history、valid、peak window、RAM沒有soft-reset清除 | 同一「reset pulse」不代表同一內部初態；需 reset matrix |
| Reset metadata矛盾 | model probe回報 `HDL_RESET_TYPE=Synchronous`，實際生成多處呈async reset寫法 | source本身混合 reset/init | generated RTL行為應優先；metadata差異列為待釐清，不影響實跑PASS |
| FSM lifecycle | `start`取消現有 operation；回到0後開始；Search/Demod/Repeat/timeout/track有明確status | distributed enables/triggers/soft reset；無單一統一lifecycle contract | host每次run的控制順序可能留下不同state |
| Timing reference | 從第一個valid sample起算，61.44 MS/s modulo 1,228,800；`start`不重啟timebase | hard-coded latency taps、dynamic RAM delay、valid-cycle counters | startup valid bubbles可改變兩邊對「offset 0」的定義 |
| Valid/clock enable | `enb` + `validIn`；state多只在valid時前進；固定速率stream，沒有AXIS ready | wrappers把ready固定1或不使用；有些block只看real-valid，有些write需I&Q valid | 任一stall/IQ-valid skew可能drop/reorder而沒有backpressure補救 |
| Input framing | explicit start/mode/timing/NCellID2/timeout；separate control ports | sync pulse被寫入real sample LSB，另配TLAST/side signals | data bit與framing耦合，會改變sample並依賴lane bit convention |
| Samples/clock | FR1 harness scalar 61.44 MS/s input，core處理7.68/3.84 MS/s | 主RX path 245.76 MHz、2 complex samples/cycle以支援491.52 MS/s | adapter必須定義lane ordering與valid semantics，不能只重採樣 |
| Input fixed point | wrapper Q1.13 14-bit；DDC/core Q1.15 16-bit | filter/PSS多為Q1.15；OFDM input Q3.13、FFT output 27-bit Q13 | normalization、rounding、saturation不同可在threshold前造成分歧 |
| PSS coverage | NCellID2 0/1/2 | 實際只有PSS0；PSS1/2 branches被註解 | 只應先比較NID2=0 vectors |
| PSS energy/threshold | 256-sample temporal mask中取128個交錯samples並×2；-6 dB energy gain；hard floor `128·2^-24`；generated prescale約0.501 amplitude後平方 | custom 256-depth full-rate history；先將I/Q各算術右移1 bit再平方，總energy約乘0.25；hard floor16（不同數值domain） | 兩種寫法都近似把256-sample energy乘0.25，數學高度相似；仍須比較raw integer rounding/saturation |
| PSS peak | 5-sample local peak，current model支援search/resume/reacquire | 5-cycle window；comparator reset port未實際使用 | 邊界一拍/valid bubble可改變winner或觸發時點 |
| CP correlation | Q1.15；delay256、moving sum18、sum current+3×274；current generated 256 history沒有reset branch | 相同數學結構；多個256/274 histories只靠declaration init | 這是高價值bit-level mapping點；兩者都需明確priming |
| CFO conversion | `round(SCS·1000·angle/(2π))`，再以32-bit NCO units輸出/輸入 | CORDIC vectoring；correction angle在每次valid estimate上累加 | `cfo_resetn`若每run未可靠拉低，會跨runcompound |
| Timing offset | PSS peak代表PSS末端，再減 `Lsym-1` 得SSB start；61.44-MS/s units | PSS/SSB trigger經固定delay與packet RAM轉成slot start | 同名timing不等unit/epoch；需事件錨點對齊 |
| Buffering | OFDM data明確落後PSS correlator一symbol；timing-ref補償各path latency | 822-bit history + tap751/739；註解稱額外3 cycles原因不明；packet dual-port RAM | hard-coded latency是startup/implementation敏感點 |
| OFDM | SSB：NFFT256、CP18、4 symbols、0.5-CP FFT window、`fftshift`、`/sqrt(256)`、保留240 bins | payload：NFFT2048、SSR2、custom CP counter/FIFO/fftshift/null removal；independent generated FFT | 不可直接用MIB OFDM替代RX6 payload OFDM；可比較trigger/order contract |
| Latency balancing | time-domain PSS配置的threshold align depth=32、OFDM align depth=512；另有generated `Report Creation`與timing refs；latency隨release/codegen可變 | 822-cycle history、固定tap 751/739及manual pipelines；部分註解標示mismatch/未解3 cycles | release、valid pattern或synthesis integration變更可能破壞硬編碼tap |
| Backpressure | fixed sample-control contract，不假裝是full AXIS | 多個AXIS wrapper忽略downstream ready | 若crossbar/consumer會stall，HELIX可能丟beat或破壞packet boundary |
| CDC | core是單clock + enables；board workflow另處理clocking | 前LDPC大致同ADC clock；LDPC有coreClk；32-bit controls逐bit 2-FF同步 | static-before-run較安全；live update可能產生mixed word |
| Repeated-run cleanup | fresh model simulation可重建state；repeat mode有明確timeout/tracking | soft reset未涵蓋全部state/RAM/history；CFO另有reset | fresh elaboration、soft reset、soft reset+priming結果可能不同 |

### 8.1 特別重要的 reset nuance

不能簡化成「MathWorks 全部 reset、HELIX 全部不 reset」。R2025b generated `Cyclic_Prefix_Correlation.vhd` 的 256-sample delay (`Delay2_reg`) 雖有零初始化，process sensitivity只有clock，沒有reset；反之 energy的 `Synchronous_Enabled_128_Sample_Delay.vhd` 明確清掉128 entries。HELIX也大量使用declaration initialization。這表示 shadow test必須同時測：

- fresh elaboration / FPGA configuration-like initialization；
- only soft reset；
- soft reset後固定valid/invalid priming；
- run A → reset → run A，而不只是啟動兩個全新simulators。

另有一個具體但尚未被runtime trace驗證的HELIX風險：`PSS_TH_COMPARE.vhd` 雖宣告 `rst_n`，所有process都未引用它；`b1_exceed`、`b2_MAX`、`b2_MAX_ind`及process variable `b2_count_var`沒有明確初始化。這不是抽象「可能有state」；它是可直接用R0/R1與simulation assertion驗證的特定state集合。

## 9. 實際 differential replay 結果

### 9.1 MathWorks positive control

installed `SimCase 1` 產生 61,440 samples、30-kHz SSB、注入5-kHz CFO。浮點 MATLAB reference與fixed-point Simulink model各找到4個PSS；timing與frequency estimates一致到預期量化誤差。結果在 `evidence/mathworks_official_vector_selfcheck/summary.json`。這排除了「本機模型根本不能detect」或「replay harness完全失效」。

### 9.2 Immutable RX8 capture

輸入：

`results/rx_observability_20260819/.../raw/Packet_0.bin`  
123,792 bytes；30,948 complex int16 samples；packing=`I0 I1 Q0 Q1`；SHA-256=`81bdfb2cb600f14998091d514a7484c46138e977ee192e4cfc8f9dd990663316`。

兩條 MathWorks paths 各跑兩次 fresh simulation：

| Path | Input adaptation | Detection | Repeat equality |
|---|---|---|---|
| FR1 | HELIX host HBF/8，Q1.15 `/32768`，61.44 MS/s → FR1 harness | 0 report；max corr/threshold 0.153–0.189 | 22/22 output variables、reports、diagnostics bit-exact |
| FR1+FR2 | direct Q1.15 `/32768`，491.52 MS/s → generic harness | 0 report；max ratio 0.104–0.160 | 22/22 output variables、reports、diagnostics bit-exact |

既有 HELIX host-equivalent PSS replay對同一 capture 得 NID2=0、peak/threshold≈3.8615。這個不同出現在PSS/threshold stage，早於OFDM、DMRS、demapper、LDPC；但目前 **不能稱為RTL divergence或bug**，因為：

- RX8 export已經是PSS-gated、slot-aligned，可能缺失前置samples；
- HELIX host analyzer與MathWorks harness的filter transient、coefficient version、exact integer rounding與sample epoch尚未完成逐項contract proof；
- HELIX結果是host floating replay，不是frozen FPGA internal trace。

因此目前最強結論是：**固定輸入+fresh model reset是deterministic；capture-interface適配尚未足以做cross-DUT correctness judgment。**

### 9.3 對故障域的限制

| 觀察 | 可以排除/支持什麼 | 不能排除什麼 |
|---|---|---|
| MathWorks同input兩次bit-exact | simulation model沒有自發隨機性；replay file本身穩定 | live ADC/RF、HELIX lifecycle、host transport |
| official vector兩種reference都detect | 本機toolchain與model功能正常 | RX8 capture適配正確性 |
| RX8已PSS-gated | 可研究gate後slot/OFDM payload | gate前startup、PSS miss、free-running ADC變異 |
| HELIX host與MW在PSS ratio不同 | PSS frontend是首個值得校準的cross-model checkpoint | 尚不能指認HELIX FPGA錯誤 |

## 10. 不擾動 frozen RX6 的最小 differential-replay experiment

### 10.1 目標與不變條件

目標不是替換 RX6，而是回答兩個可分離問題：

1. **Input-conditioned determinism：** 同一 byte-identical IQ + 同一 reset/control schedule，單一 DUT 是否bit-exact重複？
2. **Cross-implementation localization：** HELIX與MathWorks從哪個已對齊的stage開始分歧？

不更動 frozen RTL、不做implementation、不program board、不live RF。以simulation hierarchical waveform/bind或既有outputs觀測；不在synthesized design加入probe。

### 10.2 Phase A — capture contract（先做）

建立唯讀 capture bundle，每個檔至少記錄：SHA-256、byte count、I/Q/lane packing、signedness、sample rate、samples/clock、第一個sample的time epoch、valid gaps、是否PSS-gated、filter/CFO/AGC位置、carrier/SCS/BW、reset/control transcript。

先用現有 RX8 完成 **post-gate** harness；若已有 RX7.2x 或 raw/free-running IQ，再新增 **pre-gate** case。不可把兩者混成同一證據等級。

### 10.3 Phase B — 三個 DUT adapters

1. `MW-R2025b-FR1`：已存在的61.44-MS/s adapter；
2. `MW-R2025b-generic`：已存在的491.52-MS/s adapter；
3. `HELIX-RX6-RTL`：只建立simulation top，例化現有source與vendor simulation models；adapter重現 `I0/I1/Q0/Q1`、valid、register controls與clock，不改DUT。

第二階段再建立 `MW-R2021a` archived environment，以吻合HELIX DDC lineage；它不是第一階段blocker。

### 10.4 Phase C — reset/priming matrix

對每一份IQ至少執行三次相同sequence，並byte-compare所有trace：

| ID | Sequence | 要測的機制 |
|---|---|---|
| R0 | fresh elaboration → reset → replay A | configuration/init-like baseline |
| R1 | replay A → soft reset → replay A | stale state與reset coverage |
| R2 | replay A → soft reset → fixed priming → replay A | filter/history/RAM warmup依賴 |
| R3 | replay A → only receiver-enable toggle → replay A | host current procedure是否其實沒有reset完整chain |

Priming不是任選2048 zeros：應由HELIX `delayIn`、packet RAM latency、filter transient、PSS/CP histories與FFT pipeline計算，並把valid pattern列入vector。可以先做兩個明確條件：all-invalid gap與valid-zero gap，因為valid-gated history對兩者反應不同。

### 10.5 Phase D — 不修改RTL的checkpoints

依序dump：

1. lane-unpacked ADC samples/valid；
2. CFO correction input/output與accumulated angle；
3. each HBF stage output/valid；
4. PSS prefilter、correlation、energy、threshold、peak/pss_found；
5. timing reference / HELIX endSSB、CP correlation、CORDIC CFO；
6. packet RAM read/write address、sync marker、OFDM input；
7. FFT start/end、bin order/scaling；
8. channel estimate/equalized symbols；
9. LLR/TLAST/LDPC input與CRC output。

比較時先對事件（first valid、PSS peak、SSB start、FFT start）對齊，再另列cycle latency；不能用任意cross-correlation shift把真正的off-by-one隱藏掉。

### 10.6 Assertion set

simulation-only assertions：

- I-valid == Q-valid at every accepted sample；
- 若ready=0，producer不得前進，或明確assert本設計不允許ready=0；
- reset後CFO accumulator=0，直到第一個estimate；
- 每個PSS event只產生一個slot-start；
- RAM read不得先於已寫資料窗口；
- trigger/valid/TLAST與sample index monotonic；
- reset後第一次與第二次 A replay的checkpoint hash相同；
- controls在stream active時保持stable，或以atomic snapshot更新。

### 10.7 判讀樹

| 結果 | 解讀 |
|---|---|
| 同一DUT R0不重複 | simulation unknown/uninitialized state、testbench race或非決定source；先修harness |
| R0重複、R1不同 | soft-reset coverage/stale state高度可疑 |
| R1不同、R2恢復 | history/priming是直接機制證據 |
| HELIX與MW在HBF前不同 | input unpack/scaling/CFO adapter錯，或capture不是同一interface |
| HBF相同、PSS先不同 | coefficient/fixed-point/threshold/peak semantics |
| PSS/CP相同、slot start不同 | timing epoch、hard-coded latency、packet RAM lifecycle |
| RTL全程deterministic，live結果仍變 | RF/ADC input、reset/control transcript、CDC/live transport優先 |
| PHY output一致、host CRC不同 | packetizer/UDP/host parsing/experiment control優先 |

## 11. 建議排序

### 高價值、低風險

1. 將本次 positive-control、VHDL TB、RX8 replay與hash納入唯讀 research evidence；保留失敗logs，不只保留PASS。
2. 用既有RTL建立 HELIX simulation-only replay harness；先只到HBF/PSS/CP/packet_sync，不必一開始納入LDPC/vendor full chain。
3. 建立capture contract與reset/control transcript schema；優先找既有未gate raw IQ/RX7.2x evidence，不做新live capture。
4. 執行 R0/R1/R2/R3 reset matrix與checkpoint hashes；這直接測stale state而不改bitstream。
5. 以R2025b official vector同時餵MathWorks與HELIX；先限定NID2=0、30-kHz SCS，避免已知功能差異。
6. 取得/封存 R2021a 或相容 archived MathWorks environment，重建DDC Stage2–4 golden vectors；不要用R2025b latency覆蓋R2021a lineage。
7. 以simulation assertions檢查I/Q valid、ready、reset、CFO accumulator、trigger/TLAST；不需要synthesis probe。

### 中風險／需要額外工具整合，但仍不碰 frozen hardware

1. 對MathWorks standalone shadow DUT與HELIX sync子樹做out-of-context synthesis，使用同一device/clock constraint比較Fmax、latency與resource；結果不得自動變成deploy candidate。
2. 使用HDL Verifier做cosimulation，或用generated vector TB重餵HELIX block；介面adapter需獨立版本化。
3. 對reset/valid FSM做formal bounded checks，對長RAM/history則用assume-guarantee縮小範圍。
4. 建立current R2025b與R2021a trace differential，將release evolution與HELIX自製差異分離。
5. 若需要AMD board workflow，再安裝對應support package；目前shadow simulation/codegen不需要它。

### 需要重新開啟 RTL 修改（本輪不做）

1. 補齊PSS history/peak/valid/endSSB/CP-CFO/packet-sync state的明確reset或documented priming contract。
2. 將CFO accumulator lifecycle變成per-run明確reset/commit，而非依賴enable副作用。
3. 將sync/trigger從real sample LSB移到sideband；不要改動payload bit。
4. 使I/Q valid一致並真正遵守ready/backpressure，或明確改成無backpressure protocol且加assertions。
5. 將多bit controls改為atomic CDC snapshot/handshake。
6. 支援三個PSS sequence，或在experiment manifest強制記錄NID2=0限制。
7. 只有在block-level bit/cycle equivalence、OOC timing與full timing/CDC都通過後，才評估替換單一sync block；任何 `route_design Complete, Failed Timing!` 都不是可部署candidate。

## 12. 限制、矛盾與尚未完成

- 沒有執行HELIX RX6 RTL replay；這是下一個最小高價值步驟，不是本報告隱藏的成功項。
- 現有RX8 capture是PSS-gated/slot-aligned，不能判斷gate前ADC/startup/PSS miss。
- 沒有R2021a/R2021b MATLAB installation；版本比較目前來自HELIX headers、archived docs與R2025b current assets。
- 沒有生成Verilog，也沒有SystemVerilog TB；只證實API支援與SV RTL實跑。
- 沒有做OOC synthesis/resource/timing comparison。
- xsim在filesystem sandbox內因kernel IPC啟動限制失敗；同一compiled TB在核准的本機process環境連續PASS，故這是runner環境問題，不是DUT mismatch。
- 一次MATLAB startup曾segmentation fault並留下workspace外的crash dump；新的isolated preference directory隨後成功。此單次事件不是NR model corruption/root cause證據。
- 使用者提供的R2026a product overview URL在研究抓取器無法安全解析；model-specific current官方頁與本機R2025b實證足以回答核心問題，但不把R2026a overview當作R2025b model identity證據。

## 13. 最終判斷

這條研究方向適合目前 HELIX，但正確角色是 **reproducibility microscope**：用 MathWorks fixed-point/HDL artifacts、official vectors與generated TB，把 frozen RX6 的輸入條件、reset lifecycle、PSS/CP/timing/OFDM interfaces逐段變成可重播、可hash、可差分的證據。

目前不支持直接替換 RX6，也不支持把0-report RX8 replay解讀成MathWorks較差或HELIX較好。它已經支持三項具體行動：

1. 以同一input+reset先證明各DUT自身determinism；
2. 以PSS frontend作第一個cross-implementation convergence gate；
3. 只有在gate後一致時，才將調查推進到OFDM/DMRS/demapper/LDPC/host。

這比在 frozen bitstream 上增加觀測邏輯更符合本次目標：它保持原問題系統不變，同時把「live結果不同」分解成可離線重複的stage-localized問題。
