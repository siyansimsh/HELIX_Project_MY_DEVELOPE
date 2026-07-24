# Latest P04/P06 RX7.2x grid headroom audit

Date: 2026-07-24
Scope: host-only analysis of the latest same-session P04/P06 captures
Hardware access: none

## Executive conclusion

The saved RX7.2x frequency grids have substantial int16 digital headroom:

- P04 worst observed component peak: 1,788 counts, 25.26 dB below int16
  full scale;
- P06 worst observed component peak: 1,918 counts, 24.65 dB below int16
  full scale;
- zero exact full-scale components and zero components above 95% full scale
  in all ten packets.

Under a purely linear grid-domain projection, changing total attenuation from
20 dB to 17, 15 or 10 dB produces no projected int16 clipping. Even the 10 dB
projection retains at least 14.65 dB grid-peak headroom.

This result does **not** certify that 10 dB inline attenuation is safe for the
ADC analog input. RX7.2x stores a post-FFT frequency grid, not ADC time-domain
samples, ADC input voltage/power or RFDC over-range status. Grid-domain
headroom must not be presented as direct ADC protection evidence.

## Frozen inputs

P04, 64QAM/490:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_171513_phase1_2_joint-sweep_p04_64QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_paired_rate490_anchor_before_p06_20260724_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

P06, 256QAM/490:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_171531_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_paired_p06_after_rate490_anchor_20260724_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

Each raw packet was verified as 97,440 bytes and its SHA-256 was checked
against the canonical RX7.2x decoder summary.

## Observed grid-domain metrics at 20 dB

| Metric | P04 64QAM/490 | P06 256QAM/490 |
|---|---:|---:|
| Packets | 5 | 5 |
| int16 components | 243,600 | 243,600 |
| Aggregate component RMS | 331.26 | 313.33 |
| RMS level | -39.91 dBFS | -40.39 dBFS |
| Worst absolute component | 1,788 | 1,918 |
| Worst peak level | -25.26 dBFS | -24.65 dBFS |
| Worst peak headroom | 25.26 dB | 24.65 dB |
| Exact `-32768/+32767` count | 0 | 0 |
| Components above 95% FS | 0 | 0 |

Per-packet peak headroom:

- P04: 25.26 to 26.99 dB;
- P06: 24.65 to 25.99 dB.

## Linear attenuation projection

The amplitude factor is:

`10^((20 - candidate_attenuation_db)/20)`

| Total attenuation | Added input amplitude | P04 projected headroom | P06 projected headroom | Projected clipped components |
|---:|---:|---:|---:|---:|
| 20 dB | 0 dB, ×1.000 | 25.26 dB | 24.65 dB | 0 |
| 17 dB | +3 dB, ×1.413 | 22.26 dB | 21.65 dB | 0 |
| 15 dB | +5 dB, ×1.778 | 20.26 dB | 19.65 dB | 0 |
| 10 dB | +10 dB, ×3.162 | 15.26 dB | 14.65 dB | 0 |

All four candidates pass the audit's six-dB **grid-domain** peak-reserve
criterion. This criterion only describes the saved int16 grid representation.

## Why this cannot certify ADC analog safety

The audit does not observe:

- ADC time-domain sample peaks or PAPR;
- ADC analog input voltage or dBm;
- ADC over-range flags;
- analog compression before digitization;
- RFDC internal scaling between ADC samples and the exported grid;
- distortion that occurred before the grid was written.

An FFT/grid output can remain far from int16 full scale even if an earlier
analog or digital stage is near its limit. Therefore:

> No observed or projected grid clipping is necessary evidence, but not
> sufficient evidence, for reducing the physical inline attenuation.

## Recommended hardware gate

If a controlled receive-level experiment is approved, use the smallest
available attenuation change first, ideally total attenuation 17 dB
(`+3 dB` relative to the present path), followed by the same
P04 → P06 five-packet pair.

Before changing the attenuator:

1. power down the board;
2. confirm the new attenuator value and power rating;
3. establish independent ADC/RF input safety using board specifications,
   RF power measurement, or a time-domain/over-range diagnostic;
4. use a new boot-session ID and result directories;
5. stop immediately if saturation, over-range, power compression or EVM
   degradation appears.

Do not interpret this host-only audit as authorization to replace 20 dB with
10 dB directly. If only 10 dB and 20 dB pads are available, obtain independent
RF/ADC safety evidence or introduce a controlled TX-power reduction before a
10 dB hardware trial.

## Outputs

Output directory:

`results/host_analysis_20260724/20260724_092655_558_p04_p06_grid_adc_headroom_audit`

Products:

- `headroom_summary.json`;
- `packet_grid_headroom.csv`;
- `attenuation_projection.csv`;
- `plots/p04_p06_grid_headroom_projection.png`.

Analyzer:

`matlab/audit_split7_2x_adc_headroom.m`

Analyzer SHA-256:

`8f0de466f82fa352a5c97e730a170b8e479015d38a75ac9683229df2e0a6cd8e`
