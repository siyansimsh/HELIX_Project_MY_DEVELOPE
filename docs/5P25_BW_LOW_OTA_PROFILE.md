# 5.25 GHz BW_MODE_LOW OTA Profile

日期：2026-07-29
狀態：`HOST_VALIDATED_NOT_AUTHORIZED`

## 1. 結論

已建立獨立且 fail-closed 的 5.25 GHz controlled-indoor OTA baseline：

```text
RF carrier         5.25 GHz
XM655 path         HFB 5-6 GHz
RFDC Nyquist       zone 3 / API odd parity value 1
Bandwidth          BW_MODE_LOW
SCS                30 kHz
n_re               145 HELIX grid units
Active subcarriers 1740
Nominal bandwidth  52.2 MHz
Nominal edges      5223.9-5276.1 MHz
TX/RX              TX7.2x / RX6
Modulation         QPSK
code_rate          490/1024
Expected RX6       2904 bytes
RX timing          one priming waveform, continuous RX, no per-packet rearm
Measured packets   5
```

目前只完成 host-side artifact、MATLAB semantics、runner、tests 與 dry-run。
沒有連接或控制 RFSoC，也沒有載入或發射 waveform。

2.4 GHz TX7.2x/RX6 baseline 仍先於本 profile。5.25 GHz 不是用來取代
尚未完成的 2.4 GHz baseline。

## 2. VERT2450 datasheet evidence

來源：
`/home/lab609/桌面/ettus_research_vert2450_datasheet.pdf`

Datasheet specification：

```text
Operating frequency  2.4-2.5 / 5.15-5.35 / 5.725-5.85 GHz
Antenna type         Dipole
Polarization         Linear
Peak gain            2.0 dBi typical
Impedance            50 ohm nominal
VSWR                  2.0:1 maximum
```

Datasheet network-analyzer markers：

```text
5.25 GHz return loss  -20.612 dB
5.25 GHz VSWR          1.2027
```

因此 5.25 GHz 位於 VERT2450 的 5.15–5.35 GHz保證頻段內，而且比
4.95 GHz 更符合這支天線的規格。這是 antenna matching evidence，不是
HELIX link budget、ADC headroom或OTA success的保證。

## 3. Bandwidth gate

`n_re=145` 形成：

```text
145 × 12 = 1740 active subcarriers
```

BW high：

```text
1740 × 240 kHz = 417.6 MHz
edges = 5250 ± 208.8 MHz = 5041.2-5458.8 MHz
```

雖然這組 edges 仍在 XM655 HFB 5–6 GHz path內，但超出 VERT2450
5.15–5.35 GHz規格，因此 runner明確拒絕：

```text
5p25-hfb-5to6 + BW_MODE_HIGH
```

BW low：

```text
1740 × 30 kHz = 52.2 MHz
edges = 5250 ± 26.1 MHz = 5223.9-5276.1 MHz
```

這組 edges 同時落在：

```text
XM655 HFB path        5000-6000 MHz
VERT2450 operating    5150-5350 MHz
RFDC Nyquist zone 3   3932.16-5898.24 MHz
```

## 4. RFDC expected values

RFDC sample rate固定：

```text
Fs = 3932.16 MHz
```

Odd-zone request及folding：

```text
DAC requested       +5250 MHz
DAC effective       +1317.84 MHz
ADC requested       -5250 MHz
ADC effective       -1317.84 MHz
Nyquist API value   1 (odd; includes physical zone 3)
```

Host dry-run計算的48-bit expected NCO words：

```text
DAC expected NCO word  0x55CC00000000
ADC expected NCO word  0xAA3400000000
```

這些是 preflight readback的expected values。只有未來實際 preflight才能
取得 actual register values；dry-run的 actual fields保持零且不可誤稱為
hardware PASS。

## 5. Artifact root與hashes

5.25 GHz使用獨立 root，不覆寫原始 `matlab/TX_data`，也不共用4.95 GHz
的 MAT檔案：

```text
matlab/TX_data_BW_LOW_5P25/QPSK/N_RE_145_RATE_490/
```

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `slotFR2_CH1_SSB_TX1.txt` | 10,378 | `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175` |
| `slotFR2_CH1_7.2x_TX1.txt` | 313,960 | `fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c` |
| `slotFR2_CH1_NRE145.mat` | 7,749 | `01267adb33526421a75eb3ff9f3262e7823533ddd70dde86bfd629e1d309dd7d` |

SSB與TX7.2x是frequency-grid payload，因此在MATLAB證明PDSCH、DM-RS、
PT-RS indices不隨SCS改變後，從已驗證source做byte-identical reuse。
新的MAT reference則明確使用SCS=30 kHz，並移除stale BW-high/time-domain
metadata。

Profile：

```text
experiments/waveform_profiles/
  5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json
```

Profile SHA-256：

```text
b7f43be67c57a2c31002752a397b46807c2687d214a845472f91600d2a8bd9ad
```

MATLAB validation report：

```text
experiments/waveform_profiles/
  5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6_matlab_validation.json
```

Validation report SHA-256：

```text
567710f887ec26a5df2d17107fb610b38c543abcdb86997ffcc0819c1aa7fd1f
```

## 6. Host-only commands

重新驗證既有 artifacts，不覆寫report：

```bash
matlab -batch \
  "cd('/home/lab609/HELIX_Project_My_Develope/matlab'); validate_5p25_bw_low_profile"
```

Build與targeted tests：

```bash
cd /home/lab609/HELIX_Project_My_Develope
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build -j2 --target experiment_runner

python3 tests/experiment_runner_5p25_bw_low_profile_tests.py \
  build/experiment_runner \
  experiments/waveform_profiles/5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json

python3 tests/operator_campaign_5p25_tests.py \
  build/experiment_runner \
  experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  .
```

Operator-facing dry-run：

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run

./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

已完成的dry-run：

```text
results/operator_campaigns/20260729/
  F01_5p25_bw_low_qpsk490_tx7_2x_rx6/
  20260729_222217_F01_5p25_bw_low_qpsk490_tx7_2x_rx6_
  host_validation_rf5250_rxSPLIT6_txSPLIT7_2x/
```

Manifest確認：

```text
dry_run=true
transmitted_waveforms=0
profile=5p25-hfb-5to6
waveform_profile_validation_status=PASS_HOST_ONLY
expected_rx_bytes_per_packet=2904
waveform_catalog_sha256=843f0866d4d95fdaeae1b7f4f2bab1bf4ab291f48134966521fdcce3d002bcb4
```

先前`20260729_221456...`與`20260729_222001...` dry-runs亦保留不覆寫；
上列`222217` capture是catalog同步、preflight RX enable/fail-safe流程完成
並重新build後的final host-validation record。

## 7. Future Gate 2：zero-TX RFDC preflight

先只顯示命令：

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-preflight
```

未來只有在以下條件全部完成後才能另行授權：

- 2.4 GHz campaign prerequisites已完成。
- 板子斷電後改接 XM655 `HFB DAC 5-6 GHz`與`HFB ADC 5-6 GHz`。
- VERT2450、極化、距離、方向與exact port labels已記錄。
- UART顯示SD initialization successful。
- Operator提供新的boot session ID。

實際 preflight形式，現在只作文件保存：

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_HFB_5TO6_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='operator_assigned_session_id' \
HELIX_RUN_NOTE='VERT2450 x2; vertical/vertical; spacing_cm=...; height_cm=...; orientation=...; TX port=HFB DAC 5-6 GHz ...; RX port=HFB ADC 5-6 GHz ...; environment=...; power_cycle=...' \
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --execute-preflight F01_5p25_bw_low_qpsk490_tx7_2x_rx6
```

Preflight：

- 會連接RFSoC並program/read back RFDC。
- 不載入SSB。
- 不載入TX waveform。
- `transmitted_waveforms=0`。
- RFDC readback後會短暫assert一次RX enable control；不啟動streamer，也不
  capture data。runner隨即把RX恢復為disabled fail-safe狀態，不讓preflight
  process結束後留下未受控的active RX state。
- 不會自動進入pilot。

## 8. Future Gate 3：5-packet pilot

先只顯示命令：

```bash
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --print-pilot
```

只有preflight PASS且operator再次授權後，才可執行：

```bash
HELIX_RF_PATH_CONFIRMED=YES \
HELIX_HFB_5TO6_PATH_CONFIRMED=YES \
HELIX_SD_INITIALIZATION=successful \
HELIX_BOOT_SESSION_ID='same_or_new_operator_assigned_session_id' \
HELIX_RUN_NOTE='VERT2450 x2; vertical/vertical; spacing_cm=...; height_cm=...; orientation=...; TX port=HFB DAC 5-6 GHz ...; RX port=HFB ADC 5-6 GHz ...; environment=...; power_cycle=...' \
./experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh \
  --execute-pilot F01_5p25_bw_low_qpsk490_tx7_2x_rx6
```

Pilot的最大TX count：

```text
1 priming + 5 measured = 6 waveforms
```

Runner不加入per-packet RX rearm，不自動repeat，也不自動啟動下一cell。

## 9. Pilot pass/fail

Strict PASS：

```text
Transport       5/5
RX bytes        2904 per packet
UDP shape       one complete 2904-byte datagram per packet
RX6 CRC         5/5
Aggregate BER   0
Per-packet BER  0
RFDC readback   requested profile matches
Desync          none
Decoder error   none
```

單次FAIL仍只描述該次capture。先保存結果並依既定原則exact repeat一次；
只有可重現時才展開RF/CFR/decoder/transport分析。

## 10. Current compatibility boundary

目前5.25 GHz只allow-list：

```text
QPSK × 490/1024 × n_re145 × TX7.2x × RX6 × BW_MODE_LOW
```

以下均blocked：

- 5.25 GHz + `BW_MODE_HIGH`。
- generic BW-low而沒有exact profile。
- 未確認HFB 5–6 physical ports的hardware access。
- 其他modulation。
- 其他code rate。
- 其他TX/RX split。
- accelerator-only artifact。

Pilot PASS後才能重新產生5.25 GHz compatibility matrix；目前不能建立或執行
parameter sweep。
