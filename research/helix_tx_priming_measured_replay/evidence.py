#!/usr/bin/env python3
"""Capture/verify immutable inputs for the isolated two-slot experiment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COLD = ROOT / "research/helix_actual_tx_waveform_replay"
BUNDLES = [COLD] + [ROOT / "research" / name for name in (
    "helix_demux_ready_upstream_audit", "helix_ssb_transaction_tx_audit",
    "exact4900_rx_export_replay")]


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def seals():
    result = []
    for bundle in BUNDLES:
        failures, count = [], 0
        seal = bundle / "SHA256SUMS"
        for line in seal.read_text().splitlines():
            expected, rel = line.split(maxsplit=1)
            rel = rel.removeprefix("*")
            target = bundle / rel
            if not target.is_file():
                target = ROOT / rel
            if not target.is_file() or sha(target) != expected:
                failures.append(rel)
            count += 1
        result.append({"bundle": str(bundle.relative_to(ROOT)), "files": count,
                       "seal_sha256": sha(seal), "failures": failures,
                       "pass": count > 0 and not failures})
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["capture", "baseline", "verify"])
    args = ap.parse_args()
    target = HERE / {"capture": "INITIAL_CONTEXT.json", "baseline": "COLD_COMPATIBILITY.json",
                     "verify": "INTEGRITY_FINAL.json"}[args.mode]
    if target.exists():
        raise RuntimeError("refuse to overwrite an evidence receipt")
    if args.mode == "baseline":
        old = json.loads((COLD / "INITIAL_CONTEXT.json").read_text())
        expected = {p: pin["sha256"] for p, pin in old["source_and_evidence_pins"].items()}
        inv = json.loads((COLD / "source_audit/inventory.json").read_text())
        for comp in inv["components"].values():
            rows = [comp["component"]]
            for entries in comp["file_sets"].values():
                rows.extend(entries)
            for row in rows:
                if row["exists"]:
                    expected[row["path"]] = row["sha256"]
        for row in inv["supplemental_pins"]:
            if row["exists"]:
                expected[row["path"]] = row["sha256"]
        failures = [p for p, value in expected.items()
                    if not (ROOT / p).is_file() or sha(ROOT / p) != value]
        result = {"scope": "current source and fixture compatibility with sealed cold baseline",
                  "expected_pins_from": str(COLD.relative_to(ROOT)),
                  "unique_pins_checked": len(expected), "failures": failures,
                  "pass": not failures}
    elif args.mode == "capture":
        old = json.loads((COLD / "INITIAL_CONTEXT.json").read_text())
        paths = set(old["source_and_evidence_pins"])
        inv = json.loads((COLD / "source_audit/inventory.json").read_text())
        for comp in inv["components"].values():
            paths.add(comp["component"]["path"])
            for rows in comp["file_sets"].values():
                paths.update(r["path"] for r in rows if r["exists"])
        paths.update(r["path"] for r in inv["supplemental_pins"] if r["exists"])
        changed = git("diff", "--name-only").splitlines()
        paths.update(changed)
        result = {"scope": "offline two-slot lifecycle only, no production/hardware/RF authority",
                  "created_utc": datetime.now(timezone.utc).isoformat(),
                  "git_head": git("rev-parse", "HEAD"), "tracked_changed_paths": changed,
                  "pins": {p: sha(ROOT / p) for p in sorted(paths)}, "historical_seals": seals(),
                  "controlled_schedule_udp_cycles": {
                      "reset_asserted": [0, 63], "priming_input_start": 500,
                      "priming_arm": 564, "measured_trigger_low": 100484,
                      "measured_input_start": 100500, "measured_arm": 100564,
                      "simulation_end_exclusive": 220000},
                  "input_start_spacing_us": 640,
                  "scope_limits": ["controlled gap, not reconstructed live campaign timing",
                                   "no inter-slot reset, config rewrite, zero mask or FIR flush",
                                   "same static selected switch routes, RFDC ready=1"]}
        result["pass"] = all(s["pass"] for s in result["historical_seals"])
    else:
        before = json.loads((HERE / "INITIAL_CONTEXT.json").read_text())
        failed = [p for p, expected in before["pins"].items()
                  if not (ROOT / p).is_file() or sha(ROOT / p) != expected]
        result = {"scope": "integrity only, not functional acceptance",
                  "source_and_existing_edit_pins_checked": len(before["pins"]),
                  "pin_failures": failed, "historical_seals": seals(),
                  "head_unchanged": git("rev-parse", "HEAD") == before["git_head"],
                  "tracked_changed_paths_unchanged": git("diff", "--name-only").splitlines() == before["tracked_changed_paths"]}
        result["pass"] = (not failed and result["head_unchanged"]
                          and result["tracked_changed_paths_unchanged"]
                          and all(s["pass"] for s in result["historical_seals"]))
    target.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "pins"}, indent=2))
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
