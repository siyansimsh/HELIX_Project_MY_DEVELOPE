#!/usr/bin/env python3
"""Host-only tests for the bounded F01D path discriminator campaign."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "F01D_2p4_bw_low_path_discriminator_rx6"


def run(command: list[str], cwd: Path, env: dict[str, str],
        success: bool, text: str) -> str:
    completed = subprocess.run(
        command, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != success:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}")
    if text not in completed.stdout:
        raise AssertionError(f"missing {text!r}\n{completed.stdout}")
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
    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 2400
    assert fixed["rf_profile"] == "2p4-mfb"
    assert fixed["bandwidth_mode"] == "BW_MODE_LOW"
    assert fixed["tx_split"] == "SPLIT7_2x"
    assert fixed["rx_split"] == "SPLIT6"
    assert fixed["maximum_transmitted_waveforms"] == 6
    assert fixed["rfdc_program_passes"] == 2
    assert fixed["rfdc_settle_ms_after_each_stage"] == 100

    with tempfile.TemporaryDirectory(prefix="helix_f01d_test_") as temporary:
        result_root = Path(temporary) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
        })

        printed = run(
            [str(campaign), "--print-pilot"], repo_root, env, True,
            "[LIVE F01D 5-PACKET PILOT REVIEW ONLY]")
        required = [
            "--rf-profile 2p4-mfb",
            "--bandwidth low",
            "--rx-split 6",
            "--tx-split 7.2x",
            "--warmup-packets 1",
            "--initial-rx-settle-us 10000",
            "--rfdc-program-passes 2",
            "--rfdc-settle-ms 100",
            "--waveform-profile",
            "--require-all-packets",
        ]
        for item in required:
            assert item in printed, item
        assert "--rearm-rx-per-packet" not in printed
        assert not result_root.exists()

        preflight = run(
            [str(campaign), "--print-preflight"], repo_root, env, True,
            "[ZERO-TX PREFLIGHT REVIEW ONLY]")
        assert "--preflight-only" in preflight
        assert "--waveform-profile" not in preflight
        assert not result_root.exists()

        run(
            [str(campaign), "--execute-pilot", CAMPAIGN_ID],
            repo_root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        assert not result_root.exists()

        gated_env = env.copy()
        gated_env.update({
            "HELIX_RF_PATH_CONFIRMED": "YES",
            "HELIX_SD_INITIALIZATION": "successful",
            "HELIX_BOOT_SESSION_ID": "host_test",
            "HELIX_RUN_NOTE": "host test only",
        })
        run(
            [str(campaign), "--execute-pilot", CAMPAIGN_ID],
            repo_root, gated_env, False, "HELIX_MFB_PATH_CONFIRMED=YES")
        assert not result_root.exists()

        output = run(
            [str(campaign), "--dry-run"], repo_root, env, True,
            "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["capture"]["requested_packets"] == 5
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["rf"]["program_passes"] == 2
        assert manifest["rf"]["settle_ms_after_each_stage"] == 100
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["waveforms"]["waveform_profile_id"] == (
            "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6")

    print("F01D operator campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
