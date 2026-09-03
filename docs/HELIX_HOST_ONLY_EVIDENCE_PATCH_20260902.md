# HELIX host-only evidence patch (2026-09-02)

## Purpose

This patch closes four evidence gaps in `experiment_runner` without changing
FPGA RTL, firmware, the bitstream, `BOOT.bin`, or any PHY/RF parameter:

1. prove that the eleven expected LDPC configuration words are readable from
   the hardware register bank before transmission;
2. reject a run if data or metadata UDP input left by an earlier run is found;
3. record the scheduler policy and CPU affinity that the process actually
   obtained, rather than only the requested `--realtime` flag; and
4. preserve the above evidence in success and failure manifests.

The implementation is deliberately fail-closed before TX. It does not claim
that readable LDPC registers prove that the decoder consumed the values. The
receipt proves only the AXI-Lite register-bank image and narrows a later fault
to the register-to-decoder handoff or downstream processing. When a register
already held the same expected value, readback also cannot identify which
identical write established it; it proves the required state at read time.

## LDPC register receipt

After every host operation that writes the digital radio/LDPC configuration,
the runner derives the expected eleven-word image with the same canonical
`get_LDPC_config()` and `pack_LDPC_register_words()` path used by the writer.
For each word at `0xB000D000` through `0xB000D028`, it performs two independent
reads and records:

- register index and address;
- expected value;
- first and second values;
- completion flags and host monotonic timestamps for both reads;
- `stable`, `match`, and an error string.

The run is stopped before any warm-up or measured TX when either read times
out, the two reads differ, or the stable value differs from the expected word.
An entry is inserted into the evidence ledger before its first read so that a
timeout still leaves a partial receipt in the failure manifest.

The manifest object is `phy.ldpc_register_receipt`. Reconfiguration during a
run creates another indexed receipt series; it is not enough for only the
initial configuration to have passed.

## Stale UDP input gate

The generic runner now applies the stale-input rule that was previously
limited to the more specialized controlled sequence:

1. a host-side pre-bind inspection checks queued bytes on the configured data
   port;
2. after the runner owns its sockets, it nonblockingly drains both the data and
   metadata sockets;
3. any drained datagram is counted, recorded, and causes the run to fail before
   TX.

The control socket is intentionally never drained because it carries command
responses. Draining makes the receive sockets clean for the next invocation;
it does not make the contaminated invocation valid.

The receipt is serialized for generic runs under
`streaming.stale_udp_queue_preflight`, including whether each check ran and the
number of datagrams/bytes removed. A dry run neither opens nor drains HELIX
sockets and records the gate as not performed.

## Effective scheduler evidence

The manifest retains the requested realtime setting and adds an execution
scheduler receipt containing:

- whether applying realtime settings was attempted;
- requested policy, priority, and CPU affinity;
- success/error details for affinity and policy application;
- effective policy, priority, and CPU affinity queried from the OS; and
- whether the complete request was actually effective.

Failure to obtain `SCHED_FIFO` remains visible rather than being silently
represented as realtime operation. `--dry-run --realtime` observes the current
scheduler but never attempts to mutate it.

## Offline verification boundary

Regression coverage is host-only. It includes canonical LDPC packing and
address coverage, verifier call ordering before all TX paths (including
digital-only per-packet reconfiguration), partial failure-ledger preservation,
dry-run manifest schema, scheduler non-mutation in dry-run, and real localhost
UDP queue-drain behavior. No regression test connects to the RFSoC or issues a
TX command.

The first later board run should therefore be treated as validation of this
host evidence gate, not as proof that the RX6 root cause is solved. Its first
decision is binary:

- receipt fails: the run is rejected before RF and the write/read control path
  is the immediate boundary;
- receipt passes: LDPC AXI-Lite storage is ruled out for that run, and analysis
  proceeds to initialization/order state or the register-to-decoder handoff.

## Completed host validation

The final host executable built successfully and has SHA-256:

```text
047925fbd176185b768b5f05d8ae3cfa073f039d3a0d62ad65def9aa418f1e63
```

The complete registered offline suite passed `41/41`. Three additional RX6
failure/state model tests also passed. The persistent final dry-run receipt is:

```text
results/host_validation_20260902/host_evidence_patch/
20260902_144910_host_evidence_patch_final_validation_rf2400_rxSPLIT6_txSPLIT7_2x/
manifest.json
```

That dry run requested realtime operation but correctly recorded
`apply_attempted=false`, the observed `SCHED_OTHER` policy, zero transmitted
waveforms, and no RFSoC socket activity.

The historical B01 launcher deliberately retains its frozen old runner hash.
It now rejects this patched executable as drift; changing the old hash would
silently redefine B1/B2/B3. A later hardware validation of this patch must use
a new run identity and pin the executable hash above.
