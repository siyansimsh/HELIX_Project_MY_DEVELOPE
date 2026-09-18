#!/usr/bin/env python3
"""Independent, read-only integrity audit; writes one new receipt in this bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_seal(bundle):
    seal = bundle / "SHA256SUMS"
    checked, failures = 0, []
    for line in seal.read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        name = name.removeprefix("*")
        path = bundle / name
        # Existing research seals may use repository-relative paths.
        if not path.is_file():
            path = ROOT / name
        if not path.is_file() or digest(path) != expected:
            failures.append(name)
        checked += 1
    return {"seal": str(seal.relative_to(ROOT)), "checked": checked,
            "failures": failures, "pass": checked > 0 and not failures}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if not output.is_relative_to(HERE) or output.exists():
        raise RuntimeError("output must be a new file inside this research bundle")
    before = json.loads((HERE / "INITIAL_CONTEXT.json").read_text())
    pins = dict(before["source_and_evidence_pins"])
    inventory = json.loads((HERE / "source_audit/inventory.json").read_text())
    for comp in inventory["components"].values():
        entries = [comp["component"]]
        for rows in comp["file_sets"].values():
            entries.extend(rows)
        for row in entries:
            if row["exists"]:
                pins[row["path"]] = row
    for row in inventory["supplemental_pins"]:
        if row["exists"]:
            pins[row["path"]] = row
    failures = [name for name, pin in pins.items()
                if not (ROOT / name).is_file() or digest(ROOT / name) != pin["sha256"]]
    seals = [check_seal(ROOT / "research" / name) for name in (
        "helix_demux_ready_upstream_audit", "helix_ssb_transaction_tx_audit",
        "exact4900_rx_export_replay")]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    changed = subprocess.check_output(["git", "diff", "--name-only"], cwd=ROOT, text=True).splitlines()
    result = {"scope": "integrity only, not functional or hardware validation",
              "unique_pins_checked": len(pins), "pin_failures": failures,
              "historical_seals": seals, "git_head": head,
              "head_unchanged": head == before["git_head"],
              "tracked_changed_paths": changed,
              "tracked_changed_path_set_unchanged": changed == before["existing_tracked_changes"]}
    result["pass"] = (not failures and all(s["pass"] for s in seals)
                      and result["head_unchanged"] and result["tracked_changed_path_set_unchanged"])
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
