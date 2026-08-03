#!/usr/bin/env python3
"""Host-only validation for the G03 conducted alternate-RX-port diagnostic."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = (
    "G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_"
    "conducted_alternate_rx_port_direct_order"
)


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
    assert profile["status"] in {
        "HOST_PREPARATION_PENDING", "HOST_VALIDATED_NOT_AUTHORIZED",
        "COMPLETED_STRICT_SECONDARY_COMMUNICATION_PASS",
    }
    assert profile["physical_chain"]["tx_port_label"] == "5-6G HFB_DAC_02"
    assert profile["physical_chain"]["rx_port_label"] == "5-6G SHFB_ADC_01"
    assert profile["physical_chain"]["attenuation_db"] == 20
    fixed = profile["fixed_contract"]
    assert fixed["rf_profile"] == "5p25-hfb-5to6"
    assert fixed["rx_split"] == "SPLIT7_2x"
    assert fixed["expected_rx7_2x_bytes_per_packet"] == 97440
    assert fixed["expected_udp_fragment_lengths"] == [8192] * 11 + [7328]

    with tempfile.TemporaryDirectory(prefix="helix_g03_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_BOOT_SESSION_ID": "host-test-session",
            "HELIX_RUN_NOTE": "host test only",
            "HELIX_SD_INITIALIZATION": "successful",
            "HELIX_ATTENUATOR_ID": "host-test-20dB",
        })
        pilot = run([str(campaign), "--print-pilot"], root, env, True,
                    "[LIVE G03 RX7.2x 5-GRID CONDUCTED PILOT REVIEW ONLY]")
        for required in [
            "--rf-profile 5p25-hfb-5to6", "--rf-environment conducted",
            "--attenuation-db 20", "--bandwidth high", "--rx-split 7.2x",
            "--tx-split 7.2x", "--expected-rx-bytes 97440",
            "--direct-loopback-order", "--hfb-5to6-path-confirmed",
        ]:
            assert required in pilot, required
        assert "--rearm-rx-per-packet" not in pilot
        assert not result_root.exists()

        run([str(campaign), "--execute-preflight", CAMPAIGN_ID], root, env,
            False, "HELIX_CONDUCTED_PATH_CONFIRMED=YES")
        run([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env,
            False, "HELIX_CONDUCTED_PATH_CONFIRMED=YES")

        output = run([str(campaign), "--dry-run"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["environment"] == "conducted"
        assert manifest["rf"]["attenuation_db"] == 20
        assert manifest["phy"]["rx_split"] == "SPLIT7_2x"
        capture = manifest["capture"]
        assert capture["transmitted_waveforms"] == 0
        assert capture["expected_rx_bytes_per_packet"] == 97440
        assert capture["direct_loopback_order"] is True

    print("G03 conducted alternate-RX-port tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
