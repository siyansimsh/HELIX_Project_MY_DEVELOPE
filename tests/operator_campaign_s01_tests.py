#!/usr/bin/env python3
"""Host-only immutability tests for the S01 source-faithful 2.4-GHz control."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "S01_2p4_rx6_source_faithful_startup_control"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str], cwd: Path, env: dict[str, str], succeeds: bool,
        expected: str) -> str:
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
    assert profile["status"] == "HOST_ONLY_VALIDATED_NO_LIVE_TX"
    assert profile["carrier_policy"]["classification"] == (
        "2.4GHz_debug_reference_exception")
    assert profile["carrier_policy"]["future_experimental_carrier_policy"] == (
        "4.9 GHz")

    fixed = profile["fixed_contract"]
    assert fixed["rf_profile"] == "2p4-mfb"
    assert fixed["rf_environment"] == "conducted"
    assert fixed["center_frequency_mhz"] == 2400
    assert fixed["bandwidth_mode"] == "BW_MODE_HIGH"
    assert fixed["tx_split"] == "SPLIT7_2x"
    assert fixed["rx_split"] == "SPLIT6"
    assert fixed["modulation"] == "QPSK"
    assert fixed["n_re"] == 145
    assert fixed["code_rate"] == "490/1024"
    assert fixed["expected_rx_bytes_per_packet"] == 2904
    assert fixed["warmup_packets_while_rx_disabled"] == 1
    assert fixed["measured_packets"] == 20
    assert fixed["source_faithful_2p4_order"] is True
    assert fixed["direct_loopback_order"] is False
    assert fixed["rfdc_frequency_commands"] == 1
    assert fixed["nyquist_rewrites"] == 0
    assert fixed["rfdc_register_readback_before_priming"] is False
    assert fixed["post_ssb_and_frequency_guard_ms"] == 10
    assert fixed["initial_rx_settle_us"] == 0
    assert fixed["realtime_scheduler_requested"] is True
    assert fixed["rx_rearm"] is False
    assert fixed["rx_prearm"] is False
    assert fixed["metadata"] is False
    assert profile["live_gate"]["no_live_executor"]

    frozen = profile["frozen_host_artifacts"]
    actual_runner_sha256 = sha256(runner)
    source = campaign.read_text(encoding="utf-8")
    assert f'FROZEN_RUNNER_SHA256="{frozen["runner_sha256"]}"' in source
    assert '--runner-sha256 "${FROZEN_RUNNER_SHA256}"' in source

    # S01 is a frozen historical campaign, while the normal build target keeps
    # evolving with the active mainline.  If the exact frozen runner is not
    # present, the useful regression is that the wrapper rejects the drift
    # before it creates evidence or reaches any hardware path.  Retain the
    # complete dry-run contract test below when the frozen binary is supplied.
    if actual_runner_sha256 != frozen["runner_sha256"]:
        with tempfile.TemporaryDirectory(prefix="helix_s01_drift_test_") as temp:
            result_root = Path(temp) / "results"
            env = os.environ.copy()
            env.update({
                "HELIX_RUNNER": str(runner),
                "HELIX_RESULT_ROOT": str(result_root),
            })
            run([str(campaign), "--print-live"], root, env, False,
                "runner hash drift")
            assert not result_root.exists()
        print(
            "S01 frozen-runner drift rejection PASS "
            "(historical campaign remains fail-closed; no TX)")
        return 0

    with tempfile.TemporaryDirectory(prefix="helix_s01_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
        })

        printed = run([str(campaign), "--print-live"], root, env, True,
                      "[LIVE REVIEW ONLY]")
        required = [
            "--rf-profile 2p4-mfb", "--rf-environment conducted",
            "--attenuation-db 20", "--bandwidth high", "--rx-split 6",
            "--tx-split 7.2x", "--mod QPSK", "--n-re 145",
            "--code-rate 490/1024", "--packets 20", "--warmup-packets 1",
            "--ssb-post-load-settle-ms 10", "--initial-rx-settle-us 0",
            "--inter-packet-us 100", "--rfdc-program-passes 1",
            "--rfdc-settle-ms 0", "--allow-unverified-rfdc", "--realtime",
            "--source-faithful-2p4-order", "--require-all-packets",
        ]
        for item in required:
            assert item in printed, item
        for forbidden in [
            "--direct-loopback-order", "--rearm-rx-per-packet",
            "--arm-rx-before-tx", "--ce", "--energy", "--cfo",
            "--pre-ce-grid", "--execute-live",
        ]:
            assert forbidden not in printed, forbidden
        assert not result_root.exists()

        run([str(campaign), "--execute-live"], root, env, False,
            "intentionally has no execute-live mode")

        output = run([str(campaign), "--dry-run"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["capture"]["source_faithful_2p4_order"] is True
        assert manifest["capture"]["direct_loopback_order"] is False
        assert manifest["capture"]["requested_packets"] == 20
        assert manifest["capture"]["warmup_packets"] == 1
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["execution"]["scheduler"]["requested"] is True

    print("S01 source-faithful 2.4 GHz campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
