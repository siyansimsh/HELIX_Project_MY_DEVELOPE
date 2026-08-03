#!/usr/bin/env python3
"""Host-only validation of the four-cell G05 split-discovery wrapper."""
from __future__ import annotations
import json, os, subprocess, sys, tempfile
from pathlib import Path

CAMPAIGN_ID = "G05_5p25_ota_qpsk490_split_discovery"
CELLS = {"S1_TX7_2X_RX6": ("7.2x", "6", "2904"), "S2_TX7_3_RX7_2X": ("7.3", "7.2x", "97440"), "S3_TX7_2_RX7_2X": ("7.2", "7.2x", "97440"), "S4_TX8_RX7_2X": ("8", "7.2x", "97440")}

def call(command, cwd, env, success, required):
    done = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (done.returncode == 0) != success or required not in done.stdout: raise AssertionError(done.stdout)
    return done.stdout

def main():
    if len(sys.argv) != 4: raise SystemExit("usage: test.py RUNNER SCRIPT ROOT")
    runner, script, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(script.with_name(f"{script.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] in {"HOST_PREPARATION_PENDING", "COMPLETED_NO_PAYLOAD_ALL_TESTED_SPLITS"}
    assert [item["id"] for item in profile["cells"]] == list(CELLS)
    with tempfile.TemporaryDirectory(prefix="helix_g05_test_") as temp:
        env = os.environ.copy(); env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(Path(temp) / "results"), "HELIX_BOOT_SESSION_ID": "host-test", "HELIX_RUN_NOTE": "host test", "HELIX_SD_INITIALIZATION": "successful"})
        for cell, (tx, rx, size) in CELLS.items():
            preview = call([str(script), "--print-cell", cell], root, env, True, "REVIEW ONLY")
            for flag in [f"--tx-split {tx}", f"--rx-split {rx}", f"--expected-rx-bytes {size}", "--rf-environment controlled-indoor-ota", "--direct-loopback-order"]: assert flag in preview, flag
            call([str(script), "--execute-cell", cell, CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
            call([str(script), "--execute-preflight", cell, CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
            call([str(script), "--dry-run", cell], root, env, True, "hardware connection skipped")
    print("G05 split-discovery tests PASS (host-only; no TX)")

if __name__ == "__main__": main()
