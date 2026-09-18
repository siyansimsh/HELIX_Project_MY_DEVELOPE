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

See `summary.json`, `per_symbol_metrics.csv`, and `plots/` for the
machine-readable values and packet comparison figures.
