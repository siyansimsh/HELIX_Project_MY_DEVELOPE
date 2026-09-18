# RX6 C=3 instability: offline root-cause review

Date: 2026-09-02  
Scope: offline evidence audit only. No socket was opened, no RFSoC command was
sent, and no live RF transmission was performed for this review.

## Executive conclusion

The preserved data do not support one single undifferentiated "unstable RX"
failure. They separate into at least two repeatable phenotypes:

1. **Run/global-invalid state:** all three 900-byte active hard-bit sections are
   wrong. B1 contributes 20 consecutive examples. This is most compatible with
   an earlier acquisition, synchronization, configuration, or persistent
   run-state problem. The current captures cannot distinguish RF/PSS/OFDM/CE
   from a host-to-firmware-to-PL startup-state problem.
2. **Strict C=3 third-section failure:** the first two complete 968-byte
   sections and all three 68-byte filler suffixes are exact, while only the
   third 900-byte active section is wrong. This excludes MATLAB, the host file
   buffer, UDP framing, and ordinary raw-output beat/lane loss. The closest
   remaining boundary is a full-length in-place error at or before hard-decision
   generation: third-block LLR/rate recovery/SD-FEC input or decoder state, or
   an earlier timing/OFDM/CE impairment that maps preferentially into block 3.

The output AXI handshake in the original RTL is a real protocol defect, but an
exhaustive minimal model of 12,995 symmetric/asymmetric one-drop lane cases
reproduced the captured strict-third fingerprint **zero** times. Any ordinary
drop makes the fixed-size capture enter the next frame and destroys at least
half of the final filler. The C=3 rate-state arithmetic and bounded-stall xsim
also complete all three blocks with the expected byte counts and TLAST. There
is therefore no evidence-grade reason to change RTL or build another BOOT now.

## Dataset and two failure populations

Seven preserved 20-packet series were compared: H1, H2, H3, R1, B1, B2, and
B3. Every input file is 2,904 bytes.

| Result | Count |
| --- | ---: |
| Complete packets | 140 |
| Canonical raw image | 102 |
| Noncanonical raw image | 38 |
| All three active sections wrong | 24 |
| Strict third-active-section only | 10 |
| Third-dominant plus a small section-1 error | 4 |

The canonical raw SHA-256 is
`f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877`.
The failure positions change among runs; there is no fixed failing packet
index and no repeated noncanonical active-section hash.

The strict-third events are H1:p1, H2:p15, H3:p17, R1:p4/p6/p9/p11,
B2:p7/p8, and B3:p1. In every one:

- bytes 1..1936 are canonical;
- the active part of section 3 (bytes 1937..2836) differs;
- all 204 filler bytes, including bytes 2837..2904, remain exactly zero.

This is a section-local decoder-side fingerprint, not a generic UDP packet
failure.

## Minimal mechanism models

The host-only model uses the actual C=3 layout: three 968-byte sections,
900 active bytes plus 68 filler bytes per section, transported as 363 64-bit
beats.

### Model A: output stalls once at the beginning of section 3

An unbackpressured source advances while the sink is stalled for one beat. A
fixed-length sink then accepts one beat from the following frame to reach 2,904
bytes. This produces the coarse `[correct, correct, wrong]` result, but shifts
the section-3 payload and destroys its exact 68-byte filler boundary.

That does not match any of the ten strict-third captures.

### Model B: a compliant ready/valid source sees the same stall

The source holds its current beat until accepted. The resulting 2,904-byte
frame remains completely exact. A stall by itself is therefore not corruption;
corruption requires a protocol violation or an earlier bad value.

### Model C: section-3 decoder/input data fail, forced filler remains valid

Corrupting only section 3's active decoded bits while preserving its filler
semantics reproduces the observed structural fingerprint exactly. It does not
prove whether the origin is LLR quality, rate adaptation, the SD-FEC input
state, or the decoder itself. It proves that this pre-/inside-decoder mechanism
is sufficient, not that it is the only sufficient mechanism.

### Raw lane-shift test

For all ten strict events, every stored 32-bit lane was compared with the
canonical section at non-zero shifts from -8 to +8 lanes. Across 35,280
non-zero-shift comparisons, the number of exact matches was **zero**. A
one-boundary direct-to-shift test also produced no improvement.

This strongly contradicts a clean 32-bit lane deletion, duplication, or shift
at the captured RX6 interface.

### TLAST-only failure

The known-good stream manager terminates RX using a configured fixed beat
count. `packet_fragmentation.v` declares the incoming `s_axis_tlast`, but its
SEND state increments `transfer_size_count` and generates outgoing TLAST from
`transfer_size`/MSS; incoming TLAST is not used. Losing TLAST alone therefore
cannot flip the received hard bits. It can still be a protocol defect, but it
is not a byte-corruption mechanism for these fixed 2,904-byte captures.

### Original 64-to-2x32 fork model

The known-good original fork was modeled as an unbackpressured 64-bit producer,
two independently accepted 32-bit lane subsequences, the existing lockstep
combiner contract, and a downstream sink that always captures 363 combined
beats. Every choice of no drop or one drop in either lane over the block-3
active interval was exhausted: 12,995 cases in total.

No case preserved blocks 1 and 2, corrupted only block 3 active data, and kept
the final 68 filler bytes exact. A lane loss permanently shortens that lane's
accepted sequence; the fixed-length sink must consume non-zero data from the
next repeated frame. This result does not prove the AXI interface good. It
rejects ordinary symmetric/asymmetric fork loss as the origin of the ten stored
strict-third packets.

### C=3 rate/state model and xsim

The three rate phases are `(16,16,16,9,J0)`, `(7,9,7,2,J0)`, and
`(14,2,14,11,J1)`. Block 3 is genuinely the only `JumpFirst1=1` path. However,
the exact arithmetic model and the bounded-stall VHDL simulation both accept
23,936 SD-FEC input bytes and one TLAST for every block, then produce three
status events and `3 x 121 = 363` output beats. No deterministic third-block
counter or TLAST off-by-one was found.

`b3_countF` really is missing a reset/idle assignment, but every uninterrupted
filler completion returns it to zero. A stale value would shorten a later
filler by 16 bytes per count, the opposite of the ten exact filler tails. The
Re/Im input FIFOs also ignore `full`, but the complete raw C=3 slot needs only
10,934 of 16,384 entries per FIFO even with zero drain. This remains a
robustness risk under a long stall plus forced-zero writes, not a reproduced
third-active-only mechanism.

## Layer-by-layer risk assessment

### Host file memory and UDP transport: low likelihood

- B1/B2/B3 contain 60/60 complete 2,904-byte, one-datagram receives with no
  truncation, desynchronization, socket overflow, or NIC-drop delta.
- `streamer::collect_armed_receive()` sizes and zero-initializes the vector,
  requires `complete` plus the exact byte count, and clears it on failure.
- The bad raw payloads are already different before MATLAB runs.
- Noncanonical active-section hashes do not repeat, which weakens stale-buffer
  replay or file overwrite.

Host RAM corruption cannot be mathematically excluded, but it is inconsistent
with the exact section/filler boundaries and clean transport metadata.

### MATLAB/post-decoder software: very low likelihood

MATLAB consumes the already-saved raw RX6 files. The strict section-3
difference exists in those files, so MATLAB cannot have created it. The 102
canonical files also prove that the same decoder/reference chain can produce
the exact expected image.

### LDPC host packing: current deterministic bug is unlikely

An older C=3 implementation had unsafe six-code-block handling, but the runner
used by B1/B2/B3 has the same binary hash and the current canonical 11-word
configuration test passes. A static packing error would not naturally produce
102 exact packets and variable failing positions. A **delivery/state** error is
not closed, however: LDPC register writes are fire-and-forget and the frozen
live manifests do not contain readback of the decoder register bank.

### Runner/control sequencing: plausible for the global-invalid population

B1, B2, and B3 have the same BOOT, runner, waveform, reference, and decoder
hashes and the same functional arguments. Their different outcomes therefore
require dynamic state or timing, not a deterministic argument difference.

The generic B-series sequence also does not use the source example's full
DirectRF setup ordering:

- `direct_loopback_order=false`;
- `ssb_post_load_settle_ms=0`;
- `initial_rx_settle_us=0`;
- one RFDC programming pass with a 10-ms settle.

Firmware sends the `loadSSB` ACK before receiving the payload and completing
the LBM DMA. The host has no positive completion receipt for that operation.
The original DirectRF example loads SSB before two RFDC passes and therefore
gives the LBM hundreds of milliseconds before the priming TX. This is credible
support for a hidden startup/acquisition state problem, particularly B1's
20-packet global-invalid state, but it does not explain the exact third-only
boundary by itself.

The generic runner's TX-then-triggerRX sequence is also used by the original
example. It is a potentially narrow timing contract, not a newly introduced
runner regression. Testing pre-arm later would be a deliberate discriminator,
not a claim that it is the historical flow.

### FPGA memory/state before SD-FEC: medium-to-high likelihood for strict C=3

For QPSK/n145/490-of-1024, the hard-output contract is C=3, K=7,744 bits,
F=544 bits, and equal E=14,578 bits for all three blocks. However, only code
block 3 takes the `JumpFirst1=1` rate-adaptation branch. This is a concrete
third-block-specific state-machine path and matches the recurrent location of
the local failures.

The known-good LDPC RTL also contains state worth auditing before any edit:

- `b3_countF` is not explicitly assigned in the reset/idle branches;
- the Re/Im FIFO `full` outputs are connected but are not used to backpressure
  the input writes;
- demapper completion can inject extra zero words while rate adaptation is
  still active;
- SD-FEC ready controls the FIFO drain and rate-adaptation progress.

The missing reset and ignored `full` are real robustness defects, but the
offline receipt now rejects both as sufficient explanations for the strict
fingerprint. Normal blocks 1 and 2 force `b3_countF` back to zero, and the raw
slot leaves 5,450 FIFO entries of no-drain headroom. The actual AMD SD-FEC and
its independent `DIN_WORDS` behavior remain outside the behavioral model, so
that boundary is still open.

### Post-SD-FEC output fork/handoff: real defect, contradicted as the stored origin

The original SD-FEC hard output is always ready, while its 64-bit word is split
into two 32-bit AXI streams without an atomic two-lane acceptance contract.
Asymmetric downstream backpressure can therefore desynchronize the lanes.
This should eventually be corrected as an interface-quality issue.

For the present root-cause question, the observed exact fillers, zero shifted-
lane matches, and the 12,995-case minimal model contradict ordinary persistent
or transient one-drop fork loss. A more elaborate loss-plus-insertion or
full-length substitution is logically possible, but no captured or simulated
evidence supports it. The fork should be hardened as a separately justified
engineering change, not used as the explanation for these packets.

Two later blocks also contain protocol/state risks that fit global failures
better than the strict-third fingerprint:

- `rx_controlled_buffer` advertises input ready continuously but can suppress
  FIFO writes when full;
- `packet_fragmentation` does not explicitly reset every completion/trigger
  state register.

Neither block knows the C=3 section boundary, so neither is a sufficient
third-only explanation without a compound trace.

### RF/environment and synchronization: still open, but not one explanation

A conducted cable and 20-dB attenuator reduce external 2.4-GHz interference;
they do not make the board electromagnetically isolated. A nearby router,
leakage, clock/RFDC state, or bad PSS/timing/CE can still cause a global-invalid
run. The known-good BOOT exports no trustworthy pre-RX6 I/Q/CE/LLR evidence, so
this boundary remains open.

Random ambient interference alone is a weaker explanation for ten failures
that repeatedly preserve two complete code blocks and every filler boundary.
The future 4.9-GHz policy is still sensible, but changing carrier cannot by
itself diagnose this third-block digital fingerprint.

## Ranked working hypotheses

The rankings differ by phenotype.

### Strict third-section failures

1. Bad or marginal block-3 LLR input, SD-FEC input/decoder state, or an
   unobserved delivery problem at that boundary. Block 3 is the sole
   `JumpFirst1=1` path, but deterministic surrounding arithmetic passed.
2. An earlier RF/timing/OFDM/CE impairment that maps preferentially into code
   block 3 and crosses the decoder threshold intermittently.
3. A complex full-length formatter/handoff substitution that does not create
   a persistent raw lane shift.
4. Simple output beat/lane loss or TLAST loss; these are contradicted by the
   exact filler and executable models.
5. Host memory, UDP, MATLAB, or file overwrite.

### Run/global-invalid failures

1. Receiver acquisition/synchronization or persistent PL state at run start.
2. Host/firmware setup ordering or unverified register/LBM completion state.
3. RF/RFDC/channel state.
4. Host transport/post-processing.

These lists are evidence rankings, not probability measurements or root-cause
declarations.

## Decision and next gate

Do not synthesize or deploy another BOOT from the current evidence.

The next work is offline:

1. audit LDPC register delivery/readback separately from the already-passing
   host packing calculation; current manifests prove the intended values, not
   that every decoder-bank write was accepted in the intended state;
2. compare the frozen original DirectRF initialization/settling contract with
   the generic runner to address the run-wide/global phenotype separately;
3. if block-3 localization is pursued later, collect one minimal per-code-block
   pre-SD-FEC receipt (accepted LLR count/status/energy or checksum), not another
   large pre-CE UDP sidecar;
4. keep the fork, retained counter, and ignored-FIFO-full findings as hardening
   backlog items, but do not synthesize them as speculative root-cause fixes.

Only after that gate should a new live test be proposed. The first host-only
protocol discriminator should use the known-good BOOT and change one explicit
control contract (for example, a pre-armed RX comparison or the frozen original
DirectRF setup sequence), with no metadata sidecar and no RTL change.

## Verification receipt

The three Python models and the 140-packet audit were rerun on 2026-09-02 and
passed. The preserved xsim log from the same unchanged VHDL/testbench sources
contains the expected three-block PASS receipt. Two redundant fresh xsim
invocations later stopped in Vivado's generated Tcl launcher with
`ERROR: unexpected exception` before simulation began; they produced no VHDL
assertion failure and are recorded as a simulator-launch issue, not as a new
RX6 model result.

## Reproducible evidence

- `results/host_analysis_20260901/rx6_c3_origin_audit/HISTORICAL_FORENSICS.md`
- `results/host_analysis_20260901/rx6_c3_origin_audit/historical_140/REPORT.md`
- `results/host_analysis_20260901/rx6_c3_origin_audit/historical_140/summary.json`
- `results/host_analysis_20260901/rx6_c3_origin_audit/C3_RATE_STATE_AUDIT.md`
- `results/host_analysis_20260901/rx6_c3_origin_audit/ORIGINAL_FORK_MIN_MODEL.md`
- `tools/audit_rx6_c3_failure.py`
- `tests/rx6_c3_failure_model_tests.py`
- `tests/rx6_c3_rate_state_model_tests.py`
- `tests/rx6_original_fork_min_model_tests.py`
