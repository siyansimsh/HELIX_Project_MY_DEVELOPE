# Fixed-grid actual TX waveform replay — offline evidence

This step requires **no board power**. No board connection, RF transmission,
production-source edit, synthesis/implementation, or new BOOT/bitstream is part of
this work. The exact4.900GHz/BW_LOW mainline is unchanged; a digital simulation
ending before RFDC does not generate or validate that RF carrier.

**Completed result:** two independent XSim processes produced byte-identical
full traces. The original grid, IFFT bin ordering, CP and quantized interpolation
all passed their bounded checks. However, the pre-RFDC bus remains nonzero after
valid deasserts, and upIFS TLAST precedes the final valid output by37RFcycles.
Therefore **digital payload correctness passed; finite-burst silence and repeated
live lifecycle correctness have not passed**. Production demux and packet_sync
remain unchanged.

## Question and fixed fixture

After the isolated selected-port-ready demux change restored the complete TX
ingress, does the same grid survive actual OFDM IFFT/CP and LOW interpolation,
with correct sample ordering, amplitude arithmetic and output lifecycle?

- Original Host TX grid: **97,440 bytes**, SHA-256
  `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`.
  No synthetic SSB overlay, amplitude normalization or added flush samples.
- Same isolated demux candidate and late-arm input schedule: first UDP data at
  cycle500, arm at564; candidate holds the selected-port payload until ready.
- UDP clock6400ps, RF clock4069ps; cold reset for64UDPcycles. RF clock period is
  the inherited integer-picosecond approximation, not an analog clock measurement.
- Actual AXI-Lite writes: OFDM `0x003890C8`, `0x00026B66`; upIFS IFS0/BW_LOW1.
  OFDM trigger stays1; upIFS trigger follows its inputvalid, matching current Tcl.

The grid is14×1740complex. Current HELIX CP settings add400scalar samples to the
first2048-sample symbol and144 to each remaining symbol: **30,944 complex samples**
at OFDM output. LOW x8 has a conditional finite-input output count of
**247,552 complex samples**. These are current-source contracts, not a separate
NR conformance claim or proof of DAC silence after a frame.

## DUT fidelity

`same grid -> candidate demux -> actual fragmenter -> vendor CDC FIFO -> actual TX buffer -> actual OFDM wrapper/IFFT/CP -> actual upIFS wrapper/vendor FIR -> pre-RFDC bus`

The two selected TX switch routes are static zero-latency wires. Full UDP/MAC,
firmware execution, vendor switch arbitration/latency, RFDC, NCO, analog path and
receiver are outside this DUT. RFDC-side ready is fixed1.

The generated FFT RTL and vendor FIFO/FIR simulation models are used, not ideal
IFFT or FIFO replacements. Vendor products are regenerated from active XCI;
the saved old FIR wrapper's Q12/30-bit accumulator differs from active XCI's
Q13/31-bit accumulator and cannot be silently substituted. Neither has been
proven to identify deployed golden FPGA logic.

Only simulation accommodations besides the already approved demux candidate:

1. Copy/relocate XCI and coefficient paths; change old xczu28dr/ZCU111 target
   metadata to the isolated xczu48dr target. Functional component/model parameters
   are checked unchanged, including identical coefficient bytes.
2. Add a missing component declaration/map for unused `sendPacketIn=>'0'` in the
   copied OFDM wrapper. Its entity declaration has no active behavioral uses.
3. Add read-only TextIO observers to copied source. No data-path, trigger-counter,
   reset, ready, CP, scaling, padding or tail-blanking repair is made.

Original setup/elaboration failures remain under simulation/runs; see
[simulation report](simulation/REPORT.md). Passing a binding-adapted source
simulation is not passing pristine whole-project elaboration or deployed hardware.

## Measured results

Completed runs: [waveform_004/a](simulation/runs/waveform_004/a/receipts/process.json)
and [waveform_005/b](simulation/runs/waveform_005/b/receipts/process.json).
Vivado parent PIDs669717/670942; actual XSim kernel PIDs670296/671558 are recorded
in [kernel_process_snapshot.json](simulation/kernel_process_snapshot.json).
These are two independently launched cold processes, not two restarts in one
simulator. Both reached the fixed end at120,000UDPcycles, recording188,743RFcycles.

| Boundary | Both runs: accepted data | Accepted TLAST | Content check |
| --- | --- | --- | --- |
| Input / selected demux | 12,180words / 97,440bytes | 12datagrams | Original fixture SHA-256 exact |
| Fragmenter / CDC / TX buffer | 12,180words / 97,440bytes | 1slot | Original fixture SHA-256 exact at all3stages |
| OFDM output | 15,472words / 30,944complex / 123,776bytes | 1slot | All14CP copies and symbol bodies exact against actual scaled IFFT |
| LOW FIR input | 30,944scalar complex | 1input-tail pulse | Serializer exact, no missing/reordered samples |
| Pre-RFDC valid window | 123,776words / 247,552complex / 990,208bytes | 1pulse, **early** | All247,552samples exact against independent Q13 integer FIR oracle |

Parent-side [REPEATABILITY.json](REPEATABILITY.json) independently confirms all
four **complete** CSV files (`udp`, `rf`, `ofdm`, `upsample`) are byte-identical,
including reset, stalls and invalid intervals. No cross-process first divergence
exists in these captured traces. This is within one fixed cold lifecycle, not a
cross-lifecycle convergence/reset-matrix result.

The [A numerical receipt](reference/validation_a_001/validation.json) and
[B numerical receipt](reference/validation_b_001/validation.json) separately show:

- All28,672 IFFT input bins match the original grid's independently derived
  half-swap/zero insertion exactly. Actual raw-to-scaled slices also match exactly.
- Floating IFFT comparison is **not bit-exact**: maximum component error2.9694LSB,
  normalized RMS error0.00015955 (0.015955%), correlation0.9999999873. Every symbol
  meets the predeclared0.005 normalized RMS limit. Ideal IFFT gain is16.
- Scaled IFFT maximum absolute component16,496; FIR output maximum17,112.
  No signed16wrap at the checked scaling/output reductions for this fixture.
- All14CP copies, scaled symbol bodies, OFDM-to-upsample transfers, scalar
  serializer output and finite-window FIR convolution comparisons pass.
  All200generated MIF rows match independently quantized coefficients/padding.
- No accepted unknown data or measured upstream stall-stability violation.
  upIFS FIFO read-empty/write-full events are0; backpressure is actually exercised
  (prog-full asserted42,858cycles). OFDM FIFO counts were observed, but their full
  read/write-strobe overflow/underflow coverage is **unavailable** in this run.

### Output lifecycle finding: complete data is not a quiet finite burst

The following zero-based RFcycle events are identical in both runs:

| Event | RFcycle / payload |
| --- | --- |
| First valid interpolated output | 13,838 |
| upIFS output TLAST pulse | 137,576 |
| Final valid interpolated output | 137,613; word `ed2fedfbef1cebd5` |
| First post-valid cycle | 137,614; valid0, ready1, word `05dffe7f0e000529` |
| Final recorded cycle | 188,742; same valid0/nonzero word |

TLAST is **37RFcycles (150.553ns in this clock model) early**, with74more complex
valid samples following its cycle. This follows the source's input-tail tagging;
RFDC itself does not use TLAST as a slot acknowledgement.

Every one of the **51,129 post-valid cycles**, about208.044us of clock slots, has
the same nonzero word. It decodes as `I0=1321,Q0=3584,I1=-385,Q1=1503` and is
**not a held copy of the last valid word**. It is unqualified FIR payload presented
directly at the modeled RFDC boundary. No unknown post-reset DAC bus values or
interior valid-window gaps were found. Before the first valid output, the known
bus was zero.

Given the documented RF-DAC interface semantics, current-source lack of an idle
mask is a concrete **candidate for unintended between-burst input**. The simulation
does not instantiate RFDC, so it does not measure analog emission, its spectrum,
the hardware's actual ready behavior, or the historical failure's cause. Nor does
51,129observed cycles prove an infinite duration. A repeated two-sample word must
not automatically be described as a single unmodulated RF tone.

At the fixed end the observed OFDM FIFOs and upIFS input FIFO are empty, but the
unconnected wrapper `busyOut` signals remain1. Their original counter logic was
not repaired. Thus even this passing finite payload test is **not** proof that
all internal lifecycle state has returned to an initial state.

## Source-level findings that must not be lost

| Finding | Consequence and limit |
| --- | --- |
| Host/OFDM bus packs `I0,I1,Q0,Q1`; upIFS packs `I0,Q0,I1,Q1` | Decode each boundary correctly; current RFDC I/Q input ordering matches the latter. |
| RF-DAC does not use TVALID to gate input data | Inspect every ready-clock payload, including invalid intervals. A valid count cannot establish a finite RF waveform. |
| upIFS TLAST comes from the last FIR-input halfword | It is not a filtered-output-tail completion indication. |
| FIR has no runtime reset port and no automatic zero flush | Cold-process initialization differs from a primed repeated-slot lifecycle. |
| upIFS core does not honor outputready | Constant-ready replay does not validate ready stalls. |
| Campaign records Host `transmit()` completion, not DAC completion | Exact live priming-to-measured PL gap is unavailable; do not invent it from Host log wording. |

The TVALID rule is documented in [AMD PG269 Interface Data Formats](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Interface-Data-Formats?contentId=623ocxmNoqMi3_QyGQtfWg),
and already appears in [PG269 v2.5, June16,2021, p128](https://docs.amd.com/api/khub/documents/Js00azdLJwdRSP4jegDV4w/content).
See [source/metadata audit](source_audit/REPORT.md) and
[independent numerical contract](reference/REPORT.md) for exact source locations,
coefficients, arithmetic and interpretation boundaries.

## Relation to existing failures

The prior [demux candidate result](../helix_demux_ready_upstream_audit/REPORT.md)
established a conditional ingress bug and its isolated single-equation repair.
This test uses that repair; it does **not** show production demux has been fixed.
Likewise the previously evidenced BW_LOW packet_sync sparse-valid failure remains
a separate RX-side issue, not repaired by TX numerical checks. Neither is thereby
proven to cause historical live timeouts, BW_HIGH RX6 CRC/BER intermittency or
STRICT_THIRD_ONLY.

Two equal cold runs prove repeatability only under this fixture/reset/configuration.
They cannot prove live priming cleanup, RFDC/DAC behavior, carrier placement,
deployed-image identity, successful PSS acquisition or a complete received grid.

## Highest-information next offline step

Keep the fixture, candidate, OFDM/FIR configuration and all-clock monitors fixed.
Add **one controlled priming -> measured two-slot lifecycle**, with an explicitly
recorded gap, no intervening reset, and no artificial zero masking/flush. Compare
the second slot's grid, IFFT, CP, FIR output and intervening raw bus against this
cold single-slot fixture and a history-aware integer FIR reference. Record the
first stage/cycle of divergence, not just the final byte count.

That changes the lifecycle only, and tests whether the observed idle payload and
retained FIR state affect the next waveform. It does not reconstruct the unknown
live gap or authorize a new live campaign. If a tail-blanking candidate is later
needed, use this retained failure as its single-variable fixture; do not silently
combine it with reset, CP, demux or RX packet_sync changes. **No board power is
needed for that next verification either.**

## Commands and outputs

Run from the repository root. Existing run/output directories refuse reuse;
reproduction must substitute fresh names. Runs001–003 are retained setup failures,
not discarded functional negatives. No IP version upgrade or `synth_design` was run.
`generate_target all` generated vendor simulation/support products, including
synthesis-wrapper files, but no synthesis/implementation run was launched.

```sh
python3 research/helix_actual_tx_waveform_replay/simulation/run_waveform.py research/helix_actual_tx_waveform_replay/simulation/runs/waveform_004 --arms a
python3 research/helix_actual_tx_waveform_replay/simulation/run_waveform.py research/helix_actual_tx_waveform_replay/simulation/runs/waveform_005 --arms b
python3 research/helix_actual_tx_waveform_replay/reference/validate_waveform.py --run-dir research/helix_actual_tx_waveform_replay/simulation/runs/waveform_004/a --output research/helix_actual_tx_waveform_replay/reference/validation_a_001
python3 research/helix_actual_tx_waveform_replay/reference/validate_waveform.py --run-dir research/helix_actual_tx_waveform_replay/simulation/runs/waveform_005/b --output research/helix_actual_tx_waveform_replay/reference/validation_b_001
python3 research/helix_actual_tx_waveform_replay/compare_runs.py research/helix_actual_tx_waveform_replay/simulation/runs/waveform_004/a research/helix_actual_tx_waveform_replay/simulation/runs/waveform_005/b --output research/helix_actual_tx_waveform_replay/REPEATABILITY.json
```

The runner invokes local Vivado2022.2 in batch behavioral XSim mode; each arm's
`receipts/process_started.json` preserves the complete command/cwd/PID. Tcl,
source copies/diffs, active IP configurations, regenerated MIF, compile order,
simulator logs and all-clock CSV traces are retained alongside those receipts.
The original sandbox simulator-launch failure was preserved before a fresh
offline process was run with the necessary execution permission; no hardware
access was involved.

## Integrity and deliverables

[INITIAL_CONTEXT.json](INITIAL_CONTEXT.json) pins the fixture/candidate, source,
HEAD and prior evidence seals. [INTEGRITY_INITIAL.json](INTEGRITY_INITIAL.json)
independently verified110unique source/evidence pins and the three historical
seals:319/584/1720files, with no mismatches. Existing unrelated tracked edits are
preserved. All new products remain within this directory.

Final source/seal verification: [INTEGRITY_FINAL.json](INTEGRITY_FINAL.json).
New evidence seal: [SHA256SUMS](SHA256SUMS) and
[SEAL_SUMMARY.json](SEAL_SUMMARY.json).

Scripts: [simulation runner](simulation/run_waveform.py),
[numerical validator](reference/validate_waveform.py),
[independent trace comparer](compare_runs.py),
[read-only integrity verifier](verify_evidence.py).
