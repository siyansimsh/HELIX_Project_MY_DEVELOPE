#!/usr/bin/env python3
"""Host-only parser and manifest tests for direct-loopback control order."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(command: list[str], succeeds: bool, expected: str) -> str:
    completed = subprocess.run(
        command, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != succeeds:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}")
    if expected not in completed.stdout:
        raise AssertionError(f"missing {expected!r}\n{completed.stdout}")
    return completed.stdout


def base_command(runner: Path, result_root: Path) -> list[str]:
    repo = runner.parent.parent
    return [
        str(runner), "--dry-run", "--mode", "loopback",
        "--name", "direct_order_host_test", "--rf-profile", "5p25-hfb-5to6",
        "--rf-environment", "controlled-indoor-ota", "--bandwidth", "high",
        "--rx-split", "6", "--tx-split", "7.2x", "--mod", "QPSK",
        "--n-re", "145", "--code-rate", "490/1024", "--packets", "5",
        "--warmup-packets", "1", "--ssb-post-load-settle-ms", "10",
        "--initial-rx-settle-us", "0", "--inter-packet-us", "100",
        "--rfdc-program-passes", "2", "--rfdc-settle-ms", "100",
        "--realtime", "--direct-loopback-order", "--expected-rx-bytes", "2904",
        "--tx-data-root", str(repo / "matlab" / "TX_data"),
        "--result-root", str(result_root),
    ]


def replace_value(command: list[str], option: str, value: str) -> list[str]:
    changed = command.copy()
    changed[changed.index(option) + 1] = value
    return changed


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: test.py EXPERIMENT_RUNNER")
    runner = Path(sys.argv[1]).resolve()
    source = (runner.parent.parent / "experiments" / "experiment_runner.cpp").read_text()
    direct_start = source.index("if (cfg.direct_loopback_order) {", source.index("void run_loopback"))
    direct_end = source.index("    } else {", direct_start)
    direct_block = source[direct_start:direct_end]
    assert direct_block.index("configure_digital_platform(cfg, radio)") < \
        direct_block.index("radio.control->load_SSB(ssb)") < \
        direct_block.index("configure_rfdc_platform(cfg, record, radio, log)")
    warmup = source.index("for (int i = 0; i < cfg.warmup_packets; ++i)", direct_end)
    rx_enable = source.index("radio.control->enable_rx_radio(true);", warmup)
    initial_wait = source.index("if (cfg.initial_rx_settle_us > 0)", rx_enable)
    assert direct_end < warmup < rx_enable < initial_wait

    with tempfile.TemporaryDirectory(prefix="helix_direct_order_test_") as temp:
        root = Path(temp)
        command = base_command(runner, root / "success")
        run(command, True, "hardware connection skipped")
        manifests = list((root / "success").glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        capture = manifest["capture"]
        assert capture["direct_loopback_order"] is True
        assert capture["warmup_packets"] == 1
        assert capture["ssb_post_load_settle_ms"] == 10
        assert capture["initial_rx_settle_us"] == 0
        assert capture["arm_rx_before_tx"] is False
        assert capture["transmitted_waveforms"] == 0
        assert manifest["execution"]["argv"].index("--direct-loopback-order") > 0

        prearm_command = command.copy()
        prearm_command[prearm_command.index("--name") + 1] = \
            "direct_order_prearm_host_test"
        prearm_command[prearm_command.index("--result-root") + 1] = \
            str(root / "prearm_success")
        prearm_command += ["--arm-rx-before-tx", "--rx-prearm-settle-us", "1000"]
        run(prearm_command, True, "hardware connection skipped")
        prearm_manifests = list((root / "prearm_success").glob("*/manifest.json"))
        assert len(prearm_manifests) == 1, prearm_manifests
        prearm_capture = json.loads(prearm_manifests[0].read_text())["capture"]
        assert prearm_capture["direct_loopback_order"] is True
        assert prearm_capture["arm_rx_before_tx"] is True
        assert prearm_capture["rx_prearm_settle_us"] == 1000
        assert prearm_capture["transmitted_waveforms"] == 0

        run(
            replace_value(command, "--initial-rx-settle-us", "1"), False,
            "--direct-loopback-order requires exactly one warm-up TX")
        run(
            replace_value(command, "--ssb-post-load-settle-ms", "0"), False,
            "--direct-loopback-order requires exactly one warm-up TX")
        run(
            replace_value(command, "--rfdc-program-passes", "1"), False,
            "--direct-loopback-order requires exactly one warm-up TX")
        run(command + ["--rearm-rx-per-packet"], False,
            "--direct-loopback-order forbids startup acquisition")

    print("direct-loopback-order tests PASS (host-only; no RFSoC connection; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
