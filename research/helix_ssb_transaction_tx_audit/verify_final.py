#!/usr/bin/env python3
"""Read-only evidence checks, then create fresh verification/seal artifacts here."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def sha(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def main():
    outputs = [HERE / name for name in ("FINAL_CHECKS.json", "SHA256SUMS", "SEAL_VERIFICATION.json")]
    require(not any(p.exists() for p in outputs), "refuse to replace existing verification")
    old = REPO / "research/exact4900_rx_export_replay/SHA256SUMS"
    command = ["sha256sum", "--check", "--quiet", str(old)]
    checked = subprocess.run(command, cwd=REPO, text=True, capture_output=True)
    require(checked.returncode == 0, "previous evidence seal failed: " + checked.stderr + checked.stdout)
    checks = {"previous_seal": {"command": command, "returncode": checked.returncode,
                               "entries": len(old.read_text().splitlines()),
                               "sha256": sha(old), "stdout": checked.stdout, "stderr": checked.stderr}}
    native = HERE / "ssb_firmware/runs/matrix_002"
    native_blobs = [(native / f"{mode}.results.jsonl").read_bytes() for mode in ("O0", "O2", "sanitize")]
    require(native_blobs[0] == native_blobs[1] == native_blobs[2], "C optimization/sanitizer mismatch")
    native_cases = [json.loads(line) for line in native_blobs[0].splitlines()]
    require(len(native_cases) == 25 and all(case["pass"] for case in native_cases), "C matrix failed")
    for case in native_cases:
        require(case["lbm_content_readback_available"] == 0, "unexpected hardware readback claim")
        if case["case"] not in ("none", "abort_after_complete"):
            # Abort coverage can legitimately follow an earlier successful start.
            if not case["case"].startswith("abort"):
                require(case["start_assertions"] == 0, "failure newly asserted START")
    checks["C_matrix"] = {"distinct_cases": 25, "profiles": 3, "all_pass": True, "results_byte_exact": True}
    contracts = HERE / "host_contract/runs"
    records = []
    source_pins = {}
    for run in ("contract_004", "contract_005_python_optimized"):
        summary = read_json(contracts / run / "summary.json")
        require(summary["status"] == "PASS", "Host summary failed")
        require(summary["rejected_actual_legacy_ack_value"] == 16, "wrong legacy ACK fixture")
        for path, expected in summary["source_pins"].items():
            require(sha(REPO / path) == expected, "changed Host candidate input: " + path)
            source_pins[path] = expected
        for mode in ("O0", "O2"):
            cases = read_json(contracts / run / f"cases_{mode}.json")
            require(len(cases) == 34 and all(c["pass"] for c in cases), "Host matrix failed")
            require(sum(c["logical_tx_permitted"] for c in cases) == 1, "false Host success")
            uncertain = next(c for c in cases if c["name"] == "lost_completion_and_abort_reply")
            require(uncertain["host_state"] == "UNCERTAIN" and not uncertain["quiescence_known_to_host"],
                    "Host inferred remote state from lost reply")
            records.append(cases)
    require(all(cases == records[0] for cases in records), "Host result mismatch across C/Python optimizations")
    require(read_json(contracts / "review_001/summary.json")["pass"] is False, "missing preserved candidate defect")
    require(read_json(contracts / "review_003/summary.json")["pass"] is True, "negative message regression failed")
    checks["Host_contract"] = {"distinct_cases": 34, "profiles": 4, "all_pass": True,
                               "results_exact_across_all_profiles": True,
                               "candidate_source_pins": source_pins}
    payload = (native / "ssb_payload_le_i16.bin").read_bytes()
    require(len(payload) == 4032, "wrong SSB bytes")
    for run in ("contract_004", "contract_005_python_optimized"):
        require((contracts / run / "ssb_payload.bin").read_bytes() == payload, "SSB fixture mismatch")
    checks["SSB_fixture"] = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
    fixture = (HERE / "tx_path/runs/demux_002/tx_payload.bin").read_bytes()
    require(len(fixture) == 97440, "TX fixture length")
    require(hashlib.sha256(fixture).hexdigest() == "b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b", "TX fixture pin")
    prefix = HERE / "tx_path/runs/prefix_002"
    root_extract = {}
    for arm, expected in (("early", fixture), ("late64", fixture[66 * 8:])):
        with (prefix / arm / "rf.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        accepted = [r for r in rows if r["reset"] == "0" and r["buffer_valid"] == "1"]
        # Sink is wired ready=1 in this exact DUT; no unknown accepted payload is allowed.
        blob = b"".join(int(r["buffer_data"], 16).to_bytes(8, "little") for r in accepted)
        lasts = sum(r["buffer_last"] == "1" for r in accepted)
        require(blob == expected, "independent prefix byte extraction failed: " + arm)
        require(lasts == (1 if arm == "early" else 0), "prefix slot TLAST mismatch")
        require((prefix / arm / "tx_buffer_accepted.bin").read_bytes() == blob, "saved extraction mismatch")
        root_extract[arm] = {"words": len(accepted), "bytes": len(blob), "slot_TLAST": lasts,
                             "sha256": hashlib.sha256(blob).hexdigest(), "bit_exact_expected_subsequence": True}
    require(read_json(prefix / "source_preservation.json")["unchanged"], "prefix source changed")
    prefix_summary = read_json(HERE / "tx_path/runs/prefix_analysis_001/summary.json")
    require(prefix_summary["arms"]["late64"]["final_fragmenter"]["completed"] is None,
            "unknown completed must not be coerced to zero")
    checks["prefix_independent_rf_csv_extraction"] = root_extract
    link_count = 0
    broken = []
    for report in HERE.rglob("*.md"):
        for raw in re.findall(r"\[[^\]]*\]\(([^)]+)\)", report.read_text()):
            path = raw.split("#", 1)[0].split("?", 1)[0].strip("<>")
            if not path or "://" in path or path.startswith("mailto:"):
                continue
            resolved = (report.parent / unquote(path)).resolve()
            if resolved not in outputs:
                link_count += 1
                if not resolved.exists():
                    broken.append({"report": str(report.relative_to(REPO)), "link": raw})
    require(not broken, "broken report links: " + json.dumps(broken))
    checks["local_report_links"] = {"checked": link_count, "broken": broken}
    diff_cmd = ["git", "diff", "--name-only", "--", "arm_baremetal_app", "fpga", "lib", "include", "examples", "sdimage", "matlab"]
    production = subprocess.run(diff_cmd, cwd=REPO, capture_output=True, text=True, check=True)
    require(not production.stdout.strip(), "tracked production changes exist; investigate before sealing")
    checks["tracked_production_diff"] = {"command": diff_cmd, "stdout": production.stdout,
                                         "note": "not a deployment attestation or full untracked-tree ownership claim"}
    checks["status"] = "PASS"
    outputs[0].write_text(json.dumps(checks, indent=2) + "\n")
    pins = []
    for path in sorted(HERE.rglob("*")):
        if path.is_file() and path not in outputs[1:]:
            pins.append((sha(path), str(path.relative_to(REPO))))
    outputs[1].write_text("".join(f"{value}  {path}\n" for value, path in pins))
    seal_cmd = ["sha256sum", "--check", "--quiet", str(outputs[1])]
    seal = subprocess.run(seal_cmd, cwd=REPO, capture_output=True, text=True)
    require(seal.returncode == 0, "new evidence seal failed")
    outputs[2].write_text(json.dumps({"status": "PASS", "entries": len(pins),
                         "manifest_sha256": sha(outputs[1]), "command": seal_cmd,
                         "returncode": seal.returncode, "stdout": seal.stdout, "stderr": seal.stderr,
                         "excludes": [str(p.relative_to(REPO)) for p in outputs[1:]]}, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "new_seal_entries": len(pins),
                      "old_seal_entries": checks["previous_seal"]["entries"],
                      "report_links_checked": link_count, "prefix_independent_rf_csv_extraction": root_extract}, indent=2))


if __name__ == "__main__":
    main()
