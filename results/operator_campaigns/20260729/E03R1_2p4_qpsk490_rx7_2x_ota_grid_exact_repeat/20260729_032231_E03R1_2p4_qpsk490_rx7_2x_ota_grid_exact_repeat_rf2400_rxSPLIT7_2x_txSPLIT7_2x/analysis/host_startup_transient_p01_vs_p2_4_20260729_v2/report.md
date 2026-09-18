# E03R1 Packet 0/1 vs Packet 2-4 host-only comparison

## Scope

- Hardware accessed: **no**.
- Frozen source capture and canonical MATLAB products were read only.
- Existing capture, decoder outputs and plots were not overwritten.
- SNR* is DM-RS noise-derived under unit-power normalization; it is not calibrated RF SNR.
- Nearest-point EVM uses the four ideal QPSK points and is an equalized-symbol quality metric.

## Packet comparison

| Packet | Class | Transport | TX→first UDP (ms) | CRC | BER | SNR* (dB) | Noise var | Eq. power | QPSK EVM | Mean \|CPE\| |
|---:|:---|:---:|---:|:---:|---:|---:|---:|---:|---:|---:|
| 0 | transient | 12/12 | 62.139954 | FAIL | 0.499209449 | -7.170493 | 5.21254 | 0.236263 | 1.025613 | 1.605390 |
| 1 | transient | 12/12 | 0.175017 | FAIL | 0.097702753 | 1.371902 | 0.729138 | 0.394428 | 0.990519 | 0.118850 |
| 2 | stable | 12/12 | 0.250188 | PASS | 0 | 16.575257 | 0.0220026 | 0.891090 | 0.258111 | 0.013695 |
| 3 | stable | 12/12 | 0.312964 | PASS | 0 | 17.698912 | 0.0169867 | 0.908129 | 0.241506 | 0.012081 |
| 4 | stable | 12/12 | 0.192858 | PASS | 0 | 18.768357 | 0.013279 | 0.925193 | 0.243849 | 0.023095 |

## Findings

- All five packets are complete 97,440-byte/12-datagram grids with no socket overflow; Packet 0 nevertheless arrived 62.140 ms after TX.
- Packet 0 is catastrophic before LDPC: SNR* -7.170 dB, noise variance 5.213, QPSK nearest-point EVM 1.026, BER 49.921%.
- Packet 1 transport timing recovered, but CE/equalization remained degraded: SNR* 1.372 dB, QPSK EVM 0.991, BER 9.770%.
- Packets 2-4 are CRC PASS/BER 0 with mean SNR* 17.681 dB and mean QPSK EVM 0.248.
- The separation is already visible in raw-grid/DM-RS/CFR/CPE and equalized-symbol products. It is not explained by UDP fragmentation, rate recovery, or LDPC alone.

## E04 design decision

- Design E04: **true**.
- Execute hardware now: **false**.
- Rationale: One received startup discard did not guarantee a clean first measured grid. A second fully received discard observes the next acquisition, and an explicit rearm separates both sacrificial acquisitions from measured Packet 0.
- Sequence: 1 pre-RX priming; RX enable/10 ms settle; rearm; two complete RX-visible receive-and-discard grids; explicit 10 ms/10 ms rearm before measured Packet 0; rearm before Packets 1-4; five measured grids.
- Stop point: Host validation and dry-run only in this phase. Any E04 live TX requires a separate explicit operator authorization.

Machine-readable details are in `summary.json`,
`packet_metrics.csv`, `per_symbol_metrics.csv`,
`pairwise_correlations.csv`, and `plots/`.
