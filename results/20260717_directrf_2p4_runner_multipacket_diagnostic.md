# Direct-RF 2.4 GHz runner multi-packet diagnostic — 2026-07-17

## Scope and fixed conditions

- Physical path: operator-confirmed XM655 MFB conducted loopback
- Physical attenuation: 20 dB, unchanged throughout this diagnostic
- RF profile: 2.4 GHz MFB, Nyquist zone 2
- PHY: TX `SPLIT7_3`, RX `SPLIT6`, QPSK, `n_re=73`, rate `490/1024`
- Initial RFDC setup per runner session: 2 passes, 100 ms after each stage
- Official runner binary was not rebuilt: SHA-256
  `d5d5e0c52d026c58e66fe0228082275ff6e862d14613b474a9dd617d11a0f5a8`

The purpose was to distinguish RF-path instability from a same-session
TX/RX/PL re-trigger problem. No attenuation change was made.

## Follow-up that supersedes the initial re-arm interpretation

Later tests reproduced the public `loopback_test.cpp` operating pattern more
closely by using `n_re=145` and one uncounted priming TX before RX enable. The
board remained continuously powered and the 20 dB MFB path was unchanged.

| Follow-up | Delivery | Decode result |
|---|---:|---|
| `n_re=145`, priming 1, realtime requested, no per-packet reset | **5/5** | All CRC-24A PASS; BER 0/107520. `SCHED_FIFO` was denied, so realtime priority was not actually active. |
| `n_re=145`, priming 0, non-realtime, no per-packet reset | 4/5 | Packet 0 CRC FAIL with 294/21504 errors; Packet 1 missing; Packets 2-4 CRC PASS and BER 0. |
| `n_re=145`, priming 1, non-realtime, no per-packet reset | **5/5** | All CRC-24A PASS; BER 0/107520. |

These results disprove the earlier claim that Direct-RF operation inherently
requires per-packet PL reset/reconfiguration to re-arm. The reset plus digital
reconfiguration sequence remains a demonstrated recovery workaround, but it
is not evidence of a broken one-shot state machine. The public example's
priming TX materially improves acquisition, and the `n_re=145` waveform is
substantially more stable than the earlier `n_re=73` condition. Realtime
scheduling is not required for the observed 5/5 result.

A subsequent fixed-priming, non-realtime A/B/A comparison isolated `n_re`:
`145 -> 73 -> 145` produced `5/5 -> 1/5 -> 5/5`, with every received packet
bit-exact and CRC-valid. Both configurations use the exact same SSB file. This
confirms that the `n_re`-associated data waveform/radio configuration, rather
than priming waveform content or persistent board state, controls sustained
delivery under this condition. It does not yet isolate occupied bandwidth from
the coupled transfer-size, buffer, TBS/LDPC, and PHY-register changes.

## Results

| Diagnostic | Delivery | Decode result | Interpretation |
|---|---:|---|---|
| Five independent one-packet runner sessions | 4/5 | Four received packets: CRC-24A PASS, BER 0/43040 | A fresh session usually restores one correct transfer; RF/receiver state is not perfectly deterministic. |
| Same session, five packets, 50 ms inter-packet gap | 1/5 | Packet 0 CRC PASS, BER 0/10760 | The baseline failure is not caused only by the original 100 us gap. |
| Same session, RX-only hard re-arm, 50 ms | 1/5 | Packet 0 CRC PASS, BER 0/10760 | Resetting/re-enabling only RX is insufficient. |
| Same session, TX+RX `initPlatform` plus SSB reload, 50 ms | 1/5 | Packet 0 CRC PASS, BER 0/10760 | A TX/RX hard reset plus restoring `LBM_START` is insufficient by itself. |
| Same session, digital PL/stream/xbar/buffer reconfiguration plus SSB reload, no per-packet `initPlatform` | 1/5 | Packet 0 CRC PASS, BER 0/10760 | Rewriting digital configuration without the complete platform reset is insufficient. |
| Same session, `initPlatform` + complete digital reconfiguration + SSB reload + full RFDC reprogramming per packet | 5/5 | All five CRC PASS; BER 0/53800 | Same UDP socket supports sustained delivery; full state restoration works. |
| Same session, `initPlatform` + complete digital reconfiguration + SSB reload, **no per-packet RFDC programming** | **5/5** | **All five CRC PASS; BER 0/53800** | Per-packet RFDC/NCO refresh is not required. The effective recovery is in the combined digital PL reset/reconfiguration sequence. |

## Invalid diagnostic retained for audit

`20260717_202307_directrf_2p4_runnerdiag_txrx_reinit50ms...` must not be
used as evidence. `initPlatform` drives `LBM_START` low, but that first
diagnostic did not reload the SSB afterward. The corrected reset-only trial is
`20260717_202444_directrf_2p4_runnerdiag_txrx_reinit_ssbreload50ms...`.

## Evidence directories

- Independent sessions:
  - `20260717_201642_directrf_2p4_runnerdiag_independent1of5_rf2400_rxSPLIT6_txSPLIT7_3`
  - `20260717_201709_directrf_2p4_runnerdiag_independent2of5_rf2400_rxSPLIT6_txSPLIT7_3`
  - `20260717_201716_directrf_2p4_runnerdiag_independent3of5_rf2400_rxSPLIT6_txSPLIT7_3`
  - `20260717_201734_directrf_2p4_runnerdiag_independent4of5_rf2400_rxSPLIT6_txSPLIT7_3`
  - `20260717_201742_directrf_2p4_runnerdiag_independent5of5_rf2400_rxSPLIT6_txSPLIT7_3`
- 50 ms gap baseline: `20260717_201945_directrf_2p4_runnerdiag_same_session_gap50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- RX-only re-arm: `20260717_202111_directrf_2p4_runnerdiag_rxrearm50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- Corrected reset plus SSB reload: `20260717_202444_directrf_2p4_runnerdiag_txrx_reinit_ssbreload50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- Full per-packet reconfiguration: `20260717_202534_directrf_2p4_runnerdiag_full_reconfigure50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- Digital-only per-packet reconfiguration: `20260717_202717_directrf_2p4_runnerdiag_digital_reconfigure50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- Reset plus digital reconfiguration, no per-packet RFDC: `20260717_202802_directrf_2p4_runnerdiag_reset_plus_digital_no_rfdc50ms_rf2400_rxSPLIT6_txSPLIT7_3`
- Public-loopback parity, `n_re=145`, priming 1, realtime requested: `20260717_210928_directrf_2p4_loopback_parity_nre145_priming1_realtime_rf2400_rxSPLIT6_txSPLIT7_3`
- `n_re=145`, no priming, non-realtime control: `20260717_211026_directrf_2p4_nre145_no_priming_nonrealtime_control_rf2400_rxSPLIT6_txSPLIT7_3`
- `n_re=145`, priming 1, non-realtime control: `20260717_211111_directrf_2p4_nre145_priming1_nonrealtime_control_rf2400_rxSPLIT6_txSPLIT7_3`
- `n_re=73`, priming 1, non-realtime B: `20260717_211359_directrf_2p4_nre_ab_B73_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`
- `n_re=145`, priming 1, non-realtime A2 recovery: `20260717_211427_directrf_2p4_nre_ab_A2_145_recovery_priming1_nonrealtime_rf2400_rxSPLIT6_txSPLIT7_3`

Each directory has an independent `manifest.json`; decoded runs also contain
`analysis/split6/summary.json`, `packets.csv`, and `report.txt`.

## Supported conclusion

The conducted RF path, Direct-RF BOOT image, repeated TX/RX triggers, and host
UDP path are demonstrably capable of bit-exact 2.4 GHz multi-packet delivery
without per-packet reset or RFDC refresh. The original `n_re=73`, no-priming
condition must not be generalized into a PL re-arm failure.

The evidence now points to initial PHY acquisition/synchronization and waveform
configuration: one priming TX plus the `n_re=145` waveform gives repeatable
5/5 delivery, including when realtime scheduling is disabled. Future work
should compare `n_re=73` and `n_re=145` waveform/SSB/occupied-bandwidth and
receiver synchronization parameters while keeping priming fixed, rather than
rebuilding BOOT.bin or adding per-packet resets.
