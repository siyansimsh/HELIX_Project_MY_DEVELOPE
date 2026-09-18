# RX6 C=3 third-code-block audit: `jump_first_1`, LLR input, and output handoff

Date: 2026-09-02  
Scope: offline source, model, and simulation-log audit. This review did **not**
open a socket, operate the RFSoC, change RTL, synthesize, create a BOOT image,
or transmit RF.

## Question being answered

The recurring narrow RX6 fingerprint is:

```text
code block 0: active bytes correct; 68-byte filler suffix correct
code block 1: active bytes correct; 68-byte filler suffix correct
code block 2: active bytes wrong;   68-byte filler suffix still correct
```

This document audits the three places that could create that exact boundary:

1. the C=3-only `jump_first_1` rate-recovery path;
2. the LLR stream entering SD-FEC; and
3. the hard-decision output handoff from SD-FEC to RX6/packetizer.

It separates what is proved about the checked-in source from what remains
unobserved in a running FPGA. A host AXI-Lite readback proves the configuration
bank contents; it does not prove the instant at which the decoder consumes a
particular code-block configuration or LLR beat.

## Bottom line

`jump_first_1` is a real, third-code-block-specific branch, but the current
arithmetic and bounded-ready model complete it correctly. A normal output
fork/lane loss is inconsistent with the stored packets. The strongest remaining
*digital* candidate is instead the uninstrumented **end-of-demapper / LLR
tail** boundary: `lastIn` makes the LDPC core inject zero-valued LLR words while
rate recovery may still be draining its Re/Im FIFOs. That mechanism is present
in the checked-in RTL but has not been exercised with a real `lastIn` timeline
or measured in hardware. It is a targeted hypothesis, not a root-cause claim.

Accordingly, this audit does **not** justify another RTL edit or a BOOT build.
The next technical discriminator, if approved later, is an offline testbench
that drives a realistic `lastIn` at several positions around CB2/CB3 and counts
accepted real versus injected LLR beats at the SD-FEC input. It should be
completed before considering any on-board instrumentation.

## 1. `jump_first_1`: source path and arithmetic

For the frozen RX6 profile (`QPSK`, `n_re=145`, `490/1024`), the checked-in
configuration model derives three 16-lane rate-recovery phases:

| code block | first-1 | last-1 | first-2 | last-2 | `jump_first_1` | `jump_first_2` |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 16 | 16 | 16 | 9 | 0 | 0 |
| 1 | 7 | 9 | 7 | 2 | 0 | 0 |
| 2 | 14 | 2 | 14 | 11 | **1** | 0 |

The canonical 11-word LDPC register image includes the packed `JumpFirst1`
bits, with bit 2 asserted for this third block. `LDPCdecoder_top_v2.vhd`
selects the packed bit according to `b3_countC` (indices 0, 1, then 2), then
uses `jumpFirst1_s` in `send_punctured`, `send_bit1`, and `send_fillers`.
Thus the source matches the host-derived C=3 phase rule; this is not an
unexplained special case introduced by the runner.

The existing offline rate-state test passed on this checkout:

```text
tests/rx6_c3_rate_state_model_tests.py
  phases: (16,16,16,9,J0), (7,9,7,2,J0), (14,2,14,11,J1)
  one SD-FEC CB input: 704 punctured + 14578 transmitted LLR
                    + 544 fillers + 8110 zeros = 23936 bytes
```

The behavioral SD-FEC testbench also has prior successful XSim receipts for
three exact 23,936-byte CB inputs, three accepted input TLASTs, three status
events, and `3 x 121 = 363` decoded 64-bit beats. Its mocked IP deliberately
applies periodic `TREADY` stalls. This rejects an obvious deterministic
counter/TLAST error in the checked-in controller.

Limit: neither the host register receipt nor the behavioral model observes the
vendor SD-FEC IP in the deployed BOOT. They cannot prove that a real run used
the intended third-block branch at the intended time.

## 2. LLR/decoder-input boundary

### What the RTL does

The core latches the incoming packet end directly:

```vhdl
demapperDone <= lastIn;
```

While `demapperDone='1'`, the rate-recovery states `send_punctured`,
`send_bit1`, `send_bit2`, and `send_fillers` set `b3_extraRe='1'`.
`b3_extraRe` changes the quantizer input from normal demapper data to:

```vhdl
b0_valid <= "11";
b0_re1, b0_re2, b0_im1, b0_im2 <= 0;
```

Those are deliberate zero-valued LLR writes. `send_zeros` eventually clears
`b3_extraRe`, but there is no receipt in the currently deployed host manifest
for:

- when `lastIn` arrived relative to the CB2/CB3 state;
- how many real LLR writes were accepted after it; or
- how many injected zero LLR writes were accepted before the third SD-FEC
  TLAST.

This matters specifically because the demapper end is naturally adjacent to
the final code block, and code block 2 is also the only `jump_first_1=1`
branch. It is therefore capable of producing a third-block-local effect without
requiring any corruption in blocks 0 or 1. The current evidence does not say
that it *does* so.

### FIFO/backpressure assessment

The Re and Im deinterleaving FIFOs expose `full` (`b2_fullRe` and `b2_fullIm`),
but the wrapper advertises input ready continuously:

```vhdl
s00_axis_tready <= '1';
s01_axis_tready <= '1';
```

The FIFO `full` values are wired but not used as an upstream backpressure
condition. This is a real robustness gap. For the nominal C=3 raw LLR load,
however, the conservative no-drain accounting is only 10,934 entries per
16,384-entry FIFO, leaving 5,450 entries. It does **not** reproduce overflow
without additional writes. Forced-zero writes after `lastIn`, actual
cross-clock behavior, and the true SD-FEC ready pattern lie outside that bound.

The existing core testbench sets `lastIn => '0'` throughout. It validates the
normal three-CB transfer but deliberately does not cover this end-of-demapper
condition. This is the most valuable missing offline test coverage.

## 3. Decoder output and packetizer handoff

The checked-in source has a one-entry output register that holds a pending
hard-decision beat (and its last marker) when downstream ready is low. In the
current wrapper source, two 32-bit RX6 branches use a common acceptance gate:

```vhdl
core_ready      <= m00_axis_tready and m01_axis_tready;
m00_axis_tvalid <= validOutHD and core_ready;
m01_axis_tvalid <= validOutHD and core_ready;
```

`HELIX.tcl` connects these two outputs to `axis_interconnect_0/S08_AXIS` and
`S09_AXIS`, then to the AXIS combiner and packetizer path.

The wrapper testbench previously completed two independent five-cycle
asymmetric stalls, including one adjacent to the final beat, with exactly 363
transfers on each branch and exactly one TLAST per branch. The static
original-fork model was also rerun in this audit:

```text
tests/rx6_original_fork_min_model_tests.py
  one-drop lane pairs checked: 12,995
  strict-third target reproductions: 0
```

That result is decisive only against a conventional dropped/duplicated/shifted
64-to-2x32 output beat. Such a failure shifts the fixed-size packet and breaks
the final 68-byte zero filler. The ten stored strict-third packets retain all
filler suffixes exactly, so an ordinary output handoff loss does not explain
them.

This does not certify every packetizer or AXIS interconnect behavior. It means
that output handoff is lower priority than the pre-SD-FEC LLR boundary for this
specific raw-payload fingerprint.

## Evidence matrix

| Boundary | What current evidence supports | What it rules out | Remaining gap | Priority |
| --- | --- | --- | --- | --- |
| C=3 `jump_first_1` | Third block uniquely selects J1; arithmetic and mock transfer complete | Simple deterministic J1 counter/TLAST mistake | No real IP/branch-consumption receipt | medium |
| LLR tail / `lastIn` | Source injects zero LLRs after demapper end; no receipt counts them | Nominal input FIFO overflow without extra writes | Exact real `lastIn`, SD-FEC-ready, and injected-beat timing | **highest** |
| SD-FEC output / RX6 fork | Register and atomic source model preserve both branches under bounded stalls | One dropped/shifted fork beat as strict-third cause | Deployed BOOT provenance and compound fault traces | low for this fingerprint |

## Audit commands and results

All completed without hardware access:

```text
python3 tests/rx6_c3_rate_state_model_tests.py       PASS
python3 tests/rx6_c3_failure_model_tests.py          PASS
python3 tests/rx6_original_fork_min_model_tests.py   PASS
python3 tests/runner_ldpc_handshake_observability_tests.py  PASS
```

XSim compilation/elaboration of the checked-in LDPC testbench completed. The
shared XSim working directory also contains several prior successful test logs
for the core and wrapper checks above. A fresh invocation ended with XSim's
`unexpected exception when evaluating tcl command`, not a testbench assertion;
it is recorded as a local simulator/runtime problem and is **not** interpreted
as hardware evidence.

## Decision

Do not modify RTL, synthesize, or create a new BOOT from this audit. The next
evidence-producing action should remain offline: add a `lastIn` timing sweep to
the C=3 testbench, count the resulting real/injected LLR beats and SD-FEC
TLASTs per code block, and first determine whether that mechanism can even
produce the captured structure. Only if it can do so should a minimal,
measurement-oriented hardware change be considered.
