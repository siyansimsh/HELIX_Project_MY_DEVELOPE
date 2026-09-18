# packet_sync reset-matrix notes

## V2 LOW-cadence result

The preserved V2 run is `runs/packet_unit_full_v2_001`.  Vivado Simulator
2022.2 executed seven cases twice, with a fresh elaborated snapshot and XSim
process for every repetition.  The analysis receipt is PASS and the two full
cycle CSV files for every case have identical SHA-256 hashes.

The `low_cadence` stimulus abstracts the BW-low main-data interface into
`packet_sync`: paired valid is high for one clock every eight clocks and every
valid word has a unique tag.  The trigger is high on the third valid word.  A
total of 13 valid words is supplied, which is more than the nine words required
by the configured `slotLength+2` frame.

Observed result in both repetitions:

- paired-valid cycles are separated by exactly eight clocks;
- one trigger occurs and is coincident with paired valid;
- one internal beat appears one clock after the trigger;
- that beat carries `syncOut=1` and `TLAST=0`;
- the ungated observer sees the same one beat;
- the next invalid clock returns the frozen FSM to lock/idle, so the later
  cadence-valid words do not continue the frame and no TLAST is emitted.

This is a unit-level deterministic result, not a claim about a live RX6 packet.
The harness directly instantiates frozen `packet_sync.vhd` and the checked-in
behavioral RAM model; it does not instantiate `FILTER_DS_x8_v3_v1_0` itself.
The cadence is derived from the filter's SSR=1 to SSR=2 ping-pong logic at
`fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd`
lines 281-316.  `SSB_TOP_v2_wrp.vhd` lines 394-414 connect the filter's M02/M03
main path to `packet_sync` through SSB inputs S02/S03.

The earlier V1 run `runs/packet_unit_full_001` was not overwritten or edited.
Its output-artifact manifest remains SHA-256
`4f7308ea99a559fb30ea298f40a3a931de9d5bc5e6049fe1a4754f5ca06a1fa7`.
V1 and V2 record different harness/analyzer hashes by design.
