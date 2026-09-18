# HELIX RX6 simulation-only reset matrix

This isolated workspace exercises the frozen HELIX synchronization RTL without
modifying or synthesizing the deployed design.  It compares these lifecycle
conditions with byte-identical input replay:

- R0: fresh elaboration, reset, replay A.
- R1: replay A, soft reset, replay A.
- R2-invalid: replay A, soft reset, 32768 all-invalid zero sample periods,
  replay A.
- R2-valid: replay A, soft reset, 32768 valid-zero samples, replay A.
- R3: replay A, downstream receiver-enable mask low only, replay A.

The chain is HBF_DS8 -> PSS FIR prefilter -> PSS0 correlation and dynamic
threshold -> comparator/timing selection -> CP correlation/CORDIC ->
packet_sync.  Frozen VHDL is compiled directly from `fpga/IP_REPO`.  The
checked-in simulation-only FIR and BRAM models stand in for Xilinx generated
primitives and are explicitly identified in the run manifest.

Run from the repository root with a new output path:

```bash
research/helix_rx6_reset_matrix_20260904/scripts/run_matrix_v2.sh \
  research/helix_rx6_reset_matrix_20260904/runs/production_full_v2_004 \
  production full
```

The runner uses Vivado Simulator 2022.2, matching the checked-in HELIX project.
An optional final `smoke` argument reduces all lengths to 64 samples for harness
validation; smoke results are not receiver evidence.

The runner refuses to overwrite an existing output directory.  Every run keeps
source/stimulus hashes, compile/elaboration/simulation logs, receipts, CSV
traces, per-stage hashes and first-divergence reports.

Use `run_matrix_v2.sh` for new work.  The older
`tb/helix_rx6_reset_matrix_tb.vhd` / `run_matrix.sh` pair is preserved because
it produced historical evidence, but its R3 incorrectly stalled HBF.  The v2
harness hardwires HBF clock-enable as the frozen wrapper does and applies the
test-only enable mask downstream.  The completed accepted run is
`runs/production_full_v2_003`; the example above deliberately names a new
directory because runners refuse overwrite.  See `REPORT.md` for the CP reset
finding, fidelity limits, preserved failures, and exact evidence paths.

## Isolated `packet_sync` lifecycle matrix

`tb/packet_sync_reset_matrix_tb.vhd` directly instantiates the frozen
`packet_sync.vhd` with `tests/vhdl/packet_sync_mem_model.vhd`.  It does not use
or modify the composite receiver testbench.  The `full` profile runs each case
twice in fresh XSim processes: R0, R1, R2-invalid, R2-valid, R3 enable masking,
a one-clock paired-valid bubble, and `low_cadence`.

The LOW-cadence case models the BW-low SSR=1 to SSR=2 ping-pong interface in
`FILTER_DS_x8_v3_v1_0.vhd`: both packet-sync inputs assert valid together for
one clock every eight clocks.  Its single trigger is coincident with a valid
word, and the stimulus supplies more valid words than `slotLength+2`.  The CSV
therefore distinguishes trigger acceptance and first output beat from frame
completion/TLAST.

Run from the repository root with a new output directory:

```bash
research/helix_rx6_reset_matrix_20260904/scripts/run_packet_matrix.sh \
  research/helix_rx6_reset_matrix_20260904/runs/packet_unit_full_v2_001 full
```

The packet runner refuses overwrite and records the cadence-reference hash,
frozen source hashes, per-run commands/status, full cycle CSV traces, PASS
receipts, repeat hashes and normalized event comparisons.  R3 remains a
testbench-only post-DUT valid mask because frozen `packet_sync` has no enable
input.

The completed V2 run is `runs/packet_unit_full_v2_001`.  Its LOW-cadence case
supplied 13 paired-valid words at exact eight-clock spacing; the trigger was on
a valid word, and the DUT produced one synchronized beat one clock later but no
TLAST.  See `PACKET_SYNC_MATRIX_NOTES.md` and the run's `analysis/summary.md`
for the evidence boundary and detailed interpretation.

## Actual vendor-FIR R0/R1 cross-check

`vendor_ip_crosscheck/` is a separate Vivado 2022.2 behavioral run using the
seven actual FIR Compiler configurations in case-local generated-IP trees.  It
keeps the frozen HBF/PSS VHDL and source XCI/COE/MIF untouched.  The accepted
run is `vendor_ip_crosscheck/runs/vendor_fir_r0_r1_005`.

HBF events remain exact between R0 and R1, while vendor-prefilter events 0--125
differ and a retained correlation-valid precedes the first new prefilter-valid
in R1.  See `vendor_ip_crosscheck/README.md` and the run's
`post_analysis/r0_r1_detail_001/detail.md`.  Its PASS means generation and
activity coverage only; it is not a PSS-correctness, ZCU208 timing, or hardware
result.
