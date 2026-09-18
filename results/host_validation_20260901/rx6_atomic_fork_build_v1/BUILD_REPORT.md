# RX6 atomic fork candidate — offline build report

Date: 2026-09-01

This report records the work completed before any SD-card deployment. No board
was programmed, no SD card was written, and no live RF transmission was run.

## Scope

The candidate is the previously simulated atomic RX6 fork/backpressure change:

- `LDPCdecoder_top_v2` accepts a common downstream-ready and holds one decoded
  64-bit beat, including its final marker, while stalled.
- `LDPCdecoder_top_v2_wrp` exposes both 32-bit branches only when both are
  ready, so the fork commits atomically.
- Vivado elaboration required the internal `validOutHD_r` mirror because
  VHDL-93 does not allow reading an `out` port. This is a legality repair of
  the same handshake register, not a new algorithmic change.

The source tree was already dirty before this build and contains other user
changes. Therefore this artifact is a candidate built from the current
working tree, not a claim that the whole repository is a clean baseline.

## Build

Vivado 2022.2, part `xczu48dr-fsvg1517-2-e`, board
`xilinx.com:zcu208:part0:2.0`, top `design_1_wrapper`.

- Synthesis: completed, 0 errors, 0 critical warnings.
- Implementation/write_bitstream: completed, 0 errors.
- Final routed timing: WNS `+0.004 ns`, WHS `+0.009 ns`, TNS `0`, THS `0`;
  all user timing constraints reported met.
- DRC: 0 errors, 158 warnings. Warnings are retained for review and include
  inherited clock-route, BRAM collision advisory, input-pipelining, and
  no-routable-load messages.

Full logs and reports are in `vivado_synth_impl5.log` and `reports5/`.

## Candidate artifacts

The implemented PL bitstream is:

`BOOT_atomic_fork_v1.bit`

It was packaged with the carried-forward DirectRF FSBL, PMUFW, and application
ELFs from the archived workspace. The resulting independent candidate is:

`artifacts/BOOT_atomic_fork_v1.bin`

The exact bootgen input description is `artifacts/BOOT_atomic_fork_v1.bif`.
The candidate BOOT SHA-256 is recorded in `candidate_manifest.json` and
`SHA256SUMS.txt`. The known-good reference remains unchanged at SHA-256
`0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`.

## Gate

This candidate has not been loaded onto the ZCU208 and has not been tested by
UART or RF. Human review of the manifest, timing/DRC warnings, and the
carried-forward software artifacts is required before any SD-card copy.

**STOP BEFORE LIVE RF TRANSMISSION**
