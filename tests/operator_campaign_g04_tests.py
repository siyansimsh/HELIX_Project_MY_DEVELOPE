#!/usr/bin/env python3
"""Host-only validation for the G04 5.25 GHz OTA port-proven pilot."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CAMPAIGN_ID = "G04_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_ota_portproven_direct_order"


def invoke(command: list[str], cwd: Path, env: dict[str, str], ok: bool, text: str) -> str:
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != ok:
        raise AssertionError(completed.stdout)
    if text not in completed.stdout:
        raise AssertionError(completed.stdout)
    return completed.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN_SCRIPT REPO_ROOT")
    runner, campaign, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] in {
        "HOST_PREPARATION_PENDING", "COMPLETED_NO_GRID_VISIBILITY",
    }
    assert profile["physical_contract"]["tx_port_label"] == "5-6G HFB_DAC_02"
    assert profile["physical_contract"]["rx_port_label"] == "5-6G SHFB_ADC_01"
    assert profile["physical_contract"]["environment"] == "controlled-indoor-ota"
    fixed = profile["fixed_contract"]
    assert fixed["expected_rx_grid_bytes"] == 97440
    assert fixed["expected_udp_fragment_lengths"] == [8192] * 11 + [7328]

    with tempfile.TemporaryDirectory(prefix="helix_g04_test_") as directory:
        result_root = Path(directory) / "results"
        env = os.environ.copy()
        env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(result_root), "HELIX_BOOT_SESSION_ID": "host-test", "HELIX_RUN_NOTE": "host test only", "HELIX_SD_INITIALIZATION": "successful"})
        preview = invoke([str(campaign), "--print-pilot"], root, env, True, "[LIVE G04 RX7.2x 5-GRID OTA PILOT REVIEW ONLY]")
        for item in ["--rf-environment controlled-indoor-ota", "--rf-profile 5p25-hfb-5to6", "--rx-split 7.2x", "--expected-rx-bytes 97440", "--direct-loopback-order", "--hfb-5to6-path-confirmed"]:
            assert item in preview, item
        assert "--attenuation-db" not in preview
        invoke([str(campaign), "--execute-preflight", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        invoke([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        output = invoke([str(campaign), "--dry-run"], root, env, True, "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["environment"] == "controlled-indoor-ota"
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 97440
    print("G04 OTA port-proven tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
