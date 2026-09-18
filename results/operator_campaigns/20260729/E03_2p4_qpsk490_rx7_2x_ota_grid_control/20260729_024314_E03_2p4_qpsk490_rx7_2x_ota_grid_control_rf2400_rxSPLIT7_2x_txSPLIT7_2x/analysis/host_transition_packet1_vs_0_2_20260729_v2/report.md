# E03 Packet 1 vs Packet 0/2 host-only transition analysis

## Scope and provenance

- Hardware accessed: **no**.
- Sources were read-only frozen E03 raw packets and canonical channel products.
- The script refused to overwrite an existing output directory.
- DM-RS is zero-based symbol 2 (one-based symbol 3).
- DM-RS correlations below are reference-free cross-packet consistency metrics;
  they are not a new `nrPDSCHDMRS` reference decode.
- CFR and CPE come from the already frozen canonical MATLAB products.

## Packet-level canonical status

| Packet | CRC | BER | SNR* (dB) | Noise variance | Mean |CPE| (rad) |
|---:|:---:|---:|---:|---:|---:|
| 0 | PASS | 0 | 17.247610 | 0.0188468604 | 0.011446 |
| 1 | FAIL | 0.0766834077 | 1.039767 | 0.787088096 | 1.873407 |
| 2 | PASS | 0 | 13.927674 | 0.0404792667 | 0.020293 |

## Focused zero-based symbols 5–8

| Symbol | P1 raw power | Adjacent change (dB) | P1 vs controls (dB) | CPE wrapped | CPE unwrapped | CPE delta | CFR adjacent variation |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 0.947870651 | 0.070908 | 2.360715 | 0.343316 | 0.343316 | -0.004110 | 0 |
| 6 | 0.659916391 | -1.572602 | 0.819455 | 2.731663 | 2.731663 | 2.388347 | 0 |
| 7 | 0.553798984 | -0.761368 | 0.078254 | -3.130198 | 3.152987 | 0.421324 | 0 |
| 8 | 0.496183453 | -0.477099 | 0.094964 | -3.140263 | 3.142922 | -0.010065 | 0 |

## Located transitions

- Largest Packet 1 adjacent raw-power change enters zero-based symbol **6**: -1.572602 dB.
- Largest Packet 1 unwrapped-CPE change enters zero-based symbol **6**: 2.388347 rad.
- Largest Packet 1 raw-power deviation from the P0/P2 mean is at zero-based symbol **2**: 2.394361 dB.

## DM-RS consistency

- P1 vs P0 raw DM-RS-symbol correlation: 0.038951.
- P1 vs P2 raw DM-RS-symbol correlation: 0.035935.
- P0 vs P2 raw DM-RS-symbol correlation: 0.953394.
- P1 vs P0 channel-equalized DM-RS-symbol correlation: 0.803303.
- P1 vs P2 channel-equalized DM-RS-symbol correlation: 0.819650.

## Interpretation boundary

The canonical CFR is DM-RS-derived and interpolated across the slot.
A flat per-symbol CFR therefore does not prove that later data/PTRS
symbols were healthy. The raw grid and PTRS-derived CPE retain the
symbol-transition evidence needed for this audit.

## Findings

- **First abnormal point:** Packet 1 is already abnormal at zero-based symbol 0 and at the DM-RS symbol 2; the fault does not first begin at symbol 6.
- **Dominant transition:** The strongest joint raw-power/CPE boundary enters zero-based symbol 6: -1.572602 dB raw-power change and 2.388347 rad unwrapped-CPE change.
- **Symbol 7 wrap:** The wrapped CPE change from +2.731663 rad at symbol 6 to -3.130198 rad at symbol 7 is principally a +/-pi display wrap; after unwrap its incremental change is +0.421324 rad.
- **DM-RS:** The early DM-RS-bearing state differs strongly from both clean controls: raw cross-packet correlation is 0.038951/0.035935 versus P0/P2=0.953394. The channel-equalized correlations recover only partially.
- **CFR:** Packet 1 canonical CFR is a different slot-wide estimate (mean magnitude 0.362533 versus control mean 0.678793). Its per-symbol variation is exactly zero because the single DM-RS-derived estimate is interpolated over all 14 symbols.
- **Layer:** The anomaly is present in the raw RX7.2x grid and DM-RS/channel estimate before equalization or LDPC. It is not explained by RX6 export state, UDP truncation, rate recovery, or LDPC alone.
- **Working hypothesis:** The signature is most consistent with an intra-slot acquisition/synchronization/channel-state transition: symbols 0-5 reflect an abnormal early state, symbol 6 is transitional, and raw power returns near the controls by symbol 7 while phase remains near pi. This is evidence for that class of fault, not proof of one exact RTL or RF mechanism.

## E03 repeat decision

Design one exact repeat: **true**.
Execute now: **false**.
Recommended ID: `E03R1`.

One exact repeat is justified to test whether the symbol-6 acquisition signature recurs under the same profile. Changing timing or PHY now would confound the comparison.

The repeat must keep RF/PHY/startup-discard/rearm conditions fixed,
use five measured packets and a unique result directory, and stop
for the same host-only analysis before any further TX.

See `summary.json`, `per_symbol_metrics.csv`, and `plots/` for the
machine-readable values and packet comparison figures.
