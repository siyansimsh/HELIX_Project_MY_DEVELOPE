# P02 2.4 GHz OTA final three-capture decision

## Scope

This report adds the operator-authorized final exact repeat to the two earlier
P02 captures. The authorization explicitly overrode the earlier two-capture
stop point for this one final run only.

All three captures used:

- 2.4 GHz MFB controlled-indoor LOS OTA, no inline attenuator
- TX7.2x/RX7.2x
- 16QAM, `n_re=145`, `code_rate=490/1024`, `BW_MODE_HIGH`
- One priming waveform, continuous RX, 10 ms initial RX settle
- Five measured packets, 97,440 expected RX7.2x bytes per packet
- Identical runner, SSB, TX waveform, MAT reference, catalog and analyzer hashes

Only the unique run name and replicate metadata changed.

## Three-capture comparison

| Capture | Transport | CRC | Aggregate BER | SNR* range | Strict PHY |
|---|---:|---:|---:|---:|---|
| Pilot 1 | 5/5 | 0/5 | 1.6280907% | 12.88–18.59 dB | FAIL |
| Exact repeat 1 | 5/5 | 0/5 | 6.7043131% | 4.53–19.04 dB | FAIL |
| Final exact repeat 2 | 5/5 | 0/5 | 9.8034021% | 4.16–16.08 dB | FAIL |
| Combined | 15/15 | 0/15 | 6.0452686% | 4.16–19.04 dB | FAIL |

### Final exact repeat 2 packet detail

| Packet index | Bytes | Wrong bits / 43032 | BER | CRC | SNR* |
|---:|---:|---:|---:|---|---:|
| 0 | 97440 | 8082 | 18.7814% | FAIL | 4.16 dB |
| 1 | 97440 | 6374 | 14.8122% | FAIL | 8.09 dB |
| 2 | 97440 | 4326 | 10.0530% | FAIL | 11.04 dB |
| 3 | 97440 | 857 | 1.9915% | FAIL | 16.08 dB |
| 4 | 97440 | 1454 | 3.3789% | FAIL | 14.01 dB |

`SNR*` is a unit-normalized DM-RS noise-derived software estimate, not a
calibrated RF SNR.

## Final decision

The RX7.2x transport contract is stable: all 15 measured grids were received at
the exact 97,440-byte size. Strict PHY decoding did not pass any packet across
three same-profile captures.

Final classification:

`TRANSPORT_STABLE__STRICT_PHY_REPRODUCIBLE_FAIL_AT_CURRENT_OTA_OPERATING_POINT`

The result is bounded to the recorded OTA geometry and operating point. It does
not claim permanent incompatibility of 16QAM/490.

P02 is now closed. No further P02 repeat, P03, or other hardware TX was executed
after the final repeat. The next stage remains the separately gated 5.25 GHz
BW-low QPSK/490 campaign, beginning with physical HFB 5–6 GHz port transition
and a zero-TX RFDC preflight.
