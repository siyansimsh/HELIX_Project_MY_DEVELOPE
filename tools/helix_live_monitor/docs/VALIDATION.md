# Phase 1.5 validation — 2026-09-17 Asia/Taipei

## Result

**28/28 tests passed.** The Phase 1.5 additions cover canonical nested layout,
numeric campaign replay/follow-latest, exact lifecycle states, strict profile
rejection, progressive file publication and SHA-bound fixed decoder metrics.
No live RF, RX/TX trigger, UDP bind, hardware command or production receiver
change was performed.

The archived canonical result root
`results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001`
was replayed read-only with the exact monitor contract. All five direct runs
published `COMPLETE | DECODED RESULT`, `RUN_PASS`, completion-barrier `PASS`,
BER 0, TB CRC true and payload integrity `PASS`, with zero parser errors,
timeouts or malformed attempts. This validates monitor compatibility with the
existing result; it does not repeat the RF experiment.

[Archived 5/5 replay output](../output/20260917T090100_012634Z/) contains five
JSONL snapshots and the final summary.

## Progressive file-publication validation

The GUI watcher started first against a result root that did not exist. The
separate `progressive_file_producer.py` then published a clearly marked
synthetic canonical run in four stages. The monitor recorded:

| Revision | Lifecycle | Processing stage | Evidence |
|---:|---|---|---|
| 1 | `WAITING` | `WAITING` | empty `run_01` |
| 2 | `NO DATA` | `TRANSPORT` | synthetic zero-byte timeout; no grid plotted |
| 3 | `PARTIAL` | `TRANSPORT` | 16,384-byte Packet_0; no grid plotted |
| 4 | `COMPLETE` | `RAW GRID` | exact 97,440-byte RX7.2x grid |
| 5 | `COMPLETE` | `DECODED RESULT` | canonical MAT, fixed metrics, CRC and payload |

The progressive run published five snapshots with one intentionally synthetic
no-data attempt and zero malformed attempts.
[Transition telemetry](../output/20260917T090315_138551Z/telemetry.jsonl)
is the machine-readable sequence. A final offscreen Qt render shows the
verified equalized constellation, CFR, DMRS correlations, EVM, CB/TB CRC, BER,
payload integrity and BW_LOW CFO `N/A`:

- [Phase 1.5 decoded screenshot](../output/20260917T090315_138551Z/screenshot.png)

The producer is restricted to a new directory below this tool's `output/`,
refuses overwrite and opens no socket. It is validation infrastructure, not an
experiment launcher.

---

# Phase 1 validation — 2026-09-16 Asia/Taipei

## Result

**24 tests passed**, including 19 parser/model/source/render-transform tests,
3 Qt runtime preflight tests and 2 real Qt offscreen interaction tests. Eight additional CLI scenarios
completed successfully. No live RF transmission, receiver trigger, hardware
command or production receiver modification was performed.

Environment: Python 3.10.12, NumPy 2.2.6, PyQtGraph 0.14.0, PyQt6 6.11.0.
GUI packages were installed only into this tool's ignored `.venv` (using
system-site-packages for the already installed NumPy). No apt/system-Python
installation. The sandbox initially denied DNS connectivity; the subsequent
reviewed network-enabled install succeeded. Setup logs are in
`output/dependency_setup/`.

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 tools/helix_live_monitor/.venv/bin/python \
  -m unittest discover -s tools/helix_live_monitor/tests -v
```

[Actual test log](../output/unit_tests_venv.log).
Coverage: expected bytes/dimensions; signed quad packing and normalization;
column-major grid order; bad split/manifest; incomplete/oversized/odd-length
files; absent/malformed CE; numeric MAT CFR/equalized symbols; stale raw hash;
malformed MAT; scalar association and BW_LOW CFO boundary; timeout/no-data;
missing manifest/explicit contract; conflicting/missing transport; ring eviction
and late metadata; known synthetic QPSK; numeric replay ordering; stable watcher,
partial JSON recovery and late CE; producer with sockets forbidden; magnitude,
scatter and waterfall gaps. Qt tests inspect image arrays, current symbol,
history offset, unwrap, CFR waterfall, clearing old plots on NO DATA, and the
separate artifact-error banner.

Core tests also passed on the system Python without GUI dependencies. A CLI
invocation in that environment returned exit code 2 with the expected clear
missing-PyQtGraph message and a monitor log. Missing dependencies were not
silently installed by the application.

After an interactive X11 launch exposed missing `libxcb-cursor.so.0`, `ldd`
confirmed it was the only unresolved dependency of the venv's `libqxcb.so`.
Ubuntu package metadata maps it to `libxcb-cursor0`. Re-running the original
synthetic command now exits normally with code 2 and that exact install command
before Qt initializes; it no longer calls Qt's native abort/core-dump path.
No system package was installed automatically. Offscreen Qt and headless tests
continue to pass.

## CLI scenarios

[Machine-readable validation report](../output/validation_20260915T191013_168572Z/report.json)
contains exact commands, outputs, per-source before/after SHA-256 maps and all
scenario summaries.

| Scenario | Observed result |
|---|---|
| E03 historical replay | 5 complete `(1740,14)` grids, canonical Host CFR and equalized PDSCH; zero malformed attempts |
| Exact4900 RETEST_01 replay | `timeout_no_data`; 0/97,440 bytes; 0/12 datagrams; last data timestamp null; recorded receive duration 207.327367 ms |
| Synthetic overload | 200 snapshots; ring retains 64; 136 visualization history evictions; zero errors |
| Read-only watch of historical no-data directory | One timeout attempt, no duplicate count from repeated polls |
| Fabricated replay fixture | 672-byte `(12,14)` raw grid, labeled HOST-ONLY FIXTURE / NOT RF |
| Qt synthetic | 20 frames, all requested panels, screenshot saved |
| Qt E03 replay | 5 packets, canonical products displayed, screenshot saved |
| Qt no-data replay | Correct NO RX DATA banner and empty signal panels, screenshot saved |

The existing E03 directory is
`results/operator_campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control/20260729_024314_E03_2p4_qpsk490_rx7_2x_ota_grid_control_rf2400_rxSPLIT7_2x_txSPLIT7_2x`.
It is **2.4 GHz BW_HIGH historical evidence**, not exact4900 validation.
No result is promoted to a new baseline, live pass, causal diagnosis or
reproducibility claim.

## Screenshots

- [Synthetic](../output/20260915T191014_071583Z/screenshot.png)
- [Historical E03 replay](../output/20260915T191015_417192Z/screenshot.png)
- [Exact4900 NO RX DATA](../output/20260915T191016_230080Z/screenshot.png)

Screenshots were rendered by real Qt with `QT_QPA_PLATFORM=offscreen`. Screen
interaction behavior was exercised by the Qt tests; an operator desktop session
and live running RF capture were not tested. Qt's benign offscreen
`propagateSizeHints` message appears in CLI logs.

## Provenance and repository checks

- All 40 files in the E03 result and all 14 files in RETEST_01 had identical
  before/after SHA-256 maps across the eight-scenario validation run.
- `docs/BASELINE.json` records initial branch, HEAD, Git status and hashes of
  the four pre-existing tracked dirty files. Final comparison confirms those
  hashes, branch and outside-tool Git status are unchanged.
- Standard `git diff --stat` still reports only the four pre-existing edits:
  153 insertions / 55 deletions. New tool files remain untracked, so Git's
  ordinary diff does not count them. No staging, commit or push was performed.
- Whole-repository `git diff --check` detects the pre-existing trailing spaces
  at `docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md:6`. Its baseline hash is
  unchanged. The tool's new-file whitespace check is reported separately in
  `output/review/new_files_check.json` and its addition stat in
  `output/review/new_files_stat.txt`.

## Practical limits

Manifest/scalar publication may wait until the run ends; canonical equalization
is reused only when products already exist. BW_LOW reliable CFO stays N/A.
The watch validation used existing and fabricated changing files, not live RF.
Phase 2 is solely the documented type interface. See README and ARCHITECTURE
for layout, memory and evidence boundaries.
