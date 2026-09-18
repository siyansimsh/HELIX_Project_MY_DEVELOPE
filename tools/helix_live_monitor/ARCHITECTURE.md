# Architecture

```text
Existing HELIX RX / sole Host receiver (separate process)
    | writes existing files; unchanged receive timing
    v
flat raw/transport/metadata/analysis, or canonical run_N/engine + run_N/decode
Packet_N.bin + transport JSON + manifest (often final only)
canonical MAT / fixed decoder JSON (optional, later publication)
    | read only
    v
FileSource -> CaptureParser -> Snapshot -> SnapshotRing -> Qt QTimer
    worker thread             |           bounded          latest/history
                              +-> telemetry.jsonl           panels
```

## Modules

- `canonical.py`: hash-pinned adapters to existing repository I/Q and MAT
  readers. Function bodies are compiled directly from source AST definitions.
  This avoids copying parsers and avoids the E03 script's Matplotlib imports,
  global configuration and CLI. A source change fails closed with an actionable
  error; review it and its tests before updating `config/canonical_sources.json`.
- `parser.py`: detects flat and canonical run layouts; validates RX split,
  n_re, byte counts, grid dimensions and supplied Fresh015 profile; pairs
  optional CE/scalars/channel products. Grid and MAT products use canonical
  scaling; exported CE preserves producer counts. Errors retain valid grid data
  where possible. Conflicting transport/raw evidence prevents a complete-grid
  claim. All sidecar errors are logged and shown, never silently replaced by 0.
- `sources.py`: watch, campaign replay, numeric follow-latest, synthetic and
  producer lifetime. Follow-latest considers direct `run_N` children only and
  never uses mtime or a recursive search. No Qt imports.
  Watch polls file inode/size/mtime twice before read, verifies signatures after
  read, then republishes changed snapshots. This is best-effort stable-file
  observation, not an atomic publication guarantee. No source file is opened
  for writing or locked. A partial JSON is retried when its signature changes.
- `model.py`: immutable snapshot arrays, thread-safe bounded history. Updating
  an older packet with late side-info keeps it in its original position; it
  cannot become the newest slot accidentally. A status-only placeholder is
  removed when a measured packet appears.
- `render_data.py`: NumPy-only view transforms, scatter point cap, magnitude
  history with NaN gaps. CFR history never mixes exported counts with normalized
  Host channels. CFR phase is selected per symbol, not angle of a misleading
  complex average across symbols. Magnitude averaging is mean(abs(X)).
- `gui.py`: main-thread rendering from snapshots only. No file parsing, socket
  receive, producer pacing, runner launch or hardware control. Uses
  [row-major ImageItem](https://pyqtgraph.readthedocs.io/en/latest/api_reference/graphicsItems/imageitem.html)
  and a [Qt timer](https://doc.qt.io/qt-6/qtimer.html). The grid is transposed
  only for display: x=subcarrier, y=symbol. Axes use zero-based indices.
- `phase2_interface.py`: type-only RX8 window protocol; not used in Phase 1.

## Bounded memory and overload

Default ring: 64 slots; CLI range 1–256. At n_re=145 one complex64 grid is
194,880 bytes. Grid + full CFR + worst-case equalized vector is at most
584,640 bytes (~0.56 MiB)/snapshot: 35.7 MiB for 64, 142.7 MiB for 256,
excluding small metadata and Python objects. Exported CE is only 13,920 bytes.
At maximum n_re=170, 256 full snapshots take ~167 MiB for these arrays.

Watch considers the newest max(128,history) attempts, bounds signature/counter
caches and pending snapshot batches, and logs changes once. A startup poll can
temporarily hold a batch plus existing history. The directory name inventory
scales with file count; raw arrays are never retained for an entire experiment.
Replay reads every measured attempt, one at a time, without retaining all arrays.
JSON/MAT on-disk artifacts are capped at 16 MiB. Compressed MAT uses the existing
reader; use trusted HELIX analysis products, not arbitrary uploaded archives.

The GUI takes the newest ring snapshot once per timer tick. Superseded display
revisions may never be drawn; old history is evicted. Those are visualization
losses only. This process cannot drop captured RF datagrams because it has no
receiver. Logging and parsing share the observer worker; a slow disk can slow
the observer, not synchronously block the receiver. General CPU/disk contention
still exists; FPS/history controls limit observer work.

## Evidence and failure accounting

Transport status, saved-file completeness, optional metadata availability and
the source mode are separate. Timeout counts mean distinct measured attempts
observed by this monitor; they are not total firmware/FPGA events. Malformed
counts include observed raw, JSON, CE and canonical-product failures. Re-reading
an unchanged bad file does not add another count. Watch attaches to a bounded
recent window, so its counters need not equal a complete historical run.

Every invocation logs resolved CLI config, source path, parser hashes and JSONL
snapshots below `output/<UTC timestamp>/`. Errors go to `monitor.log`; normal
completion writes a summary. Qt/dependency failure does not start acquisition.
Source files and existing results are never edited. File mtime identifies a
possible update; raw SHA-256 binds analysis, not mtime. Monotonic capture stamps
are kept in their original clock domain and never relabeled as UTC/RF time.

The parser publishes a lifecycle state separately from its detailed state:
`WAITING`, `PARTIAL`, `NO DATA`, or `COMPLETE`. A partial/malformed/conflicting
packet has no grid array, so the GUI clears signal panels. Raw plots become
available at the exact-byte grid boundary. Equalized constellation, CFR and
fixed decoder metrics appear only after their SHA-bound analysis artifacts
validate. Raw constellation remains labeled pre-equalization.
