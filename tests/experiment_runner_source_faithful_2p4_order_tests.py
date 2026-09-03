#!/usr/bin/env python3
"""Host-only contract tests for the original 2.4-GHz loopback order."""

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
        "--name", "source_faithful_2p4_host_test",
        "--result-root", str(result_root),
        "--rf-profile", "2p4-mfb", "--rf-environment", "conducted",
        "--rf-path-confirmed", "--attenuation-db", "20",
        "--bandwidth", "high", "--rx-split", "6", "--tx-split", "7.2x",
        "--mod", "QPSK", "--n-re", "145", "--code-rate", "490/1024",
        "--packets", "20", "--expected-rx-bytes", "2904",
        "--tx-data-root", str(repo / "matlab" / "TX_data"),
        "--warmup-packets", "1", "--ssb-post-load-settle-ms", "10",
        "--initial-rx-settle-us", "0", "--inter-packet-us", "100",
        "--rfdc-program-passes", "1", "--rfdc-settle-ms", "0",
        "--allow-unverified-rfdc", "--realtime",
        "--source-faithful-2p4-order",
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

    source_start = source.index(
        "if (cfg.source_faithful_2p4_order) {", source.index("void run_loopback"))
    source_end = source.index("    } else if (cfg.direct_loopback_order)", source_start)
    source_block = source[source_start:source_end]
    assert source_block.index("configure_digital_platform_source_faithful_2p4") < \
        source_block.index("radio.control->load_SSB(ssb)") < \
        source_block.index("configure_rfdc_source_faithful_2p4")
    source_function = source[source.index("void configure_digital_platform_source_faithful_2p4"):source.index("void configure_rfdc_source_faithful_2p4")]
    assert "radio.control->enable_rx_radio(false)" not in source_function

    with tempfile.TemporaryDirectory(prefix="helix_source_faithful_2p4_") as temp:
        root = Path(temp)
        command = base_command(runner, root / "success")
        run(command, True, "hardware connection skipped")
        manifests = list((root / "success").glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text())
        capture = manifest["capture"]
        assert capture["source_faithful_2p4_order"] is True
        assert capture["direct_loopback_order"] is False
        assert capture["warmup_packets"] == 1
        assert capture["ssb_post_load_settle_ms"] == 10
        assert capture["initial_rx_settle_us"] == 0
        assert capture["transmitted_waveforms"] == 0
        assert manifest["execution"]["scheduler"]["requested"] is True

        observability_command = base_command(runner, root / "observability")
        observability_command.append("--require-ldpc-handshake-observability")
        run(observability_command, True, "hardware connection skipped")
        observability_manifests = list(
            (root / "observability").glob("*/manifest.json")
        )
        assert len(observability_manifests) == 1, observability_manifests
        observability_manifest = json.loads(
            observability_manifests[0].read_text()
        )
        evidence = observability_manifest["phy"]["ldpc_handshake_observability"]
        assert evidence["requested"] is True
        assert evidence["available"] is False
        assert "not performed" in evidence["unavailable_reason"]

        run(replace_value(command, "--rfdc-settle-ms", "10"), False,
            "--source-faithful-2p4-order requires exactly one warm-up TX")
        without_skip_readback = [
            argument for argument in command
            if argument != "--allow-unverified-rfdc"
        ]
        run(without_skip_readback, False,
            "--source-faithful-2p4-order requires exactly one warm-up TX")
        run(command + ["--direct-loopback-order"], False,
            "--source-faithful-2p4-order and --direct-loopback-order are mutually exclusive")
        run(command + ["--arm-rx-before-tx"], False,
            "--source-faithful-2p4-order forbids startup acquisition")

    print("source-faithful 2.4-GHz order tests PASS (host-only; no RFSoC connection; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
