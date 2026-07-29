# Direct-RF 2.4 GHz OTA TX/RX split matrix

Date: 2026-07-18 (Asia/Taipei)

## Fixed conditions

- RF environment: OTA, no conducted cable and no inline attenuator
- RF profile: 2.4 GHz MFB, DAC NCO -2400 MHz, ADC NCO +2400 MHz
- RFDC programming: Nyquist Zone 2, two passes, 100 ms settle after each stage
- PHY: QPSK, `n_re=145`, code rate `490/1024`, BW high
- Traffic: one priming TX followed by five measured packets per cell
- Execution: each cell was a separate process; no `experiment_runner` was used
- Host: `enp2s0=192.168.5.1/24`, MTU 9000, 10 Gb/s, 128 MiB socket buffers

Strict PASS means five packets were received and every decoded packet had zero
bit errors. CRC must also pass where the existing decoder exposes a CRC result.
Transport count alone is not considered a PHY pass.

## Result matrix

| RX \\ TX | SPLIT7_3 | SPLIT7_2 | SPLIT7_2x | SPLIT8 |
|---|---|---|---|---|
| **SPLIT6** | **FAIL**: 5/5, CRC 0/5, BER 53577/107520 | **FAIL**: 5/5, CRC 2/5, BER 25088/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 |
| **SPLIT7_3** | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 |
| **SPLIT7_2** | **FAIL**: 5/5, CRC 0/5, BER 53736/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 | **PASS**: 5/5, CRC 5/5, BER 0/107520 |
| **SPLIT7_2x** | **FAIL**: 4/5, BER 2/86016 among received packets | **FAIL**: 5/5, BER 30652/107520 | **PASS**: 5/5, BER 0/107520 | **FAIL**: 5/5, BER 52413/107520 |
| **SPLIT8** | **PASS**: 5/5, BER 0/107520, mean SNR 13.23 dB | **FAIL**: 5/5, BER 3618/107520, mean SNR 13.77 dB | **FAIL**: 5/5, BER 28/107520, mean valid SNR 15.53 dB | **FAIL**: 5/5; packets 0/1/3 caused decoder index errors and packets 2/4 had about 50% BER |

Strict result: **11/20 cells passed**.

Transport result: **19/20 cells received 5/5 packets**. The remaining cell,
TX SPLIT7_3 / RX SPLIT7_2x, received packets 1 through 4 and timed out on
packet 0.

## Decoder notes

- SPLIT6, SPLIT7_3, and SPLIT7_2 results include the CRC status exposed by
  their MATLAB decoding path.
- The existing SPLIT7_2x decoder reports BER but not a separate CRC summary.
- The existing SPLIT8 decoder needed two execution-time-only corrections:
  `1:size(...)` was evaluated as `1:numel(...)`, and a negative linear SNR
  estimate was recorded as `NaN` instead of aborting `pow2db`. The source
  decoder file was not modified.
- TX SPLIT7_3 / RX SPLIT7_2x missed raw `Packet_0.bin`. Its received packets
  1-4 were mapped to temporary sequential names only for decoder execution;
  the saved raw files were not renamed or changed.
- TX SPLIT8 / RX SPLIT8 is a decoder-level failure as well as a bit-error
  failure. It must not be reported as successful merely because five files
  were captured.

## Interpretation boundary

This is one five-packet snapshot per cell, not a stability study. In
particular, TX SPLIT7_3 / RX SPLIT6 had passed in the immediately preceding
standalone OTA trial but failed CRC in this matrix run. Therefore the matrix
shows current repeatability problems; it does not yet prove that every failed
split pair is intrinsically unsupported.

Raw packets are under:

`matlab/RX_data/20260718_ota_2p4_nre145_split_matrix_no_attenuator/`

Per-cell console logs and decoder summaries are under this result directory.
