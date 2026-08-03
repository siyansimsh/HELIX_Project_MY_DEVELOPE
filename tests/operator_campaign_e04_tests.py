#!/usr/bin/env python3
"""Host-only E04 two-startup/rearm-before-Packet-0 campaign tests."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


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
            "usage: operator_campaign_e04_tests.py "
            "RUNNER CAMPAIGN_SCRIPT REPO_ROOT"
        )

    runner = Path(sys.argv[1]).resolve()
    campaign = Path(sys.argv[2]).resolve()
    repo_root = Path(sys.argv[3]).resolve()
    profile = json.loads(
        campaign.with_name(f"{campaign.stem}_profile.json").read_text(
            encoding="utf-8"
        )
    )

    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] == "HOST_VALIDATED_NOT_AUTHORIZED"
    rf_phy = profile["rf_phy"]
    assert rf_phy["center_frequency_mhz"] == 2400
    assert rf_phy["bandwidth_mode"] == "BW_MODE_HIGH"
    assert rf_phy["tx_split"] == "SPLIT7_2x"
    assert rf_phy["rx_split"] == "SPLIT7_2x"
    assert rf_phy["modulation"] == "QPSK"
    assert rf_phy["code_rate"] == "490/1024"
    assert rf_phy["n_re_grid_units"] == 145
    assert rf_phy["active_subcarriers"] == 1740
    assert rf_phy["expected_rx7_2x_bytes_per_packet"] == 97440
    assert rf_phy["expected_udp_fragment_lengths"] == [8192] * 11 + [7328]

    timing = profile["timing"]
    assert timing["pre_rx_priming_waveforms"] == 1
    assert timing["initial_rx_settle_us"] == 10000
    assert timing["rx_visible_startup_packets"] == 2
    assert timing["rearm_before_startup_acquisition"] is True
    assert timing["rearm_between_startup_packets"] is False
    assert timing["rearm_rx_per_measured_packet"] is True
    assert timing["rearm_before_measured_packet_0"] is True
    assert timing["rx_rearm_us_each_side"] == 10000
    assert timing["measured_packets"] == 5
    assert timing["maximum_transmitted_waveforms"] == 8

    post = profile["post_processing"]
    for tool in (
        post["canonical_analyzer"],
        post["diagnostic_plotter"],
        post["evidence_analyzer"],
    ):
        assert sha256_file(repo_root / tool["path"]) == tool["sha256"]

    with tempfile.TemporaryDirectory(
        prefix="helix_operator_campaign_e04_test_"
    ) as temporary:
        result_root = Path(temporary) / "results"
        environment = os.environ.copy()
        environment.update(
            {
                "HELIX_RUNNER": str(runner),
                "HELIX_RESULT_ROOT": str(result_root),
            }
        )

        print_live = run(
            [str(campaign), "--print-live"],
            cwd=repo_root,
            env=environment,
            expected_success=True,
            expected_text="[LIVE TX REVIEW ONLY]",
        )
        assert "--dry-run" not in print_live
        assert "--name " + CAMPAIGN_ID in print_live
        assert "--rx-visible-startup-packets 2" in print_live
        assert "--rearm-before-startup-acquisition" in print_live
        assert "--rearm-rx-per-packet" in print_live
        assert "--rearm-before-first-packet" in print_live
        assert "--rx-rearm-us 10000" in print_live
        assert "--packets 5" in print_live
        assert "--expected-rx-bytes 97440" in print_live
        assert "--replicate-id rx7_2x_two_startup_rearm0_1" in print_live
        assert "--sequence-position 5" in print_live
        assert "REVIEW_REQUIRED_boot_session_id" in print_live
        assert not result_root.exists()

        run(
            [str(campaign), "--execute", CAMPAIGN_ID],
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
        assert manifest["schema_version"] >= 7
        assert manifest["experiment_name"] == CAMPAIGN_ID
        assert manifest["dry_run"] is True
        assert manifest["preflight_only"] is False

        capture = manifest["capture"]
        assert capture["transmitted_waveforms"] == 0
        assert capture["requested_packets"] == 5
        assert capture["warmup_packets"] == 1
        assert capture["rx_visible_startup_packets_requested"] == 2
        assert capture["rearm_before_startup_acquisition"] is True
        assert capture["startup_acquisitions_received"] == 0
        assert capture["startup_acquisition_failures"] == 0
        assert capture["rearm_rx_per_packet"] is True
        assert capture["rearm_before_first_packet"] is True
        assert capture["rx_rearm_us"] == 10000
        assert capture["expected_rx_bytes_per_packet"] == 97440

        assert manifest["phy"]["rx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["modulation"] == "QPSK"
        assert manifest["phy"]["code_rate"] == "490/1024"
        assert manifest["phy"]["n_re"] == 145
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["rf"]["environment"] == "controlled-indoor-ota"
        assert manifest["control"]["replicate_id"] == (
            "rx7_2x_two_startup_rearm0_1"
        )
        assert manifest["control"]["sequence_position"] == 5

        execution = manifest["execution"]
        assert execution["argv"][0] == str(runner)
        assert "--dry-run" in execution["argv"]
        startup_position = execution["argv"].index(
            "--rx-visible-startup-packets"
        )
        assert execution["argv"][startup_position + 1] == "2"
        assert "--rearm-before-startup-acquisition" in execution["argv"]
        assert "--rearm-before-first-packet" in execution["argv"]
        command_file = Path(execution["command_file"])
        if not command_file.is_absolute():
            command_file = repo_root / command_file
        assert command_file.is_file()
        assert execution["shell_escaped_command"] in command_file.read_text(
            encoding="utf-8"
        )

    print(
        "E04 two-startup/rearm-before-Packet-0 campaign tests PASS "
        "(host-only; no RFSoC connection; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
