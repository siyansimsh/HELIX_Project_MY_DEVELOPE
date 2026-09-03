#!/usr/bin/env python3
"""Host-only tests for the exact-4900 B1 v1 contract gate.

Every dynamic invocation retains --dry-run.  No test invokes the historical
live-capable experiment_runner or supplies a board address.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


PROTOCOL = "helix-exact4900-b1-1plus5-v1"
PROFILE_ID = "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1"
POLICY_ID = "exact4900_bw_low_rx7_2x_b1_thresholds_approved_v1"
ATTENUATOR_ID = "lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested"
BOOT_SHA256 = "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def member(document_path: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = document_path.parent / path
    return path.resolve()


def run(command: list[str], success: bool, expected: str) -> str:
    assert "--dry-run" in command, "all gate tests must remain Host-only"
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if (completed.returncode == 0) != success:
        raise AssertionError(
            f"unexpected exit {completed.returncode}: {' '.join(command)}\n"
            f"{completed.stdout}"
        )
    if expected not in completed.stdout:
        raise AssertionError(
            f"missing expected text {expected!r}: {' '.join(command)}\n"
            f"{completed.stdout}"
        )
    return completed.stdout


def replace_option(command: list[str], option: str, replacement: str) -> list[str]:
    changed = command.copy()
    changed[changed.index(option) + 1] = replacement
    return changed


def remove_flag(command: list[str], flag: str) -> list[str]:
    changed = command.copy()
    changed.remove(flag)
    return changed


def set_nested(document: dict, dotted_key: str, replacement: object) -> None:
    node = document
    parts = dotted_key.split(".")
    for part in parts[:-1]:
        node = node[part]
    node[parts[-1]] = replacement


def artifact_args(name: str, path: Path, hash_option: str | None = None) -> list[str]:
    return [
        f"--{name}",
        str(path),
        hash_option or f"--{name}-sha256",
        sha256(path),
    ]


def base_command(
    runner: Path,
    profile_path: Path,
    policy_path: Path,
    root: Path,
    receipt: Path,
) -> list[str]:
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    ssb = member(profile_path, profile["artifacts"]["ssb"]["path"])
    tx = member(profile_path, profile["artifacts"]["tx"]["path"])
    mat_reference = member(
        profile_path, profile["artifacts"]["mat_reference"]["path"]
    )
    post_decoder = member(
        profile_path, profile["host_receiver"]["analyzer"]["path"]
    )
    metrics_analyzer = member(
        profile_path,
        profile["b1_acceptance"]["metrics_analyzer"]["path"],
    )
    acceptance_analyzer = member(
        profile_path,
        profile["b1_acceptance"]["acceptance_analyzer"]["path"],
    )
    ptrs_reference = member(
        profile_path, profile["b1_acceptance"]["ptrs_reference"]["path"]
    )
    profile_validation_report = member(
        profile_path, profile["validation"]["report"]["path"]
    )
    a2_tx_off_receipt = member(
        profile_path, profile["a2_tx_off_provenance"]["receipt"]["path"]
    )
    a2_tx_off_manifest = member(
        profile_path, profile["a2_tx_off_provenance"]["manifest"]["path"]
    )
    decoder_self_test = (
        root
        / "results/host_validation_20260722"
        / "20260722_214542_807_split7_2x_analyzer_selftest"
        / "self_test_summary.json"
    )
    command = [
        str(runner),
        "--dry-run",
        "--require-all-packets",
        "--protocol",
        PROTOCOL,
        "--rf-profile",
        "4p9-hfb-4to5",
        "--center-frequency-mhz",
        "4900",
        "--bandwidth",
        "BW_MODE_LOW",
        "--modulation",
        "QPSK",
        "--n-re",
        "145",
        "--code-rate-x1024",
        "490",
        "--tx-split",
        "SPLIT7_2x",
        "--rx-split",
        "SPLIT7_2x",
        "--rf-environment",
        "conducted",
        "--attenuation-db",
        "20",
        "--attenuator-id",
        ATTENUATOR_ID,
        "--warmup-packets",
        "1",
        "--measured-packets",
        "5",
        "--expected-rx-bytes",
        "97440",
        "--expected-udp-datagrams",
        "12",
        "--udp-mss",
        "8192",
        "--rfdc-program-passes",
        "1",
        "--rfdc-settle-ms",
        "100",
        "--rx-visible-startup-packets",
        "0",
        "--rearm-before-startup-acquisition",
        "0",
        "--rearm-rx-per-packet",
        "0",
        "--rearm-before-first-packet",
        "0",
        "--reinit-platform-per-packet",
        "0",
        "--reconfigure-radio-per-packet",
        "0",
        "--reconfigure-digital-per-packet",
        "0",
        "--direct-loopback-order",
        "0",
        "--source-faithful-2p4-order",
        "0",
        "--arm-rx-before-tx",
        "0",
        "--metadata-ce",
        "0",
        "--metadata-energy",
        "0",
        "--metadata-cfo",
        "0",
        "--metadata-pre-ce-grid",
        "0",
        "--verify-rfdc-readback",
        "1",
    ]
    command += artifact_args("boot-image", root / "sdimage/BOOT_directrf_with_pmufw.bin")
    command += artifact_args("waveform-profile", profile_path)
    command += artifact_args("ssb", ssb)
    command += artifact_args("tx", tx)
    command += artifact_args("mat-reference", mat_reference)
    command += artifact_args("post-decoder", post_decoder)
    command += artifact_args("metrics-analyzer", metrics_analyzer)
    command += artifact_args("acceptance-analyzer", acceptance_analyzer)
    command += artifact_args("ptrs-reference", ptrs_reference)
    command += artifact_args("decoder-self-test", decoder_self_test)
    command += artifact_args("waveform-catalog", root / "experiments/waveform_catalog.json")
    command += artifact_args(
        "threshold-policy", policy_path, "--b1-threshold-policy-sha256"
    )
    command += artifact_args(
        "profile-validation-report", profile_validation_report
    )
    command += artifact_args("a2-tx-off-receipt", a2_tx_off_receipt)
    command += artifact_args("a2-tx-off-manifest", a2_tx_off_manifest)
    command += [
        "--runner-sha256",
        sha256(runner),
        "--receipt",
        str(receipt),
    ]
    return command


def assert_source_is_host_only(root: Path) -> None:
    source = (root / "experiments/b1_exact4900_host_runner_v1.cpp").read_text(
        encoding="utf-8"
    )
    cmake = (root / "CMakeLists.txt").read_text(encoding="utf-8")
    forbidden = (
        "#include <arpa/inet.h>",
        "#include <sys/socket.h>",
        '#include "../include/helix.h"',
        "helix::helix",
        "socket(",
        "connect(",
        "sendto(",
        "transmit(",
        "192.168.5.128",
    )
    for token in forbidden:
        assert token not in source, f"Host gate source contains forbidden {token!r}"
    target_block = cmake.split("add_executable(b1_exact4900_host_runner_v1", 1)[1]
    target_block = target_block.split("if(BUILD_TESTING)", 1)[0]
    assert "target_link_libraries(b1_exact4900_host_runner_v1" not in target_block
    assert "--dry-run is mandatory" in source
    assert '\\"live_authorization\\\": false' in source
    assert '\\"live_execution_possible\\\": false' in source


def main() -> int:
    if len(sys.argv) != 5:
        raise SystemExit(
            "usage: test.py HOST_RUNNER PROFILE POLICY REPOSITORY_ROOT"
        )
    runner = Path(sys.argv[1]).resolve()
    profile_path = Path(sys.argv[2]).resolve()
    policy_path = Path(sys.argv[3]).resolve()
    root = Path(sys.argv[4]).resolve()
    assert_source_is_host_only(root)

    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    assert profile["profile_id"] == PROFILE_ID
    assert profile["safety"]["live_rf_authorized"] is False
    assert profile["host_gate_status"] == "PASS_HOST_ONLY_B1_READY"
    assert policy["policy_id"] == POLICY_ID
    assert policy["approval_status"] == "PREDECLARED_APPROVED"
    assert policy["live_tx_authorization"] is False

    with tempfile.TemporaryDirectory(prefix="helix_b1_host_gate_v1_") as raw:
        temporary = Path(raw)
        receipt = temporary / "host_gate_receipt.json"
        command = base_command(
            runner, profile_path, policy_path, root, receipt
        )
        run(command, True, "B1_HOST_GATE_PASS")
        document = json.loads(receipt.read_text(encoding="utf-8"))
        assert document["receipt_kind"] == "HELIX_B1_EXACT4900_HOST_GATE_V1"
        assert document["status"] == "PASS_HOST_ONLY_B1_READY"
        assert document["protocol_id"] == PROTOCOL
        for key in (
            "network_access",
            "hardware_access",
            "rf_transmission",
            "live_authorization",
            "live_execution_possible",
        ):
            assert document[key] is False
        assert document["host_only"] is True
        assert document["dry_run"] is True
        assert document["hardware_dispatch_capability"] is False
        assert document["policy_verified_before_hardware"] is True
        assert document["bindings"]["profile_id"] == PROFILE_ID
        assert document["bindings"]["profile_sha256"] == sha256(profile_path)
        assert document["bindings"]["policy_id"] == POLICY_ID
        assert document["bindings"]["policy_sha256"] == sha256(policy_path)
        assert document["bindings"]["host_gate_runner_sha256"] == sha256(runner)
        assert document["bindings"]["boot_sha256"] == BOOT_SHA256
        assert document["bindings"]["profile_validation_report_sha256"] == (
            profile["validation"]["report"]["sha256"]
        )
        assert document["bindings"]["a2_tx_off_receipt_sha256"] == (
            policy["profile"]["a2_tx_off_receipt_sha256"]
        )
        assert document["bindings"]["a2_tx_off_manifest_sha256"] == (
            policy["profile"]["a2_tx_off_manifest_sha256"]
        )
        assert document["attenuation"] == {
            "attenuation_db": 20,
            "attenuator_id": ATTENUATOR_ID,
            "owner_attested": True,
        }
        assert document["sequence"] == {
            "warmup_packets": 1,
            "measured_packets": 5,
            "max_live_process_attempts": 1,
            "require_all_packets": True,
        }
        assert document["next_gate"] == "SEPARATE_LIVE_APPROVAL_RECEIPT_REQUIRED"

        # Existing evidence is immutable: a second dry-run refuses overwrite.
        run(command, False, "refusing to overwrite existing receipt")

        mutations = {
            "--protocol": "wrong-protocol",
            "--center-frequency-mhz": "4899",
            "--bandwidth": "BW_MODE_HIGH",
            "--modulation": "16QAM",
            "--n-re": "144",
            "--code-rate-x1024": "489",
            "--tx-split": "SPLIT7_2",
            "--rx-split": "SPLIT7_2",
            "--rf-environment": "controlled-indoor-ota",
            "--attenuation-db": "19",
            "--attenuator-id": "some_other_attenuator",
            "--warmup-packets": "2",
            "--measured-packets": "6",
            "--expected-rx-bytes": "97439",
            "--expected-udp-datagrams": "11",
            "--udp-mss": "4096",
            "--rfdc-program-passes": "2",
            "--rfdc-settle-ms": "10",
            "--verify-rfdc-readback": "0",
            "--rx-visible-startup-packets": "1",
            "--rearm-before-startup-acquisition": "1",
            "--rearm-rx-per-packet": "1",
            "--rearm-before-first-packet": "1",
            "--reinit-platform-per-packet": "1",
            "--reconfigure-radio-per-packet": "1",
            "--reconfigure-digital-per-packet": "1",
            "--direct-loopback-order": "1",
            "--source-faithful-2p4-order": "1",
            "--arm-rx-before-tx": "1",
            "--metadata-ce": "1",
            "--metadata-energy": "1",
            "--metadata-cfo": "1",
            "--metadata-pre-ce-grid": "1",
        }
        for option, replacement in mutations.items():
            changed = replace_option(command, option, replacement)
            changed = replace_option(
                changed, "--receipt", str(temporary / f"reject_{option[2:]}.json")
            )
            run(changed, False, f"{option} must equal")

        without_require_all = remove_flag(command, "--require-all-packets")
        without_require_all = replace_option(
            without_require_all,
            "--receipt",
            str(temporary / "reject_require_all.json"),
        )
        run(without_require_all, False, "--require-all-packets is mandatory")

        for unsafe_option in ("--ip", "--live", "--execute-live", "--preflight-only"):
            unsafe = command + [unsafe_option]
            run(unsafe, False, "unsupported option")

        wrong_hash = replace_option(
            command, "--b1-threshold-policy-sha256", "0" * 64
        )
        wrong_hash = replace_option(
            wrong_hash, "--receipt", str(temporary / "reject_policy_hash.json")
        )
        run(wrong_hash, False, "--b1-threshold-policy-sha256 mismatch")

        proposed_policy_path = temporary / "proposed_policy.json"
        proposed_policy = json.loads(policy_path.read_text(encoding="utf-8"))
        proposed_policy["approval_status"] = "PROPOSED_AWAITING_APPROVAL"
        proposed_policy_path.write_text(
            json.dumps(proposed_policy, indent=2) + "\n", encoding="utf-8"
        )
        proposed = replace_option(
            command, "--threshold-policy", str(proposed_policy_path)
        )
        proposed = replace_option(
            proposed,
            "--b1-threshold-policy-sha256",
            sha256(proposed_policy_path),
        )
        proposed = replace_option(
            proposed, "--receipt", str(temporary / "reject_proposal.json")
        )
        run(proposed, False, "threshold policy mismatch at approval_status")

        policy_mutations: dict[str, object] = {
            "approval_scope": "LIVE_RF_APPROVED",
            "live_tx_authorization": True,
            "profile.waveform_profile_id": "wrong_profile",
            "profile.waveform_profile_sha256": "0" * 64,
            "profile.golden_boot_sha256": "0" * 64,
            "profile.metrics_analyzer_sha256": "0" * 64,
            "profile.acceptance_analyzer_sha256": "0" * 64,
            "profile.canonical_decoder_sha256": "0" * 64,
            "profile.ptrs_reference_sha256": "0" * 64,
            "profile.a2_tx_off_receipt_sha256": "0" * 64,
            "profile.a2_tx_off_manifest_sha256": "0" * 64,
            "profile.warmup_packets": 0,
            "profile.expected_packets": 6,
            "profile.max_live_process_attempts": 2,
            "profile.expected_grid_bytes": 97439,
            "profile.expected_udp_datagrams_per_grid": 11,
            "profile.attenuation_db": 19,
            "profile.attenuator_id": "different_attenuator",
            "profile.rfdc_program_passes": 2,
            "profile.rfdc_settle_ms": 10,
            "thresholds.min_dmrs_equalized_normalized_correlation_per_symbol": 0.94,
            "thresholds.max_qpsk_evm_rms_percent": 31.0,
            "thresholds.max_qpsk_evm_per_symbol_rms_percent": 41.0,
            "thresholds.min_raw_tail_mean_power_ratio": 0.84,
            "thresholds.min_raw_tail_per_symbol_power_ratio": 0.74,
            "thresholds.max_exact_saturation_count": 1,
            "selection_protocol.protocol_id": "wrong-protocol",
            "selection_protocol.required_before_any_future_live_capture": False,
            "selection_protocol.required_host_gate_receipt_kind": "wrong-kind",
            "selection_protocol.required_future_live_approval_receipt_kind": "wrong-kind",
            "selection_protocol.required_future_live_approval_status": "wrong-status",
        }
        for index, (key, replacement) in enumerate(policy_mutations.items()):
            mutated_path = temporary / f"mutated_policy_{index:02d}.json"
            mutated = json.loads(policy_path.read_text(encoding="utf-8"))
            set_nested(mutated, key, replacement)
            mutated_path.write_text(
                json.dumps(mutated, indent=2) + "\n", encoding="utf-8"
            )
            changed = replace_option(
                command, "--threshold-policy", str(mutated_path)
            )
            changed = replace_option(
                changed, "--b1-threshold-policy-sha256", sha256(mutated_path)
            )
            changed = replace_option(
                changed,
                "--receipt",
                str(temporary / f"reject_policy_content_{index:02d}.json"),
            )
            run(changed, False, f"threshold policy mismatch at {key}")

        old_profile_path = (
            root
            / "experiments/waveform_profiles"
            / "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x.json"
        )
        old_profile = replace_option(
            command, "--waveform-profile", str(old_profile_path)
        )
        old_profile = replace_option(
            old_profile, "--waveform-profile-sha256", sha256(old_profile_path)
        )
        old_profile = replace_option(
            old_profile, "--receipt", str(temporary / "reject_a1_profile.json")
        )
        run(old_profile, False, "waveform profile mismatch at profile_id")

    print(
        "b1_exact4900_host_runner_v1 tests PASS: Host-only success, immutable "
        "receipt, exact contract, policy/profile/provenance fail-closed checks"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
