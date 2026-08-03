#!/usr/bin/env python3
"""Host-only contract test for the bounded G07 conducted RX8 control."""
from __future__ import annotations
import json, os, subprocess, sys, tempfile
from pathlib import Path

CAMPAIGN_ID = "G07_5p25_conducted_rx8_raw_energy_control"

def call(command, cwd, env, success, required):
    done = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (done.returncode == 0) != success or required not in done.stdout: raise AssertionError(done.stdout)
    return done.stdout

def main():
    if len(sys.argv) != 4: raise SystemExit("usage: test.py RUNNER CAMPAIGN ROOT")
    runner, campaign, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["physical_contract"]["inline_attenuator_db"] == 20
    assert profile["fixed"]["rx_split"] == "SPLIT8"
    assert profile["fixed"]["expected_rx_bytes_per_packet"] == 123792
    with tempfile.TemporaryDirectory(prefix="helix_g07_test_") as temp:
        env = os.environ.copy(); env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(Path(temp) / "results"), "HELIX_BOOT_SESSION_ID": "host-test", "HELIX_RUN_NOTE": "host test", "HELIX_SD_INITIALIZATION": "successful", "HELIX_ATTENUATOR_DB": "20", "HELIX_ATTENUATOR_ID": "host-test-20dB"})
        preview = call([str(campaign), "--print-pilot"], root, env, True, "REVIEW ONLY")
        for flag in ("--rf-environment conducted", "--attenuation-db 20", "--rx-split 8", "--tx-split 7.2x", "--expected-rx-bytes 123792", "--direct-loopback-order", "--packets 5", "--warmup-packets 1"): assert flag in preview, flag
        call([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env, False, "HELIX_CONDUCTED_PATH_CONFIRMED=YES")
        call([str(campaign), "--execute-preflight", CAMPAIGN_ID], root, env, False, "HELIX_CONDUCTED_PATH_CONFIRMED=YES")
        call([str(campaign), "--dry-run"], root, env, True, "hardware connection skipped")
    print("G07 conducted RX8 control tests PASS (host-only; no TX)")

if __name__ == "__main__": main()
