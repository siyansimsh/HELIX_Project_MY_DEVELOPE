#!/usr/bin/env python3
"""Host-only safety and equivalence checks for the frozen 8/18 RX6 runtime profile."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "R01_2p4_rx6_exact_20260818_runtime_repeat"
KNOWN_GOOD_BOOT_SHA256 = (
    "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"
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
    assert profile["status"] == "PREPARED_NO_LIVE_TX"
    assert profile["boot"]["required_active_sha256"] == KNOWN_GOOD_BOOT_SHA256
    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 2400
    assert fixed["rf_profile"] == "2p4-mfb"
    assert fixed["rf_environment"] == "conducted"
    assert fixed["attenuation_db"] == 20
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["expected_rx6_bytes_per_packet"] == 2904
    assert fixed["measured_packets_per_repeat"] == 20
    assert fixed["warmup_packets"] == 1
    assert fixed["rfdc_program_passes"] == 1
    assert fixed["rfdc_settle_ms_after_each_stage"] == 10
    assert fixed["ssb_post_load_settle_ms"] == 0
    assert fixed["direct_loopback_order"] is False
    assert fixed["realtime"] is False
    assert fixed["metadata"] is False

    with tempfile.TemporaryDirectory(prefix="helix_r01_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_RF_PATH_CONFIRMED": "YES",
            "HELIX_SD_INITIALIZATION": "successful",
        })

        printed = run([str(campaign), "--print-live", "R1"], root, env,
                      True, "[LIVE REVIEW ONLY]")
        required = [
            "--rf-profile 2p4-mfb", "--rf-environment conducted",
            "--attenuation-db 20", "--bandwidth high", "--rx-split 6",
            "--tx-split 7.2x", "--mod QPSK", "--n-re 145",
            "--code-rate 490/1024", "--packets 20", "--warmup-packets 1",
            "--ssb-post-load-settle-ms 0", "--initial-rx-settle-us 0",
            "--rx-rearm-us 100", "--rx-visible-startup-packets 0",
            "--inter-packet-us 100", "--rfdc-program-passes 1",
            "--rfdc-settle-ms 10", "--udp-mss 8192", "--udp-ifg 819",
            "--radio-tx-mss 34359738367", "--radio-tx-ifg 0", "--tx-ifs 0",
            "--expected-rx-bytes 2904", "--require-all-packets",
            f"--boot-image-sha256 {KNOWN_GOOD_BOOT_SHA256}",
        ]
        for item in required:
            assert item in printed, item
        for forbidden in [
            "--direct-loopback-order", "--realtime", "--arm-rx-before-tx",
            "--rearm-rx-per-packet", "--rearm-before-first-packet",
            "--ce", "--energy", "--cfo", "--pre-ce-grid",
            "--boot-session-id", "--attenuator-id", "--fresh-boot-confirmed",
        ]:
            assert forbidden not in printed, forbidden
        assert not result_root.exists()

        run([str(campaign), "--execute-live", "R1", CAMPAIGN_ID],
            root, env, False, "HELIX_LIVE_TX_AUTHORIZATION=")

        output = run([str(campaign), "--dry-run", "R1"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["rf"]["environment"] == "conducted"
        assert manifest["rf"]["attenuation_db"] == 20
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["n_re"] == 145
        assert manifest["phy"]["code_rate"] == "490/1024"
        assert manifest["phy"]["tx_ifs"] == 0
        capture = manifest["capture"]
        assert capture["requested_packets"] == 20
        assert capture["warmup_packets"] == 1
        assert capture["direct_loopback_order"] is False
        assert capture["ssb_post_load_settle_ms"] == 0
        assert capture["initial_rx_settle_us"] == 0
        assert capture["rx_visible_startup_packets_requested"] == 0
        assert capture["rearm_rx_per_packet"] is False
        assert capture["arm_rx_before_tx"] is False
        assert capture["transmitted_waveforms"] == 0
        assert manifest["metadata_flags"] == {
            "channel_estimation": False, "energy": False, "cfo": False,
            "pre_ce_grid": False,
        }
        assert manifest["control"]["boot_image_sha256"] == KNOWN_GOOD_BOOT_SHA256
        assert manifest["control"]["boot_session_id_source"] == (
            "host-generated-run-identity; fresh boot not asserted")
        assert manifest["control"]["attenuator_id_source"] == (
            "canonical fixed dB/50-ohm descriptor; no serial supplied")
        assert manifest["rf"]["program_passes"] == 1
        assert manifest["rf"]["settle_ms_after_each_stage"] == 10
        streaming = manifest["streaming"]
        assert streaming["udp_rx_mss"] == 8192
        assert streaming["udp_rx_ifg"] == 819
        assert streaming["radio_tx_mss"] == 34359738367
        assert streaming["radio_tx_ifg"] == 0
        assert streaming["inter_packet_us"] == 100

    print("R01 exact 2026-08-18 runtime campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
