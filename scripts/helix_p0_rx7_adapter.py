#!/usr/bin/env python3
"""Fail-closed RX7.2x decoded-TB receipt to frozen HELIX P0 adapter.

The adapter is deliberately host-only.  It does not invoke MATLAB, open an
RFSoC connection, transmit a waveform, or define a new application wire
format.  The only accepted application bytes are transport blocks validated
by :mod:`helix_p0_protocol` using the existing ``HLXAPPV1``/``HLXPRMV1``
contract.

Input is a self-contained receipt bundle.  Every referenced file must be a
non-symlink, bundle-relative path with a pinned size and SHA-256.  The receipt
links each 97,440-byte RX7.2x grid to one 2,688-byte decoded transport block,
its NR CRC result, and the runner/analyzer/profile/MAT provenance.  Decoded
wire ``chunk_index`` values, never filenames or JSON list order, drive the
assembly.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
from pathlib import Path
from typing import Any, Sequence

import helix_p0_protocol as p0


RECEIPT_SCHEMA_VERSION = 1
RECEIPT_CONTRACT = "HELIX_P0_RX7_2X_DECODED_TB_RECEIPT_V1"
OFFLINE_RECEIPT_CONTRACT = "HELIX_P0_RX7_2X_OFFLINE_RX_DISABLED_RECEIPT_V2"
RX_SPLIT = "SPLIT7_2x"
TX_SPLIT = "SPLIT7_2x"
GRID_BYTES = 97_440
GRID_COMPLEX_SAMPLES = 24_360
ACTIVE_SUBCARRIERS = 1_740
SYMBOLS_PER_SLOT = 14
RF_CENTER_MHZ = 4_900
BANDWIDTH_MODE = "BW_MODE_LOW"
MODULATION = "QPSK"
N_RE = 145
CODE_RATE_X1024 = 490


@dataclasses.dataclass(frozen=True)
class ReceiptArtifact:
    path: Path
    relative_path: str
    sha256: str
    size_bytes: int


@dataclasses.dataclass(frozen=True)
class ReceiptAttempt:
    attempt_index: int
    analyzer_packet_index: int
    role: str
    expected_chunk_index: int | None
    grid: ReceiptArtifact
    decoded_tb: ReceiptArtifact
    raw: bytes
    block: p0.ValidatedTransportBlock
    attempt_id: str | None = None


@dataclasses.dataclass(frozen=True)
class ValidatedReceipt:
    receipt_sha256: str
    profile_id: str
    provenance: dict[str, ReceiptArtifact]
    expected_file: dict[str, Any]
    attempts: tuple[ReceiptAttempt, ...]
    priming: ReceiptAttempt | None
    ordered_blocks: tuple[p0.ValidatedTransportBlock, ...]
    exact_duplicate_count: int
    assembled: bytes
    receipt_contract: str = RECEIPT_CONTRACT
    priming_control: dict[str, Any] | None = None


def _load_object(path: Path, code: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise p0.P0ProtocolError(code, f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise p0.P0ProtocolError(code, f"{path} must contain a JSON object")
    return value


def _require_object(value: Any, field: str, code: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise p0.P0ProtocolError(code, f"{field} must be an object")
    return value


def _require_list(value: Any, field: str, code: str) -> list[Any]:
    if not isinstance(value, list):
        raise p0.P0ProtocolError(code, f"{field} must be an array")
    return value


def _require_integer(value: Any, field: str, code: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise p0.P0ProtocolError(code, f"{field} must be an integer")
    return value


def _require_sha256(value: Any, field: str, code: str) -> str:
    if not isinstance(value, str):
        raise p0.P0ProtocolError(code, f"{field} must be a SHA-256 string")
    digest = value.lower()
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        raise p0.P0ProtocolError(code, f"{field} must contain 64 hexadecimal characters")
    return digest


def _require_value(actual: Any, expected: Any, field: str, code: str) -> None:
    if actual != expected:
        raise p0.P0ProtocolError(
            code, f"{field} expected {expected!r}, received {actual!r}"
        )


def _resolve_artifact(
    *, bundle_root: Path, value: Any, field: str, required_size: int | None = None
) -> ReceiptArtifact:
    descriptor = _require_object(value, field, "RECEIPT_ARTIFACT")
    relative_text = descriptor.get("path")
    if not isinstance(relative_text, str) or not relative_text:
        raise p0.P0ProtocolError(
            "RECEIPT_ARTIFACT", f"{field}.path must be a non-empty string"
        )
    relative = Path(relative_text)
    if relative.is_absolute() or ".." in relative.parts:
        raise p0.P0ProtocolError(
            "RECEIPT_PATH", f"{field}.path must be bundle-relative: {relative_text}"
        )
    candidate = bundle_root / relative
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(bundle_root)
    except (OSError, ValueError) as error:
        raise p0.P0ProtocolError(
            "RECEIPT_PATH", f"{field}.path escapes or is missing: {relative_text}"
        ) from error
    if candidate.is_symlink() or not resolved.is_file():
        raise p0.P0ProtocolError(
            "RECEIPT_PATH", f"{field}.path must name a regular non-symlink file"
        )
    recorded_size = _require_integer(
        descriptor.get("size_bytes"), f"{field}.size_bytes", "RECEIPT_SIZE"
    )
    if recorded_size < 0:
        raise p0.P0ProtocolError("RECEIPT_SIZE", f"{field}.size_bytes is negative")
    actual_size = resolved.stat().st_size
    if recorded_size != actual_size:
        raise p0.P0ProtocolError(
            "RECEIPT_SIZE",
            f"{field} records {recorded_size} bytes but file has {actual_size}",
        )
    if required_size is not None and actual_size != required_size:
        raise p0.P0ProtocolError(
            "RECEIPT_SIZE", f"{field} must be exactly {required_size} bytes"
        )
    recorded_hash = _require_sha256(
        descriptor.get("sha256"), f"{field}.sha256", "RECEIPT_HASH"
    )
    actual_hash = p0.sha256_file(resolved)
    if recorded_hash != actual_hash:
        raise p0.P0ProtocolError(
            "RECEIPT_HASH",
            f"{field} records {recorded_hash} but file hashes to {actual_hash}",
        )
    return ReceiptArtifact(
        path=resolved,
        relative_path=relative.as_posix(),
        sha256=actual_hash,
        size_bytes=actual_size,
    )


def _validate_profile(
    profile: dict[str, Any], *, profile_id: str, tx_reference_sha256: str
) -> None:
    _require_value(profile.get("schema_version"), 1, "profile.schema_version", "PROFILE_CONTRACT")
    _require_value(profile.get("profile_id"), profile_id, "profile.profile_id", "PROFILE_CONTRACT")
    rf = _require_object(profile.get("rf"), "profile.rf", "PROFILE_CONTRACT")
    phy = _require_object(profile.get("phy"), "profile.phy", "PROFILE_CONTRACT")
    expected = {
        "rf.center_frequency_mhz": (rf.get("center_frequency_mhz"), RF_CENTER_MHZ),
        "phy.bandwidth_mode": (phy.get("bandwidth_mode"), BANDWIDTH_MODE),
        "phy.modulation": (phy.get("modulation"), MODULATION),
        "phy.n_re": (phy.get("n_re"), N_RE),
        "phy.active_subcarriers": (phy.get("active_subcarriers"), ACTIVE_SUBCARRIERS),
        "phy.code_rate_x1024": (phy.get("code_rate_x1024"), CODE_RATE_X1024),
        "phy.tx_split": (phy.get("tx_split"), TX_SPLIT),
        "phy.rx_split": (phy.get("rx_split"), RX_SPLIT),
        "phy.expected_rx_bytes": (phy.get("expected_rx_bytes"), GRID_BYTES),
    }
    for field, (actual, wanted) in expected.items():
        _require_value(actual, wanted, field, "PROFILE_CONTRACT")
    artifacts = _require_object(
        profile.get("artifacts"), "profile.artifacts", "PROFILE_CONTRACT"
    )
    mat_reference = _require_object(
        artifacts.get("mat_reference"),
        "profile.artifacts.mat_reference",
        "PROFILE_CONTRACT",
    )
    _require_value(
        str(mat_reference.get("sha256", "")).lower(),
        tx_reference_sha256,
        "profile.artifacts.mat_reference.sha256",
        "PROFILE_CONTRACT",
    )


def _validate_runner_manifest(
    manifest: dict[str, Any],
    *,
    attempt_count: int,
    analyzer_sha256: str,
    profile_sha256: str,
    tx_reference_sha256: str,
) -> None:
    schema_version = _require_integer(
        manifest.get("schema_version"), "manifest.schema_version", "MANIFEST_CONTRACT"
    )
    if schema_version < 5:
        raise p0.P0ProtocolError(
            "MANIFEST_CONTRACT", "manifest.schema_version must be at least 5"
        )
    rf = _require_object(manifest.get("rf"), "manifest.rf", "MANIFEST_CONTRACT")
    phy = _require_object(manifest.get("phy"), "manifest.phy", "MANIFEST_CONTRACT")
    capture = _require_object(
        manifest.get("capture"), "manifest.capture", "MANIFEST_CONTRACT"
    )
    control = _require_object(
        manifest.get("control"), "manifest.control", "MANIFEST_CONTRACT"
    )
    provenance = _require_object(
        control.get("provenance"),
        "manifest.control.provenance",
        "MANIFEST_CONTRACT",
    )
    expected = {
        "manifest.rf.center_frequency_mhz": (rf.get("center_frequency_mhz"), RF_CENTER_MHZ),
        "manifest.phy.bandwidth_mode": (phy.get("bandwidth_mode"), BANDWIDTH_MODE),
        "manifest.phy.modulation": (phy.get("modulation"), MODULATION),
        "manifest.phy.n_re": (phy.get("n_re"), N_RE),
        "manifest.phy.code_rate_x1024": (
            phy.get("code_rate_x1024", phy.get("rate_x1024")),
            CODE_RATE_X1024,
        ),
        "manifest.phy.tx_split": (phy.get("tx_split"), TX_SPLIT),
        "manifest.phy.rx_split": (phy.get("rx_split"), RX_SPLIT),
        "manifest.capture.status": (capture.get("status"), "complete"),
        "manifest.capture.expected_rx_bytes_per_packet": (
            capture.get("expected_rx_bytes_per_packet"),
            GRID_BYTES,
        ),
        "manifest.capture.rx_bytes_per_packet": (
            capture.get("rx_bytes_per_packet"),
            GRID_BYTES,
        ),
        "manifest.capture.requested_packets": (
            capture.get("requested_packets"),
            attempt_count,
        ),
        "manifest.capture.received_packets": (
            capture.get("received_packets"),
            attempt_count,
        ),
        "manifest.capture.receive_failures": (capture.get("receive_failures"), 0),
        "manifest.control.provenance.post_decoder_sha256": (
            str(provenance.get("post_decoder_sha256", "")).lower(),
            analyzer_sha256,
        ),
        "manifest.control.provenance.mat_reference_sha256": (
            str(provenance.get("mat_reference_sha256", "")).lower(),
            tx_reference_sha256,
        ),
        "manifest.control.provenance.waveform_profile_sha256": (
            str(provenance.get("waveform_profile_sha256", "")).lower(),
            profile_sha256,
        ),
    }
    for field, (actual, wanted) in expected.items():
        _require_value(actual, wanted, field, "MANIFEST_CONTRACT")


def _validate_analyzer_summary(
    summary: dict[str, Any],
    *,
    attempts: Sequence[ReceiptAttempt],
    analyzer_sha256: str,
    tx_reference_sha256: str,
    offline_v2: bool = False,
) -> None:
    _require_value(summary.get("schema_version"), 1, "summary.schema_version", "ANALYZER_SUMMARY")
    _require_value(
        summary.get("analyzer"),
        "p0_decode_rx7_2x" if offline_v2 else "analyze_runner_split7_2x",
        "summary.analyzer",
        "ANALYZER_SUMMARY",
    )
    configuration = _require_object(
        summary.get("configuration"), "summary.configuration", "ANALYZER_SUMMARY"
    )
    totals = _require_object(summary.get("totals"), "summary.totals", "ANALYZER_SUMMARY")
    expected = {
        "summary.configuration.rx_split": (configuration.get("rx_split"), RX_SPLIT),
        "summary.configuration.tx_split": (configuration.get("tx_split"), TX_SPLIT),
        "summary.configuration.modulation": (configuration.get("modulation"), MODULATION),
        "summary.configuration.n_re": (configuration.get("n_re"), N_RE),
        "summary.configuration.code_rate_x1024": (
            configuration.get("code_rate_x1024"),
            CODE_RATE_X1024,
        ),
        "summary.configuration.active_subcarriers": (
            configuration.get("active_subcarriers"),
            ACTIVE_SUBCARRIERS,
        ),
        "summary.configuration.symbols_per_slot": (
            configuration.get("symbols_per_slot"),
            SYMBOLS_PER_SLOT,
        ),
        "summary.configuration.expected_grid_bytes": (
            configuration.get("expected_grid_bytes"),
            GRID_BYTES,
        ),
        "summary.configuration.transport_block_bits": (
            configuration.get("transport_block_bits"),
            p0.TB_SIZE * 8,
        ),
        "summary.configuration.analyzer_sha256": (
            str(configuration.get("analyzer_sha256", "")).lower(),
            analyzer_sha256,
        ),
        "summary.configuration.tx_reference_sha256": (
            str(configuration.get("tx_reference_sha256", "")).lower(),
            tx_reference_sha256,
        ),
        "summary.totals.packets_decoded": (totals.get("packets_decoded"), len(attempts)),
        "summary.totals.packets_failed": (totals.get("packets_failed"), 0),
        "summary.totals.all_decoded_crc_pass": (
            totals.get("all_decoded_crc_pass"),
            True,
        ),
        "summary.totals.delivery_complete": (totals.get("delivery_complete"), True),
    }
    for field, (actual, wanted) in expected.items():
        _require_value(actual, wanted, field, "ANALYZER_SUMMARY")

    packets = _require_list(summary.get("packets"), "summary.packets", "ANALYZER_SUMMARY")
    if len(packets) != len(attempts):
        raise p0.P0ProtocolError(
            "ANALYZER_SUMMARY", "summary packet count does not match receipt attempts"
        )
    by_index: dict[int, dict[str, Any]] = {}
    for raw_packet in packets:
        packet = _require_object(raw_packet, "summary packet", "ANALYZER_SUMMARY")
        index = _require_integer(
            packet.get("packet_index"), "summary packet_index", "ANALYZER_SUMMARY"
        )
        if index in by_index:
            raise p0.P0ProtocolError(
                "ANALYZER_SUMMARY", f"duplicate analyzer packet index {index}"
            )
        by_index[index] = packet
    for attempt in attempts:
        packet = by_index.get(attempt.analyzer_packet_index)
        if packet is None:
            raise p0.P0ProtocolError(
                "ANALYZER_SUMMARY",
                f"attempt {attempt.attempt_index} has no analyzer packet",
            )
        if offline_v2:
            descriptor = _require_object(packet.get("decoded_tb"), "summary decoded_tb", "ANALYZER_SUMMARY")
            for key, wanted in (("path", attempt.decoded_tb.relative_path),
                                ("size_bytes", p0.TB_SIZE), ("sha256", attempt.decoded_tb.sha256)):
                _require_value(descriptor.get(key), wanted, "summary.decoded_tb." + key, "ANALYZER_SUMMARY")
            _require_value(packet.get("attempt_id"), attempt.attempt_id, "summary.attempt_id", "ANALYZER_SUMMARY")
            _require_value(packet.get("code_block_crc_errors"), [0, 0, 0], "summary.CB_CRC", "NR_CRC_FAILED")
            if packet.get("nr_tb_crc_pass") is not True or packet.get("nr_tb_crc_remainder") != 0:
                raise p0.P0ProtocolError("NR_CRC_FAILED", "summary lacks actual TB CRC pass")
        packet_expected = {
            "status": (packet.get("status"), "decoded"),
            "raw_sha256": (str(packet.get("raw_sha256", "")).lower(), attempt.grid.sha256),
            "bytes": (packet.get("bytes"), GRID_BYTES),
            "expected_bytes": (packet.get("expected_bytes"), GRID_BYTES),
            "complex_samples": (packet.get("complex_samples"), GRID_COMPLEX_SAMPLES),
            "decoded_bits": (packet.get("decoded_bits"), p0.TB_SIZE * 8),
            "decoder_crc_error": (packet.get("decoder_crc_error"), False),
            "crc_pass": (packet.get("crc_pass"), True),
        }
        for name, (actual, wanted) in packet_expected.items():
            _require_value(
                actual,
                wanted,
                f"summary.packets[{attempt.analyzer_packet_index}].{name}",
                "ANALYZER_SUMMARY",
            )


def _all_crc_errors_zero(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(
            not isinstance(item, bool) and isinstance(item, (int, float)) and item == 0
            for item in value
        )
    )


def _validate_attempts(
    *, bundle_root: Path, values: Any, offline_v2: bool = False
) -> tuple[ReceiptAttempt, ...]:
    records = _require_list(values, "receipt.attempts", "ATTEMPT_SCHEMA")
    if not records:
        raise p0.P0ProtocolError("ATTEMPT_SCHEMA", "receipt.attempts is empty")
    attempts: list[ReceiptAttempt] = []
    seen_attempts: set[int] = set()
    seen_analyzer_packets: set[int] = set()
    for position, raw_record in enumerate(records):
        record = _require_object(
            raw_record, f"receipt.attempts[{position}]", "ATTEMPT_SCHEMA"
        )
        attempt_index = _require_integer(
            record.get("attempt_index"),
            f"attempts[{position}].attempt_index",
            "ATTEMPT_INDEX",
        )
        analyzer_packet_index = _require_integer(
            record.get("analyzer_packet_index"),
            f"attempts[{position}].analyzer_packet_index",
            "ATTEMPT_INDEX",
        )
        if attempt_index < 0 or attempt_index in seen_attempts:
            raise p0.P0ProtocolError(
                "ATTEMPT_INDEX", f"invalid or duplicate attempt_index {attempt_index}"
            )
        if analyzer_packet_index < 0 or analyzer_packet_index in seen_analyzer_packets:
            raise p0.P0ProtocolError(
                "ATTEMPT_INDEX",
                f"invalid or duplicate analyzer_packet_index {analyzer_packet_index}",
            )
        seen_attempts.add(attempt_index)
        seen_analyzer_packets.add(analyzer_packet_index)
        role = record.get("role")
        if role not in ("priming", "data"):
            raise p0.P0ProtocolError(
                "ATTEMPT_SCHEMA", f"attempt {attempt_index} has invalid role {role!r}"
            )
        expected_chunk_index = record.get("expected_chunk_index")
        if role == "priming":
            if expected_chunk_index is not None:
                raise p0.P0ProtocolError(
                    "ATTEMPT_SCHEMA", "priming expected_chunk_index must be null"
                )
        else:
            expected_chunk_index = _require_integer(
                expected_chunk_index,
                f"attempts[{position}].expected_chunk_index",
                "ATTEMPT_SCHEMA",
            )
            if expected_chunk_index < 0:
                raise p0.P0ProtocolError(
                    "ATTEMPT_SCHEMA", "data expected_chunk_index cannot be negative"
                )
        _require_value(
            record.get("decode_status"),
            "DECODED",
            f"attempts[{position}].decode_status",
            "DECODE_STATUS",
        )
        if (
            record.get("nr_tb_crc_pass") is not True
            or record.get("nr_tb_crc_remainder") != 0
            or not _all_crc_errors_zero(record.get("code_block_crc_errors"))
            or (offline_v2 and len(record.get("code_block_crc_errors", [])) != 3)
        ):
            raise p0.P0ProtocolError(
                "NR_CRC_FAILED", f"attempt {attempt_index} lacks a strict NR CRC pass"
            )
        grid = _resolve_artifact(
            bundle_root=bundle_root,
            value=record.get("grid"),
            field=f"attempts[{position}].grid",
            required_size=GRID_BYTES,
        )
        decoded_tb = _resolve_artifact(
            bundle_root=bundle_root,
            value=record.get("decoded_tb"),
            field=f"attempts[{position}].decoded_tb",
            required_size=p0.TB_SIZE,
        )
        try:
            raw = decoded_tb.path.read_bytes()
        except OSError as error:
            raise p0.P0ProtocolError("RECEIPT_ARTIFACT", str(error)) from error
        block = p0.validate_transport_block(raw)
        if block.classification != role:
            raise p0.P0ProtocolError(
                "ROLE_MISMATCH",
                f"attempt {attempt_index} receipt role {role} but wire role "
                f"is {block.classification}",
            )
        if role == "data" and block.header.chunk_index != expected_chunk_index:
            raise p0.P0ProtocolError(
                "ATTEMPT_CHUNK_MISMATCH",
                f"attempt {attempt_index} expected chunk {expected_chunk_index} but "
                f"decoded wire chunk is {block.header.chunk_index}",
            )
        attempts.append(
            ReceiptAttempt(
                attempt_index=attempt_index,
                analyzer_packet_index=analyzer_packet_index,
                role=role,
                expected_chunk_index=expected_chunk_index,
                grid=grid,
                decoded_tb=decoded_tb,
                raw=raw,
                block=block,
                attempt_id=record.get("attempt_id"),
            )
        )
    expected_indices = list(range(len(attempts)))
    if sorted(seen_attempts) != expected_indices:
        raise p0.P0ProtocolError(
            "ATTEMPT_INDEX", f"attempt_index values must be {expected_indices}"
        )
    if sorted(seen_analyzer_packets) != expected_indices:
        raise p0.P0ProtocolError(
            "ATTEMPT_INDEX", f"analyzer_packet_index values must be {expected_indices}"
        )
    return tuple(sorted(attempts, key=lambda item: item.attempt_index))


def _validate_offline_scope(value: dict[str, Any]) -> dict[str, Any]:
    """V2 is deliberately offline-only. It cannot authorize or prove live RF."""
    if (value.get("evidence_kind") != "SYNTHETIC_DIGITAL_PATH_STIMULUS"
            or value.get("hardware_accessed") is not False
            or type(value.get("tx_reservations")) is not int
            or value["tx_reservations"] != 0):
        raise p0.P0ProtocolError("OFFLINE_SCOPE", "V2 requires synthetic/zero-TX evidence")
    priming = _require_object(value.get("priming"), "priming", "PRIMING_CARDINALITY")
    expected = {"mode": "RX_DISABLED_CONTROL_EVENT", "status": "NOT_EXECUTED_OFFLINE",
                "rx_enabled": False, "grid": None, "decoded_tb": None,
                "assembler_eligible": False,
                "barrier": {"address": "0xB000A000", "bit": 0,
                            "required_live_transition": "0->1", "transition_observed": False}}
    _require_value(priming, expected, "priming", "PRIMING_CARDINALITY")
    return priming


def validate_receipt_bundle(receipt_path: Path) -> ValidatedReceipt:
    """Validate one isolated RX7.2x decoded-TB receipt without writing output."""

    if receipt_path.is_symlink() or not receipt_path.is_file():
        raise p0.P0ProtocolError(
            "RECEIPT_PATH", "receipt must be a regular non-symlink file"
        )
    receipt_path = receipt_path.resolve()
    bundle_root = receipt_path.parent.resolve()
    receipt = _load_object(receipt_path, "RECEIPT_JSON")
    offline_v2 = receipt.get("contract") == OFFLINE_RECEIPT_CONTRACT
    _require_value(receipt.get("schema_version"), 2 if offline_v2 else 1,
                   "receipt.schema_version", "RECEIPT_SCHEMA")
    _require_value(receipt.get("contract"), OFFLINE_RECEIPT_CONTRACT if offline_v2 else RECEIPT_CONTRACT,
                   "receipt.contract", "RECEIPT_SCHEMA")
    source = _require_object(receipt.get("source"), "receipt.source", "RECEIPT_SCHEMA")
    profile_id = source.get("profile_id")
    if not isinstance(profile_id, str) or not profile_id:
        raise p0.P0ProtocolError("RECEIPT_SCHEMA", "source.profile_id is required")
    source_expected = {
        "source.rx_split": (source.get("rx_split"), RX_SPLIT),
        "source.tx_split": (source.get("tx_split"), TX_SPLIT),
        "source.grid_bytes": (source.get("grid_bytes"), GRID_BYTES),
        "source.transport_block_bytes": (source.get("transport_block_bytes"), p0.TB_SIZE),
        "source.transport_block_bits": (source.get("transport_block_bits"), p0.TB_SIZE * 8),
        "source.application_protocol": (
            source.get("application_protocol"),
            p0.DATA_MAGIC.decode("ascii"),
        ),
    }
    for field, (actual, wanted) in source_expected.items():
        _require_value(actual, wanted, field, "RECEIPT_SCHEMA")

    provenance_record = _require_object(
        receipt.get("provenance"), "receipt.provenance", "PROVENANCE_CONTRACT"
    )
    required_provenance = (
        "runner_manifest",
        "waveform_profile",
        "analyzer",
        "analyzer_summary",
        "tx_reference",
    )
    provenance = {
        name: _resolve_artifact(
            bundle_root=bundle_root,
            value=provenance_record.get(name),
            field=f"provenance.{name}",
        )
        for name in required_provenance
    }
    attempts = _validate_attempts(bundle_root=bundle_root, values=receipt.get("attempts"), offline_v2=offline_v2)
    priming_attempts = [attempt for attempt in attempts if attempt.role == "priming"]
    priming_control = None
    if offline_v2:
        if priming_attempts:
            raise p0.P0ProtocolError("PRIMING_CARDINALITY", "RX-disabled priming has no grid or decoded TB")
        priming_control = _validate_offline_scope(receipt)
    elif len(priming_attempts) != 1 or priming_attempts[0].attempt_index != 0:
        raise p0.P0ProtocolError("PRIMING_CARDINALITY", "receipt must contain one decoded priming attempt at index 0")
    data_attempts = [attempt for attempt in attempts if attempt.role == "data"]
    if not data_attempts:
        raise p0.P0ProtocolError("NO_DATA_CHUNKS", "receipt has no data attempts")

    profile = _load_object(provenance["waveform_profile"].path, "PROFILE_JSON")
    runner_manifest = _load_object(provenance["runner_manifest"].path, "MANIFEST_JSON")
    analyzer_summary = _load_object(
        provenance["analyzer_summary"].path, "ANALYZER_SUMMARY_JSON"
    )
    if offline_v2:
        _require_value(profile.get("phy", {}).get("subcarrier_spacing_khz"), 30, "profile.SCS", "PROFILE_CONTRACT")
        _require_value(analyzer_summary.get("configuration", {}).get("subcarrier_spacing_khz"), 30, "summary.SCS", "ANALYZER_SUMMARY")
        if analyzer_summary.get("hardware_accessed") is not False or analyzer_summary.get("tx_reservations") != 0:
            raise p0.P0ProtocolError("OFFLINE_SCOPE", "summary must describe zero-TX offline decoding")
        _validate_offline_scope(runner_manifest)
        _require_value(runner_manifest.get("priming"), priming_control, "manifest.priming", "OFFLINE_SCOPE")
        _require_value(analyzer_summary.get("evidence_kind"), "SYNTHETIC_DIGITAL_PATH_STIMULUS", "summary.evidence_kind", "OFFLINE_SCOPE")
        _require_value(analyzer_summary.get("source_manifest_sha256"), provenance["runner_manifest"].sha256, "summary.manifest_sha256", "ANALYZER_SUMMARY")
        if analyzer_summary.get("reference_payload_used_for_decoding") is not False or analyzer_summary.get("ber_reference_used") is not False:
            raise p0.P0ProtocolError("REFERENCE_DEPENDENCY", "decoder cannot consume application references")
        expected_inputs = _require_list(runner_manifest.get("inputs", {}).get("grids"), "manifest.inputs.grids", "ATTEMPT_INDEX")
        if len(expected_inputs) != len(attempts):
            raise p0.P0ProtocolError("ATTEMPT_INDEX", "source inventory and attempts differ")
        ids = [attempt.attempt_id for attempt in attempts]
        if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            raise p0.P0ProtocolError("ATTEMPT_INDEX", "unique source attempt IDs required")
        by_index = {x["attempt_index"]: x for x in expected_inputs}
        if len(by_index) != len(expected_inputs):
            raise p0.P0ProtocolError("ATTEMPT_INDEX", "duplicate source attempt index")
        for attempt in attempts:
            record = by_index.get(attempt.attempt_index, {})
            for field, wanted in (("attempt_id", attempt.attempt_id),
                                  ("analyzer_packet_index", attempt.analyzer_packet_index),
                                  ("expected_chunk_index", attempt.expected_chunk_index)):
                _require_value(record.get(field), wanted, "source." + field, "ATTEMPT_INDEX")
            _require_value(record.get("grid", {}).get("sha256"), attempt.grid.sha256, "source.grid.sha256", "RECEIPT_HASH")
    _validate_profile(
        profile,
        profile_id=profile_id,
        tx_reference_sha256=provenance["tx_reference"].sha256,
    )
    _validate_runner_manifest(
        runner_manifest,
        attempt_count=len(attempts),
        analyzer_sha256=provenance["analyzer"].sha256,
        profile_sha256=provenance["waveform_profile"].sha256,
        tx_reference_sha256=provenance["tx_reference"].sha256,
    )
    _validate_analyzer_summary(
        analyzer_summary,
        attempts=attempts,
        offline_v2=offline_v2,
        analyzer_sha256=provenance["analyzer"].sha256,
        tx_reference_sha256=provenance["tx_reference"].sha256,
    )

    expected = _require_object(
        receipt.get("expected_file"), "receipt.expected_file", "EXPECTED_FILE"
    )
    expected_file = {
        "file_id": str(expected.get("file_id", "")).lower(),
        "total_chunks": _require_integer(
            expected.get("total_chunks"), "expected_file.total_chunks", "EXPECTED_FILE"
        ),
        "original_file_size": _require_integer(
            expected.get("original_file_size"),
            "expected_file.original_file_size",
            "EXPECTED_FILE",
        ),
        "sha256": _require_sha256(
            expected.get("sha256"), "expected_file.sha256", "EXPECTED_FILE"
        ),
    }
    if len(expected_file["file_id"]) != 32 or any(
        character not in "0123456789abcdef" for character in expected_file["file_id"]
    ):
        raise p0.P0ProtocolError("EXPECTED_FILE", "file_id must be 32 hexadecimal characters")
    if expected_file["total_chunks"] <= 0 or expected_file["original_file_size"] <= 0:
        raise p0.P0ProtocolError(
            "EXPECTED_FILE", "total_chunks and original_file_size must be positive"
        )

    ordered_blocks, exact_duplicate_count = p0.collect_data_chunks(
        attempt.raw for attempt in data_attempts
    )
    first = ordered_blocks[0].header
    decoded_metadata = {
        "file_id": first.file_id.hex(),
        "total_chunks": first.total_chunks,
        "original_file_size": first.original_file_size,
    }
    for name, actual in decoded_metadata.items():
        if actual != expected_file[name]:
            raise p0.P0ProtocolError(
                "EXPECTED_FILE_MISMATCH",
                f"{name} expected {expected_file[name]!r}, decoded {actual!r}",
            )
    assembled = b"".join(block.payload for block in ordered_blocks)
    if len(assembled) != expected_file["original_file_size"]:
        raise p0.P0ProtocolError(
            "ASSEMBLED_SIZE_MISMATCH",
            f"expected {expected_file['original_file_size']}, assembled {len(assembled)}",
        )
    assembled_sha256 = p0.sha256_bytes(assembled)
    if assembled_sha256 != expected_file["sha256"]:
        raise p0.P0ProtocolError(
            "ASSEMBLED_SHA256_MISMATCH",
            f"expected {expected_file['sha256']}, assembled {assembled_sha256}",
        )
    return ValidatedReceipt(
        receipt_sha256=p0.sha256_file(receipt_path),
        profile_id=profile_id,
        provenance=provenance,
        expected_file=expected_file,
        attempts=attempts,
        priming=priming_attempts[0] if priming_attempts else None,
        ordered_blocks=tuple(ordered_blocks),
        exact_duplicate_count=exact_duplicate_count,
        assembled=assembled,
        receipt_contract=receipt["contract"],
        priming_control=priming_control,
    )


def adapt_and_assemble(*, receipt_path: Path, output_directory: Path) -> Path:
    """Validate a receipt and atomically publish decoded P0 evidence/output."""

    campaign = p0.AtomicCampaign(output_directory)
    try:
        receipt_bytes = receipt_path.read_bytes()
        campaign.write_bytes("input/decoded_tb_receipt.json", receipt_bytes)
        validated = validate_receipt_bundle(receipt_path)
        if validated.priming is not None:
            campaign.write_bytes("decoded_excluded/Priming.tb", validated.priming.raw)
        else:
            campaign.write_json("priming_control.json", validated.priming_control)
        for block in validated.ordered_blocks:
            campaign.write_bytes(
                f"decoded_valid_tbs/Chunk_{block.header.chunk_index}.tb", block.raw
            )
        if validated.priming_control is None:
            recovered = campaign.write_bytes("recovered/application.bin", validated.assembled)
        else:
            profile_digest = validated.provenance["waveform_profile"].sha256
            profile_path = campaign.write_json("assembly_profile.json", {
                "schema_version": 1, "profile_digest_identifier": profile_digest,
                "expected_file": validated.expected_file})
            received_path = campaign.write_json("received_manifest.json", {
                "schema_version": 1, "profile_digest_identifier": profile_digest,
                "receipt_sha256": validated.receipt_sha256})
            recovered = campaign.partial_directory / "recovered/application.bin"
            p0.assemble_anti_copy(assembly_profile_path=profile_path,
                received_manifest_path=received_path,
                decoded_tbs_dir=campaign.partial_directory / "decoded_valid_tbs",
                output_path=recovered)
        gate = {
            "schema_version": 1,
            "gate": "HELIX_P0_RX7_2X_DECODED_TB_TO_REASSEMBLY",
            "status": "PASS",
            "contract": validated.receipt_contract,
            "receipt_sha256": validated.receipt_sha256,
            "profile_id": validated.profile_id,
            "provenance_sha256": {
                name: artifact.sha256
                for name, artifact in sorted(validated.provenance.items())
            },
            "rx_split": RX_SPLIT,
            "grid_bytes": GRID_BYTES,
            "transport_block_bytes": p0.TB_SIZE,
            "attempts": [
                {
                    "attempt_index": attempt.attempt_index,
                    "analyzer_packet_index": attempt.analyzer_packet_index,
                    "role": attempt.role,
                    "expected_chunk_index": attempt.expected_chunk_index,
                    "decoded_wire_chunk_index": (
                        None
                        if attempt.role == "priming"
                        else attempt.block.header.chunk_index
                    ),
                    "grid_sha256": attempt.grid.sha256,
                    "decoded_tb_sha256": attempt.decoded_tb.sha256,
                    "nr_tb_crc_pass": True,
                    "p0_crc_valid": True,
                    "assembler_eligible": attempt.role == "data",
                }
                for attempt in validated.attempts
            ],
            "priming_count": int(validated.priming is not None),
            "rx_disabled_priming_control": validated.priming_control,
            "rf_live_pass": False,
            "priming_excluded_from_assembler": True,
            "data_attempts": sum(
                attempt.role == "data" for attempt in validated.attempts
            ),
            "unique_chunks": len(validated.ordered_blocks),
            "exact_duplicate_count": validated.exact_duplicate_count,
            "file_id": validated.expected_file["file_id"],
            "total_chunks": validated.expected_file["total_chunks"],
            "assembled_size_bytes": len(validated.assembled),
            "assembled_sha256": p0.sha256_file(recovered),
            "expected_sha256_exact": (
                p0.sha256_file(recovered) == validated.expected_file["sha256"]
            ),
            "hardware_accessed": False,
            "transmitted_waveforms": 0,
        }
        campaign.write_json("rx7_p0_adapter_gate.json", gate)
        return campaign.finalize_success(
            {
                "stage": "rx7_2x_decoded_tb_to_p0_reassembly",
                "receipt_sha256": validated.receipt_sha256,
                "profile_id": validated.profile_id,
                "gate_sha256": p0.sha256_file(
                    campaign.partial_directory / "rx7_p0_adapter_gate.json"
                ),
                "assembled_sha256": gate["assembled_sha256"],
                "assembled_size_bytes": gate["assembled_size_bytes"],
                "priming_excluded_from_assembler": True,
                "exact_duplicate_count": validated.exact_duplicate_count,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(
                failure_stage="rx7_2x_decoded_tb_to_p0_reassembly",
                message=str(error),
            )
        raise


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    output = adapt_and_assemble(
        receipt_path=arguments.receipt.resolve(),
        output_directory=arguments.output_directory.resolve(),
    )
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
