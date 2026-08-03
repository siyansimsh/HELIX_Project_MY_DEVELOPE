#!/usr/bin/env python3
"""Host-only test for the F02T direct-loopback-order campaign."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order"


def run(command: list[str], cwd: Path, env: dict[str, str],
        succeeds: bool, expected: str) -> str:
    completed = subprocess.run(command, cwd=cwd, env=env, text=True,
                               stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != succeeds:
        raise AssertionError(f"unexpected exit {completed.returncode}: {' '.join(command)}\n{completed.stdout}")
    if expected not in completed.stdout:
        raise AssertionError(f"missing {expected!r}\n{completed.stdout}")
    return completed.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN_SCRIPT REPO_ROOT")
    runner, campaign, root = map(Path, sys.argv[1:])
    runner, campaign, root = runner.resolve(), campaign.resolve(), root.resolve()
    profile = json.loads(campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["required_runner_flags"]["direct_loopback_order"] is True
    assert profile["required_runner_flags"]["ssb_post_load_settle_ms"] == 10
    assert profile["required_runner_flags"]["initial_rx_settle_us"] == 0

    with tempfile.TemporaryDirectory(prefix="helix_f02t_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(result_root)})
        printed = run([str(campaign), "--print-pilot"], root, env, True,
                      "[LIVE F02T 5-PACKET DIRECT-ORDER PILOT REVIEW ONLY]")
        for required in [
            "--direct-loopback-order", "--realtime", "--warmup-packets 1",
            "--ssb-post-load-settle-ms 10", "--initial-rx-settle-us 0",
            "--rfdc-program-passes 2", "--rfdc-settle-ms 100",
            "--inter-packet-us 100", "--bandwidth high",
        ]:
            assert required in printed, required
        assert "--rearm-rx-per-packet" not in printed
        assert "--arm-rx-before-tx" not in printed
        assert not result_root.exists()

        run([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env,
            False, "HELIX_RF_PATH_CONFIRMED=YES")
        output = run([str(campaign), "--dry-run"], root, env, True,
                     "hardware connection skipped")
        assert "[HOST-ONLY]" in output
        manifests = list(result_root.glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        capture = manifest["capture"]
        assert manifest["dry_run"] is True
        assert capture["transmitted_waveforms"] == 0
        assert capture["direct_loopback_order"] is True
        assert capture["warmup_packets"] == 1
        assert capture["ssb_post_load_settle_ms"] == 10
        assert capture["initial_rx_settle_us"] == 0

    print("F02T direct-loopback-order campaign tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
