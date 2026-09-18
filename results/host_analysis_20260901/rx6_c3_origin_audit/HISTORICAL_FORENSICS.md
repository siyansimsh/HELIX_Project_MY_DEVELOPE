# RX6 C=3 historical raw-packet forensics

Date: 2026-09-01  
Scope: offline, read-only comparison of the seven 20-packet RX6 captures listed
below.  This note does **not** claim an FPGA, RF, LDPC, or runner root cause.  It
records what the captured raw RX6 bytes can and cannot distinguish.

## Exact input directories

All inputs are 20 raw `Packet_*.bin` files of 2,904 bytes each.

| Label | Result directory |
| --- | --- |
| H1 | `results/phase1_2_conducted_joint_sweep_20260718/20260818_234820_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x` |
| H2 | `results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x` |
| H3 | `results/phase1_2_conducted_joint_sweep_20260718/20260818_235007_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep3_rf2400_rxSPLIT6_txSPLIT7_2x` |
| R1 | `results/operator_campaigns/20260901/R01_2p4_rx6_exact_20260818_runtime_repeat/20260901_221553_R01_2p4_rx6_exact_20260818_runtime_repeat_R1_live_review_only_rf2400_rxSPLIT6_txSPLIT7_2x` |
| B1 | `results/operator_campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20/20260901_230348_B01_2p4_rx6_sdboot_known_good_3x20_B1_live_rf2400_rxSPLIT6_txSPLIT7_2x` |
| B2 | `results/operator_campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20/20260901_231454_B01_2p4_rx6_sdboot_known_good_3x20_B2_live_rf2400_rxSPLIT6_txSPLIT7_2x` |
| B3 | `results/operator_campaigns/20260901/B01_2p4_rx6_sdboot_known_good_3x20/20260901_232209_B01_2p4_rx6_sdboot_known_good_3x20_B3_live_rf2400_rxSPLIT6_txSPLIT7_2x` |

The most-common raw packet, found in 102 of 140 captures, is the canonical
expected RX6 image:

```text
SHA-256 f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877
```

Because the transmitted payload is static, an exact canonical raw image proves
that the received raw bytes are the expected image; it cannot alone exclude a
stale copy of that same expected image.

## Packet accounting and position

`G` below means raw SHA equals the canonical image; `F` means it does not.

```text
H1  GFGGGGGGGGGGGGGGGGGG   19/20 canonical
H2  FGGGGGGGGGGGGGGFFGGG   17/20 canonical
H3  FGGGGGGGGGGGGGGGGFGG   18/20 canonical
R1  FGGGFGFFGFGFGFGFGFGG   11/20 canonical
B1  FFFFFFFFFFFFFFFFFFFF    0/20 canonical
B2  GGGGGGGFFGGGGGGGGGGG   18/20 canonical
B3  GFGGGGGGGGGGGGGGGGGG   19/20 canonical
```

Thus 102/140 packets are canonical and 38/140 are noncanonical.  Failure
positions vary from run to run; B2's adjacent `p7,p8` pair is not a stable
packet-index signature, and B3 has a fault at `p1` instead.

### Three-section raw layout

The 2,904-byte image has three 968-byte logical sections.  Per section, the
first 900 bytes are active packed hard bits (7,200 bits); the last 68 bytes are
zero padding (`F=544`).  With one-based packet byte indexing this is:

```text
section 1: active 1..900       padding 901..968
section 2: active 969..1868    padding 1869..1936
section 3: active 1937..2836   padding 2837..2904
```

The sections are the MATLAB/RX6 decoder's C=3 interpretation.  They are not,
by themselves, evidence of an FPGA lane, FIFO, or code-block boundary.

The 38 noncanonical packets split as follows:

| Raw phenotype | Count | Packet identities |
| --- | ---: | --- |
| All three active sections differ | 24 | H2:p0,p16; H3:p0; R1:p0; B1:p0..p19 |
| Strict third-active-section only | 10 | H1:p1; H2:p15; H3:p17; R1:p4,p6,p9,p11; B2:p7,p8; B3:p1 |
| Third dominant, with a small section-1 difference | 4 | R1:p7,p13,p15,p17 |

The recurring strict phenotype is therefore real in the raw bytes: section 1,
section 2, and all three padding ranges are byte-for-byte canonical, while
only section 3 active bytes differ.  It is distinct from the 24 global-invalid
packets, not proof that both have the same cause.

## Strict third-only events

For every event in this table, all 204 padding bytes are still exactly the
canonical zero filler, and bytes 1..1936 are exactly canonical.  The changed
byte/bit counts therefore refer only to active bytes 1937..2836.

| Event | Changed active bytes / 900 | Changed active bits / 7,200 | Exact direct 32-bit lanes / 225 | Best nonzero lane-shift exact matches |
| --- | ---: | ---: | ---: | ---: |
| H1:p1 | 895 | 3,500 | 0 | 0 |
| H2:p15 | 761 | 3,107 | 34 | 0 |
| H3:p17 | 895 | 3,528 | 0 | 0 |
| R1:p4 | 37 | 62 | 205 | 0 |
| R1:p6 | 48 | 68 | 194 | 0 |
| R1:p9 | 67 | 113 | 186 | 0 |
| R1:p11 | 70 | 125 | 184 | 0 |
| B2:p7 | 895 | 3,634 | 0 | 0 |
| B2:p8 | 589 | 2,372 | 74 | 0 |
| B3:p1 | 759 | 3,066 | 34 | 0 |

The small R1 errors are mostly direct, in-place bit errors.  The more severe
historical/B2/B3 errors have few or no intact 32-bit lanes; this is an observed
property of the packed RX6 image, not ADC/RF amplitude saturation.

## 32-bit lane-shift / drop-shift test

### Method

Each 900-byte third active section was divided into 225 consecutive stored
four-byte lanes.  For each of the ten strict third-only events, the received
lane at position `i` was compared exactly with canonical lane `i+s` for every
nonzero `s` in `[-8,-1]` and `[1,8]`.  This makes 35,280 nonzero-shift lane
comparisons in total.  A single 32-bit lane deletion/insertion in a raw packet
stream would predict an extended suffix/prefix of exact matches at `s=+1` or
`s=-1`; a larger shift would similarly show at a nonzero `s`.

### Result

There are **zero exact 32-bit lane matches at every tested nonzero shift**, in
all ten strict events.  The best exact-lane score is always the unshifted
comparison shown in the table.  A one-switch test (direct alignment on one side
of a candidate boundary, `s=±1` or `±2` on the other) likewise never improves
over the direct-only score; the optimum is the degenerate case with no shifted
region.

This is strong negative evidence against a clean 32-bit-lane
drop/duplication/shift at the captured raw RX6 packet interface.  It is also
consistent with the preserved section padding: a raw-stream shift across a
section boundary would normally disturb the padding pattern.

It does **not** rule out a problem earlier in the signal/decoder chain where a
lost or corrupted value is transformed by coding, deinterleaving, scrambling,
or decoding into many different hard-bit errors.  Nor does it rule out a
full-length internal handoff/formatter error that does not manifest as a fixed
raw 32-bit shift.

## Other offline observations and bounded conclusions

- Every B1/B2/B3 packet transport record is one complete 2,904-byte datagram;
  no B-series result reports UDP truncation, socket overflow, or NIC drops.
  This weakens a simple host-side short receive explanation for the strict
  events.
- Across all 140 packets and their active 900-byte sections, no noncanonical
  active-section SHA repeats.  B2:p7 and B3:p1 share some wrong-bit positions
  but are not the same bad payload or the same exact error mask.  This weakens
  a simple replay of one static stale bad block, though a stateful buffer error
  is not excluded.
- The strict third-only errors appear at changing packet positions and coexist
  with 102 exact canonical packets.  This weakens a fixed deterministic C=3
  packing rule that would fail every packet in the same way.  It does not
  exclude a state-dependent packing/handshake defect.
- Conducted operation reduces the case for external over-the-air interference,
  but this capture set has no pre-RX6 I/Q, PSS/timing, CE, CFO, SNR, or energy
  sidecar.  The raw data alone cannot separate an upstream RF/synchronization/
  OFDM/CE failure from an RX6/digital-output-path failure.

### Evidence ranking (not a root-cause declaration)

1. **State-dependent full-length RX6 output phenomenon** is supported by the
   recurring C=3 tail phenotype, changing packet positions, and preserved
   framing/padding.
2. **Upstream bad input to RX6** remains plausible because no pre-RX6 evidence
   exists in these captures.
3. **TLAST/backpressure/fork/formatter issue** would require a full-length
   in-place substitution rather than ordinary lane loss. A separate exhaustive
   original-fork model found zero matches in 12,995 symmetric/asymmetric
   one-drop cases, reinforcing the raw shift result.
4. **Static deterministic packing constant or one stale bad block** is weakened
   by the successful packets, variable locations, and nonrepeating bad blocks.
5. **Host UDP truncation/short receive** is weakened for B1/B2/B3 by complete
   2,904-byte datagrams and clean transport metadata.

The next discriminating evidence must be an independently trustworthy upstream
tap/counter or a controlled comparison that changes exactly one known
pre-RX6/RX6 boundary.  Repeating the same 20-packet test can establish a rate,
but cannot alone identify which of these remaining boundaries originated a
full-length, third-section-only bad image.
