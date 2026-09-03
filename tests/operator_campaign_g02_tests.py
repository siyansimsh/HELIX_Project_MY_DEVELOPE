#!/usr/bin/env python3
"""Host-only validation for the G02 5.25 GHz RX7.2x diagnostic."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = (
    "G02_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_"
    "grid_visibility_direct_order"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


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
        "HOST_PREPARATION_PENDING",
        "HOST_VALIDATED_NOT_AUTHORIZED",
        "PREFLIGHT_PASS_AWAITING_LIVE_AUTHORIZATION",
        "COMPLETED_NO_GRID_VISIBILITY",
    }
    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 5250
    assert fixed["rf_profile"] == "5p25-hfb-5to6"
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["tx_split"] == "SPLIT7_2x"
    assert fixed["rx_split"] == "SPLIT7_2x"
    assert fixed["expected_rx7_2x_bytes_per_packet"] == 97440
    assert fixed["expected_udp_datagrams_per_packet_mss8192"] == 12
    assert fixed["expected_udp_fragment_lengths"] == [8192] * 11 + [7328]

    metadata = profile["metadata_contract"]
    assert metadata == {
        "ce_enable": False,
        "energy_enable": False,
        "cfo_enable": False,
        "reason": metadata["reason"],
    }
    analyzer = profile["post_processing"]["canonical_analyzer"]
    plotter = profile["post_processing"]["diagnostic_plotter"]
    assert sha256_file(root / analyzer["path"]) == analyzer["sha256"]
    assert sha256_file(root / plotter["path"]) == plotter["sha256"]

    with tempfile.TemporaryDirectory(prefix="helix_g02_test_") as temp:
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
                    "[LIVE G02 RX7.2x 5-GRID DIRECT-ORDER PILOT REVIEW ONLY]")
        for required in [
            "--rf-profile 5p25-hfb-5to6", "--bandwidth high",
            "--rx-split 7.2x", "--tx-split 7.2x", "--mod QPSK",
            "--n-re 145", "--code-rate 490/1024",
            "--packets 5", "--warmup-packets 1",
            "--ssb-post-load-settle-ms 10", "--initial-rx-settle-us 0",
            "--inter-packet-us 100", "--rfdc-program-passes 2",
            "--rfdc-settle-ms 100", "--realtime",
            "--direct-loopback-order", "--expected-rx-bytes 97440",
            "--rf-path-confirmed", "--hfb-5to6-path-confirmed",
        ]:
            assert required in pilot, required
        for forbidden in [
            "--ce-enable", "--energy-enable", "--cfo-enable",
            "--rx-visible-startup-packets", "--rearm-rx-per-packet",
            "--arm-rx-before-tx",
        ]:
            assert forbidden not in pilot, forbidden
        assert not result_root.exists()

        preflight = run(
            [str(campaign), "--print-preflight"], root, env, True,
            "[ZERO-TX G02 PREFLIGHT REVIEW ONLY]")
        assert "--preflight-only" in preflight
        assert "--rf-path-confirmed" in preflight
        assert "--hfb-5to6-path-confirmed" in preflight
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
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["phy"]["rx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["metadata_flags"] == {
            "channel_estimation": False,
            "energy": False,
            "cfo": False,
            "pre_ce_grid": False,
        }
        capture = manifest["capture"]
        assert capture["transmitted_waveforms"] == 0
        assert capture["direct_loopback_order"] is True
        assert capture["warmup_packets"] == 1
        assert capture["ssb_post_load_settle_ms"] == 10
        assert capture["initial_rx_settle_us"] == 0
        assert capture["expected_rx_bytes_per_packet"] == 97440
        assert capture["rx_visible_startup_packets_requested"] == 0
        assert capture["rearm_rx_per_packet"] is False

        provenance = manifest["control"]["provenance"]
        assert provenance["post_decoder_sha256"] == analyzer["sha256"]

    print("G02 5.25 GHz RX7.2x diagnostic tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
