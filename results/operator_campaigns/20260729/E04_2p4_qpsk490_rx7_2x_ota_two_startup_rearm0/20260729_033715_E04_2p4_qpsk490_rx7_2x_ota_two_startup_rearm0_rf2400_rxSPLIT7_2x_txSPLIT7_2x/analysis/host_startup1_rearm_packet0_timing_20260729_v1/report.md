# E04 startup 1 → rearm → measured Packet 0 timing audit

## Scope

- Hardware accessed: **no**.
- The audit reads frozen E04 transport reports and repository source only.
- No capture, decoder output or prior analysis was overwritten.
- Host timestamps are `CLOCK_MONOTONIC` command/receive timestamps. They are
  not direct PL clock, GPIO, lock or FIFO observations.

## Frozen transition timeline

| Stage | Duration |
|---|---:|
| Startup 1 TX complete → first UDP datagram | 0.129722 ms |
| Startup 1 receive duration | 0.475823 ms |
| Startup 1 receive complete → Packet 0 RX-disable command | 0.309522 ms |
| Packet 0 `enableRX(false)` host call | 0.007908 ms |
| Host wait after RX disable | 10.060384 ms |
| Packet 0 `enableRX(true)` host call | 0.013708 ms |
| RX-enable host return → Packet 0 TX start | 10.204494 ms |
| Packet 0 host TX call | 0.091107 ms |
| Packet 0 data wait | 207.106691 ms |
| Packet 0 result | `timeout_no_data`, 0/97,440 bytes, 0/12 datagrams |

The next measured packet used the same rearm policy:

| Stage | Packet 0 | Packet 1 |
|---|---:|---:|
| Host wait after RX disable | 10.060384 ms | 10.146920 ms |
| RX-enable host return → TX start | 10.204494 ms | 10.274389 ms |
| Host TX call | 0.091107 ms | 0.336297 ms |
| TX complete → first UDP datagram | none | 0.211561 ms |
| Result | no data | 97,440 bytes, CRC PASS, BER 0 |

The 69.895 µs difference in the post-enable wait does not explain a complete
0-byte versus 97,440-byte separation. Both waits exceeded the requested
10 ms.

## Direct-RF loopback versus E04

Both paths use the same high-level per-packet ordering:

1. `streamer::transmit()` sends `triggerTX`, waits for its ACK and sends the
   waveform payload.
2. `streamer::receive()` sends `triggerRX`, waits for its ACK and then waits
   for UDP data.

The relevant control difference is RX lifetime:

| Control | `directrf_OTA_loopback_test` | E04 runner |
|---|---|---|
| Pre-RX priming | one waveform | one waveform |
| RX enable | once before the packet loop | initial enable plus rearm pulses |
| Per-packet RX disable/reset | none | before every measured packet |
| RX hard reset | not used between packets | every `enableRX(false)` |
| Startup receive/discard | none | two complete grids |
| Packet transport instrumentation | legacy receive only | exact datagrams, overflow and timing |

In the current bare-metal source, `enableRX(false)` lowers
`ENABLE_RECV_PIN`, asserts `HARD_RESET_RX_GPIO_PIN` for 10 µs and deasserts
it. `enableRX(true)` only raises `ENABLE_RECV_PIN`.

`radio_control::enable_rx_radio()` sends `enableRX` without requesting an
ACK. Therefore `rx_enable_return_ns` proves only that the host sent the UDP
control command. It does not directly prove PL reset release, SSB lock,
slot completion, dynamic-buffer readiness or data-export readiness.

`triggerTX` and `triggerRX` do return ACKs. The bare-metal `triggerRX`
function sends its ACK immediately before asserting the stream-manager RX
start bit. A Packet 0 timeout therefore means no data datagram was exported
after the acknowledged trigger; it is not an LDPC/CRC result.

## Localization

Evidence excludes:

- host UDP truncation, partial fill or socket overflow;
- NIC RX drop/error;
- rate recovery or LDPC failure;
- an ordinary low-SNR decoded grid.

The earliest defensible failure boundary is:

`RX rearm/hard reset → SSB/slot acquisition → RX grid completion/dynamic buffer → stream-manager/UDP export`.

The frozen data cannot distinguish those internal stages because the current
host interface has no RX-enable ACK, lock/status readback, acquisition
counter or FIFO/export status snapshot.

## Decision

The different RX lifetime in the legacy loopback test is a plausible and
important contributor, but it is **not yet proven as the sole cause**:

- E04 Packet 0 failed immediately after rearm.
- E04 Packet 1 and Packets 2-4 succeeded after the same nominal rearm.
- E04 startup 0 also succeeded after rearm.

This is consistent with a stochastic acquisition/reset-state problem exposed
by per-packet rearm, not with a deterministic 10 ms host delay bug.

A new acquisition diagnostic is justified, but it should isolate the rearm
delta instead of adding more blind retries. The recommended next control is
a runner-instrumented, continuous-RX cell that keeps RX enabled across two
sacrificial and five measured acquisitions. RF/PHY/waveform/geometry remain
identical to E04. E04 remains the paired rearm reference.

Before any live execution, add host-only trigger timing fields for
`triggerTX ACK`, TX payload completion, `triggerRX ACK` and first data
datagram. Do not change RTL, firmware or BOOT.BIN for this diagnostic.

## Source fingerprints

- `Startup_discard_1_transport.json`:
  `3f93ace4e1b1fbdb9396c69bca11e725470bf6349e6f5b814d352933362310f8`
- `Packet_0_transport.json`:
  `f07c76e3af1c904d224f54a90f45a40f88ef7ee78ab39a1d426b134bf20204f4`
- `Packet_1_transport.json`:
  `ba1276105c972f8725144053442051729002fd3a72f233b90a2f7a8d56dce8ac`
- `examples/directrf_OTA_loopback_test.cpp`:
  `8356cc72906770a5bd3fff06b51400c45b859c99fc3d2adbe693cbafcbc3f621`
- `experiments/experiment_runner.cpp`:
  `d89c6a03515a960a3c02328bbf0941fc203b889491e3426f4e1ea2bdd66428cd`
- `lib/radio_control.cpp`:
  `6b67ca75cf2889c54cf2f8369ad113c00c48197b794cc9d3118eb6a887f2c671`
- `lib/streamer.cpp`:
  `1d52f4c502ea16b41089634cda31a69fd547af73cecf7f1424f0e01ad66064f8`
- `arm_baremetal_app/rx_driver.c`:
  `985edeafd09d103fad7673db22d4a39862a6eb58013ec2419592fe6ed88b16a9`
