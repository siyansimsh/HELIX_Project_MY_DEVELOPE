#!/usr/bin/env python3
"""Host-only tests for the F02 5.25 GHz BW_MODE_HIGH operator campaign."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "F02_5p25_bw_high_qpsk490_tx7_2x_rx6"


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
    runner = Path(sys.argv[1]).resolve()
    campaign = Path(sys.argv[2]).resolve()
    repo_root = Path(sys.argv[3]).resolve()
    profile = json.loads(
        campaign.with_name(f"{campaign.stem}_profile.json").read_text())

    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] == "COMPLETED_NO_DATA_NON_COMPARABLE_TIMING_ORDER"
    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 5250
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["nominal_grid_bandwidth_mhz"] == 417.6
    assert fixed["nominal_lower_edge_mhz"] == 5041.2
    assert fixed["nominal_upper_edge_mhz"] == 5458.8
    assert fixed["tx_split"] == "SPLIT7_2x"
    assert fixed["rx_split"] == "SPLIT6"
    assert fixed["expected_rx6_bytes_per_packet"] == 2904
    assert profile["operator_frequency_assumption"][
        "operator_directed_operating_range_mhz"
    ] == [4900, 5900]
    assert profile["execution"]["automatic_follow_on_cells"] is False

    with tempfile.TemporaryDirectory(prefix="helix_f02_test_") as temporary:
        root = Path(temporary) / "results"
        env = os.environ.copy()
        env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(root)})

        printed = run(
            [str(campaign), "--print-pilot"], repo_root, env, True,
            "[LIVE F02 5-PACKET PILOT REVIEW ONLY]")
        for item in [
            "--rf-profile 5p25-hfb-5to6", "--bandwidth high",
            "--rx-split 6", "--tx-split 7.2x", "--packets 5",
            "--warmup-packets 1", "--expected-rx-bytes 2904",
            "--rfdc-program-passes 2", "--rfdc-settle-ms 100",
            "--rf-path-confirmed", "--hfb-5to6-path-confirmed",
        ]:
            assert item in printed, item
        assert "--waveform-profile" not in printed
        assert not root.exists()

        preflight = run(
            [str(campaign), "--print-preflight"], repo_root, env, True,
            "[ZERO-TX PREFLIGHT REVIEW ONLY]")
        assert "--preflight-only" in preflight
        assert "--waveform-profile" not in preflight
        assert not root.exists()

        run([str(campaign), "--execute-pilot", CAMPAIGN_ID], repo_root, env,
            False, "HELIX_RF_PATH_CONFIRMED=YES")
        assert not root.exists()

        output = run([str(campaign), "--dry-run"], repo_root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["nominal_grid_bandwidth_mhz"] == 417.6
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["waveforms"]["waveform_profile_id"] == ""
        assert manifest["control"]["provenance"]["verified_before_hardware"] is True

    print("F02 5.25 GHz BW_MODE_HIGH campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
