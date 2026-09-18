# S01 source-faithful 2.4 GHz startup comparison

## Scope

This was one explicitly authorized 2.4 GHz conducted comparison.  It held the
current RX6 B-series PHY fixed: QPSK, `n_re=145`, `490/1024`, `BW_HIGH`,
TX `SPLIT7_2x`, RX `SPLIT6`, 20 measured packets, and the operator-attested
20 dB conducted path.

The deliberate discriminator was only host control order.  The runner used
the original `examples/loopback_test.cpp` 2.4 GHz order: one digital
configuration, SSB load, exactly one `set_freq_band`, a 10 ms guard, one
RX-disabled warm-up, RX enabled once, and immediate Packet 0.  It did not use
the later `--direct-loopback-order` reconstruction, RX re-arm/pre-arm,
metadata, per-packet reconfiguration, RTL changes, or BOOT changes.

## Direct observations

* Host provenance hashes matched before hardware access; see `manifest.json`.
* The stale UDP pre-bind check found zero bytes and the bound drain removed
  zero data and metadata datagrams before TX/RX.
* Capture was complete: 21 transmitted waveforms (one warm-up plus 20
  measurements), 20/20 packets received, and no receive failure.
* Offline `analyze_runner_split6` decoded all 20 RX6 payloads:
  * Packet 0: BER `10655/21504` (`0.49548921131`), CRC-24A remainder
    `0x3DDC2F` (fail).
  * Packets 1--19: BER `0/21504`, CRC-24A remainder `0x000000` (all pass).

## Interpretation boundary

This run turns the previous B1-shaped full-run failure into a single Packet 0
startup/acquisition failure while leaving packets 1--19 byte- and
decoder-correct.  Therefore a persistent, unconditional RX6/LDPC failure is
not consistent with this one capture.  It supports treating B1's 0/20 outcome
as a dynamic startup/control/acquisition candidate, rather than attributing it
directly to the third-code-block mechanism.

It does **not** prove that host ordering alone caused B1: this is one run and
does not independently control every RFDC/boot/analog acquisition state.  It
also neither proves nor disproves the separate occasional CB2/third-section
failure, because this capture contains no such packet.  No RTL or BOOT change
is justified by S01 alone.

## Result classification

* Startup discriminator: **supportive but not causal proof**.
* CB2/third-section mechanism: **not observed in S01**.
* Transport loss/stale UDP explanation: **not supported for S01**.
* Further RF action: **none performed after this single authorized run**.
