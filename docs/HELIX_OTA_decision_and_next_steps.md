# HELIX OTA Decision and Next Steps

> **Historical decision record — superseded for current execution.**
> This file preserves the pre-runtime Direct-RF risk assessment and is not the
> current operator procedure. Direct-RF runtime validation and controlled
> indoor OTA have since succeeded. Use
> `docs/HELIX_experiment_commands.md`,
> `docs/OTA_AND_SENSING_NEXT_PLAN_20260718.md`, and
> `docs/OTA_CAMPAIGN_SEQUENCE_2P4_TO_5P25.md` for the active sequence. Do not
> delete this file; its earlier conclusions describe the evidence available
> at that time.

Update 2026-07-05:

Direct-RF is now a separate active bring-up track. A direct-RF BOOT image has
reportedly been generated in an external build tree, but runtime validation is
still pending. Keep this file as the original risk/decision record for the
stable I/Q cable-loopback baseline, and use
[HELIX_directrf_boot_progress.md](/home/lab609/HELIX_Project_My_Develope/docs/HELIX_directrf_boot_progress.md)
for the current direct-RF boot status, packaging notes, and board-test checklist.

## Executive Summary

目前 HELIX repo 的可見證據只支持 **I/Q two-cable loopback**，不支持直接宣稱可做 standard SISO OTA。

短期決策：

- 不購買 mmWave/RF frontend 的前提下，先不要把目前 HELIX 改成 OTA 系統。
- 不要直接修改 `fpga/HELIX.tcl` RFDC IP，也不要重新產生或覆蓋 `BOOT.bin`。
- Phase 1 先建立可重現的 I/Q cable loopback baseline，量測 BER、constellation、RX bytes、throughput、latency，以及可用的 side information。
- sub-6 direct-RF OTA 暫列 future feasibility work，需要先取得 RFDC mode、Vivado/Vitis/BOOT 產生流程與先前 antenna 實驗 bitstream 的資訊。

## Why Current HELIX Cannot Directly Do Standard SISO OTA

目前 README 指出 HELIX 的 AD/DA mapping 是：

```text
DAC -> tile228: channel 0 for I and channel 1 for Q
ADC -> tile226: channel 0 for I and channel 1 for Q
```

Reference: [Readme.md](/home/lab609/HELIX_Project_My_Develope/Readme.md:52)

目前成功的硬體路徑是：

```text
DAC228 CH0 / I -> attenuator/cable -> ADC226 CH0 / I
DAC228 CH1 / Q -> attenuator/cable -> ADC226 CH1 / Q
```

這是 I/Q 分離的兩路有線 loopback。standard SISO OTA 則需要：

```text
digital I/Q
  -> IQ-to-real / RF upconversion
  -> one real RF TX antenna port
  -> OTA channel
  -> one real RF RX antenna port
  -> real-to-IQ / RF downconversion
  -> digital I/Q
```

目前 repo 沒有證據顯示 HELIX bitstream 已經提供這種 one real RF TX/RX antenna path。

## Why XM655 Is Not an RF Frontend

XM655 的角色是 RFSoC DAC/ADC differential channel breakout + balun + SMA connectivity。它可以把 RFSoC converter channel 接到 SMA，但它不是完整 transceiver，不會替 HELIX 自動完成：

- IQ modulation to a single RF antenna port
- RF upconversion / downconversion beyond RFDC configuration
- LO generation and RF front-end gain/filter control
- antenna switch / PA / LNA chain

因此，XM655 不等於下列架構：

```text
I/Q baseband <-> RF transceiver <-> one antenna
```

比較符合目前硬體角色的是：

```text
RFSoC DAC/ADC differential channel <-> XM655 balun <-> SMA
```

## Why Changing rx_split / tx_split Does Not Solve OTA

`rx_split` / `tx_split` 是 HELIX 數位 PHY split 與 AXI stream routing 設定，不是 RF frontend 設定。

Split definitions: [include/defines.h](/home/lab609/HELIX_Project_My_Develope/include/defines.h:79)

ARM side split functions only reconfigure AXI Stream switches:

- TX split routing: [arm_baremetal_app/tx_driver.c](/home/lab609/HELIX_Project_My_Develope/arm_baremetal_app/tx_driver.c:17)
- RX split routing: [arm_baremetal_app/rx_driver.c](/home/lab609/HELIX_Project_My_Develope/arm_baremetal_app/rx_driver.c:23)

Changing split does not change:

- DAC/ADC physical port
- RFDC data type
- RFDC mixer mode
- RFDC mixer type
- IQ-to-real / real-to-IQ mode
- XM655 SMA path
- antenna topology

Therefore, this is not a valid standard SISO OTA connection:

```text
DAC I -> WiFi antenna 1
DAC Q -> WiFi antenna 2
```

## Why Re-Burning Current HELIX Bitstream Is Not Useful Yet

The existing Vivado restoration script is not a full reproducible BOOT flow.

`fpga/HELIX.tcl` says it recreates the Vivado project and that runs are not launched automatically:
[fpga/HELIX.tcl](/home/lab609/HELIX_Project_My_Develope/fpga/HELIX.tcl:13)

It creates `synth_1` and `impl_1` run configurations, but it does not automatically run synthesis, implementation, bitstream generation, hardware export, or BOOT packaging.

Relevant run setup:

- Synthesis run: [fpga/HELIX.tcl](/home/lab609/HELIX_Project_My_Develope/fpga/HELIX.tcl:3393)
- Implementation run: [fpga/HELIX.tcl](/home/lab609/HELIX_Project_My_Develope/fpga/HELIX.tcl:3423)
- Current run selection only: [fpga/HELIX.tcl](/home/lab609/HELIX_Project_My_Develope/fpga/HELIX.tcl:3650)

The repo currently has `sdimage/BOOT.bin`, but no complete reproducible BOOT creation flow was found:

- no `.bif`
- no bootgen script
- no FSBL ELF
- no PMUFW ELF
- no compiled baremetal ELF
- no `.bit`
- no `.xsa`
- no `.hdf`

Re-burning the current HELIX `BOOT.bin` would at best restore the same current HELIX system. It would not create a direct-RF OTA path.

## What Information Is Missing for Direct-RF OTA

Direct-RF OTA feasibility remains unknown until these items are confirmed:

- Exact RFDC IP enum meanings for:
  - `DAC_Data_Type00`
  - `DAC_Mixer_Mode00`
  - `DAC_Mixer_Type00`
  - `ADC_Data_Type20`
  - `ADC_Mixer_Mode20`
  - `ADC_Mixer_Type20`
- Whether current RFDC mode is IQ/IQ, IQ-to-real, real-to-IQ, or another mode.
- Whether RFDC Nyquist zone is correct for 2.45 GHz or 4.95 GHz operation.
- Which XM655 SMA ports physically correspond to DAC228 CH0/CH1 and ADC226 CH0/CH1 on each balun path.
- Whether the previous 2.45 GHz / 4.95 GHz antenna demo used a different bitstream, RFDC mode, and Vitis application.
- How the current `sdimage/BOOT.bin` was generated and which partitions it contains.
- Whether ARM baremetal needs new commands for RFDC mode, data type, mixer type, and Nyquist configuration.

## Current Safe Path: I/Q Cable Loopback Baseline

The safe current path is to keep the existing HELIX system and build a reproducible baseline around the known working I/Q loopback:

```text
DAC228 CH0 / I -> attenuator/cable -> ADC226 CH0 / I
DAC228 CH1 / Q -> attenuator/cable -> ADC226 CH1 / Q
```

Use the experiment runner to generate:

- `manifest.json`
- `run.log`
- raw packet files
- optional metadata files
- post-processing plots and metrics

The baseline should cover at least:

- packet capture stability
- RX byte count
- all-zero / saturation sanity checks
- BER
- constellation
- spectrum
- throughput
- latency
- optional CE / SNR / CFO metadata when supported by the current example and capture path

## Direct-RF OTA as Future Feasibility Work

Direct-RF OTA should remain a separate exploration track. It should not block Phase 1.

Minimum likely requirements:

- Confirm RFDC direct-RF-capable mode in Vivado.
- Confirm or modify RFDC data type and mixer mode.
- Confirm or modify Nyquist zone.
- Confirm channel/slice selection for one real TX RF output and one real RX RF input.
- Check whether HELIX PHY stream width/sample format must change.
- Modify ARM baremetal only if runtime RFDC mode control is required.
- Modify Host API only after RFDC/ARM behavior is clear.
- Rebuild bitstream and regenerate BOOT.bin only on a separate branch and separate SD card.

Direct-RF OTA should not be claimed as supported until a specific bitstream, BOOT image, RFDC configuration, and hardware connection are proven.

## Questions to Ask Advisor / Teammate

1. Can we obtain the exact `BOOT.bin`, Vivado project, Vitis workspace, `.xsa`, `.bit`, and RFDC screenshots from the previous 2.45 GHz / 4.95 GHz antenna experiment?
2. Did that antenna experiment use HELIX, or a different RFDC/OFDM system?
3. Was the RFDC configured as IQ/IQ, IQ-to-real, real-to-IQ, or real-only?
4. Which XM655 SMA labels correspond to DAC228 CH0/CH1 and ADC226 CH0/CH1 for the 5-6 GHz balun path?
5. Is Phase 1 cable loopback acceptable as a milestone before attempting OTA?
6. Is the target OTA experiment truly SISO, or is a controlled cable/channel-emulator style experiment acceptable?
7. Are we allowed to create a separate Vivado/Vitis branch for RFDC direct-RF exploration?

## Recommended Next 2-Week Plan

Week 1:

- Preserve the current SD card and `BOOT.bin`; do not overwrite them.
- Verify and document the exact I/Q cable loopback connection.
- Run a small loopback smoke test with current HELIX settings.
- Capture `manifest.json`, `run.log`, and raw packets using `experiment_runner`.
- Run post-processing summary and basic plots.
- Record RX byte count, packet count, all-zero status, BER workflow, and constellation quality.

Week 2:

- Repeat the same experiment across multiple runs for repeatability.
- Test one or two PHY parameter sets already present in `matlab/TX_data`, such as QPSK and 16QAM when matching decoder/reference data exists.
- Add optional CE / CFO / energy capture only if current runner and hardware path produce valid metadata.
- Produce a short baseline table: settings, path, packet count, RX bytes, BER/plot status, notes.
- In parallel, ask advisor/teammate for the previous antenna experiment RFDC/Vivado/Vitis artifacts.

## Do Not Do Yet

- Do not directly edit `fpga/HELIX.tcl` RFDC IP settings.
- Do not run Vivado synthesis or implementation for this task.
- Do not generate a new bitstream.
- Do not generate a new `BOOT.bin`.
- Do not overwrite the original working SD card.
- Do not connect DAC I and DAC Q to separate WiFi antennas and call it OTA.
- Do not claim current HELIX supports direct-RF OTA.
- Do not modify ARM baremetal, `lib/radio_control.cpp`, or `lib/streamer.cpp` for Phase 1.
