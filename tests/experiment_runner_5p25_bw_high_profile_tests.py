#!/usr/bin/env python3
"""Host-only contract tests for the 5.25 GHz BW_MODE_HIGH catalog path."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(command: list[str], succeeds: bool, expected: str) -> str:
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if (completed.returncode == 0) != succeeds:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}"
        )
    if expected not in completed.stdout:
        raise AssertionError(f"missing {expected!r}\n{completed.stdout}")
    return completed.stdout


def command(runner: Path, result_root: Path) -> list[str]:
    repo_root = runner.parent.parent
    return [
        str(runner),
        "--mode", "loopback",
        "--name", "5p25_bw_high_qpsk490_rx6_host_test",
        "--rf-profile", "5p25-hfb-5to6",
        "--rf-environment", "controlled-indoor-ota",
        "--bandwidth", "high",
        "--rx-split", "6",
        "--tx-split", "7.2x",
        "--mod", "QPSK",
        "--n-re", "145",
        "--code-rate", "490/1024",
        "--packets", "5",
        "--warmup-packets", "1",
        "--initial-rx-settle-us", "10000",
        "--expected-rx-bytes", "2904",
        "--tx-data-root", str(repo_root / "matlab" / "TX_data"),
        "--result-root", str(result_root),
    ]


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: test.py EXPERIMENT_RUNNER")
    runner = Path(sys.argv[1]).resolve()

    with tempfile.TemporaryDirectory(prefix="helix_5p25_bw_high_test_") as temp:
        root = Path(temp)
        dry_command = command(runner, root / "dry") + ["--dry-run"]
        run(dry_command, True, "hardware connection skipped")

        manifests = list((root / "dry").glob("*/manifest.json"))
        if len(manifests) != 1:
            raise AssertionError(f"expected one manifest, got {manifests}")
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["dry_run"] is True
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["center_frequency_mhz"] == 5250
        assert manifest["rf"]["xm655_path"] == "HFB-5TO6"
        assert manifest["rf"]["nominal_grid_bandwidth_mhz"] == 417.6
        assert manifest["rf"]["nominal_lower_edge_mhz"] == 5041.2
        assert manifest["rf"]["nominal_upper_edge_mhz"] == 5458.8
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_HIGH"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 2904
        assert manifest["waveforms"]["waveform_profile_id"] == ""
        assert manifest["waveforms"]["tx_waveform"].endswith(
            "matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
        )

        # A real preflight has hardware access.  It must retain both physical
        # HFB gates even though the high-mode catalog selector is accepted.
        run(
            command(runner, root / "missing_hfb") + [
                "--preflight-only", "--rf-path-confirmed"
            ],
            False,
            "requires both --rf-path-confirmed and --hfb-5to6-path-confirmed",
        )

        run(
            dry_command + ["--waveform-profile", "not-applicable.json"],
            False,
            "--waveform-profile is reserved for exact BW_MODE_LOW mappings",
        )

    print(
        "experiment_runner 5.25 GHz BW_MODE_HIGH profile tests PASS "
        "(host-only; no RFSoC connection; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
