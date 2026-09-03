#!/usr/bin/env python3
"""Fail-closed host-only tests for the exact 4900 MHz BW_MODE_LOW profile."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PROFILE_ID = "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6"
RF_PROFILE = "4p9-hfb-4to5"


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
        "exact_4900_bw_low_rx6_host_test",
        "--rf-profile",
        RF_PROFILE,
        "--rf-environment",
        "conducted",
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
        "1",
        "--expected-rx-bytes",
        "2904",
        "--result-root",
        str(result_root),
    ]


def replace_option(command: list[str], option: str, value: str) -> list[str]:
    replaced = command.copy()
    index = replaced.index(option)
    replaced[index + 1] = value
    return replaced


def remove_flag(command: list[str], flag: str) -> list[str]:
    removed = command.copy()
    removed.remove(flag)
    return removed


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
        destination
        / "experiments"
        / "waveform_profiles"
        / profile.name
    )
    staged_profile.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(profile, staged_profile)
    members = [document["validation"]["report"]]
    members.extend(document["artifacts"].values())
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
            "usage: test.py EXPERIMENT_RUNNER 4P9_PROFILE_JSON "
            "HISTORICAL_4P95_PROFILE_JSON"
        )
    runner = Path(sys.argv[1]).resolve()
    profile = Path(sys.argv[2]).resolve()
    historical_4p95_profile = Path(sys.argv[3]).resolve()
    profile_document = json.loads(profile.read_text(encoding="utf-8"))
    expected_profile_hash = sha256(profile)
    expected_report_hash = profile_document["validation"]["report"]["sha256"]
    assert profile_document["hardware_validation_status"] == "NOT_RUN"
    assert profile_document["parameter_campaign_status"] == (
        "HOST_ONLY_NOT_HARDWARE_AUTHORIZED"
    )
    assert profile_document["rf"]["physical_port_mapping_status"] == (
        "UNRESOLVED"
    )
    assert profile_document["safety"]["live_rf_authorized"] is False

    with tempfile.TemporaryDirectory(
        prefix="helix_exact_4900_host_test_"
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
        assert "_rf4900_" in manifests[0].parent.name
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        assert manifest["schema_version"] >= 9
        assert manifest["dry_run"] is True
        assert manifest["preflight_only"] is False
        assert manifest["execution"]["argv"] == full_command
        assert manifest["execution"]["shell_escaped_command"]
        command_file = Path(manifest["execution"]["command_file"])
        if not command_file.is_absolute():
            command_file = Path.cwd() / command_file
        assert command_file.is_file()
        assert (
            manifest["execution"]["shell_escaped_command"]
            in command_file.read_text(encoding="utf-8")
        )
        assert manifest["files"]["executed_command"] == (
            manifest["execution"]["command_file"]
        )

        assert manifest["capture"]["transmitted_waveforms"] == 0
        assert manifest["capture"]["received_packets"] == 0
        assert manifest["capture"]["expected_rx_bytes_per_packet"] == 2904
        assert manifest["metadata_flags"] == {
            "channel_estimation": False,
            "energy": False,
            "cfo": False,
            "pre_ce_grid": False,
        }

        rf = manifest["rf"]
        assert rf["profile"] == RF_PROFILE
        assert rf["center_frequency_mhz"] == 4900
        assert rf["nyquist_api_value"] == 1
        assert rf["nyquist_parity"] == "odd"
        assert rf["xm655_path"] == "HFB-4TO5"
        assert rf["xm655_nominal_band"] == "4-5 GHz"
        assert rf["environment"] == "conducted"
        assert rf["nominal_grid_bandwidth_mhz"] == 52.2
        assert rf["nominal_lower_edge_mhz"] == 4873.9
        assert rf["nominal_upper_edge_mhz"] == 4926.1
        assert rf["rf_path_confirmed"] is False
        converters = rf["converter_config"]
        assert converters[0]["freq_mhz"] == 4900
        assert abs(converters[0]["effective_nco_mhz"] - 967.84) < 1e-6
        assert converters[1]["freq_mhz"] == -4900
        assert abs(converters[1]["effective_nco_mhz"] + 967.84) < 1e-6
        readback = rf["raw_register_readback"]
        assert readback["performed"] is False
        assert readback["expected_dac_nco_word"] == "0x3F02AAAAAAAA"
        assert readback["expected_adc_nco_word"] == "0xC0FD55555556"

        assert manifest["phy"]["bandwidth_mode"] == "BW_MODE_LOW"
        assert manifest["phy"]["modulation"] == "QPSK"
        assert manifest["phy"]["n_re"] == 145
        assert manifest["phy"]["code_rate"] == "490/1024"
        assert manifest["phy"]["tx_split"] == "SPLIT7_2x"
        assert manifest["phy"]["rx_split"] == "SPLIT6"
        assert manifest["waveforms"]["waveform_profile_id"] == PROFILE_ID
        assert manifest["waveforms"]["waveform_profile_validation_status"] == (
            "PASS_HOST_ONLY"
        )
        provenance = manifest["control"]["provenance"]
        assert provenance["waveform_profile_sha256"] == expected_profile_hash
        assert provenance["actual_waveform_profile_sha256"] == (
            expected_profile_hash
        )
        assert provenance["waveform_profile_validation_report_sha256"] == (
            expected_report_hash
        )
        assert provenance["actual_ssb_sha256"] == (
            profile_document["artifacts"]["ssb"]["sha256"]
        )
        assert provenance["actual_tx_sha256"] == (
            profile_document["artifacts"]["tx"]["sha256"]
        )
        assert provenance["actual_mat_reference_sha256"] == (
            profile_document["artifacts"]["mat_reference"]["sha256"]
        )
        assert provenance["verified_before_hardware"] is True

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

        preflight = remove_flag(
            base_command(runner, temporary_root / "preflight"), "--dry-run"
        ) + ["--preflight-only"]
        run(
            preflight + ["--network-interface", "invalid/interface"] + exact_profile_args,
            False,
            "Invalid --network-interface value",
        )
        run(
            command + ["--preflight-only"] + exact_profile_args,
            False,
            "--dry-run and --preflight-only are mutually exclusive",
        )
        live_attempt = remove_flag(
            base_command(runner, temporary_root / "live_attempt"), "--dry-run"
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
        mutated["description"] = "mutated exact-4900 host test profile"
        mutated_path = temporary_root / "mutated_profile.json"
        mutated_path.write_text(
            json.dumps(mutated, indent=2) + "\n", encoding="utf-8"
        )
        run(
            command
            + [
                "--waveform-profile",
                str(mutated_path),
                "--waveform-profile-sha256",
                sha256(mutated_path),
            ],
            False,
            "allow-listed profile file SHA-256 mismatch",
        )

        staged_report_profile = stage_profile_tree(
            profile, temporary_root / "mutated_report_tree"
        )
        staged_report_document = json.loads(
            staged_report_profile.read_text(encoding="utf-8")
        )
        staged_report = (
            staged_report_profile.parent
            / staged_report_document["validation"]["report"]["path"]
        ).resolve()
        staged_report_payload = json.loads(
            staged_report.read_text(encoding="utf-8")
        )
        staged_report_payload["center_frequency_mhz"] = 4900.001
        staged_report.write_text(
            json.dumps(staged_report_payload, indent=2) + "\n",
            encoding="utf-8",
        )
        run(
            command + profile_args(staged_report_profile),
            False,
            "host validation report SHA-256 mismatch",
        )

        staged_artifact_profile = stage_profile_tree(
            profile, temporary_root / "mutated_artifact_tree"
        )
        staged_artifact_document = json.loads(
            staged_artifact_profile.read_text(encoding="utf-8")
        )
        staged_mat = (
            staged_artifact_profile.parent
            / staged_artifact_document["artifacts"]["mat_reference"]["path"]
        ).resolve()
        staged_mat_bytes = bytearray(staged_mat.read_bytes())
        staged_mat_bytes[-1] ^= 0x01
        staged_mat.write_bytes(staged_mat_bytes)
        run(
            command + profile_args(staged_artifact_profile),
            False,
            "MATLAB reference SHA-256 does not match waveform profile",
        )

        run(
            command + profile_args(historical_4p95_profile),
            False,
            "Waveform profile mismatch at rf.profile",
        )
        historical_rf_command = replace_option(
            base_command(runner, temporary_root / "reverse_cross_mismatch"),
            "--rf-profile",
            "4p95-hfb-4to5",
        )
        run(
            historical_rf_command + exact_profile_args,
            False,
            "Waveform profile mismatch at rf.profile",
        )

        negative_cases = (
            ("--rx-split", "8", "requires RX split SPLIT6"),
            (
                "--expected-rx-bytes",
                "2905",
                "requires --expected-rx-bytes 2904",
            ),
            ("--tx-split", "7.2", "Waveform profile mismatch at phy.tx_split"),
            ("--mod", "16QAM", "Waveform profile mismatch at phy.modulation"),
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
            run(
                replace_option(
                    base_command(
                        runner,
                        temporary_root / f"wrong_{option.removeprefix('--')}",
                    ),
                    option,
                    value,
                )
                + exact_profile_args,
                False,
                expected_text,
            )

        bw_high = replace_option(
            base_command(runner, temporary_root / "bw_high_crosses_path"),
            "--bandwidth",
            "high",
        )
        run(
            bw_high,
            False,
            "exceeds the HFB-4TO5 path range 4000-5000 MHz",
        )

    print(
        "experiment_runner exact 4900 MHz BW_MODE_LOW RX6 profile tests PASS "
        "(host-only; hardware and live TX fail closed)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
