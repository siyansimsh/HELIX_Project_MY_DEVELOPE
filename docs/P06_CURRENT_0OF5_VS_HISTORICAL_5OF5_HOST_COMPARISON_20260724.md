# P06 current 0/5 vs historical 5/5 host-only comparison

Date: 2026-07-24
Scope: frozen-capture analysis only; no RFSoC access and no waveform transmission

## Conclusion

The current P06 failure is not best described as random LDPC behavior at an
unchanged receive operating point. The two captures use the same 256QAM,
490/1024 waveform, MAT reference, BOOT image and RX7.2x decoder, but the
current session reached the decoder with substantially worse upstream signal
quality:

- raw-grid average power is 49.45% lower (`-2.962 dB`);
- mean CFR magnitude is approximately `-2.929 dB` lower;
- SNR* is `0.987 dB` lower and estimator noise variance is 25.68% higher;
- EVM increased from 16.846% to 24.870%;
- aggregate pre-LDPC hard BER increased from 13.193% to 19.566%;
- median absolute LLR decreased by 20.81%;
- rate recovery added no hard-decision errors in either run.

Therefore, the evidence supports an upstream session/link operating-point
shift which moved 256QAM/490 across its LDPC decoding threshold. It does not
support a wrong P06 waveform, bit-plane mapping error, or rate-recovery
processing mismatch.

This comparison cannot identify the physical cause of the session shift from
stored frequency grids alone. Analog level, conducted-path state, RF/session
initialization state and channel-estimation quality remain possible causes.

## Frozen inputs

Current P06, CRC 0/5:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_165406_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_instrumented_after_p04_p05_code_rate_audit_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

Historical P06, CRC 5/5:

`results/phase1_2_conducted_joint_sweep_20260718/20260723_165710_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

Both runs contain five complete 97,440-byte RX7.2x grids. Every raw SHA-256
was checked against its canonical decoder summary before analysis. The packet
paths, zero-based indices, one-based positions and hashes are recorded in
`packet_summary.csv`.

## Profile and provenance identity

| Item | Comparison |
|---|---|
| TX/RX split | SPLIT7.2x / SPLIT7.2x in both |
| Modulation and code rate | 256QAM, 490/1024 in both |
| `n_re` and BW | 145, BW_MODE_HIGH in both |
| RF and path record | 2.4 GHz, conducted, 20 dB in both |
| SSB SHA-256 | identical: `2620454e...f74175` |
| TX waveform SHA-256 | identical: `ae19aabf...7e0b9` |
| MAT reference SHA-256 | identical: `70a39939...40f2` |
| BOOT image SHA-256 | identical: `0da7ec42...793c` |
| RX7.2x analyzer SHA-256 | identical: `69e6a067...b1eb1d` |
| Decoder self-test SHA-256 | identical: `17604994...d31f` |
| Capture timing contract | identical |
| Boot session | different |
| Runner SHA-256 | different; current runner includes transport instrumentation |

The runner difference is recorded but is not an exact-chain decoder
difference: both frozen raw grids are analyzed here with the same analyzer
and exact MAT reference. The current run's transport records also show exact
12-datagram packet assembly with no truncation, socket overflow, NIC drop or
desynchronization.

## Run-level comparison

| Metric | Current P06 0/5 | Historical P06 5/5 | Difference |
|---|---:|---:|---:|
| Transport | 5/5 | 5/5 | none |
| CRC | 0/5 | 5/5 | -5 packets |
| TB BER | 11.3815% | 0% | +11.3815 points |
| Raw-grid average power | 0.193927 | 0.383606 | -49.45%, -2.962 dB |
| CFR median magnitude | 0.426954 | 0.634926 | -32.76% |
| Mean CFR magnitude delta | — | — | -2.929 dB |
| SNR* | 19.761 dB | 20.749 dB | -0.987 dB |
| Noise variance | 0.0105794 | 0.00841756 | +25.68% |
| Equalized DM-RS correlation | 0.975543 | 0.989852 | -0.014309 |
| Equalized power | 0.960954 | 0.992519 | -3.18% |
| EVM RMS | 24.870% | 16.846% | +8.024 points |
| Best-fit EVM RMS | 25.655% | 17.071% | +8.584 points |
| Mean absolute CPE | 0.012789 rad | 0.011518 rad | +0.001271 rad |
| Pre-LDPC coded BER | 19.5665% | 13.1928% | +6.3736 points |
| Rate-recovery hard BER | 19.5665% | 13.1928% | exactly equals pre-LDPC |
| Median absolute LLR | 5.7396 | 7.2482 | -20.81% |
| LLR standard deviation | 38.5968 | 48.6834 | -20.72% |
| LDPC code-block BER | 11.3910% | 0% | +11.3910 points |
| Mean LDPC iterations | 10.000 | 7.564 | current reaches maximum |

SNR* is the existing unit-signal channel-estimator metric, not calibrated RF
SNR.

## CFR comparison

The current run is not merely a uniformly scaled copy of the historical
channel estimate:

- median cross-run magnitude delta: `-2.894 dB`;
- RMS difference between median-normalized CFR shapes: `1.501 dB`;
- maximum absolute normalized-shape difference: `3.882 dB`;
- normalized magnitude-shape correlation: `0.3053`;
- no subcarrier met the audit's deep-fade threshold in either run;
- mean CPE remained similar.

The changed CFR magnitude shape and lower receive level are already visible
before demapping. Absolute CFR phase is not compared across independent boot
sessions because an arbitrary global phase offset is expected. Within-packet
phase dispersion and CPE are preserved in the packet-level JSON and plots.

## 256QAM bit-level LLR and BER

| Bit position | Current BER | Historical BER | Current mean \|LLR\| | Historical mean \|LLR\| |
|---:|---:|---:|---:|---:|
| 1 | 5.213% | 3.453% | 54.230 | 70.301 |
| 2 | 5.184% | 3.304% | 54.496 | 70.568 |
| 3 | 11.333% | 7.172% | 16.743 | 21.047 |
| 4 | 11.356% | 7.136% | 16.668 | 20.870 |
| 5 | 22.041% | 14.415% | 5.939 | 7.217 |
| 6 | 22.075% | 14.365% | 5.916 | 7.187 |
| 7 | 39.780% | 27.857% | 2.420 | 2.938 |
| 8 | 39.548% | 27.842% | 2.417 | 2.931 |

Both runs retain the expected paired 256QAM reliability ordering. The current
run shows a consistent degradation on every bit plane rather than a single
swapped or inverted bit plane. Positive/negative LLR balance remains close
to 50% in both runs.

Across five packets:

- current pre-LDPC and rate-recovery errors:
  `171144 / 874680 = 19.56647%`;
- historical pre-LDPC and rate-recovery errors:
  `115395 / 874680 = 13.19282%`.

The exact equality before and after rate recovery in both captures rules out
rate recovery as the layer that introduced the cross-run difference.

## Layer localization

Observed failure onset:

`raw-grid level / CFR`
→ `higher estimator noise and worse equalized EVM`
→ `lower-magnitude LLRs and higher pre-LDPC BER`
→ `LDPC threshold crossed`
→ `CRC 0/5`

Not supported as the first failing layer:

- UDP packet boundary or partial-fill corruption;
- wrong TX artifact or MAT reference;
- 256QAM bit-plane permutation/sign inversion;
- rate-recovery hard-bit mismatch;
- a decoder version difference.

## Recommended next gate

Do not treat P06 as reproducibly strict and do not start a P06 full run yet.
If another hardware action is authorized, use a same-session paired control
with unchanged hardware:

1. capture a five-packet rate-490 lower-order anchor;
2. immediately capture one five-packet P06;
3. compare raw power, CFR shape, EVM and pre-LDPC BER before interpreting
   CRC;
4. stop after the pair.

This separates a general link/session degradation from the 256QAM decoding
threshold more directly than repeatedly seeking an occasional P06 pass.

## Outputs

Host-only output directory:

`results/host_analysis_20260724/20260724_090529_542_p06_current_0of5_vs_historical_5of5_exact_chain`

Important products:

- `comparison_summary.json`: full machine-readable packet, CFR, equalization,
  LLR, rate-recovery and LDPC metrics;
- `packet_summary.csv`: ten uniquely identified packets;
- `p06_run_metric_comparison.csv`: run-level mean/std/min/max and deltas;
- `p06_bit_level_comparison.csv`: eight 256QAM bit planes;
- `p06_cfr_subcarrier_comparison.csv`: all 1,740 active subcarriers;
- `plots/p06_cfr_llr_bit_level_comparison.png`: primary comparison plot;
- `plots/*_diagnostics.png`: ten packet-level diagnostic plots.

Analyzer:

`matlab/compare_split7_2x_transient_packets.m`

Analyzer SHA-256:

`428b9926f6a69d1aad436f66903965d38449dd71383b5b39fba96d3490ad4e67`

Validation:

- MATLAB `checkcode`: 0 issues;
- packets: 10;
- per-symbol rows: 140;
- bit-level packet rows: 80;
- CFR subcarrier rows: 1,740;
- PNG plots: 12;
- `hardware_accessed=false`;
- `sources_are_read_only=true`;
- `critical_profile_match=true`.
