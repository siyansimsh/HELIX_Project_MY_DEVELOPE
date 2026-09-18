# RX acquisition observability audit — 2026-09-02

## Scope and safety

This is a source-and-preserved-results audit only. It did not contact the
board, load a waveform, change RTL, regenerate a bitstream, write an SD card,
or transmit RF.

Question audited: can an already-readable PSS/SSB, AGC, or acquisition status
explain the intermittent RX6 failures; and can the earlier RX observability
captures or pre-CE sidecar supply that evidence?

## Result

There is **no currently readable per-packet acquisition status** in the active
design. The relevant internal signals exist, but are not exported through an
AXI-Lite status register, the UDP result protocol, or an active ILA.

| Candidate evidence | Exists in RTL? | Host-readable now? | What it can establish |
|---|---:|---:|---|
| PSS cell-ID valid, PSS energy valid, energy, CFO, end-of-SSB | Yes | No | A detector event exists internally, but not whether it occurred for an RX6 packet. |
| Packet-sync output (`SSB_syncOut`) | Yes | No | Slot-alignment event exists internally, but not an acquisition timeline. |
| AGC `lock`, gain states, slot-detected/finished | Yes | No | AGC has dynamic state, but the host can only read its configured control word. |
| SSB/AGC configuration registers | Yes | Yes | Readback verifies requested configuration was retained; it does **not** prove lock, settling, gain, or detector success. |
| Pre-CE packetizer/FIFO `STATUS0` at `0xB001500C` | Yes | Conditionally | Only diagnoses the former metadata-sidecar FIFO/packetizer path, after enabling that sidecar. It contains no PSS/AGC/acquisition fields. |
| Historical RX8 capture | Yes | Preserved result | Proves that one historical PSS-gated RX8 slot reached the host; it cannot say whether a current RX6 bad packet missed PSS. |

Therefore a present claim such as “Packet 0/17 missed SSB” remains a
**hypothesis**, not a reading from hardware.

## Source evidence

### PSS / SSB / packet sync

`fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v3.vhd` produces
`pssenergyValidOut`, `psscellidValidOut`, `pssenergyOut`, `cfoOut`, and
`endssbOut`. `SSB_TOP_v2_wrp.vhd` sends `pssenergyValidOut` into the
`packet_sync` instance and exposes its `SSB_syncOut` as `triggerOut`.

However, `SSB_AXI_LITE.vhd` reads back only its four writable slave registers
(`slv_reg0` … `slv_reg3`) and exports only `R0` and `R1` to the user logic.
There is no read mux entry for any detector, CFO, energy, or sync signal.
The commented-out SSB ILA declaration/instance is not an active measurement
path.

### AGC

`fpga/IP_REPO/automatic_gain_control/src/automatic_gain_control_v1_0.v` has
internal `lock`, `gain_b0`, `gain_b1`, `slot_detected`, and `slot_finished`.
Its commented-out ILA would have observed those signals, but it is inactive.
`agc_S00_AXI.v` reads only writable `slv_reg0` … `slv_reg3`; `slv_reg0` is
assigned to `control`. It has no dynamic-status inputs or readback mapping.

The active block-design wiring in `fpga/HELIX.tcl` connects SSB `triggerOut`
to AGC `slot_detected`, and SSB output TLAST to AGC `slot_finished`. The AGC
source latches `lock` after `slot_detected` until reset, and uses these signals
to govern its gain updates. This makes an acquisition/AGC interaction a real
candidate mechanism worth observing; it is not evidence that it caused any
particular CRC failure because the event and gain values were never exported.

Thus the runner's existing reads of `RX_SSB_ADDR` (`0xB0009000`) and
`RX_AGC_ADDR` (`0xB0016000`) are valuable configuration-receipt checks, but
cannot be interpreted as SSB acquisition or AGC settling evidence.

## Earlier RX observability: useful, but narrowly

The preserved RX8 result
`results/rx_observability_20260819/20260819_005041_p01_rx8_time_domain_visibility_rf2400_rxSPLIT8_txSPLIT7_2x/analysis/rx8_visibility/summary.json`
records one complete 123,792-byte capture. Its own explicit contract calls it
a **PSS/SSB-gated, slot-aligned time-domain export**, not free-running ADC
capture. It proves that at least one historical conducted 2.4-GHz RX8 capture
crossed the PSS-gated export boundary; its digital power was -35.73 dBFS with
no int16 saturation.

That is useful evidence against “the entire PSS-gated path has never worked.”
It cannot attribute a current RX6 packet failure to PSS because it was:

1. a separate one-packet RX8 run, rather than a simultaneous view of RX6;
2. already gated by PSS/SSB, so an absent packet cannot distinguish no RF input
   from no detector event; and
3. collected under a historical runner/boot/order context.

RX7.2x grid captures are similarly useful for paired, later-stage waveform
analysis, but they are not a detector-state trace and were not simultaneous
with the RX6 packets in the current B-series.

There is also a more useful historical RX6 side-information set than the
later pre-CE experiment: the two 20-packet runs
`20260819_025342_...sideinfo_block1...` and
`20260819_030959_...sideinfo_block2...`. They requested RX6 raw, channel
estimation, energy, and CFO together for each packet. Their preserved summaries
contain 20 CE files/run plus per-packet signal power, noise power, and CFO.
Those data are legitimate **historical same-packet correlations** to inspect
against each run's decoded CRC outcome. They are not a PSS-valid/AGC-lock trace,
and do not describe the current B-series boot/runner state, but they are the
best existing material for testing whether RX6 failure co-varied with exported
energy/CFO/CE rather than treating every failure as an unexplained transient.
Their original result directories contain `analysis/rx6_sideinfo/`, but no
co-located `analysis/split6/` decode report for these two 20-packet side-info
runs. Therefore that correlation is not yet a result; it is a bounded,
host-only next analysis using already preserved raw packets.

## Earlier pre-CE / sidecar: not suitable for this question

The later pre-CE sidecar was designed after the SSB/OFDM boundary. Its `STATUS0`
fields cover pre-CE valid/TLAST, FIFO, packetizer, and metadata handshakes;
they contain no PSS, AGC, detector threshold, acquisition state, or ADC-energy
field.

Moreover, `docs/RX_OBSERVABILITY_MATRIX.md` documents its confirmed transport
root cause: the 104,432-byte single metadata frame encounters a 16,384-byte
effective checksum payload FIFO before input TLAST. The packetizer therefore
stays in `SEND_PRE_CE`; the shared TLAST-arbitrated interconnect can also delay
control replies. This is a sidecar transport defect, not the original RX6 CRC
root cause. Enabling it again for a current RX6 reproducibility run would
perturb the system while still failing to reveal PSS/AGC state.

## Consequence for the current investigation

The current host-only evidence gates (LDPC configuration receipt, stale-UDP
check, scheduler receipt, RFDC/PL configuration readback) remain worthwhile;
they rule out several host/control explanations. They do not close the
acquisition observability gap.

No present register should be probed speculatively as a PSS/AGC status value:
the source establishes that the visible SSB and AGC register reads are writable
configuration images. Treating an arbitrary zero/nonzero as a lock result
would create false evidence.

If this hypothesis must be tested later, the smallest meaningful hardware
instrumentation is not another large sidecar. It is a bounded status snapshot
with sticky/event counters for (at minimum) PSS-valid, packet-sync, AGC-lock,
and the last/maximum PSS-energy or AGC-gain value, tagged to the RX trigger.
That is a future design decision requiring explicit approval, RTL review,
synthesis/implementation, BOOT provenance, and a narrowly scoped validation.

Until then, the correct conclusion is:

> Historical RX8 demonstrates that a PSS-gated slot was once observed. Neither
> the active host nor the old pre-CE sidecar can tell whether PSS/SSB or AGC
> acquisition failed on any particular current RX6 packet.
