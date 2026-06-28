# HELIX Phase 1 I/Q Cable Loopback Baseline Plan

## Experiment Goal

Phase 1 的目標是建立一個可重現、低風險、可量化的 HELIX baseline。

這個 baseline 不宣稱 OTA。它只驗證目前已知可工作的 I/Q cable loopback path：

```text
DAC I -> attenuator/cable -> ADC I
DAC Q -> attenuator/cable -> ADC Q
```

主要量測目標：

- RX packets 是否穩定保存
- RX byte count 是否符合預期
- raw RX data 是否不是 all-zero
- 是否有 saturation 或明顯 I/Q imbalance
- BER / constellation / spectrum 是否合理
- 多次 run 是否可重現
- CE / SNR / CFO metadata 若可用，是否能保存與解析

## Hardware Connection

目前 HELIX README mapping:

```text
DAC tile228 channel 0 = I
DAC tile228 channel 1 = Q
ADC tile226 channel 0 = I
ADC tile226 channel 1 = Q
```

Connection:

```text
DAC228 CH0 / I
    -> attenuator chain
    -> ADC226 CH0 / I

DAC228 CH1 / Q
    -> attenuator chain
    -> ADC226 CH1 / Q
```

Keep the same direction and same logical lane:

```text
I to I
Q to Q
```

Do not cross-connect I and Q unless a specific diagnostic experiment is being performed.

## Recommended Path for 4.95 GHz / 5-6 GHz Balun

For a future 4.95 GHz cable-loopback check on XM655, the 5-6 GHz balun path is the preferred starting point because 4.95 GHz lies within the 5-6 GHz balun component range discussed in UG1390.

Recommended 4.95 GHz cable path:

```text
DAC228 CH0 / I 5-6 GHz SMA output
    -> attenuator
    -> ADC226 CH0 / I 5-6 GHz SMA input

DAC228 CH1 / Q 5-6 GHz SMA output
    -> attenuator
    -> ADC226 CH1 / Q 5-6 GHz SMA input
```

Important caveat:

The current `experiment_runner` default converter config is still:

```text
DAC tile 0 block 0 NCO +400
ADC tile 2 block 0 NCO -400
```

Reference: [experiments/experiment_runner.cpp](/home/lab609/HELIX_Project_My_Develope/experiments/experiment_runner.cpp:294)

Therefore, do not assume that selecting the 5-6 GHz SMA path alone changes the RFDC NCO or RF frequency. Treat 4.95 GHz operation as a later controlled variant that requires explicit RFDC/frequency verification.

If the immediate goal is a low-risk baseline, first use the known working I/Q cable path and current HELIX frequency settings. Then document any later 4.95 GHz changes separately.

## Safety Notes

- Do not connect DAC directly to ADC without attenuation.
- Keep I/Q total attenuation symmetric when possible.
- If using two attenuators per path, use the same total attenuation on both paths, for example `-10 dB + -20 dB` on I and Q.
- Avoid one path at `-10 dB` and the other at `-20 dB`; this can introduce amplitude imbalance.
- Confirm cable labels before running.
- Preserve the original SD card and `BOOT.bin`.
- Use a second SD card for any future BOOT image test.
- Do not connect DAC I and DAC Q to separate antennas.
- Do not move to OTA until the cable baseline is repeatable.

## Software Command Using experiment_runner

Build the runner if needed:

```bash
cmake --build build --target experiment_runner
```

Dry-run manifest check without hardware:

```bash
./build/experiment_runner --dry-run --mode loopback --name phase1_manifest_check
```

Baseline loopback capture:

```bash
./build/experiment_runner \
  --mode loopback \
  --name phase1_iq_loopback_qpsk \
  --packets 5 \
  --rx-split 6 \
  --tx-split 7.3 \
  --mod QPSK \
  --n-re 145 \
  --rate 490/1024
```

Optional metadata flags, only if the current hardware/software path returns valid values:

```bash
./build/experiment_runner \
  --mode loopback \
  --name phase1_iq_loopback_qpsk_metadata \
  --packets 5 \
  --rx-split 6 \
  --tx-split 7.3 \
  --mod QPSK \
  --n-re 145 \
  --rate 490/1024 \
  --ce \
  --energy \
  --cfo
```

Post-processing summary:

```bash
python3 post_processing/helix_post_process.py summary \
  --manifest results/<run>/manifest.json
```

Generate available plots:

```bash
python3 post_processing/helix_post_process.py plots \
  --manifest results/<run>/manifest.json \
  --kind all
```

Generic byte-level BER comparison, if a known reference file is available:

```bash
python3 post_processing/helix_post_process.py ber \
  --rx results/<run>/raw/Packet_0.bin \
  --ref reference.bin
```

Note:

The Python `ber` command is byte-level. NR transport-block BER may still require the MATLAB decoder until the reference `.mat` variables and split-dependent decoding are fully mirrored in Python.

## Expected Outputs

Each runner execution should create:

```text
results/<timestamp>_<experiment_name>/
```

Expected contents:

- `manifest.json`
- `run.log`
- raw packet files under `raw/`
- metadata files under `metadata/`, if enabled and available
- captured settings:
  - FPGA IP
  - split
  - modulation
  - rate
  - N_RE
  - waveform path
  - RX byte count
  - metadata flags
  - git commit/status

Expected post-processing artifacts:

- summary text
- waveform plot
- spectrum plot
- constellation plot
- BER result, if reference exists
- CIR / Range-Doppler / Micro-Doppler outputs only as parser/pipeline preparation, not as validated sensing results yet
- SNR/CFO/CE if available from current metadata capture

## Success Criteria

A Phase 1 run is successful if:

- RFSoC boots from the preserved HELIX `BOOT.bin`.
- Host connects to the RFSoC IP.
- `experiment_runner` completes without timeout or crash.
- At least one packet is saved.
- RX byte count is nonzero.
- Raw packet files are not all-zero.
- Raw packet files are not obviously saturated.
- `manifest.json` records enough information to repeat the run.
- `run.log` captures warnings and received packet counts.
- Post-processing summary can parse the manifest and packet files.
- Constellation/spectrum/waveform plots are generated when dependencies are installed.
- Results are repeatable across multiple runs with the same hardware connection.

## Failure Diagnosis

### RX All Zero

Possible causes:

- RX not enabled.
- Wrong ADC port.
- Wrong split or waveform.
- Cable not connected.
- Excessive attenuation.
- RFDC frequency/path mismatch.
- BOOT image did not run the expected ARM app.

Checks:

- Inspect `run.log`.
- Confirm packet file sizes.
- Confirm I and Q cables.
- Confirm RFSoC IP connectivity.
- Run post-processing summary.

### RX Saturated

Possible causes:

- Insufficient attenuation.
- DAC output too strong for ADC input.
- Wrong balun/path causing unexpected gain/response.

Checks:

- Increase attenuation symmetrically.
- Inspect waveform amplitude.
- Inspect constellation spreading/clipping.

### I/Q Imbalance

Possible causes:

- I and Q attenuation not matched.
- Cable length/path mismatch.
- One connector/path has poor contact.
- I/Q cross-connection.

Checks:

- Use the same attenuator chain on I and Q.
- Swap cables as a diagnostic.
- Record I and Q path attenuation in the lab note.

### Wrong Split

Symptoms:

- Packet size unexpected.
- Parser view mismatch.
- BER/constellation looks invalid even with strong signal.

Checks:

- Confirm `--rx-split 6`.
- Confirm `--tx-split 7.3`.
- Confirm manifest `phy.rx_split` and `phy.tx_split`.

### Wrong RF Port

Symptoms:

- Low or zero RX power.
- One lane works, the other does not.
- Severe I/Q imbalance.

Checks:

- Confirm DAC228 CH0/I to ADC226 CH0/I.
- Confirm DAC228 CH1/Q to ADC226 CH1/Q.
- Do not assume nearby SMA connectors are equivalent.
- Use board labels and XM655 mapping documentation.

### Wrong Frequency / NCO

Symptoms:

- Using a 4.95 GHz physical path while RFDC is still configured for another NCO.
- Unexpectedly low signal through a selected balun path.

Checks:

- Remember current runner default is `+400` DAC NCO and `-400` ADC NCO.
- Confirm any future NCO/frequency changes in manifest or source.
- Do not treat balun path selection as frequency configuration.

### Missing Metadata

Possible causes:

- Metadata flags not enabled.
- Current split/mode does not generate the requested side information.
- Hardware path did not produce valid CE/SNR/CFO output.
- Parser does not yet know the exact metadata dtype/shape.

Checks:

- Run with `--ce`, `--energy`, and `--cfo` only after baseline packet capture works.
- Inspect `manifest.json` metadata flags.
- Inspect `metadata/` file count and sizes.
- Treat unknown metadata shape as a parser task, not as a hardware failure.

## Do Not Do in Phase 1

- Do not directly edit `fpga/HELIX.tcl` RFDC IP settings.
- Do not run Vivado synthesis.
- Do not run Vivado implementation.
- Do not generate a bitstream.
- Do not produce a new `BOOT.bin`.
- Do not overwrite the original working SD card.
- Do not connect DAC I / DAC Q to separate WiFi antennas as OTA.
- Do not claim current HELIX supports direct-RF OTA.
- Do not modify ARM baremetal.
- Do not modify `lib/radio_control.cpp`.
- Do not modify `lib/streamer.cpp`.
- Do not add new experiment functionality before the baseline is repeatable.
