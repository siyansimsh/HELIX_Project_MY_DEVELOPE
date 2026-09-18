#!/usr/bin/env python3
"""Fail-closed host-only tests for exact-4900 BW_LOW RX7.2x."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PROFILE_ID = "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x"
RF_PROFILE = "4p9-hfb-4to5"
EXPECTED_GRID_BYTES = 97_440
ANALYZER_SHA256 = (
    "69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d"
)
B1_THRESHOLD_POLICY_SHA256 = "ABCDEF0123456789" * 4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str], expected_success: bool, expected_text: str) -> str:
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
    if expected_text not in completed.stdout:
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
        "exact_4900_bw_low_rx7_2x_host_test",
        "--rf-profile",
        RF_PROFILE,
        "--rf-environment",
        "conducted",
        "--bandwidth",
        "low",
        "--rx-split",
        "7.2x",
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
        str(EXPECTED_GRID_BYTES),
        "--b1-threshold-policy-sha256",
        B1_THRESHOLD_POLICY_SHA256,
        "--result-root",
        str(result_root),
    ]


def replace_option(command: list[str], option: str, value: str) -> list[str]:
    changed = command.copy()
    changed[changed.index(option) + 1] = value
    return changed


def remove_flag(command: list[str], flag: str) -> list[str]:
    changed = command.copy()
    changed.remove(flag)
    return changed


def profile_args(profile: Path) -> list[str]:
    return [
        "--waveform-profile",
        str(profile),
        "--waveform-profile-sha256",
        sha256(profile),
    ]


def stage_profile_tree(profile: Path, destination: Path) -> Path:
    document = json.loads(profile.read_text(encoding="utf-8"))
    staged_profile = (
        destination / "experiments" / "waveform_profiles" / profile.name
    )
    staged_profile.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(profile, staged_profile)
    members = [document["validation"]["report"]]
    members.extend(document["artifacts"].values())
    members.append(document["host_receiver"]["analyzer"])
    for member in members:
        relative_member = Path(member["path"])
        source = (profile.parent / relative_member).resolve()
        target = (staged_profile.parent / relative_member).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return staged_profile


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: test.py EXPERIMENT_RUNNER RX7_PROFILE_JSON "
            "RX6_PROFILE_JSON"
        )
    runner = Path(sys.argv[1]).resolve()
    profile = Path(sys.argv[2]).resolve()
    rx6_profile = Path(sys.argv[3]).resolve()
    document = json.loads(profile.read_text(encoding="utf-8"))

    assert document["profile_id"] == PROFILE_ID
    assert document["hardware_validation_status"] == "NOT_RUN"
    assert document["parameter_campaign_status"] == (
        "HOST_ONLY_NOT_HARDWARE_AUTHORIZED"
    )
    assert document["rf"]["physical_port_mapping_status"] == "UNRESOLVED"
    assert document["safety"]["live_rf_authorized"] is False
    assert document["phy"]["rx_split"] == "SPLIT7_2x"
    assert document["phy"]["expected_rx_bytes"] == EXPECTED_GRID_BYTES
    assert document["host_receiver"]["analyzer"]["sha256"] == (
        ANALYZER_SHA256
    )
    assert document["rx_grid_contract"] == {
        "active_subcarriers": 1740,
        "symbols_per_slot": 14,
        "complex_components": 2,
        "bytes_per_component": 2,
        "expected_bytes": EXPECTED_GRID_BYTES,
        "udp_payload_bytes": 8192,
        "expected_udp_datagrams": 12,
        "full_udp_datagrams": 11,
        "last_udp_datagram_bytes": 7328,
    }

    with tempfile.TemporaryDirectory(
        prefix="helix_exact_4900_rx7_2x_host_test_"
    ) as temporary:
        temporary_root = Path(temporary)
        success_root = temporary_root / "success"
        command = base_command(runner, success_root)
        exact_profile_args = profile_args(profile)
        full_command = command + exact_profile_args
        run(full_command, True, "hardware connection skipped")

        manifests = list(success_root.glob("*/manifest.json"))
        if len(manifests) != 1:
            raise AssertionError(
                f"expected one success manifest, got {manifests}"
            )
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["dry_run"] is True
        assert manifest["preflight_only"] is False
        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["received_packets"] == 0
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == (
            EXPECTED_GRID_BYTES
        )
        assert manifest["rf"]["profile"] == RF_PROFILE
        assert manifest["rf"]["center_frequency_mhz"] == 4900
        assert manifest["rf"]["environment"] == "conducted"
        assert manifest["rf"]["rf_path_confirmed"] is False
        assert manifest["rf"]["raw_register_readback"]["performed"] is False
        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["rx_split"] == "SPLIT7_2x"
        assert manifest["waveforms"]["waveform_profile_id"] == PROFILE_ID
        assert manifest["waveforms"]["host_analyzer"]
        assert manifest["waveforms"]["host_analyzer_file_bytes"] == (
            document["host_receiver"]["analyzer"]["file_size_bytes"]
        )
        provenance = manifest["control"]["provenance"]
        assert provenance["b1_threshold_policy_sha256"] == (
            B1_THRESHOLD_POLICY_SHA256.lower()
        )
        assert provenance["actual_waveform_profile_sha256"] == sha256(profile)
        assert provenance["host_analyzer_sha256"] == ANALYZER_SHA256
        assert provenance["actual_mat_reference_sha256"] == (
            document["artifacts"]["mat_reference"]["sha256"]
        )
        assert provenance["verified_before_hardware"] is True

        run(
            [str(runner), "--help"],
            True,
            "--b1-threshold-policy-sha256 HEX",
        )
        run(
            replace_option(
                base_command(
                    runner, temporary_root / "malformed_threshold_hash"
                ),
                "--b1-threshold-policy-sha256",
                "not-a-sha256",
            )
            + exact_profile_args,
            False,
            "--b1-threshold-policy-sha256 must contain exactly 64 hexadecimal characters",
        )

        run(
            base_command(runner, temporary_root / "missing_profile"),
            False,
            "BW_MODE_LOW loopback requires --waveform-profile",
        )
        run(
            replace_option(
                base_command(runner, temporary_root / "wrong_environment"),
                "--rf-environment",
                "controlled-indoor-ota",
            )
            + exact_profile_args,
            False,
            "exact 4900 MHz profile is locked to --rf-environment conducted",
        )
        live_attempt = remove_flag(
            base_command(runner, temporary_root / "live_attempt"),
            "--dry-run",
        )
        run(
            live_attempt + exact_profile_args,
            False,
            "LIVE_RF_NOT_AUTHORIZED",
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

        mutated = json.loads(profile.read_text(encoding="utf-8"))
        mutated["rx_grid_contract"]["expected_udp_datagrams"] = 13
        mutated_profile = temporary_root / "mutated_profile.json"
        mutated_profile.write_text(
            json.dumps(mutated, indent=2) + "\n", encoding="utf-8"
        )
        run(
            command + profile_args(mutated_profile),
            False,
            "allow-listed profile file SHA-256 mismatch",
        )

        staged_profile = stage_profile_tree(
            profile, temporary_root / "tampered_analyzer_tree"
        )
        staged_document = json.loads(
            staged_profile.read_text(encoding="utf-8")
        )
        staged_analyzer = (
            staged_profile.parent
            / staged_document["host_receiver"]["analyzer"]["path"]
        ).resolve()
        staged_analyzer_bytes = bytearray(staged_analyzer.read_bytes())
        staged_analyzer_bytes[-2] ^= 0x01
        staged_analyzer.write_bytes(staged_analyzer_bytes)
        run(
            command + profile_args(staged_profile),
            False,
            "RX7.2x host analyzer SHA-256 does not match waveform profile",
        )

        staged_mat_profile = stage_profile_tree(
            profile, temporary_root / "tampered_mat_tree"
        )
        staged_mat_document = json.loads(
            staged_mat_profile.read_text(encoding="utf-8")
        )
        staged_mat = (
            staged_mat_profile.parent
            / staged_mat_document["artifacts"]["mat_reference"]["path"]
        ).resolve()
        staged_mat_bytes = bytearray(staged_mat.read_bytes())
        staged_mat_bytes[-1] ^= 0x01
        staged_mat.write_bytes(staged_mat_bytes)
        run(
            command + profile_args(staged_mat_profile),
            False,
            "MATLAB reference SHA-256 does not match waveform profile",
        )

        staged_report_profile = stage_profile_tree(
            profile, temporary_root / "tampered_report_tree"
        )
        staged_report_document = json.loads(
            staged_report_profile.read_text(encoding="utf-8")
        )
        staged_report = (
            staged_report_profile.parent
            / staged_report_document["validation"]["report"]["path"]
        ).resolve()
        staged_report_bytes = bytearray(staged_report.read_bytes())
        staged_report_bytes[-2] ^= 0x01
        staged_report.write_bytes(staged_report_bytes)
        run(
            command + profile_args(staged_report_profile),
            False,
            "host validation report SHA-256 mismatch",
        )

        run(
            command + profile_args(rx6_profile),
            False,
            "requires RX split SPLIT6",
        )

        negative_cases = (
            ("--rx-split", "6", "requires RX split SPLIT7_2x"),
            (
                "--expected-rx-bytes",
                "2904",
                "requires --expected-rx-bytes 97440",
            ),
            (
                "--tx-split",
                "7.2",
                "Waveform profile mismatch at phy.tx_split",
            ),
            (
                "--mod",
                "16QAM",
                "Waveform profile mismatch at phy.modulation",
            ),
            (
                "--n-re",
                "144",
                "Waveform profile mismatch at rf.nominal_lower_edge_mhz",
            ),
            (
                "--code-rate",
                "900/1024",
                "Waveform profile mismatch at phy.code_rate_x1024",
            ),
        )
        for option, value, expected_text in negative_cases:
            wrong_command = replace_option(
                base_command(
                    runner,
                    temporary_root / f"wrong_{option.removeprefix('--')}",
                ),
                option,
                value,
            )
            run(
                wrong_command + exact_profile_args,
                False,
                expected_text,
            )

        wrong_band = replace_option(
            base_command(runner, temporary_root / "wrong_band"),
            "--bandwidth",
            "high",
        )
        run(
            wrong_band + exact_profile_args,
            False,
            "--waveform-profile is reserved for exact BW_MODE_LOW mappings",
        )

    print(
        "experiment_runner exact 4900 MHz BW_MODE_LOW RX7.2x profile tests "
        "PASS (host-only; hardware and live TX fail closed)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
