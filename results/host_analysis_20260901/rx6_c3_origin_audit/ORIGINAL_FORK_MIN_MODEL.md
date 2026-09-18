# RX6 known-good original-fork offline model

Date: 2026-09-02  
Scope: host-only; no socket, RFSoC command, production RTL edit, synthesis, or
BOOT generation.

## Audited source contract

The production VHDL working tree contains later experimental edits, so the
original behavior below was read from Git `HEAD`
`0e869000bbe794ccd3f1654e63429919a3776761`:

- `LDPCdecoder_top_v2.vhd` blob `dfef77a...`: SD-FEC
  `m_axis_dout_tready` is tied to `1`; the wrapper output register copies
  `b5_dataOut` and `b5_validOut` every clock.  Downstream TREADY therefore
  cannot hold the 64-bit hard-output beat.
- `LDPCdecoder_top_v2_wrp.vhd` blob `d4539e8...`: the same 64-bit beat is split
  into `m00=dataOutHD[31:0]` and `m01=dataOutHD[63:32]`; both branches receive
  the same TVALID/TLAST.  Only `m00_axis_tready` is assigned to the otherwise
  unused `readyOutHD` signal, and the child does not consume it.
- `fpga/HELIX.tcl`: the two outputs route through `S08→M08` and `S09→M09` of
  the same AXIS interconnect, then enter `S00/S01` of one AXIS combiner.
- The generated Vivado 2022.2 combiner implementation drives both input
  TREADY bits from one replicated expression and asserts output TVALID only
  when both input TVALIDs are set.  Thus its functional contract is lockstep
  pairing, not an intentional independently-drained two-lane fork.

The original source violates the AXI stability rule if either branch ever
backpressures it.  That is a real design risk.  The question tested here is
narrower: does the resulting beat/lane loss reproduce the preserved raw RX6
failure fingerprint?

## Executable minimal model

Test:

```text
tests/rx6_original_fork_min_model_tests.py
SHA-256 576671d2fe84d7c90f399a1f81260ffc6abe562760abd20053886b505a676355
```

The model applies the original contract:

1. The 64-bit producer advances whether a branch is ready or not.
2. Each 32-bit branch therefore contains an ordered subsequence of its source
   lane when it stalls.
3. The combiner pairs the accepted lower/upper subsequences in order.
4. The downstream RX6 capture stops after a fixed 363 combined beats, not
   from source TLAST.
5. Subsequent controlled packets use the same frame, so the model supplies
   repeated frames when a loss forces a fixed-size capture to continue.

Run result:

```text
known-good RX6 original-fork minimal model: PASS
searched one-drop lane pairs: 12995
target fingerprint reproductions: 0
historical strict third-only captures checked: 10
decision: simple symmetric/asymmetric fork loss is contradicted
```

The 12,995 cases exhaust lane-0/lane-1 choices of no drop or one dropped cycle
at every position of code-block-3 active data.  They include:

- a lockstep 64-bit beat loss;
- only the low 32-bit lane lost;
- only the high 32-bit lane lost;
- each lane lost at a different cycle, which temporarily cross-pairs lanes.

None produces all three required properties simultaneously:

```text
CB1 exact + CB2 exact + CB3 active wrong + final 68-byte filler exact
```

The reason is structural.  A branch loss makes its accepted sequence shorter.
For a fixed 363-beat capture, the tail must then reach into the next frame.
The next frame begins with non-zero active data, so at least the affected
32-bit half of the final filler is no longer zero.  A symmetric loss corrupts
both halves.  More losses cannot restore the missing count; reproducing the
target would additionally require an insertion/duplication, valid zero
padding after the frame, or a full-length in-place substitution mechanism.
Those are different mechanisms from ordinary backpressure loss.

## Check against 140 preserved packets

Ten of 140 packets are strict third-only failures.  All ten have:

- the first two 968-byte sections exact;
- only the third 900-byte active region changed;
- all three 68-byte filler tails exact;
- best 32-bit lane alignment at shift zero for both lanes.

Across those events, errors affect both four-byte halves rather than leaving
the unstalled half intact.  The mild R1 cases retain many words at their
original positions; the severe cases retain few or none.  No event has the
extended non-zero-shift match expected after a lane/beat deletion.

## Decision boundary

The original output fork remains an AXI compliance defect worth repairing in
a separately justified hardening change.  It is **not supported as the origin
of the ten strict third-only captures** by this model and the preserved byte
fingerprint.  Do not synthesize another fork-only BOOT to explain those
captures.

For the strict third-only phenotype, evidence currently favors a full-length
in-place change before or inside hard-decision generation: third-code-block
rate recovery/LLR feed/SD-FEC state is a closer match.  In this C=3 profile all
three blocks have the same E, but only block 3 takes `jump_first_1=1`, giving a
concrete third-block-specific state boundary to audit next.

Run-wide failures such as B1 are a separate phenotype and should not be forced
into this third-only explanation; setup/acquisition/reset sequencing remains a
more plausible boundary for those.
