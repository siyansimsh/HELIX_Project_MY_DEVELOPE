# P02 2.4 GHz OTA paired decision

## Locked profile

- Controlled-indoor LOS OTA, 2.4 GHz MFB, no inline attenuator
- TX/RX: `SPLIT7_2x` / `SPLIT7_2x`
- 16QAM, `n_re=145` (`1740` active subcarriers)
- `code_rate=490/1024`, `BW_MODE_HIGH`
- One priming waveform, continuous RX, 10 ms initial RX settle
- Five measured packets, expected RX7.2x grid size 97,440 bytes

Runner, waveform, MAT reference, catalog and analyzer hashes were unchanged
between the two captures. The repeat changed only its unique run name and
replicate metadata.

## Side-by-side result

| Metric | Pilot 1 | Same-session exact repeat 1 |
|---|---:|---:|
| Transport | 5/5 | 5/5 |
| Complete 97,440-byte grids | 5/5 | 5/5 |
| CRC pass | 0/5 | 0/5 |
| Wrong bits | 3503/215160 | 14425/215160 |
| Aggregate BER | 1.6280907% | 6.7043131% |
| SNR* range | 12.88–18.59 dB | 4.53–19.04 dB |
| Strict PHY PASS | FAIL | FAIL |

### Exact-repeat packet detail

| Packet index | Bytes | Wrong bits / 43032 | BER | CRC | SNR* |
|---:|---:|---:|---:|---|---:|
| 0 | 97440 | 7467 | 17.3522% | FAIL | 4.53 dB |
| 1 | 97440 | 64 | 0.1487% | FAIL | 18.27 dB |
| 2 | 97440 | 22 | 0.0511% | FAIL | 18.02 dB |
| 3 | 97440 | 92 | 0.2138% | FAIL | 19.04 dB |
| 4 | 97440 | 6780 | 15.7557% | FAIL | 6.56 dB |

`SNR*` is the unit-normalized DM-RS noise-derived software estimate, not a
calibrated RF SNR.

## Formal decision

The operator-declared stop condition was:

> If the same-session exact repeat remains CRC 0/5, stop pursuing an
> incidental PASS and finalize the result at the current OTA operating point.

That condition is met. P02 is therefore finalized as:

`TRANSPORT_STABLE__STRICT_PHY_REPRODUCIBLE_FAIL_AT_CURRENT_OTA_OPERATING_POINT`

This label applies to the recorded setup and operating point. It does not claim
that 16QAM/490 is permanently unsupported by HELIX or by every OTA geometry.

No further P02 repeat, P03, parameter sweep, or other hardware TX was executed
after this decision.

## Next-stage gate

P03 16QAM/900 is not a useful immediate escalation because the lower-rate
16QAM/490 gate did not pass. Per the campaign sequence, the next independent
stage is the bounded 5.25 GHz BW-low QPSK/490 campaign:

1. Power down and move TX/RX to the XM655 HFB 5–6 GHz physical ports.
2. Reboot and confirm UART `SD initialization successful`.
3. Record exact port labels, boot session ID, antenna geometry and polarization.
4. Execute the zero-TX RFDC preflight.
5. Only after preflight PASS, authorize the five-packet F01 pilot separately.
