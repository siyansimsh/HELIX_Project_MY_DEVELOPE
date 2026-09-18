#!/usr/bin/env python3
"""Fail-closed host-only tests for the exact 4.95 GHz BW_MODE_LOW profiles."""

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


def base_command(
    runner: Path,
    result_root: Path,
    *,
    name: str,
    rx_split: str,
    expected_rx_bytes: int,
) -> list[str]:
    return [
        str(runner),
        "--dry-run",
        "--mode",
        "loopback",
        "--name",
        name,
        "--rf-profile",
        "4p95-hfb-4to5",
        "--rf-environment",
        "controlled-indoor-ota",
        "--bandwidth",
        "low",
        "--rx-split",
        rx_split,
        "--tx-split",
        "7.2x",
        "--mod",
        "QPSK",
        "--n-re",
        "145",
        "--code-rate",
        "490/1024",
        "--packets",
        "1",
        "--expected-rx-bytes",
        str(expected_rx_bytes),
        "--result-root",
        str(result_root),
    ]


def run_profile_success(
    command: list[str],
    profile: Path,
    *,
    expected_profile_id: str,
    expected_rx_split: str,
    expected_rx_bytes: int,
    expected_fragment_lengths: list[int],
) -> dict:
    run(
        command
        + [
            "--waveform-profile",
            str(profile),
            "--waveform-profile-sha256",
            sha256(profile),
        ],
        True,
        "hardware connection skipped",
    )
    result_root = Path(command[command.index("--result-root") + 1])
    manifests = list(result_root.glob("*/manifest.json"))
    if len(manifests) != 1:
        raise AssertionError(f"expected one success manifest, got {manifests}")
    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    assert manifest["schema_version"] >= 7
    assert manifest["dry_run"] is True
    execution = manifest["execution"]
    assert execution["working_directory"]
    assert execution["argv"] == command + [
        "--waveform-profile",
        str(profile),
        "--waveform-profile-sha256",
        sha256(profile),
    ]
    assert execution["shell_escaped_command"]
    command_file = Path(execution["command_file"])
    if not command_file.is_absolute():
        command_file = Path.cwd() / command_file
    assert command_file.is_file()
    command_text = command_file.read_text(encoding="utf-8")
    assert execution["shell_escaped_command"] in command_text
    assert manifest["files"]["executed_command"] == execution["command_file"]
    assert manifest["capture"]["transmitted_waveforms"] == 0
    assert manifest["capture"]["expected_rx_bytes_per_packet"] == expected_rx_bytes
    assert manifest["rf"]["profile"] == "4p95-hfb-4to5"
    assert manifest["rf"]["nominal_lower_edge_mhz"] == 4923.9
    assert manifest["rf"]["nominal_upper_edge_mhz"] == 4976.1
    assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
    assert manifest["phy"]["rx_split"] == expected_rx_split
    assert manifest["waveforms"]["waveform_profile_id"] == expected_profile_id
    assert manifest["waveforms"]["waveform_profile_validation_status"] == (
        "PASS_HOST_ONLY"
    )
    assert manifest["control"]["provenance"]["verified_before_hardware"] is True
    transport = manifest["streaming"]["transport_instrumentation"]
    assert transport["expected_datagram_count"] == len(expected_fragment_lengths)
    assert transport["expected_fragment_lengths"] == expected_fragment_lengths
    assert manifest["metadata_flags"] == {
        "channel_estimation": False,
        "energy": False,
        "cfo": False,
        "pre_ce_grid": False,
    }
    return manifest


def replace_value(command: list[str], old: str, new: str) -> list[str]:
    replaced = command.copy()
    index = replaced.index(old)
    replaced[index] = new
    return replaced


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: test.py EXPERIMENT_RUNNER RX6_PROFILE_JSON RX8_PROFILE_JSON"
        )
    runner = Path(sys.argv[1]).resolve()
    rx6_profile = Path(sys.argv[2]).resolve()
    rx8_profile = Path(sys.argv[3]).resolve()

    with tempfile.TemporaryDirectory(prefix="helix_bw_low_test_") as temporary:
        temporary_root = Path(temporary)
        rx6_command = base_command(
            runner,
            temporary_root / "rx6",
            name="bw_low_rx6_profile_test",
            rx_split="6",
            expected_rx_bytes=2904,
        )
        rx8_command = base_command(
            runner,
            temporary_root / "rx8",
            name="bw_low_rx8_diag_profile_test",
            rx_split="8",
            expected_rx_bytes=123792,
        )

        run_profile_success(
            rx6_command,
            rx6_profile,
            expected_profile_id="4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6",
            expected_rx_split="SPLIT6",
            expected_rx_bytes=2904,
            expected_fragment_lengths=[2904],
        )
        run_profile_success(
            rx8_command,
            rx8_profile,
            expected_profile_id="4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag",
            expected_rx_split="SPLIT8",
            expected_rx_bytes=123792,
            expected_fragment_lengths=[8192] * 15 + [912],
        )

        run(
            base_command(
                runner,
                temporary_root / "missing_profile",
                name="bw_low_missing_profile_test",
                rx_split="8",
                expected_rx_bytes=123792,
            ),
            False,
            "BW_MODE_LOW loopback requires --waveform-profile",
        )
        run(
            replace_value(rx8_command, "7.2x", "7.2")
            + ["--waveform-profile", str(rx8_profile)],
            False,
            "Waveform profile mismatch at phy.tx_split",
        )
        run(
            replace_value(rx8_command, "123792", "123791")
            + ["--waveform-profile", str(rx8_profile)],
            False,
            "requires --expected-rx-bytes 123792",
        )
        run(
            replace_value(rx8_command, "8", "7.2x")
            + ["--waveform-profile", str(rx8_profile)],
            False,
            "requires RX split SPLIT8",
        )
        run(
            rx8_command
            + [
                "--ce",
                "--waveform-profile",
                str(rx8_profile),
            ],
            False,
            "requires CE/energy/CFO metadata disabled",
        )
        run(
            rx6_command
            + [
                "--waveform-profile",
                str(rx6_profile),
                "--waveform-profile-sha256",
                "0" * 64,
            ],
            False,
            "Waveform profile SHA-256 mismatch",
        )

        unknown_profile = json.loads(rx8_profile.read_text(encoding="utf-8"))
        unknown_profile["profile_id"] = (
            "4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_not_allowlisted"
        )
        unknown_profile_path = temporary_root / "unknown_profile.json"
        unknown_profile_path.write_text(
            json.dumps(unknown_profile, indent=2) + "\n",
            encoding="utf-8",
        )
        run(
            rx8_command + ["--waveform-profile", str(unknown_profile_path)],
            False,
            "profile_id is not in the runner allow-list",
        )

        mutated_exact_profile = json.loads(
            rx8_profile.read_text(encoding="utf-8")
        )
        mutated_exact_profile["description"] = "mutated test profile"
        mutated_exact_profile_path = temporary_root / "mutated_exact_profile.json"
        mutated_exact_profile_path.write_text(
            json.dumps(mutated_exact_profile, indent=2) + "\n",
            encoding="utf-8",
        )
        run(
            rx8_command
            + ["--waveform-profile", str(mutated_exact_profile_path)],
            False,
            "allow-listed profile file SHA-256 mismatch",
        )

        run(
            replace_value(rx6_command, "low", "high"),
            False,
            "exceeds the HFB-4TO5 path range",
        )

    print(
        "experiment_runner exact BW_MODE_LOW RX6/RX8 profile tests PASS "
        "(host-only; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
