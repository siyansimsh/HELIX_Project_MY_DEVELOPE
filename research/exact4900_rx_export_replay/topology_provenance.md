# RX export replay: topology and generated-IP provenance audit

Scope: independent read-only inspection of `runs/replay_003/{early,late}` after both
XSim processes completed. This audit did not launch another simulation and did
not modify production RTL, generated run artifacts, BOOT files, or board state.
The only new file from this audit is this document. Payload/equality conclusions
belong to the separate replay checker; process exit zero alone is not a functional
PASS.

## Conclusion

The exercised S02/S03 → M08/M09 → combiner → controlled buffer → stream-manager
path uses actual vendor routing/combining/FIFO implementations and unchanged
HELIX register banks/FSMs. Effective data widths and valid/ready/TLAST wiring on
the two exercised lanes are correct. It is not an ideal static-route model.

It is a source/XCI-lineage functional simulation, **not proof of deployed golden
BOOT identity, timing closure, metastability behavior, UDP transmission, or Host
receipt**. The output observation boundary is the stream-manager's 64-bit
`M00_UDP_AXIS`, upstream of the remaining top-level register slice, UDP/IP stack,
MAC, physical link, and Host socket. Twelve output TLAST handshakes establish
twelve AXIS fragment boundaries, not twelve measured network datagrams.

## Canonical source mapping

| Item | Canonical evidence | Replay realization / interpretation |
|---|---|---|
| RX interconnect | `fpga/HELIX.tcl:1132-1140` | `axis_interconnect:2.1`, NUM_SI=12, NUM_MI=10, ROUTING_MODE=1; original port numbering retained |
| OFDM lanes | `fpga/HELIX.tcl:1191-1192` | OFDM m00/m01 enter S02/S03; fixture s0/s1 enter those same two indices |
| Export combiner | `fpga/HELIX.tcl:1128-1129,1210-1211` | M08/M09 → `axis_combiner:1.1` S00/S01, 2 × 32-bit → 64-bit |
| RX7.2x configuration | `arm_baremetal_app/rx_driver.c:63-74` | Actual switch AXI writes retain M0←S0, M1←S1, disable M2..M7, set M8←S2 and M9←S3 |
| External buffer | `fpga/HELIX.tcl:1897-1899,3035-3036` | Original `rx_controlled_buffer_v1_0`, two cascaded vendor FIFO instances, before stream-manager |
| Register addresses | `fpga/HELIX.tcl:3102-3103,3108` | CPU transaction proxy addresses each actual register bank; route register offsets 0x60=2 and 0x64=3 are exercised/read back |
| RX initialization gate | `stream_manager_1_0/hdl/stream_manager_top.v:273-277,295-296` | Original 2-stage `vt_single_sync` and ready/valid gate retained |
| CDC/FSM | `stream_manager_top.v:147-171,221-238` | Actual asynchronous FIFO and original `packet_fragmentation` RX instance retained |

The eight unused switch outputs are ready-high; the ten unused inputs are
valid-zero. This deliberately excludes activity/contention from unrelated RX
branches. It does not replace the selected vendor switch path with assignments.

## Effective generated BD and widths

Primary retained generated evidence:

- [Early BD JSON](runs/replay_003/early/project/rx_export.srcs/sources_1/bd/rx_route_bd/rx_route_bd.bd)
- [Early wrapper](runs/replay_003/early/project/rx_export.gen/sources_1/bd/rx_route_bd/hdl/rx_route_bd_wrapper.v)
- [Early generated structural model](runs/replay_003/early/project/rx_export.gen/sources_1/bd/rx_route_bd/sim/rx_route_bd.v)
- [Early compile order](runs/replay_003/early/reports/compile_order.txt)
- [Late compile order](runs/replay_003/late/reports/compile_order.txt)

The wrapper actually exposes 32-bit s0/s1 TDATA, 64-bit m0 TDATA, one valid/ready/
TLAST per lane, and an additional 4-bit m0 TDEST. The actual AXI control address
width is **7 bits**, data width 32 bits. The vendor interface omits AWPROT,
ARPROT, and WSTRB; the testbench uses whole-word writes and was corrected to match
the generated interface. The helper's original header/requested 32-bit AXI
address description is not the effective interface; generated declarations are
authoritative. Earlier `replay_001`/`replay_002` setup/elaboration issues are
retained and are not counted as receiver functional failures.

| Generated component | Effective parameters |
|---|---|
| interconnect appcore | SI=12, MI=10, ROUTING_MODE=1; all S/M HAS_REGSLICE=0 and FIFO_DEPTH=0; ARB_ON_MAX_XFERS=1, ARB_ON_NUM_CYCLES=0, ARB_ON_TLAST=0, ARB_ALGORITHM=0 |
| vendor xbar | `axis_switch:1.1`; C_NUM_SI_SLOTS=12, C_NUM_MI_SLOTS=10, C_AXIS_TDATA_WIDTH=32, C_ROUTING_MODE=1, C_DECODER_REG=1, C_OUTPUT_REG=0, C_COMMON_CLOCK=0, C_S_AXI_CTRL_ADDR_WIDTH=7 |
| combiner | NUM_SI=2, TDATA_NUM_BYTES=4, HAS_TLAST=1, C_AXIS_TDATA_WIDTH=32, C_AXIS_TDEST_WIDTH=4 |
| auto subset converter per active input | 32-bit input/output, TDATA_REMAP=`tdata[31:0]`, TLAST_REMAP=`tlast[0]`, TDEST_REMAP=`4'b0000`; no clock-enable conversion |

The canonical Tcl explicitly sets only the interconnect port counts/routing mode
and uses default combiner properties. The installed Vivado 2022.2 appcore
`axis_interconnect_v2_1/bd/bd.tcl:485-527` creates the underlying `axis_switch` and
passes down routing/arbitration settings. Its `component.xml` defaults have the
zero per-port FIFOs/register slices listed above. Thus these generated defaults
are reasonable current-source reconstruction evidence, not archived golden
compile-order evidence.

### TDEST=4 and warning interpretation

TDEST=4 is automatically propagated inside the 10-output interconnect. The two
generated subset converters introduce constant-zero TDEST while preserving all
32 data bits and TLAST. Installed vendor switch source has separate
`C_ROUTING_MODE==0` TDEST routing and `C_ROUTING_MODE==1` control-register routing
branches (`axis_switch_v1_1_vl_rfs.v:564,3466,3523`). The selected route therefore
does not depend on the fixture carrying a TDEST. The downstream controlled-buffer
interface has no TDEST and does not use that sideband.

The logs must not be described as warning-free:

- Read-only-property warnings mean several helper requests were ignored, not
  successfully applied. In particular, unused interface widths did not become
  the requested 32-bit interface vectors through those requests.
- In the generated structural model, quiescent unused SI data signals are scalar
  zero, replicated 32 times at the xbar input; their valid inputs are zero and
  TLAST inputs tied zero. Active S02/S03 are actual 32-bit vectors, with the
  correct 12-slot concatenation positions.
- Unused MI couplers have ready tied one. Their discarded scalar data/destination
  interface representations cause protocol-viewer warnings. M08/M09 remain
  proper 32-bit data and 4-bit destination vectors with TLAST.
- `IP_Flow 19-5378` warnings compare per-interface metadata widths with flattened
  multi-port vectors. Direct inspection of the generated xbar instantiation
  verifies 12 × 32 data bits in and 10 × 32 data bits out; active lane placement
  is retained. These warnings do not establish a truncation of the tested data.
- Wave viewer warnings identify inactive couplers; they are not proof that the
  active path failed to simulate. The payload checker remains required.
- Original source has a 33-bit `prog_full` AXI-bank output connected to a 32-bit
  parent signal. The source assigns a 32-bit register to that output, so the
  extra bit is zero and truncation does not alter the tested 0xD06C threshold.
  This is preserved, not silently fixed.

The early and late generated XCI `component_parameters` and `model_parameters`
were compared directly for all eight generated BD components and match. Both
also use matching effective model parameters for the three regenerated external
IPs below. This comparison excludes path/creation metadata, which naturally
differs between independent run directories.

## Regenerated IP configuration and source pins

The copied XCI model-parameter maps in each arm were compared against the current
repository XCI maps and match exactly. Generated wrapper inspection confirms:

| IP | XCI-driven generated configuration | Evidence |
|---|---|---|
| `axis_register_slice_0` | 64 bits, C_REG_CONFIG=0, bypass; no TLAST in this internal payload-only slice | [generated sim wrapper](runs/replay_003/early/generated/axis_register_slice_0/sim/axis_register_slice_0.v), line 95 |
| `fifo_0` | depth 32768, FIFO_MODE=1, synchronous, HAS_TLAST=1, C_USE_ADV_FEATURES=825241652, 32-bit write-count output | [generated sim wrapper](runs/replay_003/early/generated/fifo_0/sim/fifo_0.v), lines 94,103-110,137 |
| `fifo_CCD` | depth 16, FIFO_MODE=1, asynchronous, synchronizer depth 3, HAS_TLAST=1, C_USE_ADV_FEATURES=825241652, 32-bit write-count output | [generated sim wrapper](runs/replay_003/early/generated/fifo_CCD/sim/fifo_CCD.v), lines 98,107-114,141 |

This intentionally does **not** use the repository's stale saved simulation
wrappers: the saved register slice has C_REG_CONFIG=1; saved FIFO wrappers omit
the parent-required count ports and use C_USE_ADV_FEATURES=825241648. The packaged
`component.xml` simulation filesets reference the XCI files, so regeneration is
the explicit lineage chosen for this test. No conclusion is drawn about which
variant was deployed on the golden image.

Six copied source files are byte-identical to the current canonical repository
files, and the two arms use the same copies:

| Source | SHA-256 |
|---|---|
| `stream_manager_1_0/hdl/packet_fragmentation.v` | `c7f070731305f125b06df5bb7be93e27009ffa0a2dbd79e52dfe525a730716cc` |
| `rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v` | `1a24037401da1fe9713b4ddea33d7b58a32085a09b7dbca2468cebe8adec81db` |
| `rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0_S00_AXI.v` | `ef0fc22ea569e734be7c84e0828442e65c4498640b52d9e5be599c1eb0332aad` |
| `stream_manager_1_0/hdl/stream_manager_top.v` | `dbb6b124063eaea409dd57e1fbcab3577e62da55f8df1c18bb518a67dfbaec3a` |
| `stream_manager_1_0/hdl/stream_manager_v1_0_S00_AXI.v` | `f85987453b8811895946c37a9f4b1159e066d13233f9e98412c20da17fa09775` |
| `stream_manager_1_0/hdl/vt_single_sync.vhd` | `7e1bc79ae3b4240095cef438341660b34f306fc68267b10f66a467f29abb8a2f` |

The controlled-buffer copy of `vt_single_sync.vhd` is identical, so compiling the
entity once preserves both instances' source semantics. `STAGES=2`, default
STARTUP_VALUE='1' remain unchanged; controlled-buffer packet-size synchronizers
explicitly override their startup value to zero.

## Clocks, reset, and before-arm semantics

Canonical `HELIX.tcl:1685-1714,1770-1771` uses the same MMCM for ADC and DAC fabric
clocks: both requested 245.76 MHz / 22.5 degrees, with both effective MMCM phase
parameters 27 degrees. `HELIX.tcl:3054,3065` connects receiver logic to ADC clock
and controlled buffer / stream-manager RF side to DAC clock. The replay uses one
functional RF clock with the existing fixture's **4069 ps** period, preserving
its original cycle cadence, not exact physical clock skew. UDP runs at 6400 ps
(156.25 MHz, as documented in `udp_stack_64b_top.v:46`). AXI CPU proxies use 10000
ps clocks; stream-manager AXI bank correctly runs on the UDP clock.

Reset is replayed at the receiver/export boundaries. The original stream-manager
reset and rx_init synchronizers are present, but the GPIO command parser, reset
tree analog timing, and metastability are not modeled. This is not a replacement
for a reset/CDC timing qualification of a rebuilt image.

Before rx_init, stream-manager drives buffer-ready low. The original buffer's two
32,768-word FIFOs retain already-arrived samples. Host source
`lib/radio_control.cpp:241` sets the threshold to `65536 - num_bytes/8`, therefore
53,356 words for 97,440 bytes. One 12,180-word complete grid fits well below that
threshold. Missing frames upstream, later reset clearing the FIFO, repeated-frame
overflow/drop policy, and actual UDP/MAC stalls remain distinct from the narrow
single-grid late-arm hypothesis.

## Time label caveat

The retained testbench uses `timescale 1ps/1fs`. Its **CSV rows use `%0d`** for
`$time`, so their `time_ps` fields are correctly in ps: early RF cycles 1/2 show
2447504/2451573 (difference 4069 ps), and adjacent UDP observations differ by
6400 ps. CSV stage/state times must **not** be divided by 1000.

Only the `AXI_WRITE` and `MODEL_ACK_BEFORE_TRIGGER` `$display` messages use `%0t`.
Without `$timeformat`, these print **femtosecond-scaled ticks** despite their
`time_ps` label. For example, the initial AXI write prints 1330000000 ticks,
corresponding to 1330000 ps. Consumers must divide those particular log values by
1000 when comparing them with CSV ps timestamps. Do not rewrite retained logs or
traces to hide this harness-label issue. The simulator's own `$finish ... ps`
message already labels its unit explicitly.

## Evidence status

Both `replay_003` process receipts record exit_code=0 and a simulation receipt:
early PID 621194, late PID 621196. Each receipt records completion of its own
process, not bit-exact correctness. Setup failures 001/002 remain preserved;
003 functional packet/payload conclusions must be taken from the separate
analysis results and their fixture hashes.
