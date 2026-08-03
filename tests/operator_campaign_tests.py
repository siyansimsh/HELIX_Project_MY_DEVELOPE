#!/usr/bin/env python3
"""Host-only transparency and live-guard tests for operator campaigns."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "E01_2p4_qpsk490_rx6_ota_rearm"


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
            "usage: operator_campaign_tests.py RUNNER CAMPAIGN_SCRIPT REPO_ROOT"
        )

    runner = Path(sys.argv[1]).resolve()
    campaign = Path(sys.argv[2]).resolve()
    repo_root = Path(sys.argv[3]).resolve()

    with tempfile.TemporaryDirectory(
        prefix="helix_operator_campaign_test_"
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
        assert "--rearm-rx-per-packet" in print_live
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
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["requested_packets"] == 5
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["capture"]["rearm_rx_per_packet"] is True
        assert manifest["capture"]["rearm_before_first_packet"] is True
        assert manifest["capture"]["rx_rearm_us"] == 10000
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 2904
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["code_rate"] == "490/1024"
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["rf"]["environment"] == "controlled-indoor-ota"

        execution = manifest["execution"]
        assert execution["argv"][0] == str(runner)
        assert "--dry-run" in execution["argv"]
        assert "--rearm-rx-per-packet" in execution["argv"]
        assert execution["shell_escaped_command"]
        command_file = Path(execution["command_file"])
        if not command_file.is_absolute():
            command_file = repo_root / command_file
        assert command_file.is_file()
        command_text = command_file.read_text(encoding="utf-8")
        assert execution["shell_escaped_command"] in command_text
        assert manifest["files"]["executed_command"] == (
            execution["command_file"]
        )

    print(
        "operator campaign transparency/live-guard tests PASS "
        "(host-only; no RFSoC connection; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
