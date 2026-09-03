#!/usr/bin/env python3
"""Canonical trust-root tests for exact-4900 B1 Host gate v2.

Every dynamic invocation retains --dry-run and invokes only the standalone
Host validator.  No historical live-capable runner is called.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

import b1_exact4900_host_runner_v1_tests as v1


POLICY_SHA256 = "ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf"
PROFILE_SHA256 = "bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d"
SELF_TEST_SHA256 = "1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f"
CATALOG_SHA256 = "152f4b5b0643313b6ca7d6e25b387687b25a2472ad2cb2a4eb3a4a5195f323a2"
DECODER_SHA256 = "69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d"
V1_SOURCE_SHA256 = "81291b2ad2f8d37b474cadbb6d5b4ae485b80df160059b7f7828fabb86916c5e"
V1_BINARY_SHA256 = "594ca8e64fb6a9e668b2c2af5e6791a1c46cdf36a15b1dae9292f907a8fca1ba"
V1_RECEIPT_SHA256 = "7ed0c5d893ff444ebc6fba54a9e14d05ae56debf06e3179cf282a074f04f2db1"


def replace_artifact(
    command: list[str], path_option: str, new_path: Path, hash_option: str
) -> list[str]:
    changed = v1.replace_option(command, path_option, str(new_path))
    return v1.replace_option(changed, hash_option, v1.sha256(new_path))


def write_json(path: Path, document: dict) -> None:
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def assert_v2_source_is_host_only(root: Path) -> None:
    source = (root / "experiments/b1_exact4900_host_runner_v2.cpp").read_text(
        encoding="utf-8"
    )
    cmake = (root / "CMakeLists.txt").read_text(encoding="utf-8")
    for token in (
        "#include <arpa/inet.h>",
        "#include <sys/socket.h>",
        '#include "../include/helix.h"',
        "helix::helix",
        "socket(",
        "connect(",
        "sendto(",
        "transmit(",
        "192.168.5.128",
    ):
        assert token not in source, f"V2 Host gate contains forbidden {token!r}"
    for hard_pin in (
        POLICY_SHA256,
        PROFILE_SHA256,
        SELF_TEST_SHA256,
        CATALOG_SHA256,
        DECODER_SHA256,
        V1_SOURCE_SHA256,
    ):
        assert hard_pin in source, f"V2 source lacks hard pin {hard_pin}"
    target_block = cmake.split("add_executable(b1_exact4900_host_runner_v2", 1)[1]
    target_block = target_block.split("if(BUILD_TESTING)", 1)[0]
    assert "target_link_libraries(b1_exact4900_host_runner_v2" not in target_block


def assert_v1_preserved(root: Path) -> None:
    assert v1.sha256(
        root / "experiments/b1_exact4900_host_runner_v1.cpp"
    ) == V1_SOURCE_SHA256
    assert v1.sha256(
        root
        / "results/host_validation_20260903/b1_host_gate_implementation_v1"
        / "build/b1_exact4900_host_runner_v1"
    ) == V1_BINARY_SHA256
    assert v1.sha256(
        root
        / "results/host_validation_20260903/b1_host_gate_implementation_v1"
        / "evidence/B1_HOST_GATE_RECEIPT_v1.json"
    ) == V1_RECEIPT_SHA256


def main() -> int:
    if len(sys.argv) != 5:
        raise SystemExit("usage: test.py HOST_RUNNER_V2 PROFILE POLICY ROOT")
    runner = Path(sys.argv[1]).resolve()
    profile_path = Path(sys.argv[2]).resolve()
    policy_path = Path(sys.argv[3]).resolve()
    root = Path(sys.argv[4]).resolve()

    assert_v2_source_is_host_only(root)
    v1.assert_source_is_host_only(root)
    assert_v1_preserved(root)
    assert v1.sha256(profile_path) == PROFILE_SHA256
    assert v1.sha256(policy_path) == POLICY_SHA256
    canonical_self_test = (
        root
        / "results/host_validation_20260722"
        / "20260722_214542_807_split7_2x_analyzer_selftest"
        / "self_test_summary.json"
    )
    canonical_catalog = root / "experiments/waveform_catalog.json"
    assert v1.sha256(canonical_self_test) == SELF_TEST_SHA256
    assert v1.sha256(canonical_catalog) == CATALOG_SHA256

    with tempfile.TemporaryDirectory(prefix="helix_b1_host_gate_v2_") as raw:
        temporary = Path(raw)
        receipt = temporary / "host_gate_v2_receipt.json"
        command = v1.base_command(
            runner, profile_path, policy_path, root, receipt
        )
        v1.run(command, True, "B1_HOST_GATE_V2_PASS")
        document = json.loads(receipt.read_text(encoding="utf-8"))
        assert document["schema_version"] == 1
        assert document["implementation_version"] == 2
        assert document["receipt_kind"] == "HELIX_B1_EXACT4900_HOST_GATE_V1"
        assert document["status"] == "PASS_HOST_ONLY_B1_READY"
        assert document["host_only"] is True
        assert document["dry_run"] is True
        for key in (
            "network_access",
            "hardware_access",
            "rf_transmission",
            "live_authorization",
            "live_execution_possible",
            "hardware_dispatch_capability",
        ):
            assert document[key] is False
        assert document["policy_verified_before_hardware"] is True
        bindings = document["bindings"]
        assert bindings["profile_sha256"] == PROFILE_SHA256
        assert bindings["policy_sha256"] == POLICY_SHA256
        assert bindings["decoder_self_test_sha256"] == SELF_TEST_SHA256
        assert bindings["waveform_catalog_sha256"] == CATALOG_SHA256
        assert bindings["host_gate_runner_sha256"] == v1.sha256(runner)
        trust = document["trust_anchor"]
        assert trust["status"] == "CANONICAL_HARD_PINS_VERIFIED"
        assert trust["canonical_hashes_hard_pinned_in_binary"] is True
        assert trust["approved_policy_sha256"] == POLICY_SHA256
        assert trust["b1_profile_sha256"] == PROFILE_SHA256
        assert trust["decoder_self_test_sha256"] == SELF_TEST_SHA256
        assert trust["waveform_catalog_sha256"] == CATALOG_SHA256
        assert trust["canonical_decoder_sha256"] == DECODER_SHA256
        assert trust["frozen_v1_source_sha256"] == V1_SOURCE_SHA256
        assert trust["decoder_self_test_semantics_verified"] is True
        assert trust["decoder_self_test_fixture_packets_verified"] == 5
        assert trust["p02_packet_decode_evidence"] is False
        assert trust["catalog_semantics_verified"] is True
        assert trust["catalog_contains_direct_b1_profile"] is False
        assert trust["catalog_directly_binds_b1_exact_mat"] is False
        assert trust["historical_a1_self_test_hash_continuity"] is False
        assert document["next_gate"] == "SEPARATE_LIVE_APPROVAL_RECEIPT_REQUIRED"

        # Immutable successful receipt remains protected.
        v1.run(command, False, "refusing to overwrite existing receipt")

        # A caller cannot redefine the canonical policy by changing both file
        # contents and the CLI expected SHA to match the altered file.
        policy_document = json.loads(policy_path.read_text(encoding="utf-8"))
        altered_policy = copy.deepcopy(policy_document)
        altered_policy["evidence_scope"] += " altered"
        altered_policy_path = temporary / "self_signed_policy.json"
        write_json(altered_policy_path, altered_policy)
        policy_attack = replace_artifact(
            command,
            "--threshold-policy",
            altered_policy_path,
            "--b1-threshold-policy-sha256",
        )
        policy_attack = v1.replace_option(
            policy_attack, "--receipt", str(temporary / "reject_policy.json")
        )
        v1.run(
            policy_attack,
            False,
            "V2 canonical trust-anchor mismatch for approved policy",
        )

        # Likewise, a modified profile with a matching caller SHA is rejected.
        profile_document = json.loads(profile_path.read_text(encoding="utf-8"))
        altered_profile = copy.deepcopy(profile_document)
        altered_profile["description"] += " altered"
        altered_profile_path = temporary / "self_signed_profile.json"
        write_json(altered_profile_path, altered_profile)
        profile_attack = replace_artifact(
            command,
            "--waveform-profile",
            altered_profile_path,
            "--waveform-profile-sha256",
        )
        profile_attack = v1.replace_option(
            profile_attack, "--receipt", str(temporary / "reject_profile.json")
        )
        v1.run(
            profile_attack,
            False,
            "V2 canonical trust-anchor mismatch for B1 profile",
        )

        # Synchronized policy+profile edits and synchronized CLI hashes still
        # cannot manufacture a new trust root.
        synchronized_policy = copy.deepcopy(policy_document)
        synchronized_policy["profile"]["waveform_profile_sha256"] = v1.sha256(
            altered_profile_path
        )
        synchronized_policy_path = temporary / "synchronized_policy.json"
        write_json(synchronized_policy_path, synchronized_policy)
        synchronized = replace_artifact(
            profile_attack,
            "--threshold-policy",
            synchronized_policy_path,
            "--b1-threshold-policy-sha256",
        )
        synchronized = v1.replace_option(
            synchronized,
            "--receipt",
            str(temporary / "reject_synchronized_policy_profile.json"),
        )
        v1.run(
            synchronized,
            False,
            "V2 canonical trust-anchor mismatch for approved policy",
        )

        self_test_document = json.loads(
            canonical_self_test.read_text(encoding="utf-8")
        )
        self_test_document["generated_utc"] = "2099-01-01T00:00:00Z"
        altered_self_test = temporary / "self_signed_self_test.json"
        write_json(altered_self_test, self_test_document)
        self_test_attack = replace_artifact(
            command,
            "--decoder-self-test",
            altered_self_test,
            "--decoder-self-test-sha256",
        )
        self_test_attack = v1.replace_option(
            self_test_attack,
            "--receipt",
            str(temporary / "reject_self_test.json"),
        )
        v1.run(
            self_test_attack,
            False,
            "V2 canonical trust-anchor mismatch for decoder self-test",
        )

        catalog_document = json.loads(canonical_catalog.read_text(encoding="utf-8"))
        catalog_document["scope"] += " altered"
        altered_catalog = temporary / "self_signed_catalog.json"
        write_json(altered_catalog, catalog_document)
        catalog_attack = replace_artifact(
            command,
            "--waveform-catalog",
            altered_catalog,
            "--waveform-catalog-sha256",
        )
        catalog_attack = v1.replace_option(
            catalog_attack,
            "--receipt",
            str(temporary / "reject_catalog.json"),
        )
        v1.run(
            catalog_attack,
            False,
            "V2 canonical trust-anchor mismatch for waveform catalog",
        )

    assert_v1_preserved(root)
    print(
        "b1_exact4900_host_runner_v2 tests PASS: binary hard pins, canonical "
        "self-test/catalog semantics, self-signed and synchronized tamper "
        "rejection, V1 preservation"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
