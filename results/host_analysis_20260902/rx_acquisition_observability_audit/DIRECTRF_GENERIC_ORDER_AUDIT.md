# DirectRF versus generic runner: first-packet control-order audit

## Scope

This is a source and preserved-command audit only. It does not open an RFSoC
socket, change the board, write an SD card, modify RTL, or transmit RF.

The comparison distinguishes two baselines that must not be conflated:

1. the historical **2.4 GHz generic-runner** sequence used by the 2026-08-18
   RX6 experiments and the current R1/B-series reproduction commands; and
2. the original **DirectRF loopback source** in `examples/loopback_test.cpp`,
   plus its explicit DirectRF 5.25 GHz evolution in
   `examples/directrf_OTA_loopback_test.cpp`.

The historical 2.4 GHz results were generic-runner results; they did *not*
claim to use `--direct-loopback-order`. Therefore this audit does not rewrite
their provenance. It tests whether a concrete DirectRF/generic order delta is
a plausible explanation for the startup/all-section failure class.

## Control-order comparison

| Operation | Original 2.4 GHz DirectRF example | Historical 2.4 GHz generic runner | Consequence |
| --- | --- | --- | --- |
| Disable RX / write digital controls | `configure_radio()` | `configure_digital_platform()` | Both reset/disable RX and configure digital radio state. |
| Upload SSB | **before** RF frequency programming | **after** all RFDC programming/readback | The generic runner moves SSB loading to the end of setup. |
| RFDC/NCO operation after SSB request | `set_freq_band()`, then 10 ms wait | none; SSB is loaded only after the 1-pass RFDC 10 ms + 10 ms waits | DirectRF naturally leaves a post-SSB interval; generic does not. |
| Explicit post-SSB guard | at least 10 ms before priming TX | **0 ms** (`--ssb-post-load-settle-ms 0`) | This is the material first-packet delta. |
| Priming TX | one TX with RX disabled | one TX with RX disabled | Same intended role; neither capture records it. |
| Enable RX | after priming TX | after priming TX | Same. |
| First measured grid | immediate after RX enable | immediate after RX enable | No extra RX settling in either historical path. |
| Later packets | TX then receive, 100 us gap | TX then receive, 100 us gap | This does not explain a startup-only failure by itself. |
| RX rearm / per-packet reset | none | none | Not a difference in the frozen R1/B profile. |

The current generic runner has an explicit `--direct-loopback-order` mode that
reconstructs the evolved DirectRF ordering: configure digital → load SSB →
two RFDC passes with 100 ms at each stage → 10 ms post-SSB guard → one
RX-disabled priming TX → enable RX → measured traffic. Its host-only contract
test passed, but this mode is intentionally **not** the historical 2.4 GHz
generic profile.

## Why the zero SSB guard is technically real

This is not a cosmetic `sleep` comparison. The firmware sends the `loadSSB`
ACK *before* it sleeps, receives the SSB UDP payload, invokes the LBM DMA, and
asserts `LBM_START`:

```text
host load_SSB()
  -> firmware sends ACK
  -> firmware sleeps 1 ms
  -> firmware recvUDP(payload)
  -> DMA to LBM
  -> LBM_START = 1
```

Consequently the host return from `load_SSB()` is an acceptance acknowledgement,
not proof that the SSB storage/DMA sequence has finished. The generic
historical order allows its warm-up trigger to be issued immediately after that
acceptance. The DirectRF examples leave time for the operation to complete.

This can plausibly create a **first RX-visible packet** synchronization/CE
problem even though the warm-up itself is RX-disabled. It cannot by itself
explain a later isolated C=3 third-section failure after many healthy packets.

## Evidence against over-claiming

The sideinfo re-decode establishes that historical `block2 / Packet 0` had a
collapsed CE estimate and 68.6× the passing-median exported noise estimate.
That is compatible with SSB/acquisition readiness, but it is not proof that
the zero SSB guard caused it: no per-packet PSS-valid, SSB-valid, AGC-lock, or
gain status was exported.

Likewise, R1/B-series used the historical generic order, so their occasional
later third-section failures cannot be attributed to this start-up difference.
The SSB-order candidate is restricted to the all-section / first-packet class.

## Bounded decision

This audit identifies exactly one first-packet candidate worth testing before
any RTL or BOOT modification: preserve the known profile and BOOT, change only
the post-SSB completion guard, and retain same-packet CE/energy/CFO evidence.

The discriminating experiment should contain controls, not an open-ended
debugging loop:

1. fixed 2.4 GHz conducted RX6 profile and fixed validated BOOT;
2. one RX-disabled warm-up and no rearm/per-packet reconfiguration;
3. a measured `Packet 0` plus subsequent packets with CE/energy/CFO retained;
4. compare zero post-SSB guard versus a predeclared 10 ms guard; and
5. run only after explicit live-TX authorization.

If the Packet-0 CE/noise/CRC failure remains at the same rate with the guard,
this candidate is rejected and no additional timing tweaks are justified. If
it disappears while later third-section failures remain, the two mechanisms
are formally separated. Neither outcome needs RTL, synthesis, or a BOOT
change.

## Offline verification

```text
ctest --test-dir build --output-on-failure \\
  -R '^(experiment_runner_p0_sequence_tests|experiment_runner_direct_loopback_order_tests)$'

2 / 2 passed
```

These tests verify parser/manifest invariants and source ordering only; they
make no hardware or RF claim.
