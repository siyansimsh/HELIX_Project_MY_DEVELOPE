# RX6 historical sideinfo: CRC / CE / energy / CFO correlation

## Scope and safety

This is an offline re-decode of preserved raw RX6 captures.  No board, RFSoC
socket, BOOT image, RTL, or live RF transmission was used or changed.

The two captures use the same historical RX6 side-information layout and carry
per-packet channel-estimation (CE), energy, and CFO exports:

| Capture | Raw RX6 packets re-decoded | CRC result |
| --- | ---: | --- |
| `20260819_025342_..._sideinfo_block1_20pkt_...` | 20 | 20 pass / 0 fail |
| `20260819_030959_..._sideinfo_block2_20pkt_...` | 20 | 19 pass / 1 fail (`Packet 0`) |

The newly generated decoder evidence is kept separately at:

```text
results/host_analysis_20260902/rx_acquisition_observability_audit/
  sideinfo_block1_split6/
  sideinfo_block2_split6/
  c3_fingerprint/
```

## The discriminating packet

`block2 / Packet 0` is a genuine RX6 failure in the preserved raw bytes, not a
manifest-only verdict:

```text
BER       = 10633 / 21504 = 0.494466145833
CRC-24A   = 0x7D8413 (FAIL)
C=3 audit = multiple_sections_failed
```

Its 68-byte zero filler tails remain exact for all three code blocks.  Thus it
does not have the historical `first two exact / third bad` fingerprint, and the
simple model of losing one unbackpressured 64-bit output beat does not fit this
packet.

## Same-packet CE / energy / CFO comparison

The failing Packet 0 differs sharply from the 19 passing packets in CE quality
and the exported noise estimate:

| Quantity | Block2 Packet 0, CRC fail | Passing-packet reference / range | Interpretation |
| --- | ---: | ---: | --- |
| CE RMS magnitude | 344.39 | about 812.34–827.20 | materially degraded |
| CE median magnitude | 30.07 | about 810.72–824.82 | collapsed |
| CE coherence after relative linear-phase removal | 0.1188 | 0.9887–1.0000 | CE does not resemble a valid packet after ordinary timing/phase correction |
| CE NRMSE to passing reference | 1.0387 | 0–0.1012 | anomalous |
| exported noise power | 0.81395 | 0.00874–0.06228 | 68.63× the passing median |
| exported signal power | 0.0045624 | 0.0044250–0.0046692 | normal range |
| exported CFO | -1313 Hz | -1611 to +1014 Hz | not independently diagnostic |

The comparison rules out two overly simple explanations:

1. It is **not merely low received energy**: the exported signal-power value of
   the failed packet is within the passing range.
2. It is **not explained by the scalar CFO alone**: a passing Packet 2 has the
   same exported `-1313 Hz` value, and other passing packets span the stated
   CFO range.

The all-pass block1 capture independently shows the expected healthy envelope:
all 20 packets decode with BER 0, CE RMS remains approximately 812.48–824.11,
and exported noise is approximately 0.00935–0.03702 despite CFO values that
also vary packet to packet.

## What this establishes

For this historical full-packet failure, the earliest observable divergence is
already present at the CE/DM-RS-side measurement (or in a fault that affects it
and RX6 jointly).  The raw packet itself fails, so this cannot be a MATLAB
decoder-only artefact or only a host manifest/runner reporting error.

This gives a concrete, testable leading family of causes:

```text
packet start / synchronization timing / AGC or gain state / CE acquisition
    -> degraded CE and high exported noise
    -> full RX6 decode corruption
```

It does **not** identify which member of that family is responsible.  The
present bitstream does not expose per-packet `PSS valid`, `SSB valid`, AGC
`lock`, or AGC gain values through a read-only status interface, so these data
cannot prove a PSS miss or an AGC state transition.  The older RX8 PSS-gated
export proves that a historical PSS-gated capture reached the host; it is not a
per-packet acquisition log for these RX6 runs.

## Relation to the third-code-block failures

The separate C=3 audit still leaves a distinct class open: strict third-only
failures preserve their three filler tails and are compatible with a
third-code-block LLR/rate-recovery/decoder-input boundary.  The Packet 0 result
here is *not* that class.  Therefore the evidence supports at least two
mechanism families rather than one universal explanation:

1. a start/acquisition/CE-side event that can corrupt an entire RX6 packet; and
2. a possible block-3-specific digital boundary that needs separate proof.

No RTL change follows from this report.

## Bounded next decision

Before any hardware modification, use this result to audit the exact historical
DirectRF versus generic-runner initialization, warm-up, re-arm, and settling
order.  The next live experiment, only if explicitly approved, should be a
fixed known BOOT/profile test designed to discriminate the two families: retain
per-packet CE/energy/CFO and compare the startup packet with later packets
without changing RTL, BOOT, or waveform parameters.  A repeated association of
CRC failures with the CE/noise signature would localize the first fault boundary
to acquisition/CE; a lack of association would instead move priority to the
digital C=3 path and runner/transport ordering.
