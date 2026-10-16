# HELIX Live RX Monitor

## Purpose

Observe RX7.2x and qualified finite RX8 data already exported at the HELIX Host boundary, while an
independent receiver owns acquisition. Replay and synthetic development need
no ZCU208 and perform no RF transmission. This tool does not fix the exact
4.900 GHz timeout or diagnose unexported FPGA stages.

## Scope

All additions, configuration, fixtures and outputs live under this directory.
No RTL, Vivado, BOOT, firmware, RFDC, register-map or production receiver changes.
No sockets, control commands, TX/RX triggers, or second receiver.

## Current Phase

**Phase 1.5:** RX7.2x + existing side-info files, replay/watch/follow-latest,
bounded history, synthetic demo, explicit `WAITING` / `PARTIAL` / `NO DATA` /
`COMPLETE` states, frequency-grid/magnitude, correctly labeled constellation,
CFR, fixed-decoder metrics and frequency/CFR waterfall. Canonical
`run_N/engine` + `run_N/decode` publication is supported without changing the
capture process.

**RX8 finite capture view:** saved A02 replay and read-only context watch,
I/Q time traces/zoom/scatter, relative spectrum and qualified digital metrics.
This is offline display/update validation; live observer load is not validated.
Continuous RX8 streaming remains design only. See
[PHASE2_RX8_PLAN.md](docs/PHASE2_RX8_PLAN.md).

### RX8 saved capture replay and watch

From the repository root, replay the sealed first capture:

```bash
tools/helix_live_monitor/.venv/bin/python -B tools/helix_live_monitor/python/live_monitor.py \
  --split RX8 --replay results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001
```

Replace `--replay` with `--watch` for the same explicit run directory. For
different run IDs, use `--watch-contexts /absolute/path/contexts.json`, where
the JSON is `{"run_contexts": ["/absolute/run/RUN_BINDING.json", ...]}`. The last
entry selects the current attempt; publish list updates atomically. This is an
explicit current-run selector, not an acquisition scheduler or archive crawler.
Use `--split RX8` when a single watched run has not appeared yet. Close the
window to stop the observer; no acquisition authority is created.

RX8 waits for final `RUN_RESULT`, completed/hash-matched `PCAP_OBSERVER`,
manifest, transport/exit receipts and associated visibility evidence. Full
PCAP RX payloads must match raw; a raw file of the right size is insufficient.
No-data/errors clear current plots and metrics. Selecting older captures is
labeled `HISTORY / STALE`. The saved capture time and monitor parse time remain
separate, and each capture has its own local time axis.

The 123,776-byte, 30,944-sample `I0,I1,Q0,Q1` Q15 parser is SHA-pinned in
`config/rx8_sources.json`; numeric I retains marker bit0. A02's 61.44 MS/s rate
is bound to its plan SHA and parent contract. Unknown rates remain N/A and
disable physical-unit axes. Time/frequency selectors switch samples/µs and
cycles/sample/MHz. Spectrum uses the first 16,384 full-rate samples, Hann,
`20*log10(max(abs(FFT)/peak, 1e-6))`: relative dB, not dBFS/dBm/PSD.
Scatter drawing may select points; statistics and FFT never use drawing data.

Offline worker/GUI update validation with saved-data copies (new output only):

```bash
QT_QPA_PLATFORM=offscreen tools/helix_live_monitor/.venv/bin/python -B \
  tools/helix_live_monitor/scripts/validate_rx8_watch.py \
  --output tools/helix_live_monitor/output/rx8_watch_offline_new
```

These are REPLAY operations, not new RF tests. RX-disabled priming produces
no RX8 view; RX7.3 LLR and RX6 bits are not accepted as time-domain I/Q.

## Architecture

```text
HELIX RX
   ↓
existing Host capture (sole receiver)
   ↓ existing files, read only
Live Monitor parser / watcher thread
   ↓
bounded ring buffer (default 64 slots)
   ↓ GUI update timer, default 20 FPS
GUI (latest snapshot or previous slots)
```

See [repository audit](docs/REPO_AUDIT.md) and
[implementation architecture](ARCHITECTURE.md) for source evidence and memory
estimates. GUI speed never controls acquisition timing. A slow GUI skips
visualization frames; the original capture process remains independent.

完整的繁體中文情境式指令、既有資料 replay、單一 Packet bin staging 與
支援格式表，請見 [Phase 1.5 操作手冊](docs/OPERATION_MANUAL.md)。

## What the monitor CAN observe

- Saved measured RX7.2x packets and per-attempt transport diagnostics.
- Recorded RF carrier/BW/SCS/n_re/splits/modulation/rate, not measured RF settings.
- Exact saved bytes, recorded received/expected bytes and datagram counts,
  status, Host monotonic receive time and duration when present.
- Optional exported CE, reliably paired manifest energy/CFO values, and
  pre-existing canonical MATLAB CFR/equalized PDSCH/SNR* products.
- Explicit `NO RX DATA`, incomplete packet, missing side-info and parser errors.

## What the monitor CANNOT observe

ADC waveform, downsampler output, PSS detection, packet_sync state, internal
OFDM activity or any unexported FPGA signal. **NO RX DATA proves only that the
recorded Host RX boundary did not obtain data.** It cannot locate the failure.
This boundary is also shown permanently in the GUI and every JSONL record.

## RX7.2x Data Contract

`raw/Packet_N.bin`: headerless bytes, LE signed int16 groups
`I0,I1,Q0,Q1`. Use the existing `helix_post_process.load_complex_samples` reader
after strict byte validation. Reshape with subcarrier varying fastest to
`(n_re*12,14)` using column-major ordering; normalize by 1024 as in the canonical
MATLAB analyzer. n_re=145 gives 1740 × 14 complex samples = **97,440 bytes**.
Datagram counts come from transport sidecars, not inferred actual receives.

The raw grid includes reference/reserved REs and is **pre-equalization**.
Absent paired canonical products, the constellation explicitly says
`Raw / Pre-equalization constellation (all grid REs)`.
With matching raw SHA-256, packet index and contract, either the flat
`analysis/split7_2x` layout or canonical `run_N/decode/canonical` layout provides
equalized PDSCH and Host CFR. The fixed result is accepted only after its raw,
manifest, transport, summary and payload SHA-256 associations pass. The monitor
does not recompute NR equalization.

## Side-info Data Contract

- `metadata/Channel_Est_N.bin`: one complex value per active subcarrier,
  same signed quad packing; n_re=145 → 6960 bytes. Plot raw producer units.
- Runner wire metadata consists of optional pre-CE, CE, two energy beats,
  one CFO beat, and an 8-byte terminal beat. The combined wire packet is not
  saved by this runner; the monitor reads its existing saved products only.
- `manifest.measurements`: signal/noise retain Host producer scaling. Scalar
  arrays have no packet IDs; display only when a complete contiguous,
  failure-free loopback run proves positional pairing.
- CFO conversion in current Host code is fixed to 240 kHz. BW_HIGH displays
  the recorded Host estimate; reliable BW_LOW CFO is N/A, with the original
  Host value and limitation retained separately. No silent correction.
- SNR* comes only from a paired canonical DM-RS analysis product and assumes
  unit signal power. It is not calibrated RF SNR. Energy-derived RF SNR is N/A.
- Missing/invalid side-info does not prevent a valid raw grid from displaying.

## Installation

Python 3.10+ and NumPy for headless use. GUI additionally needs PyQtGraph and
one Qt binding; requirements choose PyQt6. No automatic apt/pip installation.
On Ubuntu/X11, Qt 6.5+ also needs the small `libxcb-cursor0` runtime package:

```bash
sudo apt-get install libxcb-cursor0
python3 -m venv tools/helix_live_monitor/.venv
tools/helix_live_monitor/.venv/bin/python -m pip install -r tools/helix_live_monitor/requirements.txt
tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --help
```

Use the venv Python in commands below if GUI packages are installed there.
Both launchers honor `HELIX_MONITOR_PYTHON`; the canonical launcher defaults
to this tool's `.venv/bin/python`, while the generic wrapper defaults to
`python3`.

## Offline Replay

```bash
python3 tools/helix_live_monitor/python/live_monitor.py --replay <experiment_dir> --fps 10
python3 tools/helix_live_monitor/python/live_monitor.py --offline <experiment_dir> --interval-ms 100
python3 tools/helix_live_monitor/python/live_monitor.py --replay <experiment_dir> --headless --fast
```

Reads every measured packet/transport attempt in numeric order, including
attempts with no raw file. If `<experiment_dir>` contains direct `run_N`
children, replay visits every run in numeric order. Existing canonical analysis
under `analysis/split7_2x` or `run_N/decode/canonical` is attached automatically
after provenance checks. `--fast` skips pacing; GUI
may render only the newest snapshot. Normal replay leaves the final screen
visible. `--exit-on-complete` closes it automatically.

Exact4900 historical no-data example:

```bash
python3 tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/exact4900_campaign_a_retest_01
```

Expected: NO RX DATA, 0/97,440 bytes, 0/12 datagrams, last data timestamp N/A,
state `timeout_no_data`. This preserves a historical failure; it is not a new
live test. Manifest absence alone is `waiting_for_manifest`, not a fabricated
timeout or observed zero datagrams.

## Synthetic Mode

```bash
python3 tools/helix_live_monitor/python/live_monitor.py --synthetic --fps 20
python3 tools/helix_live_monitor/python/live_monitor.py --synthetic --headless --fast --frames 200 --history 64
```

Known unit-magnitude QPSK, deterministic complex CFR and shaped grid. The
banner is **SYNTHETIC DATA** and all telemetry is fabricated rendering input.
This mode bypasses file parsing. File parser tests use separately marked,
small fabricated fixtures. Headless synthetic defaults to 120 frames if no
finite limit is given; GUI synthetic continues until closed.

## Live Watch Mode

```bash
python3 tools/helix_live_monitor/python/live_monitor.py --watch-dir <run-or-result-directory> --fps 20
./tools/helix_live_monitor/scripts/run_monitor.sh <experiment_dir>
```

`--watch` and `--source` are aliases of `--watch-dir`. The selected directory
may be absent when the monitor starts. Watch only reads files. It never starts
an experiment.
Runner raw/transport/CE files can appear per slot, but manifest/scalar arrays
normally appear only at finalization. To parse raw grids before the manifest,
explicitly provide the audited monitor-only profile:

```bash
python3 tools/helix_live_monitor/python/live_monitor.py --watch-dir <experiment_dir> \
  --contract tools/helix_live_monitor/config/exact4900.example.json
```

The supplied profile is labeled as user-supplied, not hardware evidence. Once
the manifest appears it governs metadata and must agree on grid dimensions.
Without a contract, transport evidence remains visible but raw-grid reshaping
waits for manifest. Two stable polls precede a read. Late CE/analysis/manifest
updates replace the same packet snapshot. Watch considers only the newest
max(128,history) attempts; use replay for a complete historical audit.

`--follow-latest <canonical-result-root>` considers only direct children whose
names exactly match `run_N`; it selects the highest numeric N and switches when
a newer run appears. It does not use mtime, recurse into unrelated directories,
or start a campaign. The launcher below combines this with the exact canonical
monitor contract.

## Canonical 4.9 GHz BW_LOW Live Usage

The monitor side of this sequence is ready before the first `run_N` directory
exists. Choose the **new, unspent result root published by the separately
authorized canonical campaign** and use the identical path in Terminal A and
Terminal C. The completed archived 5/5 root is replay evidence and cannot be
reused by its fail-closed campaign wrapper.

### Terminal A: Live RX Monitor

From the repository root:

```bash
export NEW_CANONICAL_RESULT_ROOT=/absolute/path/to/new/canonical/result_root
tools/helix_live_monitor/scripts/start_canonical_4p9_bwlow_monitor.sh \
  "$NEW_CANONICAL_RESULT_ROOT"
```

This follows only the highest direct `run_N`. Before files exist it shows
`WAITING`; a short Packet shows `PARTIAL`; a recorded zero-byte timeout shows
`NO DATA`; exactly 97,440 verified bytes show `COMPLETE | RAW GRID`. Later
canonical decoder artifacts update the same packet to `COMPLETE | DECODED
RESULT` without restarting the GUI.

### Terminal B: UART / tcpdump observer

Keep the campaign's one existing UART `screen` logger armed, then watch its
log read-only:

```bash
export UART_LOG=/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/fresh015_completion_barrier_repro_successor_observer_staging_001/uart_console.log
test -f "$UART_LOG"
tail -F "$UART_LOG"
```

Do not start a second `tcpdump`. The reviewed canonical campaign launcher owns
the passive capture on UDP 10000/10001/10002, flushes it per run and saves it
below each `run_N/observability/`. The monitor neither binds those ports nor
reads the live socket.

### Terminal C: HELIX experiment

Use only the separately reviewed launcher for the new unspent result root and
its matching live approval receipt. Run its no-TX gate first; execute only when
that gate passes and live RF has been explicitly authorized:

```bash
export CANONICAL_CAMPAIGN_LAUNCHER=/absolute/path/to/authorized/new_campaign_launcher.sh
export LIVE_APPROVAL_SHA256=<sha256-bound-to-that-new-campaign>
"$CANONICAL_CAMPAIGN_LAUNCHER" --prelaunch-check "$LIVE_APPROVAL_SHA256"
"$CANONICAL_CAMPAIGN_LAUNCHER" --execute-approved "$LIVE_APPROVAL_SHA256"
```

Terminal A then follows each new `run_N`; Terminal B remains passive. Stop the
monitor with Ctrl-C after the campaign has finalized its decoder result. The
existing archived successor wrapper points at an already claimed result root,
so it is intentionally unsuitable for a new experiment.

Controls: OFDM symbol 0–13, grid magnitude mean/current symbol, raw/unwrap
CFR phase, frequency/CFR waterfall, history offset (0=latest).

### Light theme and readable telemetry

The entire GUI uses a light Qt/plot theme, including controls, telemetry,
axes and color bars. Status text retains its existing meaning; a green
COMPLETE banner does not independently assert decoder PASS.

The right-side **CAPTURE TELEMETRY** panel groups information into Status,
Decode, Transport, Signal, RF & PHY, Source & timing, and Reading notes.
Section titles are English only. Artifact identities and the Errors section
are hidden in this panel; the original telemetry/log records are unchanged.
Each item has a bullet, a bold readable label and its recorded value. Long
paths and arrays wrap onto separate lines without truncation. Unknown
fields remain available under Additional recorded fields. Text is selectable
and copyable; scroll position is retained on refresh. Missing values stay N/A.
Explicit CRC booleans are formatted as PASS/FAIL; CB lists show their pass
count and individual verdicts. These are display labels, not new analysis.

The waterfall retains its original row ordering, capture-index ticks and
auto-ranging view. Rows represent capture history, not uniform RF time or
Doppler. Its original magnitude color bar and numerical transform are unchanged.

Historical GUI replay (no new RF experiment):

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/helix_rx7p2x_prearm_paired_ab_001/run_01_A \
  --history 8
```

For a finite screenshot without a desktop, prefix the command with
`QT_QPA_PLATFORM=offscreen` and append `--fast --exit-on-complete --screenshot`.

## Output / Logging

Each invocation creates `output/<UTC timestamp>/` containing `monitor.log`,
`telemetry.jsonl`, `config.json`, `source.json`, parser provenance (file modes),
optional contract snapshot and final `summary.json`. Unknown values are JSON
null / GUI N/A. Original experiment data are read-only.

Optional finite offscreen GUI validation:

```bash
QT_QPA_PLATFORM=offscreen tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py --synthetic --frames 20 \
  --exit-on-complete --screenshot
```

Screenshot is saved inside that invocation's output directory. Qt may require
a working platform plugin even without a screen. No package or platform repair
is performed automatically. `--duration-seconds` limits observation time;
`--frames` limits published snapshots. Neither controls an experiment.

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools/helix_live_monitor/tests -v
# Include actual Qt/plot tests using the existing GUI environment:
QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 \
  tools/helix_live_monitor/.venv/bin/python -m unittest discover \
  -s tools/helix_live_monitor/tests -v
```

See [VALIDATION.md](docs/VALIDATION.md) for actual validation, source hashes,
results and limitations. Tests create temporary files only below this tool's
`output/`. Replay fixtures are explicitly fabricated, not RF evidence.

## Troubleshooting

- Missing NumPy/Qt/PyQtGraph: actionable logged error, exit code 2; `--headless`
  needs only NumPy. The original receiver is unaffected.
- `Could not load the Qt platform plugin "xcb"`: install Ubuntu package
  `libxcb-cursor0`. The launcher now checks `libxcb-cursor.so.0` before Qt starts
  and exits cleanly with this command instead of allowing a native core dump.
  `QT_QPA_PLATFORM=offscreen` is only for non-interactive tests/screenshots; it
  does not open a visible desktop window.
- `invalid_manifest`: use RX7.2x and a consistent byte contract. RX6/RX8 are
  deliberately rejected by Phase 1.
- N/A CFR/equalized: no matching CE or canonical analysis product; a raw grid
  alone is not an equalized PDSCH constellation.
- `capture_file_pending_or_missing`: transport reported complete, but the
  saved raw artifact is not available. No grid is invented.
- `files_changing`/malformed JSON: wait for publication. Persistent failures
  appear in telemetry/log. No timeout is inferred from watcher idle time.
- Canonical source changed: review parser compatibility and tests before
  updating the source hash pins. Do not bypass the mismatch silently.

## Known Limitations

- File publication latency and scalar finalization limit live visibility;
  there is no sample-level or intra-packet display.
- Host equalization/CFR/SNR* require pre-existing canonical MATLAB products;
  live raw-only runs show raw constellation and optional exported CE.
- Supported layouts are a flat runner result and canonical
  `run_N/engine` + `run_N/decode/canonical`. Follow-latest inspects direct
  numeric run directories only. Arbitrary legacy layouts are not searched.
- Fixed decoder telemetry currently associates canonical Packet_0 with the
  reviewed `FIXED_10392_BARRIER_REPRO_RESULT.json` schema. Other decoder result
  names/schemas remain N/A until an explicit adapter is reviewed.
- Measured Packet_N attempts only; priming/startup-discard files are excluded.
  Packet index is not proof of an absolute hardware slot index.
- Watch is best-effort stable-file polling, not an atomic writer protocol.
  Monitor timeout/malformed counters cover observed measured attempts only.
- Bounded arrays/history do not remove CPU/filesystem contention. Reduce
  FPS/history on a heavily loaded capture Host.
- Phase 2 and all sensing estimators remain design-only.
