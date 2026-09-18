#!/usr/bin/env python3
"""Host-only safety and immutability checks for the BOOT-controlled B01 series."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "B01_2p4_rx6_sdboot_known_good_3x20"
BOOT_SHA256 = "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"
RECEIPT_SHA256 = "6daf793156de967124d7e1645bd79b36c4549dff0198047db89ed7415b3b167f"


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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN_SCRIPT REPO_ROOT")
    runner, campaign, root = map(Path, sys.argv[1:])
    runner, campaign, root = runner.resolve(), campaign.resolve(), root.resolve()

    profile = json.loads(
        campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] == "PREPARED_NO_LIVE_TX"
    assert profile["carrier_policy"]["classification"] == "debug_reference_exception"
    assert profile["carrier_policy"]["future_experimental_carrier_policy"] == "4.9 GHz"
    boot = profile["boot_control"]
    assert boot["active_boot_sha256"] == BOOT_SHA256
    assert boot["receipt_sha256"] == RECEIPT_SHA256
    receipt = root / boot["receipt"]
    assert sha256(receipt) == RECEIPT_SHA256

    fixed = profile["fixed_contract"]
    assert fixed["center_frequency_mhz"] == 2400
    assert fixed["rf_profile"] == "2p4-mfb"
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["tx_split"] == "SPLIT7_2x"
    assert fixed["rx_split"] == "SPLIT6"
    assert fixed["modulation"] == "QPSK"
    assert fixed["code_rate"] == "490/1024"
    assert fixed["n_re_grid_units"] == 145
    assert fixed["expected_rx6_bytes_per_packet"] == 2904
    assert fixed["warmup_packets"] == 1
    assert fixed["measured_packets_per_repeat"] == 20
    assert fixed["rfdc_program_passes"] == 1
    assert fixed["rfdc_settle_ms_after_each_stage"] == 10
    assert fixed["direct_loopback_order"] is False
    assert fixed["realtime"] is False
    assert fixed["metadata"] is False

    # B01 is historical evidence whose executable hash must remain frozen.
    # A newly instrumented runner is not silently substituted into that
    # campaign; the wrapper must fail closed on the drift instead.
    frozen_runner_sha256 = profile["frozen_host_artifacts"]["runner_sha256"]
    campaign_source = campaign.read_text(encoding="utf-8")
    assert f'FROZEN_RUNNER_SHA256="{frozen_runner_sha256}"' in campaign_source
    assert '--runner-sha256 "${FROZEN_RUNNER_SHA256}"' in campaign_source

    with tempfile.TemporaryDirectory(prefix="helix_b01_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_RF_PATH_CONFIRMED": "YES",
            "HELIX_SD_INITIALIZATION": "successful",
        })

        if sha256(runner) != frozen_runner_sha256:
            drift = run(
                [str(campaign), "--print-live", "B1"], root, env,
                False, "runner hash drift")
            assert f"expected {frozen_runner_sha256}" in drift
            assert f"got {sha256(runner)}" in drift
            assert not result_root.exists()

            # Guards that precede artifact validation remain independently
            # fail-closed even when the historical runner cannot be used.
            run([str(campaign), "--execute-live", "B1", CAMPAIGN_ID],
                root, env, False, "HELIX_LIVE_TX_AUTHORIZATION=")
            run([str(campaign), "--print-live", "B4"], root, env, False,
                "repeat must be B1, B2, or B3")
            print(
                "B01 campaign tests PASS: frozen historical runner drift "
                "was rejected (host-only; no TX)"
            )
            return 0

        printed = run([str(campaign), "--print-live", "B1"], root, env,
                      True, "[LIVE REVIEW ONLY]")
        assert f"--name {CAMPAIGN_ID}_B1_live" in printed
        assert "live_review_only" not in printed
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
            f"--boot-image-sha256 {BOOT_SHA256}",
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

        run([str(campaign), "--execute-live", "B1", CAMPAIGN_ID],
            root, env, False, "HELIX_LIVE_TX_AUTHORIZATION=")
        run([str(campaign), "--print-live", "B4"], root, env, False,
            "repeat must be B1, B2, or B3")

        output = run([str(campaign), "--dry-run", "B1"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["preflight_only"] is False
        assert manifest["control"]["boot_image_sha256"] == BOOT_SHA256
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["capture"]["requested_packets"] == 20
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["capture"]["direct_loopback_order"] is False
        assert manifest["capture"]["transmitted_waveforms"] == 0

    print("B01 BOOT-controlled 2.4 GHz campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
