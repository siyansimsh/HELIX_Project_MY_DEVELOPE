# RX6 LDPC passive observability v1

## Purpose

This candidate adds measurement only.  It does not alter the RX6 LDPC input
data, AXI-stream `ready`/`valid`, TLAST, FIFO controls, SD-FEC controls, or
the atomic output fork.  It exists to distinguish a board-level C=3 / third
code-block handoff defect from a host-side interpretation of packet bytes.

The active, already deployed BOOT does **not** expose these registers.  A
separate synthesis, implementation, BOOT package, SD-card deployment, boot
check, and explicitly authorised no-TX preflight will be required before this
can produce board evidence.

## Exact tap point

The counter process only samples the already-existing SD-FEC acceptance
condition:

```vhdl
b4_valid_r = '1' and b5_ready = '1'
```

This is the accepted `s_axis_din` beat.  A cycle with `b4_valid_r = '1'` and
`b5_ready = '0'` increments the passive stalled-cycle counter.  No signal in
this process feeds the decoder.

## Register page

The existing configuration image remains at `0xB000D000 + 0x00..0x2c`.
The new, read-only page is:

| Address | Content |
| --- | --- |
| `0xB000D030` | magic/version/flags: high 24 bits must be `0x4C4401` |
| `0xB000D034` | accepted SD-FEC input beats |
| `0xB000D038` | stalled SD-FEC input cycles |
| `0xB000D03C` | `lastIn` snapshot: seen, B3 state, B3 CB index, cycles since trigger, event count |
| `0xB000D040` | CB0 accepted bytes in `[15:0]`, TLAST count in `[31:24]` |
| `0xB000D044` | CB1 accepted bytes / TLAST count |
| `0xB000D048` | CB2 accepted bytes / TLAST count |
| `0xB000D04C` | CB0 literal all-zero accepted-payload bytes |
| `0xB000D050` | CB1 literal all-zero accepted-payload bytes |
| `0xB000D054` | CB2 literal all-zero accepted-payload bytes |

All values reset at `triggerIn`, then remain stable until the next trigger.
They cross from the decoder clock domain to AXI-Lite through an explicit
two-stage, read-only synchronizer. This adds two AXI clock cycles of
observation latency only; it has no connection back into the decoder. Because
individual counter bits are synchronized rather than transferred as an
intrusive live snapshot, the host retains its existing two-read equality
check and rejects a changing value.

## Evidence semantics

`zero_value_accepted_bytes` means a payload beat accepted by SD-FEC whose
128-bit data payload was literally zero.  It must **not** be relabelled as
"artificially injected LLR" by itself: the pre-existing deinterleaving FIFOs
do not carry a provenance tag.  The independent `b3_extraRe`-derived status
flag records whether the source-side zero-substitution state was observed in
the same packet.  The conjunction of:

1. a `lastIn` snapshot in a specific B3 state/CB;
2. `b3_extraRe` observed;
3. an abnormal CB2 literal-zero count; and
4. a malformed CB2 byte/TLAST count

is direct, bounded evidence for the timing mechanism.  A missing conjunction
does not prove the timing hypothesis.

## Host fail-closed contract

The generic runner adds:

```text
--require-ldpc-handshake-observability
```

Before any warm-up or measured transmission, this option reads `0x...D030`
twice and requires masked magic `0x4C440100`.  A legacy BOOT returns no valid
capability and the runner fails before TX.  For every later packet it reads
each status word twice, writes the raw values and decoded CB fields to the
manifest, and never claims a legacy all-zero register as evidence.

## Verification performed today

Passed:

- Vivado `xvhdl --2008` analysis of the core, AXI-Lite, wrapper, and existing
  core/wrapper testbenches.
- `runner_ldpc_handshake_observability_tests`.
- `ldpc_rx6_observability_rtl_contract_tests`.
- Existing source-faithful-runner and host-evidence tests.

The first full 2022.2 implementation exposed a real CDC defect in the initial
observability wiring: decoder-clock counters were read directly by AXI-Lite.
The final 32 failing setup paths were all from those newly added counters to
the AXI read-data register (worst slack `-3.944 ns`). That implementation is
rejected and must never be packaged.

The revised implementation adds the explicit two-stage CDC described above
and constrains only the asynchronous path into its first stage.  A read-only
what-if check on the routed revised design confirms that this removes the
newly-added CDC timing failure.  It also exposes a separate setup failure in
the pre-existing RFADC-to-automatic-gain path: `WNS=-0.100 ns`, `TNS=-1.193
ns`, and 25 failing endpoints.  Therefore the revised implementation is also
not timing-closed and cannot be used to make a candidate bitstream or BOOT.
The supporting reports are
`results/host_validation_20260903/rx6_ldpc_observability_v2_cdc/reports/`.

The existing XSim C=3 dynamic test elaborates successfully but its run phase
still fails before HDL execution with Vivado 2022.2's local Tcl/autoload
`unexpected exception`. There is no VHDL assertion failure. Dynamic XSim
evidence is therefore still unavailable.

## Explicit non-actions

- No timing-closed bitstream or BOOT package exists for either observability
  implementation.
- No SD-card write, board access, or RF transmission occurred while creating
  either observability implementation.
- The active BOOT and its known-good backup were not changed.
