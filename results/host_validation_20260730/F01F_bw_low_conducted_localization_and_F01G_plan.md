# F01F BW-low conducted localization — 2026-07-30

## Scope

`F01F` was the authorized, single live discriminator.  It used the XM655 MFB
2.4 GHz conducted SMA path with the operator-confirmed 20 dB inline
attenuator, QPSK, `n_re=145`, `code_rate=490/1024`, `BW_MODE_LOW`, TX7.2x,
and RX8.  The command transmitted one RX-invisible priming waveform and one
RX-visible measured waveform.  No follow-on TX was executed.

Result directory:

`results/operator_campaigns/20260730/F01F_2p4_bw_low_conducted_rx8/20260730_041826_F01F_2p4_bw_low_conducted_rx8_diagnostic1_rf2400_rxSPLIT8_txSPLIT7_2x`

## Result

| Item | Result |
| --- | --- |
| RX8 expected bytes | 123,792 |
| Priming / measured TX | 1 / 1 |
| RX8 received packets | 0 / 1 |
| Transport condition | `timeout_no_data`, not a partial datagram or socket-overflow result |
| RFDC raw readback | PASS |
| PL configuration readback | PASS for all 28 checked registers, including low-BW TX upsample, RX filter, and RX SSB controls |
| SSB LBM length readback | PASS (`0x0006007E`) |

The result removes OTA geometry, antenna coupling, 5/6/7.2x decoding, LDPC,
CRC, and BER from the immediate failure boundary.  RX8 only exports a slot
after the SSB PSS-energy event drives `packet_sync`; no UDP payload therefore
places the absence before OFDM/equalization/demapping/LDPC.

## What register readback does and does not prove

The low-BW control bits reached the expected PL registers.  This is strong
evidence against a host *write/readback* mismatch.  It does not prove that
the active bitstream's low-BW waveform reaches the PSS detector, nor that the
SSB LBM payload has completed its asynchronous firmware DMA transaction
before the first TX trigger.

## Concrete host-control ordering candidate

The bare-metal `loadSSB` implementation ACKs the host **before** it sleeps,
receives the data UDP payload, and runs the LBM DMA.  The original
`directrf_OTA_loopback_test.cpp` calls `load_SSB()` before its two RFDC passes,
so it naturally places roughly 400 ms between upload initiation and its first
TX trigger.  The campaign runner loads SSB after the RFDC passes and, before
this audit, had no guaranteed post-load wait before its priming trigger.

This is an evidence-based candidate, not a completed root-cause claim:
the LBM length register proves the configured length, not payload completion
or the PSS event.

## Prepared next discriminator: F01G

`F01G_2p4_bw_low_conducted_rx8_ssb_settle` changes no RF, waveform, split, or
RTL/firmware/BOOT setting.  It adds only:

- a mandatory 20 ms wait after `load_SSB()` and before any TX;
- the same one priming plus one measured RX8 waveform;
- no post-enable RX wait, matching the original direct-loopback ordering.

Host-only build, contract tests, and dry-run passed.  The live command has
not been executed and requires a separate explicit authorization.

Interpretation:

- **F01G RX8 slot received:** strong evidence that runner-side SSB/load/start
  ordering was the causal control issue for F01F.
- **F01G remains `timeout_no_data`:** the remaining boundary is the active
  BW-low transmit/receive/PSS implementation or a source-to-BOOT mismatch;
  identifying the exact internal signal then needs an already-provisioned
  observability path or a separately authorized instrumented bitstream/ILA.
