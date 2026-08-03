#!/usr/bin/env python3
"""Host-only contract validation for the G11 direct-order RX-prearm discriminator."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator"


def call(command: list[str], cwd: Path, env: dict[str, str], success: bool,
         expected: str) -> str:
    result = subprocess.run(
        command, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (result.returncode == 0) != success or expected not in result.stdout:
        raise AssertionError(
            f"unexpected command result: {' '.join(command)}\n{result.stdout}")
    return result.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN ROOT")
    runner, campaign, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(
        campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] in {
        "HOST_PREPARATION_PENDING_NOT_AUTHORIZED_FOR_LIVE_TX",
        "HOST_VALIDATED_NOT_AUTHORIZED_FOR_LIVE_TX",
        "ZERO_TX_PREFLIGHT_PASS_AWAITING_LIVE_AUTHORIZATION",
        "LIVE_COMPLETE_ACQUISITION_OR_EXPORT_TIMEOUT",
    }
    fixed = profile["fixed_contract"]
    assert fixed["direct_loopback_order"] is True
    assert fixed["arm_rx_before_tx"] is True
    assert fixed["rx_prearm_settle_us"] == 1000
    assert fixed["rx_split"] == "SPLIT7_2x"
    assert fixed["expected_rx_bytes_per_packet"] == 97440
    assert fixed["maximum_transmitted_waveforms"] == 6

    with tempfile.TemporaryDirectory(prefix="helix_g11_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_BOOT_SESSION_ID": "host-test-session",
            "HELIX_RUN_NOTE": "host-only G11 test",
            "HELIX_SD_INITIALIZATION": "successful",
            "HELIX_ATTENUATOR_DB": "20",
            "HELIX_ATTENUATOR_ID": "host-test-20dB",
        })

        preview = call(
            [str(campaign), "--print-diagnostic"], root, env, True,
            "[LIVE G11 REVIEW ONLY]")
        for required in (
            "--rf-profile 5p25-hfb-5to6",
            "--rf-environment conducted",
            "--attenuation-db 20",
            "--bandwidth high",
            "--rx-split 7.2x",
            "--tx-split 7.2x",
            "--packets 5",
            "--warmup-packets 1",
            "--direct-loopback-order",
            "--arm-rx-before-tx",
            "--rx-prearm-settle-us 1000",
            "--expected-rx-bytes 97440",
        ):
            assert required in preview, required
        assert "--rearm-rx-per-packet" not in preview
        assert not result_root.exists()

        call(
            [str(campaign), "--execute-diagnostic", CAMPAIGN_ID],
            root, env, False, "HELIX_CONDUCTED_PATH_CONFIRMED=YES")

        call([str(campaign), "--dry-run"], root, env, True,
             "hardware connection skipped")
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        assert manifest["dry_run"] is True
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["environment"] == "conducted"
        assert manifest["phy"]["rx_split"] == "SPLIT7_2x"
        capture = manifest["capture"]
        assert capture["direct_loopback_order"] is True
        assert capture["arm_rx_before_tx"] is True
        assert capture["rx_prearm_settle_us"] == 1000
        assert capture["requested_packets"] == 5
        assert capture["warmup_packets"] == 1
        assert capture["expected_rx_bytes_per_packet"] == 97440
        assert capture["transmitted_waveforms"] == 0

    print("G11 direct-order RX-prearm tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
