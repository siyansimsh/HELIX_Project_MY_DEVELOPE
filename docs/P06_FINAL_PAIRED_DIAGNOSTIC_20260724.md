# P06 final paired diagnostic

Date: 2026-07-24
Hardware TX count in this diagnostic: one TX-only warmup plus five measured
waveforms; no automatic repeat
RF path: 2.4 GHz conducted, operator-confirmed 20 dB inline attenuator
Boot/session: `20260724_fresh_rate490_ladder_boot1`

## Profile and result

The final P06 capture used TX7.2x/RX7.2x, 256QAM, `n_re=145`
(1,740 active subcarriers), `code_rate=490/1024`, `BW_MODE_HIGH`, one TX-side
warmup, 10 ms initial RX settle and a disable/wait/enable/wait rearm before
every measured packet, including packet zero.

Result:

- transport: 5/5, 97,440/97,440 bytes per packet;
- UDP boundary: 12/12 datagrams per packet (`11×8192 + 7328`);
- truncation, desynchronization and socket-overflow events: zero;
- CRC: 0/5;
- aggregate BER: `49,536/430,200 = 11.514644%`;
- SNR*: 19.3149–19.9296 dB, mean 19.5754 dB;
- CFR products: 5/5 complex `Packet_*_channel.mat` files;
- classification:
  `TRANSPORT_PASS / TIMING_TRANSIENT_SUPPRESSED / SYSTEMATIC_PHY_FAIL`.

| Packet | Raw SHA-256 (prefix) | CRC | Wrong bits / 86,040 | BER | SNR* (dB) | EVM | Pre-LDPC hard BER | LDPC iterations |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | `d18e918b19a1` | FAIL | 9,720 | 11.2971% | 19.5024 | 24.4969% | 19.5969% | 10 |
| 1 | `331c83bdeea0` | FAIL | 9,743 | 11.3238% | 19.9296 | 24.1577% | 19.4563% | 10 |
| 2 | `f5123ca66397` | FAIL | 10,020 | 11.6457% | 19.3222 | 24.7649% | 19.8650% | 10 |
| 3 | `a91bc41d95f8` | FAIL | 10,008 | 11.6318% | 19.3149 | 24.8775% | 19.8295% | 10 |
| 4 | `6a702de3c3fc` | FAIL | 10,045 | 11.6748% | 19.8076 | 25.4110% | 19.8821% | 10 |

The host-side exact-chain audit also found:

- raw-grid average power: 0.187666–0.188975, mean 0.188411;
- no zero-filled or saturated components;
- equalized DM-RS correlation: mean 0.977322;
- noise variance: 0.010163–0.011709, mean 0.011046;
- mean absolute CPE: 0.015479–0.018811 rad, mean 0.017182 rad;
- equalized power: 0.933131–0.961018, mean 0.943283;
- rate-recovery hard BER equals pre-LDPC hard BER for every packet;
- every LDPC decode reaches the configured 10-iteration limit.

## Paired P04 → P06 interpretation

The immediately preceding final P04 gate used the same boot/session, RF path
and all-packet rearm timing, changing modulation only from 64QAM to 256QAM
while keeping `code_rate=490/1024`.

| Mean metric | P04 64QAM/490 | P06 256QAM/490 |
|---|---:|---:|
| Raw-grid average power | 0.211659 | 0.188411 |
| SNR* | 19.7515 dB | 19.5754 dB |
| Equalized EVM | 24.8074% | 24.7416% |
| Pre-LDPC/rate-recovery hard BER | 10.4991% | 19.7260% |
| Post-LDPC transport-block BER | 0.0170405% | 11.5146% |
| Mean LDPC iterations | 8.85 | 10.00 |
| CRC | 1/5 | 0/5 |

No catastrophic raw-grid packet occurred in either all-packet-rearm run. The
similar EVM but much higher 256QAM pre-LDPC BER is consistent with the denser
256QAM constellation operating below its reliable decoding point. This paired
result does not support packet-zero RX-enable timing as the remaining cause
of P06 failure.

The historical P06 strict-PASS capture had CRC 5/5, BER 0, mean SNR*
20.7486 dB and mean EVM 16.8460%. It therefore proves that the exact
256QAM/490 artifact and decoder chain are feasible, but not that they are
stable at the current operating point. That historical capture has different
runner/timing provenance, so the comparison is explicitly cross-session and
was not accepted by the exact-pair identity gate.

## Decision and stopping point

P06 is closed as `FEASIBLE_HISTORICALLY / NOT_REPRODUCIBLY_STRICT`.
All-packet 10 ms rearm suppresses the observed catastrophic timing transient,
but does not make the current 256QAM/490 operating point decodable. Do not
seek an occasional P06 PASS, start a P06 full run, or continue to P07.

The conducted modulation ladder stops here. The next hardware phase is the
already-defined controlled-indoor-LOS OTA communication baseline,
TX7.2x/RX6 QPSK/490, after a separate OTA physical-geometry confirmation and
explicit authorization.

## Immutable outputs

Capture:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_181108_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_diag_rxrearm10000us_diag_rxrearmfirst_control_p06_all_packets_rearm10ms_final_paired_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

Canonical decoder:

`CAPTURE/analysis/split7_2x/summary.json`

Exact-chain host analysis:

`results/host_analysis_20260724/20260724_101342_167_p06_final_all_packets_rearm10ms_packets0_to_4_exact_chain_control`

Integrity hashes:

- capture manifest:
  `39f7a663e1fa0e4e2bd317537d66053788f7d56ff0f17a41b881dec89ba3da3a`;
- canonical summary:
  `c4b852bd5e265cd13f41b7db2734f8a4f5f03cd00848058fed8d6dbe26736391`;
- exact-chain summary:
  `6ff9d67fc1304368dbf013c6000533a29e85e43e8776412bbf7a46f955e25b7b`.
