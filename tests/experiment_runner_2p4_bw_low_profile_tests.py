#!/usr/bin/env python3
"""Fail-closed host-only tests for the exact 2.4 GHz BW-low discriminator."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str], success: bool, text: str) -> str:
    completed = subprocess.run(
        command, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, check=False)
    if (completed.returncode == 0) != success:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}")
    if text not in completed.stdout:
        raise AssertionError(f"missing {text!r}\n{completed.stdout}")
    return completed.stdout


def base_command(runner: Path, result_root: Path) -> list[str]:
    return [
        str(runner),
        "--dry-run",
        "--mode", "loopback",
        "--name", "2p4_bw_low_path_discriminator_host_test",
        "--rf-profile", "2p4-mfb",
        "--rf-environment", "controlled-indoor-ota",
        "--bandwidth", "low",
        "--rx-split", "6",
        "--tx-split", "7.2x",
        "--mod", "QPSK",
        "--n-re", "145",
        "--code-rate", "490/1024",
        "--packets", "5",
        "--expected-rx-bytes", "2904",
        "--result-root", str(result_root),
    ]


def replace_option(command: list[str], option: str, value: str) -> list[str]:
    changed = command.copy()
    changed[changed.index(option) + 1] = value
    return changed


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: test.py EXPERIMENT_RUNNER PROFILE_JSON")
    runner = Path(sys.argv[1]).resolve()
    profile = Path(sys.argv[2]).resolve()
    profile_args = [
        "--waveform-profile", str(profile),
        "--waveform-profile-sha256", sha256(profile),
    ]

    with tempfile.TemporaryDirectory(
        prefix="helix_2p4_bw_low_test_"
    ) as temporary:
        temporary_root = Path(temporary)
        command = base_command(runner, temporary_root / "success")
        run(command + profile_args, True, "hardware connection skipped")

        manifests = list((temporary_root / "success").glob("*/manifest.json"))
        assert len(manifests) == 1, manifests
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["dry_run"] is True
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["rf"]["profile"] == "2p4-mfb"
        assert manifest["rf"]["center_frequency_mhz"] == 2400
        assert manifest["rf"]["nyquist_api_value"] == 2
        assert manifest["rf"]["nyquist_parity"] == "even"
        assert manifest["rf"]["xm655_path"] == "MFB"
        assert manifest["rf"]["nominal_grid_bandwidth_mhz"] == 52.2
        assert manifest["rf"]["nominal_lower_edge_mhz"] == 2373.9
        assert manifest["rf"]["nominal_upper_edge_mhz"] == 2426.1
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["waveforms"]["waveform_profile_id"] == (
            "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6")
        assert manifest["waveforms"][
            "waveform_profile_validation_status"] == "PASS_HOST_ONLY"

        run(
            replace_option(command, "--bandwidth", "high") + profile_args,
            False,
            "--waveform-profile is reserved for exact BW_MODE_LOW mappings",
        )
        run(
            base_command(runner, temporary_root / "missing_profile"),
            False,
            "BW_MODE_LOW loopback requires --waveform-profile",
        )
        run(
            replace_option(command, "--rf-profile", "5p25-hfb-5to6")
            + profile_args,
            False,
            "Waveform profile mismatch at rf.profile",
        )
        run(
            replace_option(command, "--rx-split", "7.2x") + profile_args,
            False,
            "requires RX split SPLIT6",
        )
        run(
            command + [
                "--waveform-profile", str(profile),
                "--waveform-profile-sha256", "0" * 64,
            ],
            False,
            "Waveform profile SHA-256 mismatch",
        )

        mutated = json.loads(profile.read_text(encoding="utf-8"))
        mutated["description"] = "mutated host-only test profile"
        mutated_path = temporary_root / "mutated_profile.json"
        mutated_path.write_text(
            json.dumps(mutated, indent=2) + "\n", encoding="utf-8")
        run(
            command + ["--waveform-profile", str(mutated_path)],
            False,
            "allow-listed profile file SHA-256 mismatch",
        )

    print(
        "experiment_runner exact 2.4 GHz BW_MODE_LOW discriminator tests "
        "PASS (host-only; no RFSoC connection; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
