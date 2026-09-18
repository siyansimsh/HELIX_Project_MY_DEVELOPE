# Offline examples

From repository root, use `tools/helix_live_monitor/.venv/bin/python` for GUI.

```bash
# Rendering-only demo (clearly labeled SYNTHETIC DATA)
tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py --synthetic

# Historical exact4900 failure; no new RF activity
tools/helix_live_monitor/.venv/bin/python tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/exact4900_campaign_a_retest_01

# Small, fabricated parser fixture
python3 tools/helix_live_monitor/python/live_monitor.py \
  --replay tools/helix_live_monitor/tests/fixtures/replay --headless --fast

# Read-only attach to an already existing capture directory
HELIX_MONITOR_PYTHON=tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/scripts/run_monitor.sh <experiment_dir>
```

Screenshots and runtime logs belong to `output/<timestamp>/`, not source
experiment folders. See `docs/VALIDATION.md` for inspected screenshots and replay
provenance from this implementation run.
