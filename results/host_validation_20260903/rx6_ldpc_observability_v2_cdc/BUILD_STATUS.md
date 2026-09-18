# RX6 LDPC passive observability v2 — build status

**Status: REJECTED — do not package or deploy.**

This offline build uses Vivado 2022.2, device `xczu48dr-fsvg1517-2-e`, and
adds only read-only RX6 LDPC observability.  No SD card, board, UART, runner,
or RF path was accessed.

## What was verified

- The source-level VHDL and host contract tests passed.
- The initial implementation (v1) was rejected: its decoder-clock status
  signals drove the AXI-Lite read-data logic directly, producing 32 new setup
  failures with worst slack `-3.944 ns`.
- v2 uses a two-flop `ASYNC_REG` synchronizer into the AXI-Lite clock domain.
- A narrow false-path to **only** v2's first synchronizer stage was applied in
  memory to the routed v2 checkpoint.  It removes the new artificial CDC
  timing path; this is recorded in
  `reports/route_cdc_with_cdc_exception_whatif.rpt`.

## Blocking evidence

After the narrow CDC exception, the routed checkpoint still reports:

```text
WNS = -0.100 ns
TNS = -1.193 ns
Failing setup endpoints = 25
```

The worst path is unrelated to the observability status interface:

```text
RFADC FABRIC_CLK
  -> automatic_gain_contr_0/data_out_0_I_reg[9]
```

See `reports/route_timing_summary_with_cdc_exception_whatif.rpt`, especially
the design summary and worst-path section.  The status CDC also retains
intentional multi-bit snapshot warnings; the host's two-identical-reads rule
is required before treating those counters as evidence.  Two duplicated
`lastIn_seen` observations produce CDC fan-out warnings and must be resolved
or explicitly justified before any future deployment.

## Consequence

There is deliberately no `.bit`, `.bif`, manifest, or `BOOT*.bin` in this
directory.  It would be unsafe to create a candidate BOOT from a build that
does not meet timing.  The next engineering decision is to recover a
timing-closed baseline/provenance for the known-good deployed BOOT or perform
a separately scoped base-design timing-closure investigation; it is not safe
to conceal the RFADC-to-AGC failure with a broad timing exception.
