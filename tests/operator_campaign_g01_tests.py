#!/usr/bin/env python3
"""Host-only validation for the G01 2.4 GHz direct-order campaign."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "G01_2p4_bw_high_qpsk490_tx7_2x_rx6_direct_order"


def run(command: list[str], cwd: Path, env: dict[str, str],
        succeeds: bool, expected: str) -> str:
    completed = subprocess.run(
        command, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != succeeds:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}")
    if expected not in completed.stdout:
        raise AssertionError(f"missing {expected!r}\n{completed.stdout}")
    return completed.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN_SCRIPT REPO_ROOT")
    runner, campaign, root = map(Path, sys.argv[1:])
    runner, campaign, root = runner.resolve(), campaign.resolve(), root.resolve()

    profile = json.loads(
        campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 2400
    assert fixed["rf_profile"] == "2p4-mfb"
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["expected_rx6_bytes_per_packet"] == 2904
    flags = profile["required_runner_flags"]
    assert flags["direct_loopback_order"] is True
    assert flags["ssb_post_load_settle_ms"] == 10
    assert flags["initial_rx_settle_us"] == 0

    with tempfile.TemporaryDirectory(prefix="helix_g01_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_BOOT_SESSION_ID": "host-test-session",
            "HELIX_RUN_NOTE": "host test only",
            "HELIX_SD_INITIALIZATION": "successful",
        })

        pilot = run([str(campaign), "--print-pilot"], root, env, True,
                    "[LIVE G01 5-PACKET DIRECT-ORDER PILOT REVIEW ONLY]")
        for required in [
            "--rf-profile 2p4-mfb", "--bandwidth high",
            "--rx-split 6", "--tx-split 7.2x", "--mod QPSK",
            "--n-re 145", "--code-rate 490/1024",
            "--packets 5", "--warmup-packets 1",
            "--ssb-post-load-settle-ms 10", "--initial-rx-settle-us 0",
            "--inter-packet-us 100", "--rfdc-program-passes 2",
            "--rfdc-settle-ms 100", "--realtime",
            "--direct-loopback-order", "--expected-rx-bytes 2904",
            "--rf-path-confirmed",
        ]:
            assert required in pilot, required
        assert "--hfb-5to6-path-confirmed" not in pilot
        assert "--rearm-rx-per-packet" not in pilot
        assert "--arm-rx-before-tx" not in pilot
        assert not result_root.exists()

        preflight = run(
            [str(campaign), "--print-preflight"], root, env, True,
            "[ZERO-TX G01 PREFLIGHT REVIEW ONLY]")
        assert "--preflight-only" in preflight
        assert "--rf-path-confirmed" in preflight
        assert not result_root.exists()

        run([str(campaign), "--execute-preflight", CAMPAIGN_ID],
            root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        run([str(campaign), "--execute-pilot", CAMPAIGN_ID],
            root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")

        output = run([str(campaign), "--dry-run"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        capture = manifest["capture"]
        assert capture["transmitted_waveforms"] == 0
        assert capture["direct_loopback_order"] is True
        assert capture["warmup_packets"] == 1
        assert capture["ssb_post_load_settle_ms"] == 10
        assert capture["initial_rx_settle_us"] == 0

    print("G01 2.4 GHz direct-order campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
