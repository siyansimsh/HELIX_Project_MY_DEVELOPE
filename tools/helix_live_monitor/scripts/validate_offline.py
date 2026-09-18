#!/usr/bin/env python3
"""Repeatable local validation; subprocesses invoke only this monitor, never HELIX."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]
REPO = TOOL.parents[1]


def file_hashes(root: Path) -> dict[str, str]:
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            result[str(path.relative_to(root))] = digest.hexdigest()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, required=True, help="Existing RX7.2x result with canonical products")
    parser.add_argument("--no-data", type=Path, required=True, help="Existing result with timeout_no_data")
    parser.add_argument("--gui", action="store_true", help="Also render real Qt offscreen screenshots")
    args = parser.parse_args()
    output = TOOL / "output" / ("validation_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ"))
    output.mkdir()
    roots = [args.replay.resolve(), args.no_data.resolve()]
    if not all(root.is_dir() and not root.is_relative_to(TOOL / "output") for root in roots):
        parser.error("Both sources must be existing experiment directories outside monitor output")
    before = {str(root): file_hashes(root) for root in roots}
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen",
           "XDG_CACHE_HOME": str(output / "cache")}
    cases = [("replay", ["--replay", str(roots[0]), "--headless", "--fast"]),
             ("no_data", ["--replay", str(roots[1]), "--headless", "--fast"]),
             ("synthetic", ["--synthetic", "--headless", "--fast", "--frames", "200", "--history", "64"]),
             ("watch_no_data", ["--watch", str(roots[1]), "--headless", "--duration-seconds", "0.4"]),
             ("fixture", ["--replay", str(TOOL / "tests/fixtures/replay"), "--headless", "--fast"])]
    if args.gui:
        cases.extend([
            ("gui_synthetic", ["--synthetic", "--frames", "20", "--fps", "20", "--exit-on-complete", "--screenshot"]),
            ("gui_replay", ["--replay", str(roots[0]), "--fps", "10", "--exit-on-complete", "--screenshot"]),
            ("gui_no_data", ["--replay", str(roots[1]), "--fps", "10", "--exit-on-complete", "--screenshot"])])
    results = {}
    for name, flags in cases:
        command = [sys.executable, str(TOOL / "python/live_monitor.py"), *flags]
        result = subprocess.run(command, cwd=REPO, env=env, capture_output=True, text=True, timeout=60)
        (output / f"{name}.log").write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(f"{name} failed; see {output}")
        run_path = Path(next(line.split("Monitor output: ", 1)[1] for line in result.stdout.splitlines() if line.startswith("Monitor output: ")))
        summary = json.loads((run_path / "summary.json").read_text())
        results[name] = {"command": command, "output": str(run_path), "summary": summary}
    assert results["replay"]["summary"]["final"]["cfr_kind"].startswith("Host DM-RS")
    assert results["replay"]["summary"]["malformed_attempts_observed"] == 0
    for name in ("no_data", "watch_no_data"):
        summary = results[name]["summary"]
        telem = summary["final"]["telemetry"]
        assert summary["final"]["state"] == "timeout_no_data"
        assert telem["received_bytes"] == 0 and telem["datagram_count"] == 0
        assert telem["last_data_monotonic_ns"] is None
        assert summary["timeout_attempts_observed"] == 1
    synthetic = results["synthetic"]["summary"]
    assert synthetic["history_size"] == 64 and synthetic["history_evictions"] == 136
    after = {str(root): file_hashes(root) for root in roots}
    report = {"sources_sha256_before": before, "sources_sha256_after": after,
              "source_files_unchanged": before == after, "runs": results,
              "scope": "Host-only replay/rendering; no live RF or acquisition commands"}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    assert before == after, "Source artifacts changed during validation"
    print(output / "report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
