# P05 Normal-Packet LLR / Iteration / Rate-Recovery Audit

## Scope

This is a host-only audit. It did not access the RFSoC or transmit a
waveform, and it did not overwrite the source capture or canonical decoder
summary.

Source run:

`results/phase1_2_conducted_joint_sweep_20260718/20260724_162735_phase1_2_joint-sweep_p05_64QAM-n145-r900-TX7_2x_pilot_instrumented_same_session_exact_repeat_environment_static_rf2400_rxSPLIT7_2x_txSPLIT7_2x`

The audit includes zero-based Packet 0, 2, 3 and 4. Packet 1 is excluded
because its raw-grid power falls to approximately 52% from OFDM symbol 10;
it is a separate slot-tail transient rather than a normal-grid P05 packet.

## Frozen profile and rate-recovery contract

- Modulation: `64QAM`, `Qm=6`
- `n_re=145`, or 1740 active subcarriers
- `code_rate=900/1024`
- Transport block: 118,896 bits
- Rate-matched coded bits (`E`): 131,202
- RV: 0
- LDPC base graph: BG1
- Code blocks: 15
- TB CRC: CRC24A
- Lifting size `Zc`: 384
- `K=8448`, `N=25344`, filler bits `F=496`

The MAT reference SHA-256 remains pinned by the hardware-run manifest.

## Packet-level results

| Packet | SNR* (dB) | Equalized EVM | Pre-LDPC coded BER | Rate-recovery hard BER | LDPC CB BER | TB BER | CRC |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 19.262 | 23.064% | 10.145% | 10.145% | 12.516% | 12.492% | FAIL |
| 2 | 18.702 | 23.452% | 10.666% | 10.666% | 12.796% | 12.778% | FAIL |
| 3 | 19.830 | 23.440% | 10.366% | 10.366% | 12.740% | 12.722% | FAIL |
| 4 | 19.561 | 23.242% | 10.363% | 10.363% | 12.710% | 12.693% | FAIL |

Aggregate pre-LDPC and rate-recovery results are both exactly
54,501 wrong hard bits out of 524,808 valid coded-bit positions
(`10.3849%`). Rate recovery therefore did not introduce additional hard-bit
sign errors in these packets.

All 15 code blocks in every packet reached the canonical maximum of 10
iterations. Zero code blocks passed their final parity checks.

## 64QAM bit-level LLR result

| QAM bit position | Aggregate pre-LDPC hard BER |
|---:|---:|
| 1 | 4.119% |
| 2 | 4.142% |
| 3 | 9.036% |
| 4 | 9.023% |
| 5 | 17.946% |
| 6 | 18.043% |

Positive and negative LLR ratios remain close to 50/50. The ordered
reliability loss from the most reliable to least reliable 64QAM bit levels
is consistent across the four packets. This does not resemble a simple
global polarity inversion.

## Iteration and LLR sensitivity

The canonical unweighted, 10-iteration, scale-1 configuration was
reproduced exactly: CRC `0/4`, 60,263 wrong transport-block bits out of
475,584.

The sweep covered:

- iterations: `1, 2, 5, 10, 20, 50, 100`
- uniform LLR scales: `0.125, 0.25, 0.5, 1, 2, 4, 8`
- unweighted and CSI-weighted LLRs

No configuration passed CRC for any packet. Uniform scaling produced
identical results at a fixed iteration count, as expected for this
normalized-min-sum implementation. CSI weighting did not improve CRC or
aggregate BER. The numerically lowest aggregate BER occurred at one
iteration, but still had CRC `0/4` and 59,969 wrong bits (`12.6095%`).
Increasing the limit to 100 iterations did not cause convergence.

## Conclusion

The P05 normal-packet failure is not caused by UDP transport, a missing
packet fragment, insufficient LDPC iteration count, or rate recovery adding
new hard-decision sign errors.

The failure is already present at the demapper input/output boundary:
approximately 23.3% equalized EVM produces approximately 10.4% pre-LDPC
coded-bit BER, with the least reliable 64QAM bit levels near 18%. At
`900/1024`, all 15 code blocks remain outside the decoder convergence
region.

This supports insufficient LLR quality / high-code-rate robustness as the
immediate mechanism. It does not yet prove whether the upstream LLR quality
is limited purely by the RF/equalization operating point or also by a
P05-specific waveform, demapper, or reference-generation mismatch.

The strongest next host-only control is to run the same exact-chain audit
on the same-session P04/490 pre-anchor and compare pre-LDPC coded BER and
the six bit-level distributions. If P04 begins with comparable pre-LDPC BER
but converges, the redundancy difference is directly demonstrated. If P04
has much lower pre-LDPC BER, investigate P05-specific waveform/equalization
processing before changing RF power.

## Outputs

Detailed packet, symbol, bit-LLR, rate-recovery and LDPC metrics:

`results/host_analysis_20260724/20260724_083725_934_p05_normal_packets_packets0_2_3_4_llr_rate_recovery_audit/`

Iteration and LLR sensitivity:

`results/host_analysis_20260724/20260724_164045_233_ldpc_llr_sensitivity/`
