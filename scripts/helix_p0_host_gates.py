#!/usr/bin/env python3
"""Run only the frozen HELIX P0 MATLAB host gates with atomic evidence.

This is deliberately not a general transfer CLI.  It prepares the fixed P0
sequence and closes the pinned historical, standard live, or independent
transition-diagnostic RX6 host gates.  Each MATLAB-backed stage launches one
batch process and never opens an RFSoC connection.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import helix_p0_protocol as p0


def _load_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise p0.P0ProtocolError("INVALID_JSON", f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise p0.P0ProtocolError("INVALID_JSON", f"{path} must contain an object")
    return value


def _matlab_string(value: Path | str) -> str:
    return str(value).replace("'", "''")


def _run_matlab_once(*, repo: Path, expression: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["matlab", "-batch", expression],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=900,
    )


def _write_matlab_log(
    campaign: p0.AtomicCampaign, completed: subprocess.CompletedProcess[str]
) -> None:
    campaign.write_bytes(
        "matlab_batch.log",
        (
            f"returncode={completed.returncode}\n"
            f"hardware_accessed=false\n"
            f"transmitted_waveforms=0\n"
            f"{completed.stdout}"
        ).encode("utf-8", errors="replace"),
    )


def _fsync_matlab_outputs(root: Path) -> None:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _verify_profile(profile_path: Path, expected_sha256: str) -> tuple[dict[str, Any], str]:
    actual = p0.sha256_file(profile_path)
    if actual != expected_sha256.lower():
        raise p0.P0ProtocolError(
            "PROFILE_DIGEST_MISMATCH",
            f"expected {expected_sha256.lower()}, calculated {actual}",
        )
    profile = _load_object(profile_path)
    p0.validate_immutable_profile(profile)
    return profile, actual


def _resolve_reference(repo: Path, manifest_dir: Path, value: str) -> Path:
    raw = Path(value)
    if raw.is_absolute():
        return raw.resolve()
    local = (manifest_dir / raw).resolve()
    if local.is_file():
        return local
    return (repo / raw).resolve()


def _verify_sequence_manifest(
    *, repo: Path, partial: Path, manifest: dict[str, Any], profile_sha256: str
) -> dict[str, Any]:
    if manifest.get("schema_version") != 1:
        raise p0.P0ProtocolError("SEQUENCE_SCHEMA", "schema_version must be 1")
    profile = manifest.get("profile")
    ssb = manifest.get("ssb")
    entries = manifest.get("entries")
    if not isinstance(profile, dict) or not isinstance(ssb, dict) or not isinstance(entries, list):
        raise p0.P0ProtocolError("SEQUENCE_SCHEMA", "profile/ssb/entries are required")
    if profile.get("sha256") != profile_sha256:
        raise p0.P0ProtocolError("PROFILE_DIGEST_MISMATCH", "sequence profile digest drift")
    profile_file = _resolve_reference(repo, partial, str(profile.get("path", "")))
    if p0.sha256_file(profile_file) != profile_sha256:
        raise p0.P0ProtocolError("PROFILE_DIGEST_MISMATCH", "sequence profile file drift")

    ssb_path = _resolve_reference(repo, partial, str(ssb.get("path", "")))
    if ssb_path.stat().st_size != int(ssb.get("size_bytes", -1)):
        raise p0.P0ProtocolError("SEQUENCE_SSB_SIZE", "SSB size mismatch")
    if p0.sha256_file(ssb_path) != str(ssb.get("sha256", "")):
        raise p0.P0ProtocolError("SEQUENCE_SSB_HASH", "SSB hash mismatch")

    if len(entries) != 6:
        raise p0.P0ProtocolError("SEQUENCE_CARDINALITY", "expected exactly 1+5 entries")
    expected_names = ["Priming.bin", *[f"Packet_{index}.bin" for index in range(5)]]
    tb_hashes: set[str] = set()
    waveform_hashes: set[str] = set()
    for position, (entry, expected_name) in enumerate(zip(entries, expected_names)):
        if not isinstance(entry, dict):
            raise p0.P0ProtocolError("SEQUENCE_SCHEMA", "entry must be an object")
        expected_role = "priming" if position == 0 else "measured"
        if entry.get("role") != expected_role:
            raise p0.P0ProtocolError("SEQUENCE_ROLE", f"entry {position} role mismatch")
        if position == 0:
            if entry.get("packet_index") not in (None, "null"):
                raise p0.P0ProtocolError("SEQUENCE_INDEX", "priming must not consume an index")
        elif entry.get("packet_index") != position - 1:
            raise p0.P0ProtocolError("SEQUENCE_INDEX", "measured indices must be 0..4")
        if entry.get("capture_name") != expected_name:
            raise p0.P0ProtocolError("CAPTURE_NAME", f"expected {expected_name}")
        for kind, required_size, hashes in (
            ("tb", 2688, tb_hashes),
            ("waveform", 97440, waveform_hashes),
        ):
            artifact = entry.get(kind)
            if not isinstance(artifact, dict):
                raise p0.P0ProtocolError("SEQUENCE_SCHEMA", f"entry lacks {kind}")
            raw_path = Path(str(artifact.get("path", "")))
            if raw_path.is_absolute() or ".." in raw_path.parts:
                raise p0.P0ProtocolError(
                    "SEQUENCE_PATH", f"{kind} path must be manifest-relative"
                )
            path = (partial / raw_path).resolve()
            try:
                path.relative_to(partial.resolve())
            except ValueError as error:
                raise p0.P0ProtocolError("SEQUENCE_PATH", f"{kind} escapes campaign") from error
            if path.stat().st_size != required_size or int(artifact.get("size_bytes", -1)) != required_size:
                raise p0.P0ProtocolError("SEQUENCE_SIZE", f"{kind} size mismatch")
            actual_hash = p0.sha256_file(path)
            if actual_hash != str(artifact.get("sha256", "")):
                raise p0.P0ProtocolError("SEQUENCE_HASH", f"{kind} hash mismatch")
            hashes.add(actual_hash)
    if len(tb_hashes) != 6 or len(waveform_hashes) != 6:
        raise p0.P0ProtocolError(
            "SEQUENCE_DUPLICATE", "all six TB and waveform hashes must be distinct"
        )
    return {
        "priming_entries": 1,
        "measured_entries": 5,
        "planned_capture_names": expected_names,
        "unique_tb_hashes": len(tb_hashes),
        "unique_waveform_hashes": len(waveform_hashes),
    }


def _all_zero(value: Any) -> bool:
    if isinstance(value, list):
        return bool(value) and all(_all_zero(item) for item in value)
    return isinstance(value, (int, float)) and value == 0


def _verify_live_transport_manifest(
    *, capture_dir: Path, manifest_path: Path
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = _load_object(manifest_path)
    if manifest.get("schema_version") != 1:
        raise p0.P0ProtocolError("RECEIVE_MANIFEST_SCHEMA", "schema_version must be 1")
    priming = manifest.get("priming")
    measured = manifest.get("measured")
    if not isinstance(priming, dict) or not isinstance(measured, list) or len(measured) != 5:
        raise p0.P0ProtocolError(
            "RECEIVE_MANIFEST_SCHEMA", "one priming and five measured records are required"
        )

    entries = [priming, *measured]
    expected_names = ["Priming.bin", *[f"Packet_{index}.bin" for index in range(5)]]
    sanitized: list[dict[str, Any]] = []
    for position, (entry, capture_name) in enumerate(zip(entries, expected_names)):
        expected_index = None if position == 0 else position - 1
        if entry.get("capture") != capture_name or entry.get("packet_index") != expected_index:
            raise p0.P0ProtocolError(
                "RECEIVE_ATTEMPT_MAPPING", f"receive record {position} identity mismatch"
            )
        transport = entry.get("transport")
        if not isinstance(transport, dict):
            raise p0.P0ProtocolError("RECEIVE_MANIFEST_SCHEMA", "transport object missing")
        required_true = ("attempted", "complete", "capture_saved")
        if any(transport.get(name) is not True for name in required_true):
            raise p0.P0ProtocolError(
                "TRANSPORT_NOT_COMPLETE", f"{capture_name} was not completely captured"
            )
        expected_bytes = int(transport.get("expected_bytes", -1))
        observed_bytes = int(transport.get("observed_bytes", -1))
        if expected_bytes != 2904 or observed_bytes != 2904:
            raise p0.P0ProtocolError(
                "TRANSPORT_SIZE", f"{capture_name} must be exactly 2904 bytes"
            )
        capture_path = capture_dir / capture_name
        if not capture_path.is_file() or capture_path.stat().st_size != 2904:
            raise p0.P0ProtocolError("CAPTURE_MISSING", str(capture_path))
        sanitized.append(
            {
                "attempted": True,
                "complete": True,
                "status": str(transport.get("status", "")),
                "expected_bytes": 2904,
                "observed_bytes": 2904,
                "capture_saved": True,
                "capture_sha256": p0.sha256_file(capture_path),
            }
        )
    return sanitized[0], sanitized[1:]


def _verify_live_matlab_decode(
    *,
    capture_dir: Path,
    matlab_output_dir: Path,
    profile_sha256: str,
    priming_transport: dict[str, Any],
    measured_transport: list[dict[str, Any]],
) -> tuple[bytes | None, list[bytes], dict[str, Any], list[dict[str, Any]], str]:
    report_path = matlab_output_dir / "decode_batch.json"
    report = _load_object(report_path)
    if report.get("schema_version") != 1 or report.get("mode") != "live":
        raise p0.P0ProtocolError("LIVE_DECODE_SCHEMA", "not a P0 live decode report")
    profile = report.get("profile")
    if not isinstance(profile, dict) or profile.get("sha256") != profile_sha256:
        raise p0.P0ProtocolError("PROFILE_DIGEST_MISMATCH", "MATLAB decode profile drift")
    if report.get("status") != "PASS":
        raise p0.P0ProtocolError("LIVE_DECODE_FAILED", "MATLAB measured decode did not PASS")
    records = report.get("records")
    if not isinstance(records, list) or len(records) != 6:
        raise p0.P0ProtocolError("LIVE_DECODE_SCHEMA", "decode report requires six records")

    expected_names = ["Priming.bin", *[f"Packet_{index}.bin" for index in range(5)]]
    transport_entries = [priming_transport, *measured_transport]
    priming_raw: bytes | None = None
    measured_raw: list[bytes] = []
    priming_metadata: dict[str, Any] | None = None
    measured_metadata: list[dict[str, Any]] = []
    for position, (record, capture_name, transport) in enumerate(
        zip(records, expected_names, transport_entries)
    ):
        expected_role = "priming" if position == 0 else "measured"
        expected_index = -1 if position == 0 else position - 1
        if (
            not isinstance(record, dict)
            or record.get("role") != expected_role
            or int(record.get("measured_index", -99)) != expected_index
            or record.get("capture_name") != capture_name
        ):
            raise p0.P0ProtocolError(
                "LIVE_DECODE_MAPPING", f"decode record {position} mapping mismatch"
            )
        capture_path = capture_dir / capture_name
        if (
            int(record.get("capture_size_bytes", -1)) != 2904
            or record.get("capture_sha256") != transport["capture_sha256"]
            or p0.sha256_file(capture_path) != transport["capture_sha256"]
        ):
            raise p0.P0ProtocolError(
                "LIVE_CAPTURE_PROVENANCE", f"{capture_name} capture provenance mismatch"
            )

        if position == 0 and record.get("status") == "NR_CRC_FAIL_DIAGNOSTIC":
            nr_crc_pass = (
                record.get("transport_block_crc_pass") is True
                and int(record.get("transport_block_crc_remainder", -1)) == 0
                and _all_zero(record.get("code_block_crc_errors"))
            )
            if nr_crc_pass or record.get("decoded_output") not in (None, ""):
                raise p0.P0ProtocolError(
                    "LIVE_DECODE_FAILED",
                    "Priming.bin diagnostic record contradicts its NR CRC status",
                )
            priming_metadata = {
                "status": "NR_CRC_FAIL_DIAGNOSTIC",
                "nr_tb_crc_pass": False,
                "decoded_tb_bytes": 0,
                "decoded_tb_sha256": None,
                "classification": "unavailable_due_nr_crc",
                "assembler_eligible": False,
            }
            continue

        if (
            record.get("status") != "DECODED"
            or record.get("transport_block_crc_pass") is not True
            or int(record.get("transport_block_crc_remainder", -1)) != 0
            or not _all_zero(record.get("code_block_crc_errors"))
            or int(record.get("decoded_tb_bits", -1)) != p0.TB_SIZE * 8
            or int(record.get("decoded_tb_bytes", -1)) != p0.TB_SIZE
            or record.get("decoded_output") != capture_name
        ):
            raise p0.P0ProtocolError(
                "LIVE_DECODE_FAILED", f"{capture_name} lacks a strict decoded TB"
            )
        decoded_path = matlab_output_dir / capture_name
        if not decoded_path.is_file() or decoded_path.stat().st_size != p0.TB_SIZE:
            raise p0.P0ProtocolError("DECODED_TB_MISSING", str(decoded_path))
        raw = decoded_path.read_bytes()
        decoded_hash = p0.sha256_bytes(raw)
        if record.get("decoded_tb_sha256") != decoded_hash:
            raise p0.P0ProtocolError(
                "DECODED_TB_HASH", f"{capture_name} decoded hash mismatch"
            )
        metadata = {
            "status": "DECODED",
            "nr_tb_crc_pass": True,
            "decoded_tb_bytes": p0.TB_SIZE,
            "decoded_tb_sha256": decoded_hash,
        }
        if position == 0:
            priming_raw = raw
            priming_metadata = metadata
        else:
            measured_raw.append(raw)
            measured_metadata.append(metadata)
    if priming_metadata is None or len(measured_raw) != 5:
        raise p0.P0ProtocolError("LIVE_DECODE_SCHEMA", "incomplete P0 decode records")
    return (
        priming_raw,
        measured_raw,
        priming_metadata,
        measured_metadata,
        p0.sha256_file(report_path),
    )


def validate_and_assemble_live_rx6(
    *,
    campaign: p0.AtomicCampaign,
    profile: dict[str, Any],
    profile_sha256: str,
    capture_dir: Path,
    transport_receive_manifest: Path,
    matlab_output_dir: Path,
) -> dict[str, Any]:
    """Close the live RX6 decode boundary without touching hardware."""

    priming_transport, measured_transport = _verify_live_transport_manifest(
        capture_dir=capture_dir, manifest_path=transport_receive_manifest
    )
    (
        priming_raw,
        measured_raw,
        priming_decode,
        measured_decode,
        decode_report_sha256,
    ) = _verify_live_matlab_decode(
        capture_dir=capture_dir,
        matlab_output_dir=matlab_output_dir,
        profile_sha256=profile_sha256,
        priming_transport=priming_transport,
        measured_transport=measured_transport,
    )

    # A decoded priming TB is classified before measured invariants.  A
    # sacrificial priming NR-CRC failure has no trustworthy wire identity and
    # is diagnostic only; the five measured TBs remain strict and authoritative.
    if priming_raw is None:
        priming_classification = "unavailable_due_nr_crc"
        measured = p0.validate_live_measured_sequence(measured_raw)
    else:
        priming, measured = p0.validate_live_decoded_sequence(
            priming_raw=priming_raw, measured_raw_by_attempt=measured_raw
        )
        if p0.sha256_bytes(priming.payload) != profile["priming"]["payload_sha256"]:
            raise p0.P0ProtocolError(
                "PRIMING_PAYLOAD_MISMATCH",
                "priming payload is not canonical fixture chunk 0",
            )
        priming_classification = "priming"

    isolation_prefix = Path("isolated_assembly")
    assembly_profile = p0.sanitized_assembly_profile(profile_sha256)
    assembly_profile_path = campaign.write_json(
        isolation_prefix / "assembly_profile.json", assembly_profile
    )
    decoded_dir = campaign.partial_directory / isolation_prefix / "decoded_valid_TBs"
    measured_manifest: list[dict[str, Any]] = []
    for attempt_index, block in enumerate(measured):
        chunk_index = block.header.chunk_index
        campaign.write_bytes(
            isolation_prefix / "decoded_valid_TBs" / f"Chunk_{chunk_index}.bin",
            block.raw,
        )
        measured_manifest.append(
            {
                "packet_index": attempt_index,
                "capture": f"Packet_{attempt_index}.bin",
                "transport": measured_transport[attempt_index],
                "decode": {
                    **measured_decode[attempt_index],
                    "classification": "data",
                    "decoded_chunk_index": chunk_index,
                    "decoded_file_id": block.header.file_id.hex(),
                    "payload_length": block.header.payload_length,
                },
            }
        )
    sanitized_manifest = {
        "schema_version": 1,
        "profile_digest_identifier": profile_sha256,
        "priming": {
            "packet_index": None,
            "capture": "Priming.bin",
            "transport": priming_transport,
            "decode": {
                **priming_decode,
                "classification": priming_classification,
                "assembler_eligible": False,
            },
        },
        "measured": measured_manifest,
        "statistics": {
            "priming_transport": {"planned": 1, "complete": 1},
            "measured_transport": {"planned": 5, "complete": 5},
            "priming_decode": {
                "planned": 1,
                "completed": int(priming_raw is not None),
                "crc_failed_diagnostic": int(priming_raw is None),
            },
            "measured_decode": {"planned": 5, "completed": 5},
        },
    }
    received_manifest_path = campaign.write_json(
        isolation_prefix / "received_manifest.json", sanitized_manifest
    )
    assembled_path = (
        campaign.partial_directory
        / isolation_prefix
        / "recovered"
        / "fixture.bin"
    )
    assembly = p0.assemble_anti_copy(
        assembly_profile_path=assembly_profile_path,
        received_manifest_path=received_manifest_path,
        decoded_tbs_dir=decoded_dir,
        output_path=assembled_path,
    )
    if assembly.sha256 != p0.FIXTURE_SHA256 or assembly.size_bytes != p0.FIXTURE_SIZE:
        raise p0.P0ProtocolError("ASSEMBLY_GATE", "fixture exact reconstruction failed")
    if (decoded_dir / "Priming.bin").exists() or any(
        p0.validate_transport_block(path.read_bytes()).classification == "priming"
        for path in decoded_dir.iterdir()
        if path.is_file()
    ):
        raise p0.P0ProtocolError(
            "PRIMING_IN_ASSEMBLER", "priming entered decoded_valid_TBs"
        )

    gate = {
        "schema_version": 1,
        "gate": "HELIX_P0_LIVE_RX6_PROTOCOL_AND_ANTI_COPY",
        "status": "PASS",
        "profile_sha256": profile_sha256,
        "decode_report_sha256": decode_report_sha256,
        "priming_classification": priming_classification,
        "priming_excluded_from_assembler": True,
        "measured_attempt_chunk_mapping": [
            {
                "attempt_index": index,
                "decoded_chunk_index": block.header.chunk_index,
            }
            for index, block in enumerate(measured)
        ],
        "decoded_valid_tbs": 5,
        "assembled_size_bytes": assembly.size_bytes,
        "assembled_sha256": assembly.sha256,
        "fixture_sha256_exact": assembly.sha256 == p0.FIXTURE_SHA256,
        "hardware_accessed": False,
        "transmitted_waveforms": 0,
    }
    campaign.write_json("live_rx6_gate.json", gate)
    return gate


def _verify_transition_transport_manifest(
    *, capture_dir: Path, manifest_path: Path
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Verify the fixed 1 priming + 1 transition + 5 measured contract."""

    manifest = _load_object(manifest_path)
    if manifest.get("schema_version") != 1:
        raise p0.P0ProtocolError("RECEIVE_MANIFEST_SCHEMA", "schema_version must be 1")
    priming = manifest.get("priming")
    transition = manifest.get("transition")
    measured = manifest.get("measured")
    if (
        not isinstance(priming, dict)
        or not isinstance(transition, dict)
        or not isinstance(measured, list)
        or len(measured) != 5
    ):
        raise p0.P0ProtocolError(
            "RECEIVE_MANIFEST_SCHEMA",
            "one priming, one transition, and five measured records are required",
        )

    entries = [priming, transition, *measured]
    expected_names = [
        "Priming.bin",
        "Transition.bin",
        *[f"Packet_{index}.bin" for index in range(5)],
    ]
    expected_indices = [None, None, 0, 1, 2, 3, 4]
    sanitized: list[dict[str, Any]] = []
    for position, (entry, capture_name, expected_index) in enumerate(
        zip(entries, expected_names, expected_indices)
    ):
        if (
            entry.get("capture") != capture_name
            or entry.get("packet_index") != expected_index
        ):
            raise p0.P0ProtocolError(
                "RECEIVE_ATTEMPT_MAPPING",
                f"transition diagnostic receive record {position} identity mismatch",
            )
        if position == 1 and entry.get("source_chunk_index") != 2:
            raise p0.P0ProtocolError(
                "TRANSITION_SOURCE_MAPPING",
                "Transition.bin must be pinned to canonical source_chunk_index 2",
            )
        if position != 1 and entry.get("source_chunk_index") not in (None, ""):
            raise p0.P0ProtocolError(
                "TRANSITION_SOURCE_MAPPING",
                f"{capture_name} must not claim transition source provenance",
            )
        transport = entry.get("transport")
        if not isinstance(transport, dict):
            raise p0.P0ProtocolError(
                "RECEIVE_MANIFEST_SCHEMA", "transport object missing"
            )
        if any(
            transport.get(name) is not True
            for name in ("attempted", "complete", "capture_saved")
        ):
            error_code = (
                "TRANSITION_TRANSPORT_NOT_COMPLETE"
                if position == 1
                else "TRANSPORT_NOT_COMPLETE"
            )
            raise p0.P0ProtocolError(
                error_code, f"{capture_name} was not completely captured"
            )
        expected_bytes = int(transport.get("expected_bytes", -1))
        observed_bytes = int(transport.get("observed_bytes", -1))
        if expected_bytes != 2904 or observed_bytes != 2904:
            error_code = (
                "TRANSITION_TRANSPORT_SIZE" if position == 1 else "TRANSPORT_SIZE"
            )
            raise p0.P0ProtocolError(
                error_code, f"{capture_name} must be exactly 2904 bytes"
            )
        capture_path = capture_dir / capture_name
        if not capture_path.is_file() or capture_path.stat().st_size != 2904:
            raise p0.P0ProtocolError("CAPTURE_MISSING", str(capture_path))
        sanitized.append(
            {
                "attempted": True,
                "complete": True,
                "status": str(transport.get("status", "")),
                "expected_bytes": 2904,
                "observed_bytes": 2904,
                "capture_saved": True,
                "capture_sha256": p0.sha256_file(capture_path),
            }
        )
    return sanitized[0], sanitized[1], sanitized[2:]


def _verify_transition_matlab_decode(
    *,
    capture_dir: Path,
    matlab_output_dir: Path,
    profile_sha256: str,
    priming_transport: dict[str, Any],
    transition_transport: dict[str, Any],
    measured_transport: list[dict[str, Any]],
) -> tuple[
    bytes | None,
    bytes | None,
    list[bytes],
    dict[str, Any],
    dict[str, Any],
    list[dict[str, Any]],
    str,
]:
    """Verify the independent seven-capture MATLAB diagnostic report."""

    report_path = matlab_output_dir / "decode_batch.json"
    report = _load_object(report_path)
    if (
        report.get("schema_version") != 1
        or report.get("mode") != "transition-diagnostic"
    ):
        raise p0.P0ProtocolError(
            "TRANSITION_DECODE_SCHEMA", "not a P0 transition diagnostic report"
        )
    profile = report.get("profile")
    if not isinstance(profile, dict) or profile.get("sha256") != profile_sha256:
        raise p0.P0ProtocolError(
            "PROFILE_DIGEST_MISMATCH", "MATLAB transition decode profile drift"
        )
    if report.get("status") != "PASS":
        raise p0.P0ProtocolError(
            "LIVE_DECODE_FAILED", "MATLAB measured decode did not PASS"
        )
    records = report.get("records")
    if not isinstance(records, list) or len(records) != 7:
        raise p0.P0ProtocolError(
            "TRANSITION_DECODE_SCHEMA", "decode report requires seven records"
        )

    expected_names = [
        "Priming.bin",
        "Transition.bin",
        *[f"Packet_{index}.bin" for index in range(5)],
    ]
    expected_roles = ["priming", "transition", *(["measured"] * 5)]
    expected_indices = [-1, -1, 0, 1, 2, 3, 4]
    transport_entries = [priming_transport, transition_transport, *measured_transport]
    priming_raw: bytes | None = None
    transition_raw: bytes | None = None
    measured_raw: list[bytes] = []
    priming_metadata: dict[str, Any] | None = None
    transition_metadata: dict[str, Any] | None = None
    measured_metadata: list[dict[str, Any]] = []

    for position, (record, capture_name, expected_role, expected_index, transport) in enumerate(
        zip(
            records,
            expected_names,
            expected_roles,
            expected_indices,
            transport_entries,
        )
    ):
        if (
            not isinstance(record, dict)
            or record.get("role") != expected_role
            or int(record.get("measured_index", -99)) != expected_index
            or record.get("capture_name") != capture_name
        ):
            raise p0.P0ProtocolError(
                "TRANSITION_DECODE_MAPPING",
                f"decode record {position} mapping mismatch",
            )
        capture_path = capture_dir / capture_name
        if (
            int(record.get("capture_size_bytes", -1)) != 2904
            or record.get("capture_sha256") != transport["capture_sha256"]
            or p0.sha256_file(capture_path) != transport["capture_sha256"]
        ):
            raise p0.P0ProtocolError(
                "LIVE_CAPTURE_PROVENANCE",
                f"{capture_name} capture provenance mismatch",
            )

        diagnostic_role = position in (0, 1)
        if diagnostic_role and record.get("status") == "NR_CRC_FAIL_DIAGNOSTIC":
            nr_crc_pass = (
                record.get("transport_block_crc_pass") is True
                and int(record.get("transport_block_crc_remainder", -1)) == 0
                and _all_zero(record.get("code_block_crc_errors"))
            )
            if nr_crc_pass or record.get("decoded_output") not in (None, ""):
                raise p0.P0ProtocolError(
                    "LIVE_DECODE_FAILED",
                    f"{capture_name} diagnostic record contradicts its NR CRC status",
                )
            metadata = {
                "status": "NR_CRC_FAIL_DIAGNOSTIC",
                "nr_tb_crc_pass": False,
                "decoded_tb_bytes": 0,
                "decoded_tb_sha256": None,
                "classification": "unavailable_due_nr_crc",
                "assembler_eligible": False,
            }
            if position == 0:
                priming_metadata = metadata
            else:
                transition_metadata = metadata
            continue

        if (
            record.get("status") != "DECODED"
            or record.get("transport_block_crc_pass") is not True
            or int(record.get("transport_block_crc_remainder", -1)) != 0
            or not _all_zero(record.get("code_block_crc_errors"))
            or int(record.get("decoded_tb_bits", -1)) != p0.TB_SIZE * 8
            or int(record.get("decoded_tb_bytes", -1)) != p0.TB_SIZE
            or record.get("decoded_output") != capture_name
        ):
            raise p0.P0ProtocolError(
                "LIVE_DECODE_FAILED", f"{capture_name} lacks a strict decoded TB"
            )
        decoded_path = matlab_output_dir / capture_name
        if not decoded_path.is_file() or decoded_path.stat().st_size != p0.TB_SIZE:
            raise p0.P0ProtocolError("DECODED_TB_MISSING", str(decoded_path))
        raw = decoded_path.read_bytes()
        decoded_hash = p0.sha256_bytes(raw)
        if record.get("decoded_tb_sha256") != decoded_hash:
            raise p0.P0ProtocolError(
                "DECODED_TB_HASH", f"{capture_name} decoded hash mismatch"
            )
        metadata = {
            "status": "DECODED",
            "nr_tb_crc_pass": True,
            "decoded_tb_bytes": p0.TB_SIZE,
            "decoded_tb_sha256": decoded_hash,
        }
        if position == 0:
            priming_raw = raw
            priming_metadata = metadata
        elif position == 1:
            transition_raw = raw
            transition_metadata = metadata
        else:
            measured_raw.append(raw)
            measured_metadata.append(metadata)

    if (
        priming_metadata is None
        or transition_metadata is None
        or len(measured_raw) != 5
    ):
        raise p0.P0ProtocolError(
            "TRANSITION_DECODE_SCHEMA", "incomplete transition diagnostic records"
        )
    return (
        priming_raw,
        transition_raw,
        measured_raw,
        priming_metadata,
        transition_metadata,
        measured_metadata,
        p0.sha256_file(report_path),
    )


def validate_and_assemble_transition_live_rx6(
    *,
    campaign: p0.AtomicCampaign,
    profile: dict[str, Any],
    profile_sha256: str,
    capture_dir: Path,
    transport_receive_manifest: Path,
    matlab_output_dir: Path,
) -> dict[str, Any]:
    """Close the transition diagnostic while assembling measured TBs only."""

    (
        priming_transport,
        transition_transport,
        measured_transport,
    ) = _verify_transition_transport_manifest(
        capture_dir=capture_dir, manifest_path=transport_receive_manifest
    )
    (
        priming_raw,
        transition_raw,
        measured_raw,
        priming_decode,
        transition_decode,
        measured_decode,
        decode_report_sha256,
    ) = _verify_transition_matlab_decode(
        capture_dir=capture_dir,
        matlab_output_dir=matlab_output_dir,
        profile_sha256=profile_sha256,
        priming_transport=priming_transport,
        transition_transport=transition_transport,
        measured_transport=measured_transport,
    )

    if priming_raw is None:
        priming_classification = "unavailable_due_nr_crc"
    else:
        priming = p0.validate_transport_block(priming_raw)
        if priming.classification != "priming":
            raise p0.P0ProtocolError(
                "PRIMING_IDENTITY_MISMATCH",
                "Priming.bin decoded as an ordinary data chunk",
            )
        if p0.sha256_bytes(priming.payload) != profile["priming"]["payload_sha256"]:
            raise p0.P0ProtocolError(
                "PRIMING_PAYLOAD_MISMATCH",
                "priming payload is not canonical fixture chunk 0",
            )
        priming_classification = "priming"

    measured = p0.validate_live_measured_sequence(measured_raw)
    _, canonical_measured = p0.build_fixture_transport_blocks()
    canonical_transition_raw = canonical_measured[2]
    canonical_transition_sha256 = p0.sha256_bytes(canonical_transition_raw)
    if transition_raw is None:
        transition_classification = "unavailable_due_nr_crc"
        transition_canonical_chunk2_exact: bool | None = None
        transition_decoded_chunk_index: int | None = None
    else:
        transition = p0.validate_transport_block(transition_raw)
        if transition.classification != "data" or transition.header.chunk_index != 2:
            raise p0.P0ProtocolError(
                "TRANSITION_IDENTITY_MISMATCH",
                "Transition.bin must decode as canonical data chunk 2",
            )
        if transition.raw != canonical_transition_raw or transition.raw != measured[2].raw:
            raise p0.P0ProtocolError(
                "TRANSITION_CANONICAL_MISMATCH",
                "Transition.bin is not the exact canonical Chunk 2 duplicate",
            )
        transition_classification = "data"
        transition_canonical_chunk2_exact = True
        transition_decoded_chunk_index = transition.header.chunk_index

    isolation_prefix = Path("isolated_assembly")
    assembly_profile = p0.sanitized_assembly_profile(profile_sha256)
    assembly_profile_path = campaign.write_json(
        isolation_prefix / "assembly_profile.json", assembly_profile
    )
    decoded_dir = campaign.partial_directory / isolation_prefix / "decoded_valid_TBs"
    measured_manifest: list[dict[str, Any]] = []
    for attempt_index, block in enumerate(measured):
        chunk_index = block.header.chunk_index
        campaign.write_bytes(
            isolation_prefix / "decoded_valid_TBs" / f"Chunk_{chunk_index}.bin",
            block.raw,
        )
        measured_manifest.append(
            {
                "packet_index": attempt_index,
                "capture": f"Packet_{attempt_index}.bin",
                "transport": measured_transport[attempt_index],
                "decode": {
                    **measured_decode[attempt_index],
                    "classification": "data",
                    "decoded_chunk_index": chunk_index,
                    "decoded_file_id": block.header.file_id.hex(),
                    "payload_length": block.header.payload_length,
                },
            }
        )

    transition_manifest_decode = {
        **transition_decode,
        "classification": transition_classification,
        "assembler_eligible": False,
        "expected_chunk_index": 2,
        "decoded_chunk_index": transition_decoded_chunk_index,
        "canonical_chunk2_tb_sha256": canonical_transition_sha256,
        "canonical_chunk2_exact": transition_canonical_chunk2_exact,
    }
    sanitized_manifest = {
        "schema_version": 1,
        "profile_digest_identifier": profile_sha256,
        "priming": {
            "packet_index": None,
            "capture": "Priming.bin",
            "transport": priming_transport,
            "decode": {
                **priming_decode,
                "classification": priming_classification,
                "assembler_eligible": False,
            },
        },
        "transition": {
            "packet_index": None,
            "capture": "Transition.bin",
            "transport": transition_transport,
            "decode": transition_manifest_decode,
        },
        "measured": measured_manifest,
        "statistics": {
            "priming_transport": {"planned": 1, "complete": 1},
            "transition_transport": {"planned": 1, "complete": 1},
            "measured_transport": {"planned": 5, "complete": 5},
            "priming_decode": {
                "planned": 1,
                "completed": int(priming_raw is not None),
                "crc_failed_diagnostic": int(priming_raw is None),
            },
            "transition_decode": {
                "planned": 1,
                "completed": int(transition_raw is not None),
                "crc_failed_diagnostic": int(transition_raw is None),
            },
            "measured_decode": {"planned": 5, "completed": 5},
        },
    }
    received_manifest_path = campaign.write_json(
        isolation_prefix / "received_manifest.json", sanitized_manifest
    )
    assembled_path = (
        campaign.partial_directory
        / isolation_prefix
        / "recovered"
        / "fixture.bin"
    )
    assembly = p0.assemble_anti_copy(
        assembly_profile_path=assembly_profile_path,
        received_manifest_path=received_manifest_path,
        decoded_tbs_dir=decoded_dir,
        output_path=assembled_path,
    )
    if assembly.sha256 != p0.FIXTURE_SHA256 or assembly.size_bytes != p0.FIXTURE_SIZE:
        raise p0.P0ProtocolError("ASSEMBLY_GATE", "fixture exact reconstruction failed")
    expected_decoded_names = [f"Chunk_{index}.bin" for index in range(5)]
    actual_decoded_names = sorted(
        path.name for path in decoded_dir.iterdir() if path.is_file()
    )
    if actual_decoded_names != expected_decoded_names or assembly.exact_duplicate_count != 0:
        raise p0.P0ProtocolError(
            "TRANSITION_IN_ASSEMBLER",
            "transition duplicate entered the measured-only assembly boundary",
        )

    gate = {
        "schema_version": 1,
        "gate": "HELIX_P0_LIVE_RX6_TRANSITION_DIAGNOSTIC_AND_ANTI_COPY",
        "status": "PASS",
        "profile_sha256": profile_sha256,
        "decode_report_sha256": decode_report_sha256,
        "priming_classification": priming_classification,
        "priming_excluded_from_assembler": True,
        "transition_transport_complete": True,
        "transition_nr_crc_pass": transition_raw is not None,
        "transition_classification": transition_classification,
        "transition_canonical_chunk2_exact": transition_canonical_chunk2_exact,
        "transition_canonical_chunk2_tb_sha256": canonical_transition_sha256,
        "transition_excluded_from_assembler": True,
        "measured_attempt_chunk_mapping": [
            {
                "attempt_index": index,
                "decoded_chunk_index": block.header.chunk_index,
            }
            for index, block in enumerate(measured)
        ],
        "strict_measured_decode": {"planned": 5, "completed": 5},
        "decoded_valid_tbs": 5,
        "assembly_exact_duplicate_count": assembly.exact_duplicate_count,
        "assembled_size_bytes": assembly.size_bytes,
        "assembled_sha256": assembly.sha256,
        "fixture_sha256_exact": assembly.sha256 == p0.FIXTURE_SHA256,
        "hardware_accessed": False,
        "transmitted_waveforms": 0,
    }
    campaign.write_json("transition_rx6_gate.json", gate)
    return gate


def prepare_sequence(arguments: argparse.Namespace) -> Path:
    repo = arguments.repo.resolve()
    profile_path = arguments.profile.resolve()
    _, profile_sha256 = _verify_profile(profile_path, arguments.profile_sha256)
    fixture_dir = arguments.fixture_campaign.resolve()
    fixture_success = _load_object(fixture_dir / "SUCCESS.json")
    if (
        fixture_success.get("status") != "SUCCESS"
        or fixture_success.get("profile_sha256") != profile_sha256
        or fixture_success.get("hardware_accessed") is not False
        or fixture_success.get("transmitted_waveforms") != 0
    ):
        raise p0.P0ProtocolError("FIXTURE_CAMPAIGN", "fixture campaign is not pinned PASS")

    source_names = ["Priming", *[f"Packet_{index}" for index in range(5)]]
    campaign = p0.AtomicCampaign(arguments.output_directory)
    try:
        campaign.write_bytes("pinned_profile.json", profile_path.read_bytes())
        campaign.write_bytes(
            "assembly_profile.json", (fixture_dir / "assembly_profile.json").read_bytes()
        )
        campaign.write_bytes(
            "fixture_manifest.json", (fixture_dir / "fixture_manifest.json").read_bytes()
        )
        for name in source_names:
            source = fixture_dir / "transport_blocks" / f"{name}.tb"
            raw = source.read_bytes()
            if len(raw) != p0.TB_SIZE:
                raise p0.P0ProtocolError("INVALID_TB_LENGTH", str(source))
            p0.validate_transport_block(raw)
            campaign.write_bytes(f"tb/{name}.bin", raw)

        expression = (
            f"addpath('{_matlab_string(repo / 'matlab')}');"
            f"p0_prepare_sequence('{_matlab_string(profile_path)}',"
            f"'{_matlab_string(campaign.partial_directory.resolve())}');"
        )
        completed = _run_matlab_once(repo=repo, expression=expression)
        _write_matlab_log(campaign, completed)
        if completed.returncode != 0:
            raise p0.P0ProtocolError(
                "MATLAB_PREPARE_FAILED", f"MATLAB exited {completed.returncode}"
            )

        gate = _load_object(campaign.partial_directory / "canonical_tx_gate.json")
        if gate.get("status") != "PASS" or gate.get("gate") != "HELIX_P0_CANONICAL_TX7_2X_BIT_EXACT":
            raise p0.P0ProtocolError("CANONICAL_GATE", "canonical gate did not PASS")
        checks = gate.get("checks")
        if not isinstance(checks, dict) or not checks or not all(value is True for value in checks.values()):
            raise p0.P0ProtocolError("CANONICAL_GATE", "one or more exact checks failed")
        manifest_path = campaign.partial_directory / "sequence_manifest.json"
        sequence = _load_object(manifest_path)
        sequence_summary = _verify_sequence_manifest(
            repo=repo,
            partial=campaign.partial_directory,
            manifest=sequence,
            profile_sha256=profile_sha256,
        )
        _fsync_matlab_outputs(campaign.partial_directory)
        return campaign.finalize_success(
            {
                "stage": "canonical_tx7_2x_and_sequence_prepare",
                "profile_sha256": profile_sha256,
                "canonical_gate_sha256": p0.sha256_file(
                    campaign.partial_directory / "canonical_tx_gate.json"
                ),
                "sequence_manifest_sha256": p0.sha256_file(manifest_path),
                **sequence_summary,
                "matlab_batch_processes": 1,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(failure_stage="canonical_tx7_2x_and_sequence_prepare", message=str(error))
        raise


def historical_rx6(arguments: argparse.Namespace) -> Path:
    repo = arguments.repo.resolve()
    profile_path = arguments.profile.resolve()
    profile, profile_sha256 = _verify_profile(profile_path, arguments.profile_sha256)
    campaign = p0.AtomicCampaign(arguments.output_directory)
    try:
        campaign.write_bytes("pinned_profile.json", profile_path.read_bytes())
        report_path = campaign.partial_directory / "historical_rx6_gate.json"
        expression = (
            f"addpath('{_matlab_string(repo / 'matlab')}');"
            f"p0_historical_rx6_gate('{_matlab_string(profile_path)}',"
            f"'{_matlab_string(report_path.resolve())}');"
        )
        completed = _run_matlab_once(repo=repo, expression=expression)
        _write_matlab_log(campaign, completed)
        if completed.returncode != 0:
            raise p0.P0ProtocolError(
                "MATLAB_HISTORICAL_FAILED", f"MATLAB exited {completed.returncode}"
            )
        report = _load_object(report_path)
        expected = profile["historical_rx6"]
        capture = report.get("capture")
        decode = report.get("decode")
        checks = report.get("checks")
        if not isinstance(capture, dict) or not isinstance(decode, dict) or not isinstance(checks, dict):
            raise p0.P0ProtocolError("HISTORICAL_GATE", "report sections are missing")
        required = (
            ("status", report.get("status"), "PASS"),
            ("capture.size_bytes", capture.get("size_bytes"), int(expected["capture_size_bytes"])),
            ("decode.decoded_tb_bits", decode.get("decoded_tb_bits"), int(expected["decoded_tb_bits"])),
            ("decode.decoded_tb_bytes", decode.get("decoded_tb_bytes"), int(expected["decoded_tb_bytes"])),
            ("decode.decoded_tb_sha256", decode.get("decoded_tb_sha256"), str(expected["canonical_tb_sha256"])),
        )
        for key, actual, wanted in required:
            if actual != wanted:
                raise p0.P0ProtocolError(
                    "HISTORICAL_GATE", f"{key}: expected {wanted!r}, got {actual!r}"
                )
        if (
            decode.get("transport_block_crc_remainder") != 0
            or checks.get("canonical_bytes_exact") is not True
            or not checks
            or not all(value is True for value in checks.values())
        ):
            raise p0.P0ProtocolError("HISTORICAL_GATE", "CRC/exact-byte gate failed")
        _fsync_matlab_outputs(campaign.partial_directory)
        return campaign.finalize_success(
            {
                "stage": "historical_rx6_decode_gate",
                "profile_sha256": profile_sha256,
                "historical_gate_sha256": p0.sha256_file(report_path),
                "matlab_batch_processes": 1,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(failure_stage="historical_rx6_decode_gate", message=str(error))
        raise


def live_rx6(arguments: argparse.Namespace) -> Path:
    """Decode an already captured P0 1+5 set and close the host-only gates."""

    repo = arguments.repo.resolve()
    profile_path = arguments.profile.resolve()
    profile, profile_sha256 = _verify_profile(profile_path, arguments.profile_sha256)
    capture_dir = arguments.capture_directory.resolve()
    receive_manifest = arguments.transport_receive_manifest.resolve()
    campaign = p0.AtomicCampaign(arguments.output_directory)
    try:
        campaign.write_bytes("pinned_profile.json", profile_path.read_bytes())
        matlab_output = campaign.partial_directory / "matlab_decode"
        expression = (
            f"addpath('{_matlab_string(repo / 'matlab')}');"
            f"p0_decode_rx6_batch('{_matlab_string(profile_path)}',"
            f"'{_matlab_string(capture_dir)}',"
            f"'{_matlab_string(matlab_output.resolve())}');"
        )
        completed = _run_matlab_once(repo=repo, expression=expression)
        _write_matlab_log(campaign, completed)
        if completed.returncode != 0:
            raise p0.P0ProtocolError(
                "MATLAB_LIVE_DECODE_FAILED", f"MATLAB exited {completed.returncode}"
            )
        _fsync_matlab_outputs(matlab_output)
        gate = validate_and_assemble_live_rx6(
            campaign=campaign,
            profile=profile,
            profile_sha256=profile_sha256,
            capture_dir=capture_dir,
            transport_receive_manifest=receive_manifest,
            matlab_output_dir=matlab_output,
        )
        return campaign.finalize_success(
            {
                "stage": "live_rx6_protocol_and_anti_copy",
                "profile_sha256": profile_sha256,
                "live_rx6_gate_sha256": p0.sha256_file(
                    campaign.partial_directory / "live_rx6_gate.json"
                ),
                "assembled_sha256": gate["assembled_sha256"],
                "priming_excluded_from_assembler": True,
                "matlab_batch_processes": 1,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(failure_stage="live_rx6_protocol_and_anti_copy", message=str(error))
        raise


def transition_live_rx6(arguments: argparse.Namespace) -> Path:
    """Decode an already captured fixed 1+1+5 transition diagnostic set."""

    repo = arguments.repo.resolve()
    profile_path = arguments.profile.resolve()
    profile, profile_sha256 = _verify_profile(profile_path, arguments.profile_sha256)
    capture_dir = arguments.capture_directory.resolve()
    receive_manifest = arguments.transport_receive_manifest.resolve()
    campaign = p0.AtomicCampaign(arguments.output_directory)
    try:
        campaign.write_bytes("pinned_profile.json", profile_path.read_bytes())
        matlab_output = campaign.partial_directory / "matlab_decode"
        expression = (
            f"addpath('{_matlab_string(repo / 'matlab')}');"
            f"p0_decode_rx6_batch('{_matlab_string(profile_path)}',"
            f"'{_matlab_string(capture_dir)}',"
            f"'{_matlab_string(matlab_output.resolve())}',"
            "'Mode','transition-diagnostic');"
        )
        completed = _run_matlab_once(repo=repo, expression=expression)
        _write_matlab_log(campaign, completed)
        if completed.returncode != 0:
            raise p0.P0ProtocolError(
                "MATLAB_TRANSITION_DECODE_FAILED",
                f"MATLAB exited {completed.returncode}",
            )
        _fsync_matlab_outputs(matlab_output)
        gate = validate_and_assemble_transition_live_rx6(
            campaign=campaign,
            profile=profile,
            profile_sha256=profile_sha256,
            capture_dir=capture_dir,
            transport_receive_manifest=receive_manifest,
            matlab_output_dir=matlab_output,
        )
        return campaign.finalize_success(
            {
                "stage": "live_rx6_transition_diagnostic_and_anti_copy",
                "profile_sha256": profile_sha256,
                "transition_rx6_gate_sha256": p0.sha256_file(
                    campaign.partial_directory / "transition_rx6_gate.json"
                ),
                "assembled_sha256": gate["assembled_sha256"],
                "priming_excluded_from_assembler": True,
                "transition_excluded_from_assembler": True,
                "matlab_batch_processes": 1,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(
                failure_stage="live_rx6_transition_diagnostic_and_anti_copy",
                message=str(error),
            )
        raise


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    subparsers = parser.add_subparsers(dest="stage", required=True)
    prepare = subparsers.add_parser("prepare-sequence")
    prepare.add_argument("--profile", type=Path, required=True)
    prepare.add_argument("--profile-sha256", required=True)
    prepare.add_argument("--fixture-campaign", type=Path, required=True)
    prepare.add_argument("--output-directory", type=Path, required=True)
    historical = subparsers.add_parser("historical-rx6")
    historical.add_argument("--profile", type=Path, required=True)
    historical.add_argument("--profile-sha256", required=True)
    historical.add_argument("--output-directory", type=Path, required=True)
    live = subparsers.add_parser("live-rx6")
    live.add_argument("--profile", type=Path, required=True)
    live.add_argument("--profile-sha256", required=True)
    live.add_argument("--capture-directory", type=Path, required=True)
    live.add_argument("--transport-receive-manifest", type=Path, required=True)
    live.add_argument("--output-directory", type=Path, required=True)
    transition = subparsers.add_parser("live-rx6-transition-diagnostic")
    transition.add_argument("--profile", type=Path, required=True)
    transition.add_argument("--profile-sha256", required=True)
    transition.add_argument("--capture-directory", type=Path, required=True)
    transition.add_argument("--transport-receive-manifest", type=Path, required=True)
    transition.add_argument("--output-directory", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    if arguments.stage == "prepare-sequence":
        output = prepare_sequence(arguments)
    elif arguments.stage == "historical-rx6":
        output = historical_rx6(arguments)
    elif arguments.stage == "live-rx6":
        output = live_rx6(arguments)
    else:
        output = transition_live_rx6(arguments)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
