# Direct-RF 2.4 GHz LDPC packing exclusion test — 2026-07-17

## Question

Does zero-padding the unused `Em1`/`nZeros` LDPC register fields and using
well-defined unsigned shifts eliminate the `n_re=73` one-of-five delivery
pattern?

## Temporary host-only change

- `set_rx_ldcp_param()` padded `Em1` and `nZeros` to six zero-initialized
  entries before packing.
- Every packed field was promoted to `uint64_t` before shifting and then
  explicitly truncated to the 32-bit register word.
- No BOOT.bin, bitstream, RFDC profile, waveform, attenuation, priming,
  scheduler, split, or per-packet reset setting was changed.
- Patched runner SHA-256:
  `a495161371acc10dff4d7feb48781bfba4d6aa3dd6e71fd7d8a4f2ca59ff1d1f`

## Fixed hardware and experiment conditions

- Continuously powered board
- 2.4 GHz MFB conducted path, 20 dB attenuation
- RFDC programming: two passes, 100 ms settle
- QPSK, rate `490/1024`, TX `SPLIT7_3`, RX `SPLIT6`
- One priming TX, non-realtime scheduling
- Five counted packets, 100 us inter-packet delay
- No per-packet reset, re-arm, or reconfiguration

## Patched A/B/A result

| Sequence | `n_re` | Delivery | MATLAB validation |
|---|---:|---:|---|
| A1 | 145 | 5/5 | Five CRC-24A PASS; BER 0/107520 |
| B | 73 | 1/5 | Packet 0 CRC-24A PASS; BER 0/10760; packets 1-4 timed out |
| A2 recovery | 145 | 5/5 | Five CRC-24A PASS; BER 0/107520 |

Result directories:

- `20260717_221003_directrf_2p4_ldpcfix_A1_nre145_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`
- `20260717_221024_directrf_2p4_ldpcfix_B_nre73_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`
- `20260717_221047_directrf_2p4_ldpcfix_A2_nre145_recovery_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`

## Interpretation

The LDPC packing defect is real, but correcting it did not change the observed
`n_re=73` delivery behavior. It is therefore not a sufficient explanation for
the one-of-five result under this condition. The valid first packet still
passes CRC with zero BER, while returning to `n_re=145` immediately restores
strict five-of-five delivery.

The next diagnosis should return to the other settings coupled to `n_re`:
synchronization/acquisition, waveform and slot length, stream-manager transfer
boundaries, and dynamic-buffer behavior.

## Recovery

The temporary LDPC source patch was reversed after the A/B/A test. The original
pinned runner binary was restored with SHA-256:
`d5d5e0c52d026c58e66fe0228082275ff6e862d14613b474a9dd617d11a0f5a8`.

One build-system caveat is recorded for reproducibility: compiling the patched
library also rebuilt a newer dirty-worktree `experiment_runner.cpp` object, so
the patched executable is not byte-identical to the earlier pinned runner plus
only one linked-object change. All three cells in this exclusion sequence used
the same patched executable, and the complete `5/5 -> 1/5 -> 5/5` behavior was
nevertheless reproduced exactly.
