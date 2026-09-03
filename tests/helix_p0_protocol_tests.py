#!/usr/bin/env python3
"""Minimal frozen HELIX P0 protocol/fixture host tests."""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path


def load_module(repo: Path):
    path = repo / "scripts" / "helix_p0_protocol.py"
    spec = importlib.util.spec_from_file_location("helix_p0_protocol", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_host_gates(repo: Path):
    path = repo / "scripts" / "helix_p0_host_gates.py"
    spec = importlib.util.spec_from_file_location("helix_p0_host_gates", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def expect_error(module, code: str, callback) -> None:
    try:
        callback()
    except module.P0ProtocolError as error:
        assert error.code == code, (error.code, code, str(error))
    else:
        raise AssertionError(f"expected {code}")


def test_crc_header_fixture(module) -> tuple[bytes, list[bytes]]:
    assert module.HEADER_STRUCT.format == "<8sHHI16sIIHHQIII"
    assert module.HEADER_STRUCT.size == 64
    assert module.crc32_iso_hdlc(b"123456789") == 0xCBF43926
    fixture = module.generate_fixture()
    assert len(fixture) == 11875
    assert hashlib.sha256(fixture).hexdigest() == module.FIXTURE_SHA256
    assert hashlib.sha256(fixture).digest()[:16] == module.FIXTURE_FILE_ID
    priming, measured = module.build_fixture_transport_blocks()
    assert len(priming) == 2688
    assert len(measured) == 5
    assert len({hashlib.sha256(tb).digest() for tb in [priming, *measured]}) == 6
    assert [module.validate_transport_block(tb).header.payload_length for tb in measured] == [
        2624, 2624, 2624, 2624, 1379
    ]
    assert module.msb_bits_to_tb_bytes(module.tb_bytes_to_msb_bits(measured[0])) == measured[0]
    return priming, measured


def test_quantization(module) -> None:
    half_lsb = 0.5 / 16384.0
    assert module.quantize_tx_component(half_lsb) == 1
    assert module.quantize_tx_component(-half_lsb) == -1
    assert module.quantize_tx_component((0.5 - 1e-6) / 16384.0) == 0
    assert module.quantize_tx_component(-(0.5 - 1e-6) / 16384.0) == 0
    assert module.quantize_tx_component(32767.0 / 16384.0) == 32767
    assert module.quantize_tx_component(2.0) == 32767
    assert module.quantize_tx_component(-2.0) == -32768


def test_priming_precedes_data_invariants(module, priming: bytes) -> None:
    validated = module.validate_transport_block(priming)
    assert validated.classification == "priming"
    header = validated.header
    assert header.magic == b"HLXPRMV1"
    assert header.flags == module.FLAG_PRIMING
    assert header.file_id == b"\x00" * 16
    assert header.chunk_index == 0xFFFFFFFF
    assert header.total_chunks == 0
    assert header.payload_length == 2624
    assert header.original_file_size == 0
    assert header.reserved0 == header.reserved1 == 0
    assert len(validated.payload) == 2624

    # PRIMING flag + data magic also violates ordinary data invariants (zero
    # file_id/total_chunks), but frozen classification must report priming first.
    malformed_header = dataclasses.replace(header, magic=module.DATA_MAGIC)
    malformed = module.pack_header(malformed_header) + priming[module.HEADER_SIZE :]
    expect_error(
        module,
        "MALFORMED_PRIMING",
        lambda: module.validate_transport_block(malformed),
    )


def test_data_and_chunk_invariants(module, measured: list[bytes]) -> None:
    blocks = [module.validate_transport_block(tb) for tb in measured]
    assert all(block.classification == "data" for block in blocks)
    assert [block.header.chunk_index for block in blocks] == list(range(5))
    assert [bool(block.header.flags & module.FLAG_LAST) for block in blocks] == [
        False, False, False, False, True
    ]
    assert blocks[-1].raw[module.HEADER_SIZE + 1379 :] == b"\x00" * (2624 - 1379)

    bad_last_header = dataclasses.replace(
        blocks[-1].header, flags=blocks[-1].header.flags & ~module.FLAG_LAST
    )
    bad_last = module.pack_header(bad_last_header) + blocks[-1].raw[module.HEADER_SIZE :]
    expect_error(
        module,
        "LAST_CHUNK_INVARIANT",
        lambda: module.validate_transport_block(bad_last),
    )

    altered = module.pack_data_tb(
        blocks[1].payload,
        file_id=b"\x11" * 16,
        chunk_index=1,
        total_chunks=5,
        original_file_size=11875,
    )
    expect_error(
        module,
        "CROSS_CHUNK_METADATA_MISMATCH",
        lambda: module.collect_data_chunks([measured[0], altered]),
    )

    collected, duplicates = module.collect_data_chunks([*measured, measured[2]])
    assert len(collected) == 5
    assert duplicates == 1
    conflict_payload = bytearray(blocks[2].payload)
    conflict_payload[0] ^= 1
    conflict = module.pack_data_tb(
        bytes(conflict_payload),
        file_id=blocks[2].header.file_id,
        chunk_index=2,
        total_chunks=5,
        original_file_size=11875,
    )
    expect_error(
        module,
        "DUPLICATE_CONFLICT",
        lambda: module.collect_data_chunks([*measured, conflict]),
    )


def test_sanitized_anti_copy_assembly(module, measured: list[bytes], root: Path) -> None:
    isolated = root / "isolated"
    decoded = isolated / "decoded_valid_TBs"
    decoded.mkdir(parents=True)
    profile_digest = "ab" * 32
    profile = module.sanitized_assembly_profile(profile_digest)
    profile_path = isolated / "assembly_profile.json"
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    received_path = isolated / "received_manifest.json"
    received_path.write_text(
        json.dumps(
            {
                "profile_digest_identifier": profile_digest,
                "priming": {"capture": "Priming.bin", "transport": {}, "decode": {}},
                "measured": [
                    {
                        "packet_index": index,
                        "capture": f"Packet_{index}.bin",
                        "transport": {},
                        "decode": {},
                    }
                    for index in range(5)
                ],
            }
        ),
        encoding="utf-8",
    )
    # Deliberately reverse and rename files. Wire chunk_index, never attempt or
    # filename order, remains the sole assembly identity.
    for ordinal, raw in enumerate(reversed(measured)):
        (decoded / f"arbitrary_{ordinal}.bin").write_bytes(raw)
    assert not (isolated / "fixture.bin").exists()
    output = isolated / "assembled" / "recovered.bin"
    result = module.assemble_anti_copy(
        assembly_profile_path=profile_path,
        received_manifest_path=received_path,
        decoded_tbs_dir=decoded,
        output_path=output,
    )
    assert result.sha256 == module.FIXTURE_SHA256
    assert result.size_bytes == module.FIXTURE_SIZE
    assert output.read_bytes() == module.generate_fixture()
    expect_error(
        module,
        "REFUSE_OVERWRITE",
        lambda: module.assemble_anti_copy(
            assembly_profile_path=profile_path,
            received_manifest_path=received_path,
            decoded_tbs_dir=decoded,
            output_path=output,
        ),
    )


def test_atomic_output(module, root: Path) -> None:
    success = module.AtomicCampaign(root / "success_campaign")
    success.write_bytes("nested/evidence.bin", b"evidence")
    published = success.finalize_success(
        {"hardware_accessed": False, "transmitted_waveforms": 0}
    )
    assert published.is_dir()
    assert not Path(f"{published}.partial").exists()
    success_json = json.loads((published / "SUCCESS.json").read_text())
    assert success_json["transmitted_waveforms"] == 0

    failed = module.AtomicCampaign(root / "failed_campaign")
    marker = failed.fail(failure_stage="host_test", message="intentional")
    assert marker.name == "FAILED.json"
    assert failed.partial_directory.is_dir()
    assert not failed.final_directory.exists()
    assert not (failed.partial_directory / "SUCCESS.json").exists()
    expect_error(
        module,
        "FAILED_CAMPAIGN",
        lambda: failed.finalize_success({"transmitted_waveforms": 0}),
    )


def test_prepare_fixture_cli_boundary(module, repo: Path, root: Path) -> None:
    profile = repo / "experiments" / "p0" / "p0_profile.json"
    module.validate_immutable_profile(json.loads(profile.read_text()))
    profile_hash = module.sha256_file(profile)
    output = root / "prepared_fixture"
    published = module.prepare_fixture_campaign(
        profile_path=profile,
        expected_profile_sha256=profile_hash,
        output_directory=output,
    )
    assert published == output
    success = json.loads((output / "SUCCESS.json").read_text())
    assert success["hardware_accessed"] is False
    assert success["transmitted_waveforms"] == 0
    assert (output / "transport_blocks" / "Priming.tb").stat().st_size == 2688
    assert len(list((output / "transport_blocks").glob("Packet_*.tb"))) == 5
    assembly_profile = json.loads((output / "assembly_profile.json").read_text())
    serialized = json.dumps(assembly_profile).lower()
    for forbidden in ("canonical", "source_path", "mat_reference", "historical", "tx_waveform"):
        assert forbidden not in serialized


def make_live_decode_fixture(
    module,
    root: Path,
    profile_sha256: str,
    *,
    mismatch_attempt: bool = False,
    priming_crc_diagnostic: bool = False,
) -> tuple[Path, Path, Path]:
    capture_dir = root / "captures"
    matlab_output = root / "matlab_output"
    capture_dir.mkdir(parents=True)
    matlab_output.mkdir(parents=True)
    priming, measured = module.build_fixture_transport_blocks()
    decoded = [priming, *measured]
    if mismatch_attempt:
        decoded[2] = measured[2]  # Packet_1 carries authoritative chunk_index=2.
    names = ["Priming.bin", *[f"Packet_{index}.bin" for index in range(5)]]
    roles = ["priming", *(["measured"] * 5)]
    records = []
    transport_entries = []
    for position, (name, role, raw) in enumerate(zip(names, roles, decoded)):
        capture = bytes([position + 1]) * 2904
        capture_path = capture_dir / name
        capture_path.write_bytes(capture)
        if not (position == 0 and priming_crc_diagnostic):
            (matlab_output / name).write_bytes(raw)
        measured_index = -1 if position == 0 else position - 1
        diagnostic = position == 0 and priming_crc_diagnostic
        records.append(
            {
                "role": role,
                "measured_index": measured_index,
                "capture_name": name,
                "capture_sha256": module.sha256_bytes(capture),
                "capture_size_bytes": 2904,
                "code_block_crc_errors": [0, 0, 0],
                "transport_block_crc_remainder": 1 if diagnostic else 0,
                "transport_block_crc_pass": not diagnostic,
                "decoded_tb_bits": 21504,
                "decoded_tb_bytes": 2688,
                "decoded_tb_sha256": module.sha256_bytes(raw),
                "decoded_output": "" if diagnostic else name,
                "status": "NR_CRC_FAIL_DIAGNOSTIC" if diagnostic else "DECODED",
            }
        )
        transport_entries.append(
            {
                "packet_index": None if position == 0 else position - 1,
                "capture": name,
                "transport": {
                    "attempted": True,
                    "complete": True,
                    "status": "complete",
                    "expected_bytes": 2904,
                    "observed_bytes": 2904,
                    "report": f"transport/{name}.json",
                    "capture_saved": True,
                },
                "decode": {"status": "not_run"},
            }
        )
    (matlab_output / "decode_batch.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "decoder": "p0_decode_rx6_batch",
                "mode": "live",
                "status": "PASS",
                "profile": {"sha256": profile_sha256},
                "records": records,
            }
        ),
        encoding="utf-8",
    )
    receive_manifest = root / "runner_receive_manifest.json"
    receive_manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "priming": transport_entries[0],
                "measured": transport_entries[1:],
            }
        ),
        encoding="utf-8",
    )
    return capture_dir, matlab_output, receive_manifest


def test_live_rx6_protocol_and_anti_copy(
    module, host_gates, repo: Path, root: Path
) -> None:
    profile_path = repo / "experiments" / "p0" / "p0_profile.json"
    profile = json.loads(profile_path.read_text())
    profile_sha256 = module.sha256_file(profile_path)
    capture_dir, matlab_output, receive_manifest = make_live_decode_fixture(
        module, root / "live_inputs", profile_sha256
    )
    campaign = module.AtomicCampaign(root / "live_success")
    gate = host_gates.validate_and_assemble_live_rx6(
        campaign=campaign,
        profile=profile,
        profile_sha256=profile_sha256,
        capture_dir=capture_dir,
        transport_receive_manifest=receive_manifest,
        matlab_output_dir=matlab_output,
    )
    assert gate["status"] == "PASS"
    assert gate["priming_classification"] == "priming"
    assert gate["priming_excluded_from_assembler"] is True
    assert gate["measured_attempt_chunk_mapping"] == [
        {"attempt_index": index, "decoded_chunk_index": index}
        for index in range(5)
    ]
    assert gate["assembled_sha256"] == module.FIXTURE_SHA256
    decoded_dir = campaign.partial_directory / "isolated_assembly" / "decoded_valid_TBs"
    assert sorted(path.name for path in decoded_dir.iterdir()) == [
        f"Chunk_{index}.bin" for index in range(5)
    ]
    assert all(
        module.validate_transport_block(path.read_bytes()).classification == "data"
        for path in decoded_dir.iterdir()
    )
    sanitized = json.loads(
        (campaign.partial_directory / "isolated_assembly" / "received_manifest.json").read_text()
    )
    assert sanitized["priming"]["decode"]["classification"] == "priming"
    assert sanitized["priming"]["decode"]["assembler_eligible"] is False
    recovered = (
        campaign.partial_directory
        / "isolated_assembly"
        / "recovered"
        / "fixture.bin"
    )
    assert recovered.read_bytes() == module.generate_fixture()
    published = campaign.finalize_success(
        {
            "stage": "host_test_live_rx6",
            "hardware_accessed": False,
            "transmitted_waveforms": 0,
        }
    )
    assert (published / "SUCCESS.json").is_file()


def test_live_rx6_attempt_identity_fail_stop(
    module, host_gates, repo: Path, root: Path
) -> None:
    profile_path = repo / "experiments" / "p0" / "p0_profile.json"
    profile = json.loads(profile_path.read_text())
    profile_sha256 = module.sha256_file(profile_path)
    capture_dir, matlab_output, receive_manifest = make_live_decode_fixture(
        module, root / "mismatch_inputs", profile_sha256, mismatch_attempt=True
    )
    campaign = module.AtomicCampaign(root / "mismatch_campaign")
    expect_error(
        module,
        "ATTEMPT_IDENTITY_MISMATCH",
        lambda: host_gates.validate_and_assemble_live_rx6(
            campaign=campaign,
            profile=profile,
            profile_sha256=profile_sha256,
            capture_dir=capture_dir,
            transport_receive_manifest=receive_manifest,
            matlab_output_dir=matlab_output,
        ),
    )
    campaign.fail(
        failure_stage="live_rx6_protocol_and_anti_copy",
        message="ATTEMPT_IDENTITY_MISMATCH",
    )
    assert (campaign.partial_directory / "FAILED.json").is_file()
    assert not (campaign.partial_directory / "SUCCESS.json").exists()
    assert not (campaign.partial_directory / "isolated_assembly").exists()


def test_live_rx6_priming_crc_diagnostic_allows_measured_assembly(
    module, host_gates, repo: Path, root: Path
) -> None:
    profile_path = repo / "experiments" / "p0" / "p0_profile.json"
    profile = json.loads(profile_path.read_text())
    profile_sha256 = module.sha256_file(profile_path)
    capture_dir, matlab_output, receive_manifest = make_live_decode_fixture(
        module,
        root / "priming_diagnostic_inputs",
        profile_sha256,
        priming_crc_diagnostic=True,
    )
    campaign = module.AtomicCampaign(root / "priming_diagnostic_success")
    gate = host_gates.validate_and_assemble_live_rx6(
        campaign=campaign,
        profile=profile,
        profile_sha256=profile_sha256,
        capture_dir=capture_dir,
        transport_receive_manifest=receive_manifest,
        matlab_output_dir=matlab_output,
    )
    assert gate["status"] == "PASS"
    assert gate["priming_classification"] == "unavailable_due_nr_crc"
    assert gate["priming_excluded_from_assembler"] is True
    assert gate["assembled_sha256"] == module.FIXTURE_SHA256
    decoded_dir = campaign.partial_directory / "isolated_assembly" / "decoded_valid_TBs"
    assert sorted(path.name for path in decoded_dir.iterdir()) == [
        f"Chunk_{index}.bin" for index in range(5)
    ]
    sanitized = json.loads(
        (campaign.partial_directory / "isolated_assembly" / "received_manifest.json").read_text()
    )
    assert sanitized["priming"]["decode"] == {
        "assembler_eligible": False,
        "classification": "unavailable_due_nr_crc",
        "decoded_tb_bytes": 0,
        "decoded_tb_sha256": None,
        "nr_tb_crc_pass": False,
        "status": "NR_CRC_FAIL_DIAGNOSTIC",
    }
    assert sanitized["statistics"]["priming_decode"] == {
        "planned": 1,
        "completed": 0,
        "crc_failed_diagnostic": 1,
    }
    assert not (matlab_output / "Priming.bin").exists()
    assert (
        campaign.partial_directory / "isolated_assembly" / "recovered" / "fixture.bin"
    ).read_bytes() == module.generate_fixture()


def make_transition_decode_fixture(
    module,
    root: Path,
    profile_sha256: str,
    *,
    transition_crc_diagnostic: bool = False,
) -> tuple[Path, Path, Path]:
    capture_dir = root / "captures"
    matlab_output = root / "matlab_output"
    capture_dir.mkdir(parents=True)
    matlab_output.mkdir(parents=True)
    priming, measured = module.build_fixture_transport_blocks()
    names = [
        "Priming.bin",
        "Transition.bin",
        *[f"Packet_{index}.bin" for index in range(5)],
    ]
    roles = ["priming", "transition", *("measured" for _ in range(5))]
    decoded = [priming, measured[2], *measured]
    records = []
    transport_entries = []
    for position, (name, role, raw) in enumerate(zip(names, roles, decoded)):
        capture = bytes([position + 1]) * 2904
        capture_path = capture_dir / name
        capture_path.write_bytes(capture)
        diagnostic = position == 1 and transition_crc_diagnostic
        if not diagnostic:
            (matlab_output / name).write_bytes(raw)
        measured_index = position - 2 if position >= 2 else -1
        records.append(
            {
                "role": role,
                "measured_index": measured_index,
                "capture_name": name,
                "capture_sha256": module.sha256_bytes(capture),
                "capture_size_bytes": 2904,
                "code_block_crc_errors": [1, 1, 1] if diagnostic else [0, 0, 0],
                "transport_block_crc_remainder": 1 if diagnostic else 0,
                "transport_block_crc_pass": not diagnostic,
                "decoded_tb_bits": 0 if diagnostic else 21504,
                "decoded_tb_bytes": 0 if diagnostic else 2688,
                "decoded_tb_sha256": "" if diagnostic else module.sha256_bytes(raw),
                "decoded_output": "" if diagnostic else name,
                "status": "NR_CRC_FAIL_DIAGNOSTIC" if diagnostic else "DECODED",
            }
        )
        entry = {
            "packet_index": None if position < 2 else position - 2,
            "capture": name,
            "transport": {
                "attempted": True,
                "complete": True,
                "status": "complete",
                "expected_bytes": 2904,
                "observed_bytes": 2904,
                "report": f"transport/{name}.json",
                "capture_saved": True,
            },
            "decode": {"status": "not_run"},
        }
        if position == 1:
            entry["source_chunk_index"] = 2
        transport_entries.append(entry)
    (matlab_output / "decode_batch.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "decoder": "p0_decode_rx6_batch",
                "mode": "transition-diagnostic",
                "status": "PASS",
                "profile": {"sha256": profile_sha256},
                "records": records,
            }
        ),
        encoding="utf-8",
    )
    receive_manifest = root / "runner_receive_manifest.json"
    receive_manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "priming": transport_entries[0],
                "transition": transport_entries[1],
                "measured": transport_entries[2:],
            }
        ),
        encoding="utf-8",
    )
    return capture_dir, matlab_output, receive_manifest


def test_transition_rx6_diagnostic_boundary(
    module, host_gates, repo: Path, root: Path
) -> None:
    profile_path = repo / "experiments" / "p0" / "p0_profile.json"
    profile = json.loads(profile_path.read_text())
    profile_sha256 = module.sha256_file(profile_path)

    capture_dir, matlab_output, receive_manifest = make_transition_decode_fixture(
        module, root / "transition_pass_inputs", profile_sha256
    )
    campaign = module.AtomicCampaign(root / "transition_pass")
    gate = host_gates.validate_and_assemble_transition_live_rx6(
        campaign=campaign,
        profile=profile,
        profile_sha256=profile_sha256,
        capture_dir=capture_dir,
        transport_receive_manifest=receive_manifest,
        matlab_output_dir=matlab_output,
    )
    assert gate["status"] == "PASS"
    assert gate["transition_transport_complete"] is True
    assert gate["transition_nr_crc_pass"] is True
    assert gate["transition_canonical_chunk2_exact"] is True
    assert gate["transition_excluded_from_assembler"] is True
    assert gate["assembly_exact_duplicate_count"] == 0
    assert gate["assembled_sha256"] == module.FIXTURE_SHA256
    decoded_dir = campaign.partial_directory / "isolated_assembly" / "decoded_valid_TBs"
    assert sorted(path.name for path in decoded_dir.iterdir()) == [
        f"Chunk_{index}.bin" for index in range(5)
    ]

    crc_capture, crc_matlab, crc_manifest = make_transition_decode_fixture(
        module,
        root / "transition_crc_inputs",
        profile_sha256,
        transition_crc_diagnostic=True,
    )
    crc_campaign = module.AtomicCampaign(root / "transition_crc_pass")
    crc_gate = host_gates.validate_and_assemble_transition_live_rx6(
        campaign=crc_campaign,
        profile=profile,
        profile_sha256=profile_sha256,
        capture_dir=crc_capture,
        transport_receive_manifest=crc_manifest,
        matlab_output_dir=crc_matlab,
    )
    assert crc_gate["status"] == "PASS"
    assert crc_gate["transition_nr_crc_pass"] is False
    assert crc_gate["transition_classification"] == "unavailable_due_nr_crc"
    assert crc_gate["transition_canonical_chunk2_exact"] is None
    assert crc_gate["transition_excluded_from_assembler"] is True
    assert crc_gate["assembled_sha256"] == module.FIXTURE_SHA256

    bad_manifest = json.loads(receive_manifest.read_text())
    bad_manifest["transition"]["source_chunk_index"] = 1
    receive_manifest.write_text(json.dumps(bad_manifest), encoding="utf-8")
    bad_campaign = module.AtomicCampaign(root / "transition_bad_source")
    expect_error(
        module,
        "TRANSITION_SOURCE_MAPPING",
        lambda: host_gates.validate_and_assemble_transition_live_rx6(
            campaign=bad_campaign,
            profile=profile,
            profile_sha256=profile_sha256,
            capture_dir=capture_dir,
            transport_receive_manifest=receive_manifest,
            matlab_output_dir=matlab_output,
        ),
    )


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    module = load_module(repo)
    host_gates = load_host_gates(repo)
    priming, measured = test_crc_header_fixture(module)
    test_quantization(module)
    test_priming_precedes_data_invariants(module, priming)
    test_data_and_chunk_invariants(module, measured)
    with tempfile.TemporaryDirectory(prefix="helix_p0_protocol_") as temporary:
        root = Path(temporary)
        test_sanitized_anti_copy_assembly(module, measured, root)
        test_atomic_output(module, root)
        test_prepare_fixture_cli_boundary(module, repo, root)
        test_live_rx6_protocol_and_anti_copy(module, host_gates, repo, root)
        test_live_rx6_attempt_identity_fail_stop(module, host_gates, repo, root)
        test_live_rx6_priming_crc_diagnostic_allows_measured_assembly(
            module, host_gates, repo, root
        )
        test_transition_rx6_diagnostic_boundary(module, host_gates, repo, root)
    print(
        "HELIX P0 protocol tests PASS "
        "(fixture/header/CRC/priming/invariants/duplicates/quantization/"
        "live-rx6/transition-rx6/anti-copy/atomic; "
        "hardware_accessed=false; transmitted_waveforms=0)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
