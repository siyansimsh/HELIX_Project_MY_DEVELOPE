# P04 → P06 same-session rate-490 paired diagnostic

Date: 2026-07-24
RF path: 2.4 GHz conducted, operator-recorded 20 dB inline attenuator
Split: TX7.2x / RX7.2x
Common PHY: `n_re=145`, `code_rate=490/1024`, BW_MODE_HIGH
Measured packets: 5 per cell, with one priming transmission

## Result

The pair supports a 256QAM operating-threshold limitation at the current
session operating point. It does not support general link collapse or a
rate-recovery mismatch.

P04, 64QAM/490, remained nearly correct after LDPC:

- transport: 5/5 complete;
- CRC: 1/5;
- aggregate TB BER: `19/322760 = 0.0058867%`;
- four failed CRC packets contained only 9, 4, 1 and 5 wrong TB bits;
- the fifth packet passed CRC with BER zero.

Eighteen seconds later, P06, 256QAM/490, failed systematically:

- transport: 5/5 complete;
- CRC: 0/5;
- aggregate TB BER: `50272/430200 = 11.6857%`;
- every packet had 11.53% to 11.97% TB BER.

Both cells used the same boot-session ID, RF path record, attenuation record,
runner, SSB hash, RX7.2x analyzer and decoder self-test.

## Same-session exact-chain comparison

| Metric | P04 64QAM/490 | P06 256QAM/490 | Interpretation |
|---|---:|---:|---|
| Transport | 5/5 | 5/5 | transport stable |
| CRC | 1/5 | 0/5 | both strict FAIL |
| TB BER | 0.005887% | 11.6857% | P06 systematic failure |
| Mean SNR* | 19.475 dB | 19.727 dB | P06 was not lower by SNR* |
| Raw-grid average power | 0.209299 | 0.187257 | P06 -0.483 dB |
| Equalized power | 0.950206 | 0.953796 | effectively comparable |
| EVM RMS | 24.088% | 25.384% | P06 +1.297 points |
| Mean absolute CPE | 0.01756 rad | 0.01567 rad | P06 not worse |
| Pre-LDPC coded BER | 10.6326% | 19.8539% | modulation-order penalty |
| Rate-recovery hard BER | 10.6326% | 19.8539% | exactly equals pre-LDPC |
| Mean LDPC iterations | 7.98 | 10.00 | P06 always reaches maximum |

SNR* is the existing unit-signal channel-estimator metric and is not
calibrated RF SNR.

P04 pre-LDPC and rate-recovery errors were both:

`69751/656010 = 10.6326%`

P06 pre-LDPC and rate-recovery errors were both:

`173658/874680 = 19.8539%`

Rate recovery introduced no additional hard-decision errors in either cell.
The primary difference is therefore already present in the demapper input
quality required by 64QAM versus 256QAM.

## Relation to historical strict P06

The paired P06 was also compared with the historical P06 CRC 5/5 run:

- current P06 raw power is 48.82% of historical;
- current mean CFR magnitude is 3.066 dB lower;
- current EVM is 25.384%, historical EVM is 16.846%;
- current pre-LDPC BER is 19.854%, historical is 13.193%;
- current median absolute LLR is 5.650, historical is 7.248;
- rate recovery adds no hard-bit errors in either run.

Consequently, two effects coexist:

1. the present boot/session operates at a worse RF/channel point than the
   historical strict P06 session;
2. within the present session, that point is still nearly decodable for
   64QAM/490 but is beyond the 256QAM/490 decoder threshold.

This is stronger evidence for a session-dependent 256QAM operating threshold
than for waveform or decoder-processing mismatch.

## Frozen captures

P04 anchor:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_171513_phase1_2_joint-sweep_p04_64QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_paired_rate490_anchor_before_p06_20260724_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

P06:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_171531_phase1_2_joint-sweep_p06_256QAM-n145-r490-TX7_2x_pilot_rx7grid_diag_initialrx10000us_control_paired_p06_after_rate490_anchor_20260724_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

Every measured packet is 97,440 bytes and consists of the exact expected 12
UDP datagrams. The captures have separate result directories and no prior
results were overwritten.

## Host-only analysis products

P04 exact-chain audit:

`results/host_analysis_20260724/20260724_091744_665_p04_paired_rate490_anchor_packets0_to_4_exact_chain_control`

P06 versus historical strict P06:

`results/host_analysis_20260724/20260724_091802_489_p06_current_0of5_vs_historical_5of5_exact_chain`

## Classification and next gate

- P04 paired anchor:
  `TRANSPORT_STABLE / STRICT_PHY_FAIL / NEAR_CLEAN_TB`
- P06 paired cell:
  `TRANSPORT_STABLE / STRICT_PHY_REPRODUCIBLE_FAIL`

Do not start a P06 full run and do not seek an occasional P06 strict pass.
The next useful work is host-only or a deliberately controlled RF-level
experiment. No further hardware cell was executed after this pair.
