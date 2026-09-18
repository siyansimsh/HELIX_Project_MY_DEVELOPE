# HELIX Historical Evidence Index

截至：2026-08-18

> **2026-08-31 policy addendum：** 未來新的 live-RF carrier 已固定為 exact **4.900 GHz（4900 MHz）**；詳見 [`HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](HELIX_CARRIER_FREQUENCY_POLICY_20260831.md)。本索引內 2.4、4.95、5.25 GHz entries 全部保留為歷史 evidence，不能當成新頻率政策的 executable profile。

本索引是 G0 的 canonical evidence entry point。內部 campaign 名稱只放在 trace path；對外描述使用頻率、拓撲、PHY、split、觀測結果與限制。

## Repository state at G0 start

- Git commit：`0e869000bbe794ccd3f1654e63429919a3776761`
- Branch：`checkpoint/2026-08-03-pre-p0`
- Working tree：dirty；既有修改與未追蹤成果均未改動。
- Current local executable hash：`build/experiment_runner` = `e00d3232409d987dd2e7418e73a995e7be73d16d8d37b8212bfbf5c2c0fdee01`
- Local BOOT candidates（不代表 active SD image）：
  - `sdimage/BOOT.bin` = `cc7f87e96073045bfe8693a1d9cfbdafdea11d859a77bc5e9dd0e30e23aa455c`
  - `sdimage/BOOT_directrf_with_pmufw.bin` = `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`
- Active SD BOOT、embedded bitstream identity 與板上 current session：`UNKNOWN`；host 無法直接 hash active SD image。

## Evidence status vocabulary

| Status | Meaning |
|---|---|
| `PASS_ONCE` | 單次成功，只能作為成功證據 |
| `FAIL` | 該 run 未達成條件 |
| `NON_REPRODUCIBLE` | 相同類型條件出現不一致結果 |
| `DIAGNOSTIC_ONLY` | 用於觀測或假設區分，不能作 baseline |
| `CLAIM_REVOKED` | 原先 claim 不符合目前驗收標準 |
| `OBSERVABILITY_GAP` | 所需 stage 沒有可讀取 evidence |

## Required historical entries

### 1. 2.4 GHz conducted QPSK/490 TX7.2x→RX6 reference

固定條件（由三份 manifest）：2400 MHz、conducted、20 dB、BW high、QPSK、`n_re=145`、490/1024、TX7.2x／RX6、20 measured packets、warmup 1、initial RX settle 10 ms；三份 run 使用同一 `boot_session_id=20260722_p01_boot3_sd_init_ok`，`fresh_boot_confirmed=false`。

| Human-readable run | Result | Status | Trace path |
|---|---:|---|---|
| 2.4 GHz conducted QPSK/490 reference repeat 1 | 20/20 packets, CRC 20/20, BER 0 | `PASS_ONCE` | `results/phase1_2_conducted_joint_sweep_20260718/20260722_195440_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_diag_initialrx10000us_rf2400_rxSPLIT6_txSPLIT7_2x/` |
| 2.4 GHz conducted QPSK/490 reference repeat 2 | 20/20 packets, CRC 20/20, BER 0 | `PASS_ONCE` | `results/phase1_2_conducted_joint_sweep_20260718/20260722_200431_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_diag_initialrx10000us_rf2400_rxSPLIT6_txSPLIT7_2x/` |
| 2.4 GHz conducted QPSK/490 reference repeat 3 | 20 packets received; CRC 19/20; 3,531/430,080 wrong bits | `FAIL` | `results/phase1_2_conducted_joint_sweep_20260718/20260722_200509_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep3_diag_initialrx10000us_rf2400_rxSPLIT6_txSPLIT7_2x/` |

Aggregate interpretation: `NON_REPRODUCIBLE` + `CLAIM_REVOKED`。59/60 不能稱為 reproducible 或 baseline。三份歷史 run 沒有本次規格要求的完整 per-datagram、NIC before/after、CPU governor 與 MSG_TRUNC evidence，因此 manifest reconstruction 仍為 partial。

### 2. 5.25 GHz conducted RX7.2x alternate-port evidence

固定類型條件：5250 MHz、HFB 5–6 GHz、conducted、20 dB、BW high、QPSK、`n_re=145`、490/1024、TX7.2x／RX7.2x、5 measured packets。

| Human-readable run | Result | Status | Trace path |
|---|---:|---|---|
| 5.25 GHz conducted RX7.2x alternate-port pilot | 5/5 grids, CRC 5/5, BER 0 | `PASS_ONCE` + `DIAGNOSTIC_ONLY` | `results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/` |
| 5.25 GHz conducted RX7.2x same-type control | 0/5; first datagram timeout; no raw payload | `FAIL` + `NON_REPRODUCIBLE` evidence | `results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_225811_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/` |
| 5.25 GHz conducted RX prearm control | 0/5 after approximately 1 ms RX prearm | `FAIL` + `DIAGNOSTIC_ONLY` | `results/operator_campaigns/20260731/G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator/20260731_234600_G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator_diagnostic1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/` |

Interpretation: the single 5/5 run is not a baseline. The later 0/5 control has a different boot session and prior run history, so it is evidence of non-repeatability, not a complete controlled causal contrast.

### 3. 4.9 GHz primary target and nearest evidence

repo 現已建立 exact 4900 MHz 的 `PASS_HOST_ONLY` profile與 dry-run manifest contract，但仍沒有 4900 MHz hardware／conducted result。最近似歷史資料是 4950 MHz `controlled-indoor-ota`，不是 conducted：

- Exact-4900 profile：`experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6.json`；固定 4900 MHz、BW_LOW、QPSK、n145、490/1024、TX7.2x→RX6；可做完整驗證後的 no-TX preflight，但仍禁止 live RF。
- Exact-4900 pinned dry-run：`results/host_validation_20260831/exact_4900_host_only_profile/20260831_205520_exact_4900_bw_low_rx6_host_validation_rf4900_rxSPLIT6_txSPLIT7_2x/`；manifest SHA-256 `ff6f9f7fc692a4cd4481caa795498162c64c42081ef6a20f8db68bf737a1b2d9`，`transmitted_waveforms=0`、`received_packets=0`，只屬 host evidence。

- 4.95 GHz RX6 pilot：`results/phase3_controlled_indoor_ota_4p95_20260729/20260729_005309_4p95_bw_low_qpsk490_tx7_2x_rx6_pilot1_rf4950_rxSPLIT6_txSPLIT7_2x/`，0/5。
- 4.95 GHz corrected ADC226 RX6 pilot：`results/phase3_controlled_indoor_ota_4p95_20260729/20260729_005648_4p95_bw_low_qpsk490_tx7_2x_rx6_pilot1_corrected_adc226_rf4950_rxSPLIT6_txSPLIT7_2x/`，0/5。
- 4.95 GHz RX8 diagnostic：`results/phase3_controlled_indoor_ota_4p95_20260729/rx8_exact_diagnostic/20260729_011803_4p95_bw_low_rx8_exact_diag1_rf4950_rxSPLIT8_txSPLIT7_2x/`，0/1。
- 4.95 GHz zero-TX RFDC preflight：`results/phase3_controlled_indoor_ota_4p95_20260729/20260729_005104_4p95_bw_low_zero_tx_rfdc_preflight_rf4950_rxSPLIT6_txSPLIT7_2x/`，register readback evidence only。

Current classification: exact profile為 `PASS_HOST_ONLY`；hardware／conducted evidence仍為 `NOT_RUN` + `OBSERVABILITY_GAP`。4.95 GHz OTA 0/5 不得改名為 4.9 GHz conducted failure。

### 4. Host transport and exported RX evidence

- Transport boundary source: `docs/RX7_2X_HOST_STREAMER_BOUNDARY_AUDIT_20260724.md`
- Paired evidence: `docs/P02_BOUNDARY_PACKET2_VS_CONTROLS_20260724.md`
- Host analysis: `results/host_analysis_20260724/20260724_073640_195_p02_boundary_diag_packet2_vs_packet1_3_comparison/`

The paired failing packet had complete 97,440/97,440 bytes, 12/12 expected datagrams, no truncation, `SO_RXQ_OVFL=0` and NIC `rx_dropped=0`, while raw-grid power and equalized EVM diverged from controls. Safe conclusion: the anomaly is already present at exported RX7.2x grid/equalization products; the earliest FPGA-internal divergence remains unknown. This does not prove host transport is excluded for every run.

## Current gaps blocking later gates

- Active BOOT／bitstream identity and reproducible build provenance。
- RFDC converter-to-XM655 silk-screen mapping closure。
- Exact frequency definition：`RESOLVED_BY_20260831_POLICY`；target 是 4900 MHz，4950 MHz 不得代替。Exact-4900 host-only executable profile已存在，但 hardware result與validation仍不存在。
- Exact 4.9 GHz conducted ports、DC block、cable、attenuator chain與 ADC safety budget。
- RX stage exports before synchronization／grid／equalization。
- Historical CPU/network counters and complete manifest fields。

## G0 stop condition

G0 is complete only when every required historical entry has an exact path, status, raw completeness, manifest reconstruction status and evidence gaps. At that point report one next highest-information test and stop. Do not start G1, code changes, live RF or attenuation sweep in the same task.
