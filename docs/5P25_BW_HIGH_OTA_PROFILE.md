# 5.25 GHz BW_MODE_HIGH OTA Profile

日期：2026-07-30
狀態：`HOST_VALIDATED_NOT_AUTHORIZED`

## Decision

本 profile 採用 operator 於 2026-07-30 指定的 VERT2450 使用假設：
`4.9–5.9 GHz`。這取代先前文件中僅以 `5.15–5.35 GHz` 作為 5.25 GHz
campaign operational gate 的限制；先前 BW-low 的 result 與文件保留為
歷史記錄，並不被覆寫。

這是 operator-provided deployment assumption，不是本 repository 對全頻段
antenna gain、matching、EIRP、法規適用性、ADC headroom 或 OTA 成功率的獨立
量測／保證。任何 live transmission 仍要求所在地規範與實驗室授權均已滿足。

## Exact five-packet pilot

```text
RF center            5250 MHz
XM655 path           HFB 5-6 GHz DAC/ADC
RFDC                 Nyquist zone 3; API odd parity/value 1
RFDC sample rate     3.93216 GSPS (bitstream-fixed)
Bandwidth            BW_MODE_HIGH / SCS 240 kHz
n_re                 145 HELIX grid units = 1740 active subcarriers
Nominal grid         417.6 MHz; 5041.2-5458.8 MHz
TX/RX                SPLIT7_2x / SPLIT6
Modulation           QPSK
LDPC code_rate       490/1024
Expected RX6 payload 2904 bytes per packet
Timing               one priming waveform; 10 ms initial RX settle;
                     five measured packets
```

The occupied high-mode grid is completely within the selected XM655 HFB
5-6 GHz path. It is accepted under the operator-provided 4.9–5.9 GHz antenna
assumption. No BW-low waveform, empty vector, or alternate modulation/rate
artifact is permitted.

## Waveform and RF boundaries

The runner uses the existing normal high-mode catalog selector:

```text
matlab/TX_data/QPSK/N_RE_145_RATE_490/
  slotFR2_CH1_SSB_TX1.txt
  slotFR2_CH1_7.2x_TX1.txt
  slotFR2_CH1_NRE145.mat
```

Their SHA-256 values are pinned by the launcher. A `--waveform-profile` is
intentionally absent: exact profiles are reserved for the separate BW-low
path, and the runner rejects an attempt to combine one with `BW_MODE_HIGH`.

## Host-only review

```bash
./experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh \
  --print-dry-run

./experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh \
  --dry-run
```

Both forms are host-only; they neither connect to nor control the RFSoC.

## Hardware gates and stop point

Before a separately authorized preflight or pilot, the operator must record
the actual antenna geometry/polarization, confirm the physical XM655 HFB
5-6 GHz DAC and ADC ports, SD initialization, boot-session ID, and the indoor
environment. The launcher requires both physical gates:

```text
--rf-path-confirmed
--hfb-5to6-path-confirmed
```

The next hardware action, if explicitly authorized, is zero-TX preflight—not
the pilot. A successful preflight does not auto-run the five-packet pilot; a
pilot does not auto-run a repeat, sweep, MP4, or sensing experiment.

Machine-readable declaration:
`experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6_profile.json`.

## 2026-07-30 F02 timing correction

F02 zero-TX preflight passed, but its pilot produced 0/5 `timeout_no_data`.
This is not a valid 5.25 GHz compatibility result: F02 used the generic runner
order rather than the source-of-truth `directrf_OTA_loopback_test.cpp` order.
F02T is the replacement host-validated control. It preserves RF, waveform,
split and PHY, and changes only the host sequence to:

```text
digital configuration → SSB load → RFDC two-pass/100-ms settling
→ 10-ms wait → priming TX → RX enable → immediate measured Packet 0
```

F02T has not transmitted. Its operator command is
`experiments/campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order.sh`.
