# Claim–source ledger

本表是 `report-source.md` 的可稽核索引。Local paths以repository root為基準；官方頁面均為MathWorks primary sources。

| ID | Claim | Source / URL / repository path | File / model / line or subsystem | Confidence | Interpretation |
|---|---|---|---|---|---|
| C01 | NR reference family包含不可直接產HDL的MATLAB hardware reference與可產HDL的fixed-point Simulink models | [NR HDL Reference Applications Overview](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-reference-applications-overview.html) | workflow steps 1–3 | High | 不能由MATLAB reference限制推論整個產品沒有HDL |
| C02 | Cell Search提供top model、FR1 core、DDC core、dictionary、run scripts、namespace | [NR HDL Cell Search](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-cell-search.html) | File Structure | High | 官方asset contract |
| C03 | MIB Recovery提供integrated model、SSB decoder、polar core與scripts | [NR HDL MIB Recovery](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-mib-recovery.html) | File Structure | High | 不只是Cell Search數學公式 |
| C04 | 本機為R2025b Update 4且安裝所需核心products | `logs/matlab_environment_probe.log` | lines 1–4, 7–118 | High | current local execution baseline |
| C05 | 本機examples不在初始path但physical assets存在 | `logs/matlab_model_inspection.log` | lines 1–10 | High | addpath後可使用，不等於缺套件 |
| C06 | dictionary含20個bus/rate/control objects | `logs/matlab_model_inspection.log` | lines 12–36 | High | interface metadata可用於adapter |
| C07 | AMD FPGA/SoC support package未安裝 | `logs/matlab_environment_probe.log` | lines 146–154 | High | 阻擋board workflow，不阻擋standalone HDL |
| C08 | `license('test')`猜測feature-name結果與功能實跑矛盾 | `logs/matlab_environment_probe.log`; generation logs | 120–132；多個SUCCESS marker | High | 功能checkout比猜測feature string可靠 |
| C09 | FR1 core VHDL成功生成 | `logs/makehdl_fr1_core_vhdl.log` | 2–7, 225–227 | High | 直接否定「本機不能產VHDL」 |
| C10 | Cell Search VHDL與TB成功生成 | `logs/makehdl_makehdltb_fr1_harness_vhdl_retry.log` | 14–27, 348–355, 411 | High | subsystem/model references均成功 |
| C11 | Cell Search generated TB在xsim連續兩次PASS | `logs/xsim_run_escalated.log`; `logs/xsim_run_escalated_repeat2.log` | line 28 | High | deterministic generated-vector execution |
| C12 | MIB VHDL與positive-control TB成功生成 | `logs/makehdl_makehdltb_mib_harness_vhdl_retry.log` | 14–25, 542–555, 631 | High | integrated detection+polar chain可生成 |
| C13 | MIB generated TB在xsim PASS | `logs/xsim_mib_run_escalated.log` | line 28 | High | actual offline simulation evidence |
| C14 | NR FR1 core SystemVerilog RTL成功生成 | `logs/probe_simulink_systemverilog_retry.log` | 1–17, 221–223 | High | generic SV能力在此模型實跑成立 |
| C15 | current makehdl/makehdltb支援VHDL/Verilog/SystemVerilog | [makehdl](https://www.mathworks.com/help/hdlcoder/ref/makehdl.html); [makehdltb](https://www.mathworks.com/help/hdlcoder/ref/makehdltb.html) | TargetLanguage / examples | High | Verilog/SV-TB本輪未全部實跑 |
| C16 | Cell wrapper為Q1.13 scalar input，DDC/core為Q1.15，含explicit control/report ports | `research/mathworks_nrhdl_rx6_20260904/generated/nrhdlSSBDetection_harness_vhdl_tb/nrhdlSSBDetection/SSB_Detection.vhd` | 56–142 | High | adapter必須匹配quantization與control |
| C17 | MIB wrapper含Lmax、PBCH/BCH/status/payload ports | `research/mathworks_nrhdl_rx6_20260904/generated/nrhdlMIBRecovery_harness_vhdl_tb/nrhdlMIBRecovery/MIB_Recovery.vhd` | 63–99, 104–200 | High | 可以作standalone shadow MIB DUT |
| C18 | current timing reference自first valid連續運行，start不重置 | [NR HDL Cell Search](https://www.mathworks.com/help/wireless-hdl/ug/nr-hdl-cell-search.html) | SSB Detection Model | High | startup valid pattern是observable input |
| C19 | current repeat/timing tracking是R2023a功能 | [Wireless HDL Toolbox Release Notes](https://www.mathworks.com/help/wireless-hdl/release-notes.md) | R2023a entry | High | 不可回推到HELIX R2021a lineage |
| C20 | HELIX paper明載SSB design based on MathWorks ref、PSS dynamic threshold、CP-CFO、RAM sync、HDL-Coder FFT | `evidence/helix_paper.txt` | 360–404; ref 24 at 1036–1038 | High | paper描述與source互相印證 |
| C21 | HELIX DDC Stage2–4具有直接MathWorks NR code lineage；9.10/3.18對應R2021a | `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/Stage_2.vhd`; `HBF_DS8.vhd`; [MathWorks previous releases](https://www.mathworks.com/support/requirements/previous-releases.html) | 1–55; 92–134; release matrix | High | nrhdl source path是直接signature，官方matrix鎖定MATLAB release |
| C22 | FILTER_DS_x8是另一個custom Simulink model generated output | `fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/Stage_1.vhd` | 1–32 | High | 不能把所有HBF都稱為MathWorks NR copy |
| C23 | RX6 FFT來自獨立MathWorks FFT example | `fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_HDL_Optimized_Streaming.vhd` | 1–40 | High | R2021b generated code，但非NR MIB FFT lineage |
| C24 | RX6是hybrid；有custom RTL、HDL Coder、vendor IP，Vitis HLS signatures不等於RX6 receive path | `fpga/HELIX.tcl`; relevant `.vhd`/`.xci` | 1089–1215 | High | full-system direct-copy hypothesis被反駁 |
| C25 | HELIX只啟用PSS0 | `.../SSB_v3_5G_IP/src/PSS_DETECTION_TOP.vhd` | 215–259, 297–340 | High | cross-test先限制NID2=0 |
| C26 | HELIX PSS threshold/history與peak state未完整reset | `PSS_THRESHOLD.vhd`; `PSS_TH_COMPARE.vhd` | 38–135; 67–128 | High | repeated-run stale-state機制，尚非root cause |
| C27 | HELIX CP-CFO採delay256/CP18/4×274，長history未soft-reset | `CP_correlation_CFO.vhd` | 93–123, 134–252 | High | 與MW數學對應很強，適合bit-level differential |
| C28 | current MW CP correlation同為256/18/4×274，其256 history亦無reset branch | `research/mathworks_nrhdl_rx6_20260904/generated/nrhdlSSBDetectionFR1Core_vhdl/nrhdlSSBDetectionFR1Core/Cyclic_Prefix_Correlation.vhd` | 75–175 | High | 不能假設shadow天然沒有priming問題 |
| C29 | HELIX CFO correction跨estimate累加，需額外reset/disable清除 | `.../CFO_correction_TOP.vhd` | 197–214 | High | run-boundary lifecycle高價值假說 |
| C30 | packet_sync write需I&Q valid，但read/valid只依real valid，RAM/valid未完整reset | `.../SSB_v3_5G_IP/src/packet_sync.vhd` | 115–147, 168–214 | High | 可產生address/slot alignment差異 |
| C31 | HELIX以real sample LSB承載sync/trigger | `packet_sync.vhd`; `OFDM_demod_TOP_v3_wrp.vhd` | 175–176; 277–308 | High | data與control耦合且改變sample bit |
| C32 | SSB/OFDM wrappers不執行downstream backpressure | `SSB_TOP_v2_wrp.vhd`; `OFDM_demod_TOP_v3_wrp.vhd` | 394–442; 279–317 | High | ready stall會是protocol風險 |
| C33 | 32-bit configs逐bit 2-FF CDC而非atomic transfer | `SSB_TOP_v2_wrp.vhd`; `vt_single_sync.vhd` | 368–391; 27–41 | High | static-before-run風險低，active update風險高 |
| C34 | relevant source在Git只有initial import，不能回復原始演進 | Git log for `Stage_2.vhd` | commit `95a1e24...` | High | source headers優於commit time做版本判定 |
| C35 | official vector在MATLAB/fixed model各找到4 PSS | `evidence/mathworks_official_vector_selfcheck/summary.json` | 1–77 | High | local functional positive control |
| C36 | 同一RX8 capture的兩次FR1 replay 22/22 outputs bit-exact | `evidence/rx8_mathworks_replay/summary.json` | 1–21 | High | input-conditioned determinism，不是live reproducibility |
| C37 | 同一RX8 capture的兩次generic replay 22/22 outputs bit-exact | `evidence/rx8_mathworks_fr1fr2_replay/summary.json` | 1–37 | High | 第二條sample-rate path一致 |
| C38 | RX8 export是PSS-gated、slot-aligned而非free-running ADC | two replay summaries; original RX8 visibility evidence | `scope` fields | High | 不能觀察gate前failure |
| C39 | HELIX host replay ratio≈3.86，MW replay<0.19，最早差異在PSS frontend | `results/rx_observability_20260819/20260819_005041_p01_rx8_time_domain_visibility_rf2400_rxSPLIT8_txSPLIT7_2x/analysis/rx8_visibility/Packet_0_pss_correlation.json`; `research/mathworks_nrhdl_rx6_20260904/logs/rx8_mathworks_replay_metrics.log` | 20–37; 6–11 | Medium | adapter/epoch未證明，不能稱RTL bug |
| C40 | no tracked HELIX files were changed by this research | `git diff --name-only`; `git diff --cached --name-only` | both empty at QA | High | new artifacts只在untracked research directory |
| C41 | MW MATLAB reference的PSS threshold為交錯128/256 energy、×2、-6 dB gain、hard floor，並搜尋三個PSS | `/usr/local/MATLAB/R2025b/toolbox/whdl/whdlexamples/whdlexamples/+nrhdlexamples/ssbDetectSearchDemod.m` | 72–106 | High | 可與HELIX integer threshold逐stage比較 |
| C42 | MW PSS timing offset由PSS末端回推SSB起點，local peak window為5 samples | same `ssbDetectSearchDemod.m` | 242–307 | High | 同名offset需先統一epoch/units |
| C43 | MW SSB OFDM reference為NFFT256、4 symbols、half-CP window、sqrt normalization、fftshift、240 bins | same `ssbDetectSearchDemod.m` | 460–483 | High | 與HELIX payload NFFT2048不可直接bit-compare |
| C44 | HELIX SSB end timing使用822-bit history與固定tap，且註解有未解3-cycle補償 | `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v3.vhd` | 293–305 | High | hard-coded latency是valid/startup敏感點 |
| C45 | RX6主要stream共用ADC clock，LDPC另有coreClk | `fpga/HELIX.tcl` | 1239, 1243–1247, 3054–3067 | High | CDC主要集中在control/LDPC boundaries，不代表無CDC風險 |
| C46 | HELIX PSS 256-window先對I/Q右移1bit再平方，近似0.25 energy scaling | `fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/PSS_THRESHOLD.vhd` | 38–74, 80–135 | High | 與MW -6 dB≈0.251的總體數學高度相似，但rounding/domain不同 |
