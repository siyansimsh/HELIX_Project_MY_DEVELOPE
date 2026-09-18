# Two-slot TX idle payload → RX shadow: fixed intervention

This is an offline, ideal digital-coupling experiment, not a live Campaign A
rerun, deployment, RFDC loopback, or a new production RTL candidate.

## Fixed inputs and receiver

- Source: sealed `../helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a/rf.csv`;
  SHA-256 `118bc7aa99701505245aac73c7a91e7bd63f40cdd9a35db9f995534f453fd8df`.
- Preserve all 346,030 source rows, including startup reset and final observed
  idle tail. No sample compression, gain fit, conjugation, retiming between
  slots, SSB overlay, resampling, or appended flush samples.
- Unpack TX low-to-high `I0,Q0,I1,Q1` into RX `I0,I1,Q0,Q1` ports. Two complex
  samples per 4,069 ps clock. This is a unity numerical bridge into the
  post-AGC/post-CFO-correction, pre-HBF boundary; ADC/DAC transfer functions,
  NCOs, analog RF, AGC, and CFO correction feedback are not modeled.
- RX `raw_valid=1` throughout both replays. TX `dac_valid` selects the offline
  payload intervention only; it never gates RX sampling.
- Common fresh RX reset follows the source reset rows 0–100, with no later
  reset, dirty SSB prelude, or live Host-sequence emulation. Preserve row 0's
  unknown payload/unknown TX valid in both arms under reset. No unknown is
  silently converted to an observed zero.
- Existing actual RX HBF/LOW/PSS/threshold/CP/CFO/packet RAM composition,
  gap-hold packet_sync candidate SHA-256
  `f06fadffb968cb32fb921a061f112bc3448a4cb498d3a9c41e95f7a7237594d6`,
  delay 10392, slotLength register 15472. No new counter or RTL change,
  forced trigger, suppressed accepted PSS, or gain adjustment.
- One fresh XSim process per arm. These are two different treatments, not
  two repeats of an identical condition.

## Sole independent variable

| Arm | Each original source row |
| --- | --- |
| raw_idle | Original DAC-bound IQ bits, including invalid-cycle payload |
| zero_idle | Zero IQ only where original `dac_valid` is exactly `0`; otherwise original bits |

Input checker must prove valid-qualified payload equality, full-cycle/reset
equality, and that no changed row lies outside known TX-invalid clocks.

## Outcomes and interpretation fixed before simulation

1. Compare complete receiver traces, strict unknown-aware and valid-qualified
   known values separately. Record stage-first divergence and last divergence
   plus any permanent equal suffix within the finite observed horizon.
2. Record raw comparator crossings with cycle/ordinal/offset, accepted PSS with
   cell/threshold, CP correlation values, end-SSB and CFO events/values.
3. Count internal and visible packet valid/sync/TLAST separately; report complete
   frame lengths and incomplete fragments, never infer completion from length
   or a trigger alone. A false trigger can produce a complete but invalid frame.
4. Use original TX cycle numbers and priming/gap/measured/tail windows. Do not
   claim the measured slot starts at a receiver trigger without alignment evidence.
5. Independently inspect fixture SSB/PSS content. A complete TX grid is not proof
   that it contains the expected synchronization sequence. Do not add that
   sequence if absent; this fixed-fixture result still matters but cannot qualify
   intended synchronization or establish historical live no-data causality.
6. Preserve no-event/failure results, startup unknowns and all attempt logs.
   No result authorizes changing frozen RTL/BOOT, powering the board, or RF TX.

All new files live in this directory. Existing source, report edits and old
sealed evidence are pinned in `INITIAL_CONTEXT.json` and rechecked at the end.

## Input-only prediction (not a receiver simulation result)

The already measured idle word `05dffe7f0e000529` repeats the two complex values
`1321+j3584`, `-385+j1503`. Its scalar-sequence decomposition is a constant
`468+j2543.5` plus an alternating component `853+j1040.5`. Thus it is not
zero-mean idle at this ideal digital boundary. A low-pass receiver can retain
the constant component while suppressing the alternating one; actual HBF
rounding, scaling and subsequent PSS/threshold response must be measured,
not inferred from this decomposition. Neither term is a measured RF tone.

The record has a finite end at TX cycle 346029. Packet readout starts after
PSS detection and is delayed relative to TX onset; a late second detection
can require readout clocks beyond this end. In that case, report a
right-censored second frame and the missing beats/projected completion cycle
under unchanged cadence. Do not call it an observed DUT framing failure, and
do not extend the input merely to obtain a TLAST.
