# RX export replay: pinned existing grid fixture

This is an isolated simulation-only test asset. No RF, programming, synthesis,
production source change, or modification of old evidence is authorized here.

## Original evidence and exact boundary

Source run:
`research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/runs/grid_003`.

| Artifact | SHA-256 |
|---|---|
| `inputs/packet_cycles.txt` | `ab5a25f3ce950613a270822a352697a23efe2284ad7d0ede0fe345458ef29e39` |
| `trace/stages.csv` | `8211640eea13574776f63439d9e85fcf530027fc2a120c95c5bbdc55a708c374` |
| `analysis/rx7_2x_grid_sim.bin` | `c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0` |
| `inputs/grid_tb.vhd` | `8493174d27d9917b3d168cc0fbad604f8ad63f0acc71ba90ea4b6cc56b392ae8` |

The original test compared untouched DUT and observer twin on **653144 clocks**,
including invalid/reset/unknown outputs. However, `stages.csv` itself is
**event-only**, not an all-port all-clock dump. The logger emits grid records if
`valid_out OR last_out OR trigger_out` is 1. Do not claim the reconstructed input
is bit-exact on invalid payloads or on unknown control values absent from that log.

The original testbench `observe:process(clk)` samples on `rising_edge(clk)` without
a delta wait. It records the output value **before that edge's sequential updates**,
which is precisely what a consumer clocked on that edge would sample. The replay
therefore presents each row before the same numbered consumer edge. No additional
one-cycle latency should be silently added. Original `ADC_CLOCK_PERIOD` is **4069 ps**.

`prepare_fixture.py` combines full lifecycle/cycle/reset metadata from
`packet_cycles.txt` with the grid events. It emits every cycle, fills unavailable
invalid payload with X, and preserves all recorded valid/TLAST events, including
two dirty-reset beats. Missing grid-event rows get valid=0,last=0; this is a
known-event replay, not a reconstruction of unknown startup control states.

## Cadence and lifecycle

| Phase | Global cycles | Meaning / preserved input |
|---|---|---|
| 0 | 1–68 | Initial reset and release; 60 asserted-reset cycles |
| 1 | 69–100676 | Dirty prelude; 4739 recorded grid words |
| 5 | 100677–149841 | Cleanup; 12 grid words before reset, 2 during reset |
| 10 | 149842–653139 | Target; target_cycle = global_cycle − 149842 |
| 11 | 653140–653144 | Five final clocks; no grid events |

Dirty reset is asserted on global cycles **100689–103147**. The two recorded grid
beats during reset occur at **100689 and 100690**. They are not silently removed.

The target grid is **12180 SSR2 words = 14 × 1740 complex samples = 97440 bytes**.
It starts at global cycle **244655** / target cycle **94813**, and ends at global
cycle **359508** / target cycle **209666**. Each symbol has 870 consecutive valid
clocks; between symbols there are 7898 invalid clocks (valid-event delta 7899).
Compacting valid words would destroy the observed timing and is prohibited.

The 64-bit bus word is `{data_q[31:0], data_i[31:0]}`. Little-endian byte output is
`I0, I1, Q0, Q1` signed int16. The production wrapper's sync LSB embedding is
already present in this data. Target TLAST occurs only on word index **12179**.

## Limits

This fixture is the existing isolated gap-hold candidate with delay **10392**,
single accepted PSS counterfactual and actual vendor OFDM FFT/crop. It is **not**
the current production RTL, deployed golden BOOT, ADC capture, or a live IFS
measurement. Original aggregate `exact_path_mapping_pass=false` and the dirty-reset
finding remain preserved; target grid verification and earlier Host CRC pass do
not erase them.

## Export observer schema

CSV columns:
`domain,cycle,time_ps,phase,target_cycle,reset,stage,valid,ready,last,keep,data`.

- `reset=1` means asserted, regardless of DUT active-low reset pin naming.
- `domain=rf`: stages `grid_in`, `route_out`, `buffer_out`, `cdc_in`.
- `domain=udp`: stages `cdc_out`, `export_out`.
- Emit each stage on every clock of its own domain, before sequential updates.
- `data`: 64-bit hexadecimal, `keep`: 8-bit hexadecimal (normally `ff`).
- Unknowns are preserved as X, not converted to zero.
- Source `grid_in` is offered by the non-backpressure-aware receiver. Its offered
  words and ready-accepted words must be separately counted. The testbench must
  not hold the input fixture when ready is low.
- Handshakes require valid=1 AND ready=1 AND reset=0. Reset-valid observations are
  reported separately, not called accepted transfers.
- Downstream stalls must preserve valid/data/keep/last through acceptance.

Expected export contract: **11 × 8192 bytes + 7328 bytes = 97440 bytes**, with 12
accepted TLAST boundaries. These are AXIS fragment boundaries at the simulated
export output, **not proof of 12 actual Ethernet/UDP datagrams at a Host socket**.
