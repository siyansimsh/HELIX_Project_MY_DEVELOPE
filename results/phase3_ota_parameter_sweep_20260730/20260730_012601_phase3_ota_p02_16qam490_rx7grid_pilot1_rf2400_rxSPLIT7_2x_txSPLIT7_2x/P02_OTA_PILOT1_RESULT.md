# P02 2.4 GHz OTA 16QAM/490 RX7.2x pilot 1

## Profile

- RF/environment: 2.4 GHz MFB, controlled-indoor LOS OTA, no inline attenuator
- TX/RX: `SPLIT7_2x` / `SPLIT7_2x`
- PHY: 16QAM, `n_re=145` (`1740` active subcarriers),
  `code_rate=490/1024`, `BW_MODE_HIGH`
- Capture: one priming waveform, 5 measured packets, continuous RX,
  10 ms initial RX settle, no per-packet rearm
- Expected RX7.2x grid: 97,440 bytes per packet

All pinned runner, SSB, TX waveform, MAT reference, catalog, analyzer and
analyzer-self-test hashes passed before live hardware access. RFDC raw register
readback matched the requested 2.4 GHz profile.

## Result

| Packet index | Observed bytes | Wrong bits / 43032 | BER | CRC | SNR* |
|---:|---:|---:|---:|---|---:|
| 0 | 97440 | 1099 | 2.5539% | FAIL | 14.61 dB |
| 1 | 97440 | 1846 | 4.2898% | FAIL | 12.88 dB |
| 2 | 97440 | 103 | 0.2394% | FAIL | 18.59 dB |
| 3 | 97440 | 174 | 0.4044% | FAIL | 18.09 dB |
| 4 | 97440 | 281 | 0.6530% | FAIL | 17.95 dB |

- Transport: 5/5 complete
- Packet size: 5/5 exactly 97,440 bytes
- Datagram shape: each packet was `11 × 8192 + 1 × 7328` bytes, with no
  `MSG_TRUNC` indication
- CRC: 0/5
- Aggregate BER: `3503/215160 = 1.6280907%`
- Strict PHY PASS: **FAIL**

`SNR*` is the unit-normalized DM-RS noise-derived estimate produced by the
software analyzer; it is not a calibrated RF SNR.

## Interpretation and stop point

The grid transport contract passed, but this capture did not establish a
strictly decodable 16QAM/490 OTA link. The first two packets were the weakest
by both SNR* and BER. Packets 2–4 improved substantially but retained nonzero
BER and CRC failure.

Classification:

`TRANSPORT_PASS__PHY_FAIL__OTA_OPERATING_POINT_BELOW_STRICT_16QAM_GATE`

This single capture does not distinguish channel variation from a repeatable
16QAM operating-point limit. Per the one-cell authorization boundary, no exact
repeat, P03, or other live TX was started automatically.
