# Direct-RF 2.4 GHz `n_re` A/B/A comparison — 2026-07-17

## Fixed conditions

- Continuously powered board; no power-cycle boundary was asserted
- Operator-confirmed unchanged XM655 MFB conducted path
- 20 dB attenuation
- 2.4 GHz, Nyquist zone 2
- QPSK, rate `490/1024`, TX `SPLIT7_3`, RX `SPLIT6`
- One uncounted priming TX before RX enable
- Non-realtime host scheduling
- Five counted packets, 100 us inter-packet delay
- No per-packet reset, RX re-arm, digital reconfiguration, or RFDC refresh
- RFDC configured once per runner session with 2 passes and 100 ms per stage
- Official pinned runner SHA-256: `d5d5e0c52d026c58e66fe0228082275ff6e862d14613b474a9dd617d11a0f5a8`

Only the `n_re`-selected radio configuration and associated TX/reference
waveform set changed.

## A/B/A results

| Sequence | `n_re` | Delivery | CRC / BER |
|---|---:|---:|---|
| A1 | 145 | **5/5** | Five CRC-24A PASS; BER **0/107520** |
| B | 73 | **1/5** | Packet 0 CRC-24A PASS; BER **0/10760**; packets 1-4 timed out |
| A2 recovery | 145 | **5/5** | Five CRC-24A PASS; BER **0/107520** |

Result directories:

- A1: `20260717_211111_directrf_2p4_nre145_priming1_nonrealtime_control_rf2400_rxSPLIT6_txSPLIT7_3`
- B: `20260717_211359_directrf_2p4_nre_ab_B73_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`
- A2: `20260717_211427_directrf_2p4_nre_ab_A2_145_recovery_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`

## Artifact and sizing comparison

| Item | `n_re=73` | `n_re=145` |
|---|---:|---:|
| Occupied subcarriers (`n_re * 12`) | 876 | 1740 |
| Nominal occupied bandwidth at 120 kHz SCS | 105.12 MHz | 208.8 MHz |
| SSB samples / bytes | 2016 / 4032 | 2016 / 4032 |
| SSB SHA-256 | `2620454e...f74175` | `2620454e...f74175` |
| TX samples / bytes | 1316 / 2632 | 2736 / 5472 |
| RX SPLIT6 bytes | 1408 | 2904 |
| TX waveform SHA-256 | `7edb5eb3...bb006` | `0b28bd0a...8b306` |

The priming SSB is byte-for-byte identical between A and B. Therefore the A/B
difference is not caused by a different priming waveform.

## Supported conclusion

Under the tested 2.4 GHz, 20 dB MFB condition, the `n_re`-associated waveform
and radio configuration is a reproducible determinant of sustained packet
delivery. Returning from `n_re=73` to `n_re=145` immediately restores strict
5/5 delivery, so the B failure is not explained by a persistent board, BOOT,
wiring, attenuation, scheduler, or UDP-link failure.

This comparison does **not** identify occupied RF bandwidth as the sole root
cause. Changing `n_re` also changes `num_sc`, transport-block/LDPC sizing,
TX/RX transfer sizes, dynamic-buffer parameters, and multiple PHY register
values. The next diagnosis should compare those derived settings and the
stream-manager transfer-size behavior before changing BOOT.bin or adding a
per-packet reset workaround.

## LDPC packing follow-up

A temporary host-side fix zero-padded the unused `Em1`/`nZeros` fields and used
well-defined unsigned register shifts. Under the same fixed conditions, the
patched runner again produced `n_re 145 -> 73 -> 145 = 5/5 -> 1/5 -> 5/5`;
all received packets passed CRC with zero BER. The patch was then reversed and
the pinned runner restored. This excludes the LDPC packing defect as a
sufficient explanation for the `n_re=73` one-of-five behavior, although the
defect remains a valid independent software issue. See
`results/20260717_directrf_2p4_ldpc_padding_ab.md`.

## RX acquisition and TX split isolation follow-up

The next diagnostics kept the same powered board, 2.4 GHz MFB conducted path,
20 dB attenuation, QPSK, rate `490/1024`, one priming TX, and non-realtime
runner sequence. Temporary source changes that did not improve `n_re=73` were
reversed immediately, and the pinned runner binary was restored afterward.

| Diagnostic | Result | Supported interpretation |
|---|---:|---|
| RX trigger armed 2 ms before TX | 1/5 | Host RX-trigger ordering is not sufficient to explain the loss. |
| `n_re=73` dynamic-buffer threshold forced to the `n_re=145` value | 1/5 | The tested threshold difference is not sufficient to explain the loss. |
| RX moved upstream to SPLIT7_3 | 1/5 | Demapper/LDPC and later RX blocks are not required for the failure. |
| RX moved upstream to SPLIT8, immediately after SSB acquisition | 1/5 | Later RX processing and the 176-beat (1408-byte) SPLIT6 transfer are not required for the failure. |
| `n_re=145`, TX SPLIT7_3, RX SPLIT8 control | 5/5 | The SPLIT8 acquisition/capture path itself supports sustained delivery. |
| `n_re=73`, TX SPLIT8, RX SPLIT8 | 5/5 | RFDC, conducted RF path, SSB acquisition, and downstream TX path support sustained `n_re=73`. |
| `n_re=73`, TX SPLIT7_2, RX SPLIT8 | 5/5 | Grid builder/OFDM/downstream path supports sustained `n_re=73`; bypassing the TX nrPDSCH mapper removes the failure. |

The TX split comparison localizes the reproducible 1/5 behavior to the stage
that is present in TX SPLIT7_3 and bypassed by TX SPLIT7_2: the `nrPDSCH`
symbol-mapper/wrapper boundary. The result is not consistent with exhausted
host data: every counted iteration retransmits the same waveform, and the
same `n_re=73` waveform/configuration produces 5/5 when the mapper is bypassed.

Additional negative tests were retained for audit:

- Forcing the mapper `leftBits` value from 62 to 0 did not improve 1/5.
- Sending five waveform copies under one TX transfer still produced only one
  logical output slot; the wrapper supplies a slot trigger only at a transfer
  boundary, so payload quantity alone does not create additional slots.
- Repeating only `changeTXsplit` before later packets did not improve 1/5.
  That test also clears TX-block AXI configuration registers, so it is not a
  valid standalone recovery method.
- Moving the nominal `n_re=73` TLAST lane from the final lane to an earlier
  lane did not improve 1/5; a final-lane-only off-by-one is therefore not a
  sufficient explanation.

The exact internal condition is not yet proven because `nrPDSCH_top/busyOut`,
input/output handshakes, and `symbolsOut_TLAST` are not exposed to the host in
the current bitstream. The strongest supported hypothesis is a configuration-
dependent mapper completion/re-arm boundary. Confirming the exact RTL signal
requires an ILA or a host-visible status register; it does not require changing
the physical RF path. The already demonstrated host recovery remains
`initPlatform` plus complete digital reconfiguration and SSB reload between
packets, without per-packet RFDC programming.

### Why this is not a "smaller payload was exhausted" result

The runner does not divide one finite n73 payload across five logical packets.
Each counted iteration issues a new firmware `triggerTX` and sends the complete
2632-byte n73 waveform; the RX command likewise requests one complete
1408-byte SPLIT6 output packet each time.  The n73 RX transfer is 176 AXI
64-bit beats and n145 is 363 beats.  A direct test forced the n73 dynamic-
buffer threshold to the n145 value and remained 1/5.  More decisively, the
n73 TX-SPLIT7_3 failure is already present at RX SPLIT8, before the SPLIT6
176-beat capture boundary exists.

A static review of `nrPDSCH_top.vhd` identifies the most relevant control
contract for the next hardware-visible check: its state machine enters BUSY
after input `TVALID`, and returns to WAIT only when mapper output
`TLAST && TVALID` is seen.  It does not expose BUSY/TLAST to software and it
does not qualify either state transition with AXIS `TREADY`.  This is a
plausible re-arm defect, but is **not yet a proven root cause**: the active
BOOT image has not been changed and no RTL rebuild has been performed.

### Scope decision: use n145 as the experiment baseline

An AXIS-handshake correction was prepared and passed isolated VHDL analysis,
but it was never deployed or tested in a bitstream.  Because the research goal
is platform-based TX/RX validation rather than repair of the platform RTL, that
candidate change was reverted.  The original FPGA source and active BOOT image
remain unchanged.

Use `n_re=145` for subsequent experiments: it is the demonstrated stable
baseline (5/5 packets, CRC PASS, BER 0).  Treat `n_re=73` with TX SPLIT7_3 as a
known unsupported/unstable configuration in this setup.  The evidence above is
retained so the mapper re-arm hypothesis can be investigated later without
blocking the main experiment plan.

Key evidence directories:

- `20260717_225221_directrf_2p4_diag_rx_prearmed_nre73_priming1_rf2400_rxSPLIT6_txSPLIT7_3`
- `20260717_225428_directrf_2p4_diag_nre73_threshold_as145_rf2400_rxSPLIT6_txSPLIT7_3`
- `20260717_225656_directrf_2p4_diag_nre73_rxsplit7_3_upstream_rf2400_rxSPLIT7_3_txSPLIT7_3`
- `20260717_225731_directrf_2p4_diag_nre73_rxsplit8_ssbacq_rf2400_rxSPLIT8_txSPLIT7_3`
- `20260717_225754_directrf_2p4_control_nre145_rxsplit8_ssbacq_rf2400_rxSPLIT8_txSPLIT7_3`
- `20260717_230202_directrf_2p4_diag_nre73_txsplit8_rxsplit8_rf2400_rxSPLIT8_txSPLIT8`
- `20260717_230225_directrf_2p4_diag_nre73_txsplit7_2_rxsplit8_rf2400_rxSPLIT8_txSPLIT7_2`
- `20260717_230745_directrf_2p4_diag_nre73_txsplit_reset_per_packet_rxsplit8_rf2400_rxSPLIT8_txSPLIT7_3`
- `20260717_231220_diag_tx_burst_directrf_2p4_nre73_rxsplit8_rf2400_rxSPLIT8_txSPLIT7_3`
- `20260717_231443_directrf_2p4_diag_nre73_mapper_leftbits58_rxsplit8_rf2400_rxSPLIT8_txSPLIT7_3`
