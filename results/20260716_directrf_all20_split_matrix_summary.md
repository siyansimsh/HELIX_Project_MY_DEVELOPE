# Direct-RF all-split loopback smoke test

- Date: 2026-07-16 (Asia/Taipei)
- RF path: DAC 0 / Tile 228 through LFB and 20 dB attenuator to ADC 0 / Tile 226 through LFB
- Host: `enp2s0` at `192.168.5.1/24`, MTU 9000, 10 Gb/s full duplex
- Board: `192.168.5.128`, HELIX platform version 1.0
- Fixed PHY parameters: QPSK, `n_re=145`, `rate=490/1024`, high bandwidth mode
- Streaming: one packet per combination, UDP RX MSS 8192 bytes, radio TX MSS `2^35-1`

## Result matrix

Each cell shows received/requested packets. All raw packet sizes matched the RX split's declared size.

| RX split / TX split | SPLIT7_3 | SPLIT7_2 | SPLIT7_2x | SPLIT8 |
|---|---:|---:|---:|---:|
| SPLIT6 | 1/1 PASS | 1/1 PASS | 1/1 PASS | 1/1 PASS |
| SPLIT7_3 | 1/1 PASS | 1/1 PASS | 1/1 PASS | 1/1 PASS |
| SPLIT7_2 | 1/1 PASS | 1/1 PASS | 1/1 PASS | 1/1 PASS |
| SPLIT7_2x | 1/1 PASS | 1/1 PASS | 1/1 PASS | 1/1 PASS |
| SPLIT8 | 1/1 PASS | 1/1 PASS | 1/1 PASS | 1/1 PASS |

## Expected and observed packet sizes

| RX split | Expected bytes | Observed in every TX combination |
|---|---:|---:|
| SPLIT6 | 2,904 | 2,904 |
| SPLIT7_3 | 91,088 | 91,088 |
| SPLIT7_2 | 91,088 | 91,088 |
| SPLIT7_2x | 97,440 | 97,440 |
| SPLIT8 | 123,792 | 123,792 |

## End-to-end payload validation

The four SPLIT6 RX packets were decoded with MATLAB 5G Toolbox against the known transmitted transport block:

| RX split | TX split | CRC | BER |
|---|---|---:|---:|
| SPLIT6 | SPLIT7_3 | 0 | 0 / 21,504 |
| SPLIT6 | SPLIT7_2 | 0 | 0 / 21,504 |
| SPLIT6 | SPLIT7_2x | 0 | 0 / 21,504 |
| SPLIT6 | SPLIT8 | 0 | 0 / 21,504 |

Total SPLIT6 BER: **0 / 86,016**.

The higher RX splits expose intermediate PHY representations. In this smoke test they were validated for successful transport and exact payload length, not claimed as transport-block BER results.

## Raw results

The 20 result directories match:

`results/20260716_*_directrf_all20_rx*_tx*_20db/`

The separate baseline preflight is:

`results/20260716_001844_directrf_matrix_preflight_rx6_tx73_20db/`
