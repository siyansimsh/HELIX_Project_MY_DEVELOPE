#!/usr/bin/env python3
"""Fail-closed host-only tests for the exact 5.25 GHz BW_MODE_LOW profile."""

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


def run(command: list[str], expected_success: bool, expected_text: str = "") -> str:
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if (completed.returncode == 0) != expected_success:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}"
        )
    if expected_text and expected_text not in completed.stdout:
        raise AssertionError(
            f"missing expected text {expected_text!r}\n{completed.stdout}"
        )
    return completed.stdout


def base_command(runner: Path, result_root: Path) -> list[str]:
    return [
        str(runner),
        "--dry-run",
        "--mode",
        "loopback",
        "--name",
        "5p25_bw_low_qpsk490_rx6_host_test",
        "--rf-profile",
        "5p25-hfb-5to6",
        "--rf-environment",
        "controlled-indoor-ota",
        "--bandwidth",
        "low",
        "--rx-split",
        "6",
        "--tx-split",
        "7.2x",
        "--mod",
        "QPSK",
        "--n-re",
        "145",
        "--code-rate",
        "490/1024",
        "--packets",
        "5",
        "--expected-rx-bytes",
        "2904",
        "--result-root",
        str(result_root),
    ]


def replace_value(command: list[str], old: str, new: str) -> list[str]:
    replaced = command.copy()
    replaced[replaced.index(old)] = new
    return replaced


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: test.py EXPERIMENT_RUNNER 5P25_RX6_PROFILE_JSON"
        )
    runner = Path(sys.argv[1]).resolve()
    profile = Path(sys.argv[2]).resolve()

    with tempfile.TemporaryDirectory(
        prefix="helix_5p25_bw_low_test_"
    ) as temporary:
        temporary_root = Path(temporary)
        command = base_command(runner, temporary_root / "success")
        profile_args = [
            "--waveform-profile",
            str(profile),
            "--waveform-profile-sha256",
            sha256(profile),
        ]
        run(
            command + profile_args,
            True,
            "hardware connection skipped",
        )

        manifests = list((temporary_root / "success").glob("*/manifest.json"))
        if len(manifests) != 1:
            raise AssertionError(
                f"expected one success manifest, got {manifests}"
            )
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["schema_version"] >= 7
        assert manifest["dry_run"] is True
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 2904
        assert manifest["rf"]["profile"] == "5p25-hfb-5to6"
        assert manifest["rf"]["center_frequency_mhz"] == 5250
        assert manifest["rf"]["nyquist_api_value"] == 1
        assert manifest["rf"]["nyquist_parity"] == "odd"
        assert manifest["rf"]["xm655_path"] == "HFB-5TO6"
        assert manifest["rf"]["nominal_grid_bandwidth_mhz"] == 52.2
        assert manifest["rf"]["nominal_lower_edge_mhz"] == 5223.9
        assert manifest["rf"]["nominal_upper_edge_mhz"] == 5276.1
        assert manifest["rf"]["rf_path_confirmed"] is False
        assert manifest["rf"]["hfb_5to6_path_confirmed"] is False
        converters = manifest["rf"]["converter_config"]
        assert converters[0]["freq_mhz"] == 5250
        assert abs(converters[0]["effective_nco_mhz"] - 1317.84) < 1e-6
        assert converters[1]["freq_mhz"] == -5250
        assert abs(converters[1]["effective_nco_mhz"] + 1317.84) < 1e-6
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["waveforms"]["waveform_profile_id"] == (
            "5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6"
        )
        assert manifest["waveforms"]["waveform_profile_validation_status"] == (
            "PASS_HOST_ONLY"
        )
        assert manifest["control"]["provenance"]["verified_before_hardware"] is True

        run(
            base_command(runner, temporary_root / "missing_profile"),
            False,
            "BW_MODE_LOW loopback requires --waveform-profile",
        )
        run(
            replace_value(
                base_command(runner, temporary_root / "wrong_rx"),
                "6",
                "7.2x",
            )
            + profile_args,
            False,
            "requires RX split SPLIT6",
        )
        run(
            replace_value(
                base_command(runner, temporary_root / "wrong_bytes"),
                "2904",
                "2905",
            )
            + profile_args,
            False,
            "requires --expected-rx-bytes 2904",
        )
        run(
            command
            + [
                "--waveform-profile",
                str(profile),
                "--waveform-profile-sha256",
                "0" * 64,
            ],
            False,
            "Waveform profile SHA-256 mismatch",
        )

        preflight_without_hfb_gate = [
            value for value in command if value != "--dry-run"
        ]
        preflight_without_hfb_gate += [
            "--preflight-only",
            "--rf-path-confirmed",
        ]
        run(
            preflight_without_hfb_gate,
            False,
            "requires both --rf-path-confirmed and "
            "--hfb-5to6-path-confirmed",
        )

        preflight_without_generic_gate = [
            value for value in command if value != "--dry-run"
        ]
        preflight_without_generic_gate += [
            "--preflight-only",
            "--hfb-5to6-path-confirmed",
        ]
        run(
            preflight_without_generic_gate,
            False,
            "requires both --rf-path-confirmed and "
            "--hfb-5to6-path-confirmed",
        )

        mutated = json.loads(profile.read_text(encoding="utf-8"))
        mutated["description"] = "mutated host-only test profile"
        mutated_path = temporary_root / "mutated_profile.json"
        mutated_path.write_text(
            json.dumps(mutated, indent=2) + "\n",
            encoding="utf-8",
        )
        run(
            command + ["--waveform-profile", str(mutated_path)],
            False,
            "allow-listed profile file SHA-256 mismatch",
        )

    print(
        "experiment_runner exact 5.25 GHz BW_MODE_LOW RX6 profile tests PASS "
        "(host-only; no RFSoC connection; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
