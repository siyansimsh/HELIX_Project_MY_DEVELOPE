# RX6 C=3 `lastIn` / LLR timing sweep

Date: 2026-09-02  
Scope: offline only. No RFSoC access, RTL change, synthesis, BOOT generation,
or RF transmission occurred.

## Purpose

This follows the C=3 boundary audit. The narrow question is whether the
checked-in `lastIn` behavior is at least *structurally capable* of producing
the stored RX6 fingerprint:

```text
CB0 active correct, CB1 active correct, CB2 active wrong,
with the fixed 68-byte filler suffix of every block still exact.
```

## Mechanism found in the source

`LDPCdecoder_top_v2.vhd` assigns `demapperDone <= lastIn`. If that one-cycle
condition is observed while rate recovery is in `send_punctured`, `send_bit1`,
`send_bit2`, or `send_fillers`, it latches `b3_extraRe <= '1'`. The input
quantizer then changes from demapper samples to two valid, all-zero complex
samples per cycle. `send_zeros` clears the flag later.

Therefore this is not a generic software hypothesis: it is an explicit
source-level path from packet end to additional zero LLR FIFO writes.

## Sweep model

The input contract for every C=3 block is fixed:

| region | bytes |
| --- | ---: |
| punctured zero LLR | 704 |
| transmitted LLR from the Re/Im FIFO | 14,578 |
| forced filler | 544 |
| forced tail zero LLR | 8,110 |
| total passed to SD-FEC | 23,936 |

`jump_first_1` changes only the CB2 rate-recovery ordering; it does not change
the 14,578-byte LLR budget. The model therefore conserves that budget and
replaces only the transmitted-LLR portion after a captured `lastIn`.

| scenario | CB0 real / injected LLR | CB1 real / injected LLR | CB2 real / injected LLR |
| --- | --- | --- | --- |
| no `lastIn` before end | 14,578 / 0 | 14,578 / 0 | 14,578 / 0 |
| `lastIn` after two CB LLR budgets | 14,578 / 0 | 14,578 / 0 | **0 / 14,578** |
| `lastIn` 4,096 bytes into CB2 | 14,578 / 0 | 14,578 / 0 | **4,096 / 10,482** |

In both `lastIn` scenarios the 704-byte punctured region, 544-byte forced
filler, and 8,110-byte forced tail remain unchanged. This is sufficient to
preserve the raw packet's exact filler boundary while damaging only the third
active hard-decision section, provided the vendor decoder reacts to degraded
LLR as expected.

The model passed:

```text
python3 tests/rx6_c3_lastin_llr_boundary_tests.py
PASS: checked-in RTL contains the lastIn -> b3_extraRe zero-LLR path
PASS: no-last baseline real/injected LLR [(14578, 0), (14578, 0), (14578, 0)]
PASS: CB2/CB3 boundary real/injected LLR [(14578, 0), (14578, 0), (0, 14578)]
PASS: partial-CB3 real/injected LLR [(14578, 0), (14578, 0), (4096, 10482)]
```

## Executed VHDL sweep

`tests/fpga/ldpc_3cb_lastin_timing_tb.vhd` connects the existing DUT
`dataOutRateAdap` / `validOutRateAdap` outputs, which are emitted only when the
same `b5_ready` condition accepts a word for the SD-FEC input. The behavioral
SD-FEC model separately checks every input TLAST and exact byte budget.

The initial XSim error was environmental: XSim launched from the filesystem
sandbox crashed in `HUTFileUtils::doWork` before time 0, while the identical
test launched normally from the user's terminal environment completed. The
`~/.Xilinx/xsim` cache was preserved as a timestamped backup and rebuilt; no
project, RTL, synthesis output, or BOOT image was modified.

Vivado 2022.2 executed the following real FIFO-write sweep:

| `NORMAL_INPUT_CYCLES` | CB0 zero / nonzero word bytes | CB1 zero / nonzero word bytes | CB2 zero / nonzero word bytes | SD-FEC input result |
| ---: | --- | --- | --- | --- |
| 0 (baseline) | 8,814 / 15,122 | 8,814 / 15,122 | 8,814 / 15,122 | all three TLASTs, each 23,936 bytes |
| 7,000 | 8,814 / 15,122 | 9,938 / 13,998 | no CB2 completion | CB0/CB1 TLAST; then timeout |
| 9,000 | 8,814 / 15,122 | 8,814 / 15,122 | **16,516 / 7,420** | all three TLASTs, each 23,936 bytes |
| 11,000 | 8,814 / 15,122 | 8,814 / 15,122 | 8,814 / 15,122 | all three TLASTs, each 23,936 bytes |

`zero_word_bytes` counts accepted byte budget carried by a wholly zero
128-bit rate-adapter word. It includes the expected forced-tail zero region,
so the evidential quantity is the difference from the baseline. At 9,000
cycles CB2 alone gains **7,702** zero-word bytes and loses exactly **7,702**
nonzero-word bytes, while its total and TLAST remain exact. This is the
minimal simulation reproduction of “first two blocks clean; third input
payload replaced/contaminated; framing intact.”

At 7,000 cycles the event instead alters CB1 and prevents CB2 from completing.
At 11,000 cycles it has no measurable effect. This establishes that the
failure mode is timing/state-sensitive rather than a permanent C=3 byte-count
error.

## Fine sweep: exact CB2-only boundary

The original four points did not establish how narrow the effect was.  The
same XSim harness was therefore extended to accept an explicit list of
`NORMAL_INPUT_CYCLES`, compiling the checked-in RTL once per invocation and
elaborating one isolated timing point at a time.  This is still an offline
simulation: the argument is a testbench cycle count, **not** a measured board
timestamp.

The coarse 100-cycle sweep covered 7,000 through 11,000.  It was followed by
one-cycle sweeps at each transition.  All full three-CB runs below preserve
all three SD-FEC input TLASTs and the exact 23,936-byte budget per CB.

| `NORMAL_INPUT_CYCLES` band | CB0 / CB1 | CB2 completion | CB2 zero-word delta from baseline | interpretation |
| --- | --- | --- | ---: | --- |
| 7,000--7,200 | CB1 has an early zero-word substitution | no | n/a | `lastIn` is early enough to alter CB1 and prevent CB2 completion |
| 7,300--8,314 | baseline | no | n/a | CB1 is clean, but the model has not completed CB2 by the 600 us limit |
| **8,315** | baseline | yes | **+10,454 bytes** | first full-frame CB2-only contaminated point |
| 8,400 | baseline | yes | +10,102 bytes | CB2-only contamination, all TLASTs exact |
| 9,000 | baseline | yes | +7,702 bytes | prior minimal-reproduction point |
| 10,000 | baseline | yes | +3,702 bytes | CB2-only contamination diminishes monotonically |
| 10,900 | baseline | yes | +118 bytes | only a small CB2 substitution remains |
| 10,920--10,926 | baseline | yes | **+22 bytes** | final non-baseline points |
| **10,927--11,000** | baseline | yes | **0 bytes** | exact baseline recovery |

The exact transition probes were:

```text
8311--8314: incomplete before CB2 status
8315:        CB2 zero/nonzero = 19268 / 4668 bytes

10921--10926: CB2 zero/nonzero = 8836 / 15100 bytes
10927--10930: CB2 zero/nonzero = 8814 / 15122 bytes (baseline)
```

Thus, in this model the full-frame, CB2-only replacement window is inclusive:

```text
8315 <= NORMAL_INPUT_CYCLES <= 10926
```

Inside it, the accepted CB2 byte count and TLAST never change; the excess
whole-zero 128-bit words replace the same number of non-zero LLR bytes.  This
is precisely the interface condition that a host-side byte-count or UDP
receipt cannot reveal.

The runner remains reproducible as a standalone offline test:

```bash
cd /home/lab609/HELIX_Project_My_Develope
tests/run_ldpc_3cb_lastin_timing_sim.sh 8314 8315 10926 10927
```

The runner accepts any list of non-negative testbench cycle values.  With no
arguments it retains the prior four-point smoke sweep.

## What this establishes and what it does not

Established:

- `jump_first_1` itself has no standalone byte-count discrepancy.
- The source contains a C=3-local-capable LLR replacement path.
- A real FIFO-write simulation can preserve three exact 23,936-byte TLASTs
  while replacing 7,702 bytes of the third block's nonzero rate-adapter
  payload with zero-word payload only.

Not established:

- that the running BOOT uses this exact source revision;
- that board-side `lastIn` occurs in one of the four vulnerable states;
- that the actual Re/Im FIFO has the critical occupancy at that instant; or
- that AMD SD-FEC maps the substituted LLR to the stored third-block CRC
  result.

## Decision

Do not change RTL or build a BOOT from this result. The behavioral mechanism
is now bounded, but it is not yet a board root cause. The requested offline
comparison of the generic runner with the original DirectRF ordering is now
recorded in
[`DirectRF source flow vs. B-series generic runner`](../results/host_analysis_20260902/directrf_sequence_diff/REPORT.md).
It establishes that host packet/send timestamps cannot measure, or directly
place, the PL AXI `lastIn` cycle in the **8,315--10,926 cycle model window**.
The runner can still influence startup/acquisition indirectly, but it cannot
be credited with a direct `lastIn` timing cause from host timing alone. The
current VHDL testbench observes the existing external rate-adapter handoff; it
does not expose the DUT-local `b3State`, nor can it measure the board's actual
`lastIn` time.

If the runner ordering cannot exclude this window host-side, the threshold for
an instrumentation image is now precise: acquire board evidence of the three
quantities below:

```text
lastIn time relative to rate-recovery state
real versus injected LLR count per code block
SD-FEC input TLAST count and byte count per code block
```

Only a measurement showing CB0/CB1 clean and CB2 receiving injected LLR would
justify a minimal observability or repair change.
