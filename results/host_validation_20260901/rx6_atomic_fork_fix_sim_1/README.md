# RX6 atomic fork/backpressure offline verification

Date: 2026-09-01

Scope: offline Vivado 2022.2 VHDL simulation only. No board access, no SD-card write, no RF transmission, and no synthesis/implementation/BOOT deployment.

## Change under test

The RX6 decoder emits one 64-bit decoded beat which the wrapper exposes as two 32-bit AXI-stream branches (`m00` and `m01`). The correction makes this fork atomic:

1. `LDPCdecoder_top_v2.readyOutHD` is a common input, not an un-driven output.
2. The SD-FEC output `TREADY` is driven by that common ready.
3. The decoder's one-entry output register holds `data/valid` while the common ready is low.
4. The wrapper drives common ready as `m00_tready AND m01_tready` and gates both branch `TVALID`s by that shared commit condition.
5. `TLAST` is emitted only when the final SD-FEC beat is actually accepted.

## Tests and evidence

`core_handshake.log`:

- three 23936-byte code-block inputs accepted with matching input TLAST;
- three status events observed;
- 3 x 121 decoded beats and final TLAST observed under continuous ready;
- PASS marker: `exact three-code-block input/status chain ... valid cycles=363`.

`wrapper_atomic_stall.log`:

- `m00` is deliberately stalled for five AXIS cycles after beat 250 and again around the final-beat region while `m01` remains ready;
- both branch payload sequences are checked independently (frame/beat fields);
- both branches receive exactly 363 beats and exactly one TLAST;
- PASS marker: `atomic 64-to-2x32 fork preserved both branches under two controlled five-cycle asymmetric stalls (including final-beat region); m00=m01=363, TLAST=1/1`.

The earlier wrapper test failed before the correction (`m00=358`, `m01=363` under the same asymmetric stall). That failure is the direct reproducer for the lost-beat mechanism; it is not used as a claim about the RF path.

## Source hashes

```
eb6ce2691ccb1290a1ace9471b842caf4f33263a97cc7e7dee0e102c28816ca7  fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src/LDPCdecoder_top_v2.vhd
8db3ae53cc937aa5eaca35b92ea1e5e12becf52c256a92794291278e2b60d9b9  fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src/LDPCdecoder_top_v2_wrp.vhd
8c026910b39afd955c1b7ca360db47e7e1bb9b619ba59ce4e2f765ea04292551  fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src/LDPCdecoder_top_v2_tb.vhd
1263705fde4456c5990de7e15b9f43d97499d1ce4ea2ce426eae664c21170f03  tests/fpga/ldpc_handshake_sim_models.vhd
fb3f418036e8c45d7b70679ab1fc258233cc8c15d571563078d52387354ffd3c  tests/fpga/ldpc_3cb_handshake_tb.vhd
0ce3f51571106d0c8e158f4f95d9cbee0d1df084da92584876451457d8bbdd14  tests/fpga/ldpc_wrapper_counter_tb.vhd
```

Log hashes:

```
33e8b211d8648846e4db94d09d210d7121e3c861fe89b45d1dc865a64478c8d5  core_handshake.log
788cd24ef5de16f12876891224aea32540ad581f8ab26d388dbf4aeba496ff32  wrapper_atomic_stall.log
```

## Decision

The atomic-fork mechanism is supported by the offline evidence. Because production RTL changed, a new synthesis/implementation and bitstream would be required before hardware validation. They were intentionally **not** started in this step. The known-good active BOOT remains untouched.
