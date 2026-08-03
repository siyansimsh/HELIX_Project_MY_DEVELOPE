#!/usr/bin/env python3
"""Host-only contract test for G09's host-Wi-Fi-off OTA control."""
from __future__ import annotations
import json, os, subprocess, sys, tempfile
from pathlib import Path

CAMPAIGN_ID = "G09_5p25_ota_rx8_host_wifi_off_control"

def call(command, cwd, env, success, required):
    done = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (done.returncode == 0) != success or required not in done.stdout:
        raise AssertionError(done.stdout)
    return done.stdout

def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN ROOT")
    runner, campaign, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["fixed"]["rx_split"] == "SPLIT8"
    assert profile["physical_contract"]["host_wifi"] == "OFF"
    assert profile["physical_contract"]["router_5ghz"] == "ACTIVE"
    with tempfile.TemporaryDirectory(prefix="helix_g09_test_") as temp:
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(Path(temp) / "results"),
            "HELIX_BOOT_SESSION_ID": "host-test",
            "HELIX_RUN_NOTE": "host-only test",
            "HELIX_SD_INITIALIZATION": "successful",
            "HELIX_HOST_WIFI_STATE": "OFF",
            "HELIX_ROUTER_5GHZ_STATE": "ACTIVE",
            "HELIX_ROUTE_CHECKED": "YES",
        })
        preview = call([str(campaign), "--print-pilot"], root, env, True, "REVIEW ONLY")
        for flag in ("--rf-environment controlled-indoor-ota", "--rx-split 8", "--tx-split 7.2x", "--expected-rx-bytes 123792", "--direct-loopback-order", "--packets 5", "--warmup-packets 1", "host_wifi=OFF", "router_5ghz=ACTIVE"):
            assert flag in preview, flag
        call([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        call([str(campaign), "--execute-preflight", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        call([str(campaign), "--dry-run"], root, env, True, "hardware connection skipped")
    print("G09 host-Wi-Fi-off OTA control tests PASS (host-only; no TX)")

if __name__ == "__main__":
    main()
