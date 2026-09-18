# RX6 2.4 GHz cross-run interpretation — 2026-09-02

This report is derived solely from preserved `raw/Packet_*.bin`, manifests, and
transport sidecars. No socket, RFSoC command, waveform load, or RF transmission
was performed to create it.

## Scope

The comparison uses seven complete 20-packet captures with the common runtime
shape: 2.4 GHz, conducted path, RX6 / TX7.2x, QPSK, `n_re=145`, `490/1024`,
`BW_MODE_HIGH`, one warm-up TX and 20 measured captures. The 2026-08-18 rep1
directory is not included because it has no complete 2,904-byte RX6 packet set.

`canonical` below means byte-identical to the modal 2,904-byte RX6 payload
(`f30f82d7…0ef11877`), not merely a successful UDP receive. `third-only` means
the first two decoder-defined 968-byte sections are exact and only the third
section differs. These sections are a host-side C=3 reshape; they do not name a
specific FPGA FIFO, lane, or internal LDPC code block.

| Series | Canonical | Third-only | Multi-section | Noncanonical positions |
| --- | ---: | ---: | ---: | --- |
| 2026-08-18 rep2 | 17/20 | 1 | 2 | 0 multi; 15 third-only; 16 multi |
| 2026-08-18 rep3 | 18/20 | 1 | 1 | 0 multi; 17 third-only |
| R01 | 11/20 | 4 | 5 | 0 multi; 4, 6, 9, 11 third-only; 7, 13, 15, 17 multi |
| B1 | 0/20 | 0 | 20 | 0–19 multi |
| B2 | 18/20 | 2 | 0 | 7, 8 third-only |
| B3 | 19/20 | 1 | 0 | 1 third-only |
| 2026-09-02 host-evidence run | 17/20 | 1 | 2 | 0 multi; 17 multi; 18 third-only |

Aggregate over the 140 complete packets: 100 canonical, 10 third-only, and 30
multi-section failures. Every third-only failure retains the three exact
68-byte zero filler tails. No strict third-only failure is better explained by
a non-zero whole 64-bit-beat shift.

The successful payload is exactly the same SHA-256 in every canonical capture.
In contrast, no packet-0 multi-section failure or third-only failure shares an
identical erroneous 2,904-byte image with another series. This rejects a
simple model in which the host repeatedly receives one fixed stale UDP frame.
It does **not** reject unstable buffer-valid/reset behavior whose contents vary
from event to event.

## Evaluation of the two packet-order hypotheses

### Packet 0 as a startup/acquisition transient

This is supported as a candidate, not proven: packet 0 is a multi-section
failure in the 2026-08-18 rep2, rep3, R01, and the 2026-09-02 run. It is absent
in B2 and B3, while B1 is a run-wide failure. The generic runner enables RX
immediately after the warm-up send and its current capture has no exported
PSS/SSB-lock, AGC-settling, channel-estimate, or RF power trace. Therefore the
existing data cannot distinguish missed SSB synchronization from another
startup state (RFDC/AGC/packetizer/decoder reset-domain state).

### Packet 17 causing packet 18's third-only failure

The latest run has the locally suggestive order `17 multi -> 18 third-only`.
However it is not a necessary cross-run condition. Eight of the ten third-only
failures follow a canonical packet (rep2 packet 15, rep3 packet 17, R01 packets
4/6/9/11, B2 packet 7, and B3 packet 1); one follows another third-only packet
(B2 packet 8), and only the latest packet 18 follows a multi-section failure.

Thus a prior failed packet might influence the latest pair, but the observed
third-only mode also occurs without a prior full-packet failure. The data do
not support treating packet 17 as the established cause of packet 18.

## Timing and transport evidence for the latest run

All 20 packets were one complete 2,904-byte datagram, with zero socket overflow,
NIC drop, or transport desynchronization. The host-side TX-complete-to-first-
datagram latency was 330 us for failing packet 0, 514 us for failing packet 17,
and 455 us for third-only packet 18, compared with a 211 us median. This is a
timing correlation, not an SSB-lock measurement: two canonical packets also
had elevated latency (346 and 358 us).

The host evidence gates passed before the first TX: RFDC raw readback, 28 PL
configuration registers, an empty stale UDP queue, and two matching reads of
each of the 11 LDPC configuration registers. Those checks rule out host UDP
truncation/queue carry-over and a detectable pre-TX register-image mismatch;
they do not prove what the decoder consumed at a packet boundary.

## Current inference

The evidence calls for two separate candidate classes rather than one broad
"RF interference" explanation:

1. A run/startup acquisition or state problem can produce multi-section,
   approximately random failures and in B1 can persist for the full run.
2. An isolated third-section mode remains consistent with the C=3
   `jump_first_1` rate-adaptation boundary, an LDPC-input/decoder state issue,
   or a more complex asymmetric output-fork failure.

The simple "one post-decoder beat lost because TLAST/backpressure failed"
model does not fit the preserved third filler boundaries. Do not synthesize,
modify RTL, or replace BOOT based on this comparison alone. The next useful
evidence step is to expose or independently test acquisition state and the
C=3 third-boundary behavior; it is not another unconstrained live run.

## Provenance limitation

The historical B/R manifests record an operator-supplied BOOT hash. The host
did not cryptographically read the active SD image during those old runs, so
they are runtime-comparable captures but not strict BOOT-identical controls.
