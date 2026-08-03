#!/usr/bin/env python3
"""Host-only F01 5.25 GHz campaign/profile/live-guard tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "F01_5p25_bw_low_qpsk490_tx7_2x_rx6"


def run(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    expected_success: bool,
    expected_text: str,
) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if (completed.returncode == 0) != expected_success:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}"
        )
    if expected_text not in completed.stdout:
        raise AssertionError(
            f"missing expected text {expected_text!r}\n{completed.stdout}"
        )
    return completed.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: operator_campaign_5p25_tests.py "
            "RUNNER CAMPAIGN_SCRIPT REPO_ROOT"
        )

    runner = Path(sys.argv[1]).resolve()
    campaign = Path(sys.argv[2]).resolve()
    repo_root = Path(sys.argv[3]).resolve()
    profile_path = campaign.with_name(f"{campaign.stem}_profile.json")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))

    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] == "HOST_VALIDATED_NOT_AUTHORIZED"
    rf_phy = profile["rf_phy"]
    assert rf_phy["center_frequency_mhz"] == 5250
    assert rf_phy["rf_profile"] == "5p25-hfb-5to6"
    assert rf_phy["bandwidth_mode"] == "BW_MODE_LOW"
    assert rf_phy["subcarrier_spacing_khz"] == 30
    assert rf_phy["nominal_lower_edge_mhz"] == 5223.9
    assert rf_phy["nominal_upper_edge_mhz"] == 5276.1
    assert rf_phy["expected_folded_nco_magnitude_mhz"] == 1317.84
    assert rf_phy["tx_split"] == "SPLIT7_2x"
    assert rf_phy["rx_split"] == "SPLIT6"
    assert rf_phy["expected_rx6_bytes_per_packet"] == 2904

    timing = profile["timing"]
    assert timing["pre_rx_priming_waveforms"] == 1
    assert timing["initial_rx_settle_us"] == 10000
    assert timing["rx_visible_startup_packets"] == 0
    assert timing["rearm_rx_per_packet"] is False
    assert timing["measured_packets"] == 5
    assert timing["maximum_transmitted_waveforms"] == 6

    with tempfile.TemporaryDirectory(
        prefix="helix_operator_campaign_5p25_test_"
    ) as temporary:
        result_root = Path(temporary) / "results"
        environment = os.environ.copy()
        environment.update(
            {
                "HELIX_RUNNER": str(runner),
                "HELIX_RESULT_ROOT": str(result_root),
            }
        )

        print_preflight = run(
            [str(campaign), "--print-preflight"],
            cwd=repo_root,
            env=environment,
            expected_success=True,
            expected_text="[ZERO-TX PREFLIGHT REVIEW ONLY]",
        )
        assert "--preflight-only" in print_preflight
        assert "--rf-path-confirmed" in print_preflight
        assert "--hfb-5to6-path-confirmed" in print_preflight
        assert "--waveform-profile" not in print_preflight
        assert not result_root.exists()

        print_pilot = run(
            [str(campaign), "--print-pilot"],
            cwd=repo_root,
            env=environment,
            expected_success=True,
            expected_text="[LIVE 5-PACKET PILOT REVIEW ONLY]",
        )
        assert "--rf-profile 5p25-hfb-5to6" in print_pilot
        assert "--bandwidth low" in print_pilot
        assert "--rx-split 6" in print_pilot
        assert "--tx-split 7.2x" in print_pilot
        assert "--warmup-packets 1" in print_pilot
        assert "--initial-rx-settle-us 10000" in print_pilot
        assert "--waveform-profile" in print_pilot
        assert "--waveform-profile-sha256" in print_pilot
        assert "--rf-path-confirmed" in print_pilot
        assert "--hfb-5to6-path-confirmed" in print_pilot
        assert "--rearm-rx-per-packet" not in print_pilot
        assert not result_root.exists()

        run(
            [str(campaign), "--execute-preflight", CAMPAIGN_ID],
            cwd=repo_root,
            env=environment,
            expected_success=False,
            expected_text="HELIX_RF_PATH_CONFIRMED=YES",
        )
        assert not result_root.exists()

        run(
            [str(campaign), "--execute-pilot", CAMPAIGN_ID],
            cwd=repo_root,
            env=environment,
            expected_success=False,
            expected_text="HELIX_RF_PATH_CONFIRMED=YES",
        )
        assert not result_root.exists()

        dry_output = run(
            [str(campaign), "--dry-run"],
            cwd=repo_root,
            env=environment,
            expected_success=True,
            expected_text="hardware connection skipped",
        )
        assert "[HOST-ONLY]" in dry_output

        manifests = list(result_root.glob("*/manifest.json"))
        if len(manifests) != 1:
            raise AssertionError(
                f"expected exactly one dry-run manifest, got {manifests}"
            )
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["experiment_name"] == f"{CAMPAIGN_ID}_host_validation"
        assert manifest["dry_run"] is True
        assert manifest["preflight_only"] is False
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["requested_packets"] == 5
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["capture"]["initial_rx_settle_us"] == 10000
        assert manifest["capture"]["rearm_rx_per_packet"] is False
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 2904
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["center_frequency_mhz"] == 5250
        assert manifest["rf"]["hfb_5to6_path_confirmed"] is False
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["waveforms"]["waveform_profile_id"] == (
            "5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6"
        )
        assert manifest["waveforms"]["waveform_profile_validation_status"] == (
            "PASS_HOST_ONLY"
        )

    print(
        "F01 5.25 GHz operator campaign tests PASS "
        "(host-only; no RFSoC connection; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
