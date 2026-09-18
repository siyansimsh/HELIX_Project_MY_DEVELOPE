# Repository audit — 2026-09-16

Read-only source inspection completed before implementation. Baseline branch:
`checkpoint/2026-09-04-helix-state`, HEAD `4439a768135ac33a480bd41ff81d130d798d99b2`.
Existing dirty/untracked work is recorded in `BASELINE.json`. No applicable
AGENTS.md was found. This task authorizes additions only under this tool.

## Host receive and persistence

- `lib/streamer.cpp:190-246`: `collect_armed_receive` owns the data receive;
  `recv_exact_datagrams` completes a slot before metadata receive. Partial data
  is cleared on failure; complete data survives metadata failure.
- `experiments/experiment_runner.cpp:6041-6104`: writes
  `transport/Packet_N_transport.json` for attempts, `raw/Packet_N.bin` for
  complete data, and `metadata/Channel_Est_N.bin` for valid CE. There is no
  observer API needed. `examples/helpers.cpp:69` writes and closes binary files.
- Writes are per packet, but are not atomic publication. Readers must check
  stability and exact sizes, retry changed/incomplete JSON, and never assume
  file creation means a complete packet.
- `experiment_runner.cpp:6635-6748`: manifest including scalar arrays is
  finalized on success/failure, not after every slot. During a run there may
  be no manifest. A supplied monitor-only contract can permit early parsing;
  otherwise wait for manifest or use explicit transport profile evidence.
  Scalars remain N/A until a reliably paired manifest is available.
- Priming/startup attempts are distinct from measured `Packet_N` attempts.
  Phase 1 follows measured packets only. Atomic runner directory rename needs
  watching the actual capture directory; the monitor does not launch a runner.

## RX7.2x contract (proven from repository)

| Property | Contract / source |
|---|---|
| Processing stage | Raw pre-equalization frequency grid, including reference/reserved REs; not PDSCH-only. `matlab/analyze_runner_split7_2x.m:478-510` performs Host channel estimation/equalization afterwards. |
| Bytes | `num_sc * num_OFDM_syms * 4`, `lib/radio_control.cpp:276-277`. |
| Dimensions | `num_sc = n_re * 12`, 14 symbols, `radio_control.cpp:295-300`, `include/defines.h:82`. `n_re` is the HELIX PRB count despite its name. Reject inconsistent manifest byte counts. |
| Packing | Little-endian signed int16 words `[I0,I1,Q0,Q1]` per 8-byte beat. `post_processing/helix_post_process.py:88-117`. No UDP/header bytes remain in Packet_N.bin. |
| Ordering | Subcarrier varies fastest; MATLAB reshape `(active_subcarriers,14)` column-major. `analyze_runner_split7_2x.m:487-499`. |
| Scaling | Divide by `2^10`, canonical analyzer lines 458-460. This is numeric grid normalization, not calibrated RF amplitude. |
| Exact4900 | n_re=145 → 1740 × 14 = 24,360 complex samples = 97,440 bytes. MSS=8192 → 11 × 8192 + 7328 = 12 datagrams; observed count must come from transport, never file-size inference. |
| SCS | BW_MODE_HIGH=240 kHz; BW_MODE_LOW=30 kHz, `experiment_runner.cpp:702-706`. Frequency/BW metadata describes the recorded configuration, not measured RF. |

## Existing parsers and analysis to reuse

1. `post_processing/helix_post_process.py::load_complex_samples`: reusable
   dependency-light signed quad unpacker. It silently truncates partial beats,
   so the monitor must validate exact bytes before calling it. No parser copy.
2. `scripts/analyze_e03_packet_transition.py::load_mat_v5_numeric` and helper
   functions: existing numeric MATLAB v5 reader, including compressed complex
   arrays. The surrounding script imports Matplotlib and fixes E03 dimensions.
   Use a narrow source adapter for these reader definitions only, recording
   source hashes; no copied MAT reader and no Matplotlib dependency.
3. `matlab/analyze_runner_split7_2x.m` is the canonical equalizer; saved
   `analysis/split7_2x/channel/Packet_N_channel.mat` contains `estChannelGrid`,
   `equalizedPDSCH`, `noiseVariance`, `snrDbUnitSignalAssumption`, `packet_index`.
   Its summary binds products to packet index, profile and `raw_sha256`.
   Consume existing products with that association; do not reimplement NR
   equalization or run MATLAB against a live experiment directory.
4. `tools/analyze_rx_pipeline.py` supplies useful stage-boundary conventions
   and transport field names; it is a report, not a streaming grid parser.

## Side-information wire versus saved artifact contract

`lib/streamer.cpp:10-100` defines the current Host decoder. Enabled sections are:
optional pre-CE grid → optional CE → optional energy (16 bytes) → optional CFO
(8 bytes) → all-zero terminal AXI beat (8 bytes). If no fields are enabled,
there is no metadata receive. Each beat is 8 bytes. CE is `num_sc * 4` bytes;
n_re=145 gives 6,960 bytes / 1,740 complex values.

CE packing is also signed LE int16 `[Re0,Re1,Im0,Im1]`, confirmed independently
by `matlab/analyze_runner_rx6_sideinfo.m:60-72`. That analyzer preserves raw
producer units. Do not apply RX grid's /1024 scale to exported CE. This CE is
one subcarrier vector, not a 14-symbol channel grid. Hardware availability
depends on the actual experiment; flags/configuration alone do not prove CE
was captured. RX6 examples establish saved CE format, not RX7 live success.

Energy: signed LE int32 in the low word of each of two beats. Host exports
`signal_power = power / 2^16`, `noise_power = noise / 2^31` in
`manifest.measurements`. These retain producer scaling. Host's intermediate
`snr=(signal-noise)/noise` is **linear**, not dB; it is not a trustworthy RF
SNR and is not a runner measurement array. Do not invent an SNR from it.

CFO: signed LE int32 in the low word of one beat. Current Host converts
`round(240000 * (raw/2^15)/(2*pi))` regardless of BW. The runner saves only
`measurements.cfo_hz`, not raw CFO beats. Show the recorded Host estimate for
BW_HIGH with its provenance; BW_LOW reliable CFO is N/A (retain recorded
value separately in telemetry with the scaling limitation). Do not silently
correct historical values by eight.

Raw wire metadata is not persisted as a combined packet by this runner. The
monitor reads saved CE, transport JSON and manifest scalars; it does not decode
UDP or fabricate raw metadata. Energy/CFO arrays lack explicit packet IDs and
skip failed metadata receives. Pair only when a complete, contiguous run and
array lengths make the association unambiguous; otherwise N/A.

Canonical MATLAB **SNR*** is `snrDbUnitSignalAssumption` derived from DM-RS
noise under unit signal normalization, not calibrated RF SNR. It is separate
from metadata energy. `estChannelGrid` and equalized constellation are offline
Host analysis products, not additional FPGA telemetry.

## Historical validation sources and boundary

- `results/operator_campaigns/exact4900_campaign_a_retest_01/`: measured packet
  0 transport proves 0/97,440 bytes, 0/12 datagrams, `timeout_no_data`, errno 11,
  receive interval 207.327367 ms. Last data timestamp is N/A. This is preserved
  history; no claim about the board's current runtime.
- E03 `20260729_024314_...rf2400_rxSPLIT7_2x_txSPLIT7_2x`: five saved packets,
  transport and canonical MAT products. Metadata flags are false. This is
  2.4 GHz BW_HIGH replay evidence, not exact4900 live verification.
- Available telemetry: RF/PHY config, recorded attempt index, byte counts,
  datagram counts, Host monotonic timestamps, failures, optional CE/scalars,
  existing canonical analysis. File mtime is an observation hint, not RF time.
- Unavailable: ADC waveform, downsampler/PSS/packet_sync internal events,
  true slot timing, independent analog power/SNR, and unexported RX8 nodes.
  NO RX DATA proves only no data at the recorded Host receive boundary.

## Selected integration

Priority 1: read-only folder watch/replay → parser worker → bounded snapshots
→ Qt timer. No sockets, receive hooks, subprocess runner, hardware commands,
or changes outside `tools/helix_live_monitor/`. GUI and parser failures are
isolated from the existing capture process. Phase 2 is interface/design only.

## Phase 1.5 canonical integration evidence — 2026-09-17

The current archived Fresh015 successor campaign contains five direct
`run_01`…`run_05` directories. Each has `engine/manifest.json`, one exact
97,440-byte `engine/raw/Packet_0.bin`, transport JSON, canonical summary/MAT,
`FIXED_10392_BARRIER_REPRO_RESULT.json`, payload files and `RUN_PASS.json`.
Read-only parser validation recomputed and associated the raw, manifest,
transport, summary, fixed-result and payload SHA-256 values for all five runs.

The integration therefore recognizes the reviewed canonical publication shape:
`run_N/engine` for the existing sole capture and `run_N/decode/canonical` plus
the fixed result for later Host analysis. It does not invoke that analyzer.
`--follow-latest` selects only the greatest numeric direct `run_N` child; this
bounded rule avoids guessing among unrelated or partially named directories.

The archived campaign root is already claimed and complete. Its launcher
explicitly rejects reuse, so README live instructions require a separately
reviewed new launcher/result identity. The monitor can start before that future
root exists and is independent of any RF authorization.
