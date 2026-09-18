# Exact 4.900 GHz / BW_LOW TX `prog_empty` → PS EMIO audit

Date: 2026-09-09 (Asia/Taipei)  
Scope: source/netlist lineage, existing complete-slot simulation evidence, and a bounded idle readback  
Safety boundary: **no payload, TX trigger, reset, configuration write, synthesis, BOOT operation, or RF transmission**

## Executive result

The audit **passes as a read-only connectivity/readback check**, but **rejects `prog_empty` as a positive TX-completion gate**.

The current canonical source connects one scalar `tx_blocks/prog_empty` to the entire 95-bit PS `emio_gpio_i` vector. Generated source-level VHDL expands this to 95 loads, bits 0 through 94. The signal is the active-high programmable-empty output of a 16,384-word, 8-byte/word AXI FIFO with threshold 1,400 words. Therefore:

```text
prog_empty = 1  <=>  FIFO occupancy <= 1,400 words (<= 11,200 bytes)
```

It does **not** mean exact empty, accepted input, observed TLAST, DAC consumption, or RF emission.

This is not merely a semantic objection. In the existing actual full-TX replay, all 97,440 input bytes reach the TX buffer bit-exactly, the TX buffer emits one TLAST, and 123,776 valid-qualified DAC words are produced; nevertheless `prog_empty` is `1` on all 188,743 RF-clock trace rows. The independently measured maximum TX-buffer handshake occupancy is only two words, far below the 1,400-word threshold.

The 24 approved idle reads also pass: four rounds return the same three broadcast-compatible input patterns (`FFFFFFFF`, `FFFFFFFF`, `7FFFFFFF`) across all 95 EMIO inputs. This confirms that the current running system provides a readable, stable high level consistent with the source mapping while idle. It does **not** prove the active SD image is byte-identical to the audited source or archived golden BOOT, and the all-high level cannot prove a TX occurred.

## Evidence table

| Claim | Evidence | Location | Confidence | Interpretation |
|---|---|---:|---|---|
| One scalar drives the full 95-bit PS EMIO input | canonical BD Tcl | [`fpga/HELIX.tcl`](../../fpga/HELIX.tcl), lines 2641–2644 and 3070 | High, source-level | There is no unique `prog_empty` GPIO bit; all 95 inputs receive the same scalar in this source. |
| Generated source expands the scalar into 95 loads | Vivado-generated VHDL | `results/host_validation_20260901/.../bd/design_1/synth/design_1.vhd`, lines 18765, 19379, 20892–20986 | High, source-level generated netlist | Mechanical check finds exactly bits 0–94, each mapped to `tx_blocks_prog_empty`. Not active-image identity evidence. |
| `prog_empty` comes directly from vendor AXI FIFO | wrapper RTL | [`tx_buffer_top.v`](../../fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/new/tx_buffer_top.v), lines 14 and 32–47 | High, source-level | The wrapper does not redefine or qualify the flag. |
| FIFO is 16,384 × 8 bytes, common-clock, TLAST-enabled; threshold is 1,400 | XCI | [`axis_data_fifo_0.xci`](../../fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/ip/axis_data_fifo_0/axis_data_fifo_0.xci), lines 10, 14, 16, 21, 26–27 | High, source-level | Capacity 131,072 bytes; high threshold region is 11,200 bytes or less. |
| Active-high means occupancy is at or below threshold | generated AMD/Xilinx FIFO source | `.../axis_data_fifo_0/hdl/axis_data_fifo_v2_0_vl_rfs.v`, lines 460–464 | High, vendor-generated source | Explicitly rules out interpreting high as exact empty. |
| A complete 97,440-byte TX can keep `prog_empty` high throughout | existing actual TX simulation | [`transport_a.json`](../helix_actual_tx_waveform_replay/simulation/transport_a.json) and `simulation/runs/waveform_005/b/rf.csv` | High, simulation fixture | 97,440 bytes at input/demux/fragmenter/CDC/TX buffer, one TX-buffer TLAST, 123,776 DAC words; 188,743/188,743 rows have `prog_empty=1`. |
| The complete fixture never built meaningful FIFO backlog | existing candidate report | [`demux_candidate/REPORT.md`](../helix_demux_ready_upstream_audit/demux_candidate/REPORT.md), line 66 | High, same simulation lineage | Maximum accepted-write-minus-read balance is two words; threshold 1,400 can never deassert. |
| Current board idle read is stable and broadcast-compatible | bounded live read | [`RESULT.json`](run_001/RESULT.json), [`transactions.jsonl`](run_001/transactions.jsonl), [`idle_network.trace`](idle_network.trace) | High for the values read; Medium for deployed lineage | 24/24 accepted; 4 identical rounds; no writes/triggers/payload. It does not attest active SD bytes. |
| Firmware configures all 95 EMIO GPIOs as outputs | bare-metal source and live bank-3 DIRM/OEN | [`gpio_driver.c`](../../arm_baremetal_app/gpio_driver.c), lines 34–45; `RESULT.json` | High for current source; High for bank-3 live values | `read_gpio()` exists but is not exposed as a command. Raw DATA_RO was used. Direction configuration is another reason not to invent a single logical GPIO identity. |
| Host TX API does not wait for completion | Host source | [`streamer.cpp`](../../lib/streamer.cpp), lines 100–110 and 155–170 | High, source-level | It waits only for command ACK, then sends payload immediately. |
| Firmware ACK is sent before the TX arm register writes | bare-metal source | [`tx_driver.c`](../../arm_baremetal_app/tx_driver.c), lines 179–190 | High, source-level | ACK proves command receipt, not arm completion, payload ingress, TLAST, DAC completion, or RF output. The previously identified late-arm concern remains observable only indirectly. |
| Existing TX completion bit is unsafe as a repeated-run completion gate | packet fragmenter and AXI register source | [`packet_fragmentation.v`](../../fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v), lines 73–118; [`stream_manager_top.v`](../../fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v), lines 174–217; [`stream_manager_v1_0_S00_AXI.v`](../../fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_v1_0_S00_AXI.v), line 410 | High, source-level | `transfer_completed`, `trigger_r`, and `trigger_rising_edge` are not reset in the shown reset branch; completion is only assigned `1` and never cleared. `tx_data_count` is wired internally but not exposed. |

## Bounded live-read result

The executed command was limited to the control port and four rounds of six register reads:

```bash
strace -f -ttt -xx -e trace=network -o research/exact4900_tx_prog_empty_audit/idle_network.trace \
  python3 -B research/exact4900_tx_prog_empty_audit/read_idle_emio.py \
  --execute-approved-read-only
```

| Register | Address | Four returned values |
|---|---:|---|
| GPIO DATA3 output latch | `FF0A004C` | `FFFFFFB8` × 4 |
| GPIO DATA_RO3 / EMIO 0–31 | `FF0A006C` | `FFFFFFFF` × 4 |
| GPIO DATA_RO4 / EMIO 32–63 | `FF0A0070` | `FFFFFFFF` × 4 |
| GPIO DATA_RO5 / EMIO 64–94 | `FF0A0074` | `7FFFFFFF` × 4 |
| GPIO DIRM3 | `FF0A02C4` | `FFFFFFFF` × 4 |
| GPIO OEN3 | `FF0A02C8` | `FFFFFFFF` × 4 |

The trace contains one UDP socket, 24 sends and 24 four-byte replies, all on `192.168.5.1:10000 ↔ 192.168.5.128:10000`. There is no access to data ports 10001/10002. The first send to last reply spans about 65.596 ms, or about 2.733 ms per register transaction.

Even in a hypothetical run where FIFO occupancy exceeded 1,400 words, a no-stall 245.76 MHz drain would take only about 5.697 µs from the high crossing to exact empty, before downstream pipeline effects. Millisecond control-plane polling cannot reliably resolve that transition. More decisively, the complete fixture never deasserts the flag at all.

## What this closes—and what it does not

Confirmed:

- The canonical/source-level design exposes `prog_empty`, and exposes it incorrectly as a scalar broadcast across all 95 EMIO input bits.
- The current running system returned stable idle patterns consistent with that broadcast-high topology.
- `prog_empty=1` cannot distinguish no payload from a correct complete-slot TX.
- `prog_empty` therefore cannot be used to approve exact-4.900/BW_LOW Campaign A or to claim TX consumption/completion.
- The current stream-manager completion bit and hidden `tx_data_count` do not provide a safe repeated-run substitute without further qualification or design change.

Not established:

- Active SD/BOOT byte identity versus the source-level design or archived `BOOT_directrf_with_pmufw.bin`.
- Whether the prior `timeout_no_data` originated in Host send, board UDP ingress, TX fragmentation/CDC, OFDM/DAC/RF, PSS detection, BW_LOW `packet_sync`, RX export, transport, or Host receive.
- Whether the conducted 4.900 GHz port/cable/attenuation/LPF path emits or passes the intended waveform. No RF measurement occurred here.
- Any causal link between this observability limitation and historical BW_LOW no-data.

## Decision for Campaign A

Do **not** add `prog_empty-high` as a pass condition. It would create a false-positive gate: both “no TX data ever arrived” and “one complete grid was transmitted” satisfy it.

The exact-4.900/BW_LOW route/config readback from [`exact4900_runtime_route_check_02`](../exact4900_runtime_route_check_02/REPORT.md) remains valid within its stated boundary. This audit adds that the frozen design currently has no qualified positive control-plane proof of TX payload ingestion or DAC completion. A future bounded live run can still test end-to-end success (`97,440 bytes / 12 datagrams`), but without a positive TX-side observable it cannot localize a failure to TX versus RX solely from a Host timeout.

## Highest-information next single verification

Before another RF transmission, perform one **read-only source/register-map audit of existing UDP-ingress and TX-stream status/counters**. The objective is narrowly defined: find a currently deployed-readable counter or sticky event that proves at least one of these boundaries without RTL changes:

```text
Host datagrams accepted by board UDP ingress
  → 97,440 bytes / 12 fragments accepted by TX fragmenter
  → one TLAST crossed TX CDC
```

Any candidate must first pass four qualifications: reset/clear semantics, per-run lifecycle safety, sufficient temporal persistence for millisecond polling, and an unambiguous mapping in both source-level and deployed-image evidence. If no such existing signal exists, record that negative result; the next meaningful discriminator would then require either an external RF observer or a separately authorized one-slot digital-loopback test. Neither is performed or authorized by this audit.

## Reproduction and integrity

Offline verification:

```bash
python3 -B research/exact4900_tx_prog_empty_audit/verify_audit.py
(cd research/exact4900_tx_prog_empty_audit && sha256sum -c SHA256SUMS)
```

The verifier checks the live transaction evidence, trace socket/port bounds, exact 95-bit generated mapping, FIFO configuration and vendor semantics, complete-slot TX trace, Host/firmware sequencing, fragmenter lifecycle hazard, and all sealed research files. See [`VERIFICATION.json`](VERIFICATION.json) and [`SHA256SUMS`](SHA256SUMS).

### Tool limitation

The source-level synthesized checkpoint could be queried and agreed with the generated VHDL. Opening the optimized implementation checkpoint was not possible in this environment because the `sd_fec@2018.04` license feature was unavailable (`Netlist 29-57`). No synthesis or implementation was rerun. This limits optimized-netlist inspection; it does not change the stronger functional finding that the complete existing simulation holds `prog_empty=1` throughout.
