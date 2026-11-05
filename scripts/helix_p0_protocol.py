#!/usr/bin/env python3
"""HELIX P0 framing with frozen wire semantics and explicit TB sizes.

This module intentionally implements only the P0 protocol/fixture boundary.
It does not access the RFSoC, invoke MATLAB, transmit a waveform, or provide a
general bulk-file protocol.  All paths written by the optional fixture CLI are
new, fail-closed campaign paths.
"""

from __future__ import annotations

import argparse
import binascii
import dataclasses
import hashlib
import json
import math
import os
import struct
from pathlib import Path
from typing import Any, Iterable, Sequence


DATA_MAGIC = b"HLXAPPV1"
PRIMING_MAGIC = b"HLXPRMV1"
PROTOCOL_VERSION = 1
HEADER_SIZE = 64
TB_SIZE = 2688
PAYLOAD_CAPACITY = 2624
FLAG_LAST = 0x00000001
FLAG_PRIMING = 0x00000002
KNOWN_FLAGS = FLAG_LAST | FLAG_PRIMING
PRIMING_CHUNK_INDEX = 0xFFFFFFFF

FIXTURE_ALGORITHM_VERSION = "HELIX-P0-FIXTURE-V1"
FIXTURE_SEED = b"HELIX-P0-APP-BYTES-V1"
FIXTURE_SIZE = 11875
FIXTURE_BLOCKS = 372
FIXTURE_SHA256 = (
    "777e94044835cc9148f782c06ff64ba9"
    "cdaa95f0d3b6252b70db02e45b04aa7c"
)
FIXTURE_FILE_ID = bytes.fromhex("777e94044835cc9148f782c06ff64ba9")

# 0 magic[8], 8 version, 10 header_size, 12 flags, 16 file_id[16],
# 32 chunk_index, 36 total_chunks, 40 payload_length, 42 reserved0,
# 44 original_file_size, 52 reserved1, 56 header_crc32, 60 payload_crc32.
HEADER_STRUCT = struct.Struct("<8sHHI16sIIHHQIII")
assert HEADER_STRUCT.size == HEADER_SIZE


class P0ProtocolError(ValueError):
    """A fail-closed P0 validation error with a machine-readable code."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def payload_capacity_for(tb_size: int = TB_SIZE) -> int:
    """Derive capacity from an explicit caller contract, never received bytes.

    The default remains the frozen QPSK fixture. The payload_length wire field
    is uint16 and the 64-byte header layout is identical for every size.
    """
    if type(tb_size) is not int or not HEADER_SIZE < tb_size <= HEADER_SIZE + 0xFFFF:
        raise P0ProtocolError("INVALID_TB_CONTRACT", "TB size must leave a uint16 payload after the 64-byte header")
    return tb_size - HEADER_SIZE


@dataclasses.dataclass(frozen=True)
class Header:
    magic: bytes
    version: int
    header_size: int
    flags: int
    file_id: bytes
    chunk_index: int
    total_chunks: int
    payload_length: int
    reserved0: int
    original_file_size: int
    reserved1: int
    header_crc32: int
    payload_crc32: int


@dataclasses.dataclass(frozen=True)
class ValidatedTransportBlock:
    classification: str
    header: Header
    payload: bytes
    raw: bytes


@dataclasses.dataclass(frozen=True)
class AssemblyResult:
    output_path: Path
    sha256: str
    size_bytes: int
    file_id: str
    total_chunks: int
    exact_duplicate_count: int


def crc32_iso_hdlc(data: bytes) -> int:
    """CRC-32/ISO-HDLC (check value for b"123456789" is 0xCBF43926)."""

    return binascii.crc32(data) & 0xFFFFFFFF


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quantize_tx_component(value: float) -> int:
    """Apply the frozen TX7.2x scale/round/saturate rule to one component."""

    scaled = float(value) * 16384.0
    magnitude = math.floor(abs(scaled) + 0.5)
    rounded = -magnitude if scaled < 0.0 else magnitude
    return min(32767, max(-32768, rounded))


def _pack_header_raw(header: Header) -> bytes:
    if len(header.magic) != 8:
        raise P0ProtocolError("INVALID_MAGIC_SIZE", "magic must be eight bytes")
    if len(header.file_id) != 16:
        raise P0ProtocolError("INVALID_FILE_ID_SIZE", "file_id must be 16 bytes")
    try:
        return HEADER_STRUCT.pack(
            header.magic,
            header.version,
            header.header_size,
            header.flags,
            header.file_id,
            header.chunk_index,
            header.total_chunks,
            header.payload_length,
            header.reserved0,
            header.original_file_size,
            header.reserved1,
            header.header_crc32,
            header.payload_crc32,
        )
    except struct.error as error:
        raise P0ProtocolError("HEADER_RANGE", str(error)) from error


def pack_header(header: Header) -> bytes:
    """Pack a header and calculate its CRC with bytes 56..59 cleared."""

    cleared = dataclasses.replace(header, header_crc32=0)
    cleared_bytes = _pack_header_raw(cleared)
    checksum = crc32_iso_hdlc(cleared_bytes)
    return _pack_header_raw(dataclasses.replace(cleared, header_crc32=checksum))


def unpack_header(data: bytes) -> Header:
    if len(data) != HEADER_SIZE:
        raise P0ProtocolError(
            "INVALID_HEADER_LENGTH",
            f"expected {HEADER_SIZE} bytes, received {len(data)}",
        )
    return Header(*HEADER_STRUCT.unpack(data))


def _verify_header_crc(header_bytes: bytes, header: Header) -> None:
    cleared = bytearray(header_bytes)
    cleared[56:60] = b"\x00\x00\x00\x00"
    actual = crc32_iso_hdlc(bytes(cleared))
    if actual != header.header_crc32:
        raise P0ProtocolError(
            "HEADER_CRC_MISMATCH",
            f"expected 0x{header.header_crc32:08x}, calculated 0x{actual:08x}",
        )


def _verify_common_header(header: Header) -> None:
    if header.version != PROTOCOL_VERSION:
        raise P0ProtocolError(
            "UNSUPPORTED_VERSION",
            f"expected {PROTOCOL_VERSION}, received {header.version}",
        )
    if header.header_size != HEADER_SIZE:
        raise P0ProtocolError(
            "INVALID_HEADER_SIZE",
            f"expected {HEADER_SIZE}, received {header.header_size}",
        )
    if header.flags & ~KNOWN_FLAGS:
        raise P0ProtocolError(
            "UNKNOWN_FLAGS", f"unknown flag bits 0x{header.flags & ~KNOWN_FLAGS:08x}"
        )


def _verify_payload_crc(header: Header, payload: bytes) -> None:
    actual = crc32_iso_hdlc(payload)
    if actual != header.payload_crc32:
        raise P0ProtocolError(
            "PAYLOAD_CRC_MISMATCH",
            f"expected 0x{header.payload_crc32:08x}, calculated 0x{actual:08x}",
        )


def _validate_priming_fields(header: Header, capacity: int) -> None:
    magic_marks_priming = header.magic == PRIMING_MAGIC
    flag_marks_priming = bool(header.flags & FLAG_PRIMING)
    if magic_marks_priming != flag_marks_priming:
        raise P0ProtocolError(
            "MALFORMED_PRIMING", "priming magic and PRIMING flag disagree"
        )
    if not magic_marks_priming:
        raise P0ProtocolError("MALFORMED_PRIMING", "missing priming identity")
    expected = {
        "flags": FLAG_PRIMING,
        "file_id": b"\x00" * 16,
        "chunk_index": PRIMING_CHUNK_INDEX,
        "total_chunks": 0,
        "payload_length": capacity,
        "reserved0": 0,
        "original_file_size": 0,
        "reserved1": 0,
    }
    for name, value in expected.items():
        if getattr(header, name) != value:
            raise P0ProtocolError(
                "INVALID_PRIMING_FIELD",
                f"{name} expected {value!r}, received {getattr(header, name)!r}",
            )


def _validate_data_fields(header: Header, tail: bytes, capacity: int) -> None:
    if header.magic != DATA_MAGIC:
        raise P0ProtocolError("INVALID_MAGIC", f"unexpected magic {header.magic!r}")
    if header.flags & FLAG_PRIMING:
        # Classification handles this first.  Retain a defensive hard failure.
        raise P0ProtocolError("MALFORMED_PRIMING", "data magic has PRIMING flag")
    if header.reserved0 != 0 or header.reserved1 != 0:
        raise P0ProtocolError("RESERVED_NONZERO", "reserved fields must be zero")
    if header.file_id == b"\x00" * 16:
        raise P0ProtocolError("INVALID_FILE_ID", "data file_id must be nonzero")
    if header.total_chunks == 0:
        raise P0ProtocolError("INVALID_TOTAL_CHUNKS", "total_chunks must be nonzero")
    if header.chunk_index >= header.total_chunks:
        raise P0ProtocolError(
            "INVALID_CHUNK_INDEX",
            f"chunk {header.chunk_index} is outside total {header.total_chunks}",
        )
    if header.original_file_size == 0:
        raise P0ProtocolError("INVALID_ORIGINAL_SIZE", "original size must be nonzero")
    if not 1 <= header.payload_length <= capacity:
        raise P0ProtocolError(
            "INVALID_PAYLOAD_LENGTH", f"invalid payload length {header.payload_length}"
        )

    expected_chunks = math.ceil(header.original_file_size / capacity)
    if header.total_chunks != expected_chunks:
        raise P0ProtocolError(
            "TOTAL_CHUNKS_INVARIANT",
            f"expected {expected_chunks}, received {header.total_chunks}",
        )
    is_last = header.chunk_index == header.total_chunks - 1
    flag_last = bool(header.flags & FLAG_LAST)
    if flag_last != is_last:
        raise P0ProtocolError(
            "LAST_CHUNK_INVARIANT", "LAST flag does not match decoded chunk identity"
        )
    expected_payload = (
        header.original_file_size
        - capacity * (header.total_chunks - 1)
        if is_last
        else capacity
    )
    if header.payload_length != expected_payload:
        raise P0ProtocolError(
            "LAST_CHUNK_INVARIANT" if is_last else "PAYLOAD_LENGTH_INVARIANT",
            f"expected payload {expected_payload}, received {header.payload_length}",
        )
    if any(tail):
        raise P0ProtocolError(
            "NONZERO_UNUSED_PAYLOAD", "unused data payload bytes must be zero"
        )


def validate_transport_block(raw: bytes, *, tb_size: int = TB_SIZE) -> ValidatedTransportBlock:
    """Validate one TB using the frozen priming-before-data order.

    Ordering is: fixed TB length, parse magic/flags, header CRC, priming
    classification/validation when either indicator is present, otherwise data
    invariants, then payload CRC.
    """

    capacity = payload_capacity_for(tb_size)
    if len(raw) != tb_size:
        raise P0ProtocolError(
            "INVALID_TB_LENGTH", f"expected {tb_size} bytes, received {len(raw)}"
        )
    header_bytes = raw[:HEADER_SIZE]
    header = unpack_header(header_bytes)
    _verify_header_crc(header_bytes, header)

    magic_marks_priming = header.magic == PRIMING_MAGIC
    flag_marks_priming = bool(header.flags & FLAG_PRIMING)
    payload_area = raw[HEADER_SIZE:]

    # Priming classification is deliberately before every data invariant.
    if magic_marks_priming or flag_marks_priming:
        _validate_priming_fields(header, capacity)
        _verify_common_header(header)
        payload = payload_area[: header.payload_length]
        _verify_payload_crc(header, payload)
        return ValidatedTransportBlock("priming", header, payload, raw)

    _verify_common_header(header)
    payload = payload_area[: header.payload_length]
    tail = payload_area[header.payload_length :]
    _validate_data_fields(header, tail, capacity)
    _verify_payload_crc(header, payload)
    return ValidatedTransportBlock("data", header, payload, raw)


def _build_tb(header: Header, payload: bytes, *, tb_size: int = TB_SIZE) -> bytes:
    capacity = payload_capacity_for(tb_size)
    if len(payload) != header.payload_length:
        raise P0ProtocolError(
            "PAYLOAD_LENGTH_MISMATCH",
            f"header says {header.payload_length}, received {len(payload)}",
        )
    if len(payload) > capacity:
        raise P0ProtocolError("PAYLOAD_TOO_LARGE", "payload exceeds P0 capacity")
    header = dataclasses.replace(header, payload_crc32=crc32_iso_hdlc(payload))
    raw = pack_header(header) + payload + b"\x00" * (capacity - len(payload))
    # Validate our own output so no invalid TB can leave this helper.
    validate_transport_block(raw, tb_size=tb_size)
    return raw


def pack_data_tb(
    payload: bytes,
    *,
    file_id: bytes,
    chunk_index: int,
    total_chunks: int,
    original_file_size: int,
    tb_size: int = TB_SIZE,
) -> bytes:
    flags = FLAG_LAST if chunk_index == total_chunks - 1 else 0
    return _build_tb(
        Header(
            magic=DATA_MAGIC,
            version=PROTOCOL_VERSION,
            header_size=HEADER_SIZE,
            flags=flags,
            file_id=file_id,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            payload_length=len(payload),
            reserved0=0,
            original_file_size=original_file_size,
            reserved1=0,
            header_crc32=0,
            payload_crc32=0,
        ),
        payload,
        tb_size=tb_size,
    )


def pack_priming_tb(payload: bytes, *, tb_size: int = TB_SIZE) -> bytes:
    capacity = payload_capacity_for(tb_size)
    if len(payload) != capacity:
        raise P0ProtocolError(
            "INVALID_PRIMING_PAYLOAD_LENGTH",
            f"priming payload must be {capacity} bytes",
        )
    return _build_tb(
        Header(
            magic=PRIMING_MAGIC,
            version=PROTOCOL_VERSION,
            header_size=HEADER_SIZE,
            flags=FLAG_PRIMING,
            file_id=b"\x00" * 16,
            chunk_index=PRIMING_CHUNK_INDEX,
            total_chunks=0,
            payload_length=capacity,
            reserved0=0,
            original_file_size=0,
            reserved1=0,
            header_crc32=0,
            payload_crc32=0,
        ),
        payload,
        tb_size=tb_size,
    )


def generate_fixture() -> bytes:
    blocks = [
        hashlib.sha256(FIXTURE_SEED + counter.to_bytes(4, "big")).digest()
        for counter in range(FIXTURE_BLOCKS)
    ]
    fixture = b"".join(blocks)[:FIXTURE_SIZE]
    if len(fixture) != FIXTURE_SIZE or sha256_bytes(fixture) != FIXTURE_SHA256:
        raise P0ProtocolError("FIXTURE_SELF_CHECK", "frozen fixture hash mismatch")
    return fixture


def build_fixture_transport_blocks() -> tuple[bytes, list[bytes]]:
    fixture = generate_fixture()
    chunks = [
        fixture[offset : offset + PAYLOAD_CAPACITY]
        for offset in range(0, len(fixture), PAYLOAD_CAPACITY)
    ]
    measured = [
        pack_data_tb(
            chunk,
            file_id=FIXTURE_FILE_ID,
            chunk_index=index,
            total_chunks=len(chunks),
            original_file_size=len(fixture),
        )
        for index, chunk in enumerate(chunks)
    ]
    # Frozen decision: priming uses the complete first canonical fixture chunk.
    priming = pack_priming_tb(chunks[0])
    return priming, measured


def tb_bytes_to_msb_bits(raw: bytes) -> list[int]:
    return [(byte >> shift) & 1 for byte in raw for shift in range(7, -1, -1)]


def msb_bits_to_tb_bytes(bits: Sequence[int]) -> bytes:
    if len(bits) % 8:
        raise P0ProtocolError("BIT_ALIGNMENT", "bit count is not byte aligned")
    output = bytearray()
    for offset in range(0, len(bits), 8):
        value = 0
        for bit in bits[offset : offset + 8]:
            if bit not in (0, 1):
                raise P0ProtocolError("INVALID_BIT", f"invalid bit value {bit!r}")
            value = (value << 1) | int(bit)
        output.append(value)
    return bytes(output)


def fixture_metadata() -> dict[str, Any]:
    priming, measured = build_fixture_transport_blocks()
    return {
        "fixture_algorithm_version": FIXTURE_ALGORITHM_VERSION,
        "seed_hex": FIXTURE_SEED.hex(),
        "counter_start": 0,
        "counter_end": FIXTURE_BLOCKS - 1,
        "blocks": FIXTURE_BLOCKS,
        "fixture_size": FIXTURE_SIZE,
        "fixture_sha256": FIXTURE_SHA256,
        "file_id": FIXTURE_FILE_ID.hex(),
        "chunk_sizes": [validate_transport_block(tb).header.payload_length for tb in measured],
        "priming_tb_sha256": sha256_bytes(priming),
        "measured_tb_sha256": [sha256_bytes(tb) for tb in measured],
    }


def sanitized_assembly_profile(profile_digest_identifier: str) -> dict[str, Any]:
    if len(profile_digest_identifier) != 64 or any(
        character not in "0123456789abcdef" for character in profile_digest_identifier.lower()
    ):
        raise P0ProtocolError("INVALID_PROFILE_DIGEST", "expected 64 hex characters")
    return {
        "schema_version": 1,
        "profile_digest_identifier": profile_digest_identifier.lower(),
        "protocol": {
            "version": PROTOCOL_VERSION,
            "data_magic": DATA_MAGIC.decode("ascii"),
            "priming_magic": PRIMING_MAGIC.decode("ascii"),
            "header_size": HEADER_SIZE,
            "transport_block_size": TB_SIZE,
            "payload_capacity": PAYLOAD_CAPACITY,
            "crc": "CRC-32/ISO-HDLC",
        },
        "expected_file": {
            "file_id": FIXTURE_FILE_ID.hex(),
            "total_chunks": math.ceil(FIXTURE_SIZE / PAYLOAD_CAPACITY),
            "original_file_size": FIXTURE_SIZE,
            "sha256": FIXTURE_SHA256,
        },
    }


def _cross_chunk_key(block: ValidatedTransportBlock) -> tuple[Any, ...]:
    header = block.header
    return (
        header.version,
        header.header_size,
        header.file_id,
        header.total_chunks,
        header.original_file_size,
    )


def collect_data_chunks(
    raw_transport_blocks: Iterable[bytes],
    *, tb_size: int = TB_SIZE,
) -> tuple[list[ValidatedTransportBlock], int]:
    by_index: dict[int, ValidatedTransportBlock] = {}
    duplicate_count = 0
    expected_key: tuple[Any, ...] | None = None
    for raw in raw_transport_blocks:
        block = validate_transport_block(raw, tb_size=tb_size)
        if block.classification == "priming":
            raise P0ProtocolError("PRIMING_IN_ASSEMBLER", "priming never enters assembler")
        key = _cross_chunk_key(block)
        if expected_key is None:
            expected_key = key
        elif key != expected_key:
            raise P0ProtocolError(
                "CROSS_CHUNK_METADATA_MISMATCH", "decoded chunk metadata is inconsistent"
            )
        existing = by_index.get(block.header.chunk_index)
        if existing is not None:
            if existing.raw != block.raw:
                raise P0ProtocolError(
                    "DUPLICATE_CONFLICT",
                    f"chunk {block.header.chunk_index} has conflicting valid TBs",
                )
            duplicate_count += 1
            continue
        by_index[block.header.chunk_index] = block

    if not by_index:
        raise P0ProtocolError("NO_DATA_CHUNKS", "no decoded data chunks supplied")
    total_chunks = next(iter(by_index.values())).header.total_chunks
    missing = [index for index in range(total_chunks) if index not in by_index]
    if missing:
        raise P0ProtocolError("MISSING_CHUNKS", f"missing decoded chunks {missing}")
    return [by_index[index] for index in range(total_chunks)], duplicate_count


def validate_live_measured_sequence(
    measured_raw_by_attempt: Sequence[bytes],
) -> list[ValidatedTransportBlock]:
    """Validate the five strict measured TBs and their attempt mapping."""

    if len(measured_raw_by_attempt) != 5:
        raise P0ProtocolError(
            "MEASURED_CARDINALITY",
            f"expected five measured TBs, received {len(measured_raw_by_attempt)}",
        )

    measured: list[ValidatedTransportBlock] = []
    for attempt_index, raw in enumerate(measured_raw_by_attempt):
        block = validate_transport_block(raw)
        if block.classification != "data":
            raise P0ProtocolError(
                "MEASURED_IDENTITY_MISMATCH",
                f"Packet_{attempt_index}.bin decoded as priming",
            )
        if block.header.chunk_index != attempt_index:
            raise P0ProtocolError(
                "ATTEMPT_IDENTITY_MISMATCH",
                f"attempt {attempt_index} decoded wire chunk_index "
                f"{block.header.chunk_index}",
            )
        measured.append(block)

    ordered, duplicates = collect_data_chunks(block.raw for block in measured)
    if duplicates != 0 or [block.header.chunk_index for block in ordered] != list(range(5)):
        raise P0ProtocolError(
            "MEASURED_IDENTITY_MISMATCH", "measured decoded identities are not 0..4"
        )
    return measured


def validate_live_decoded_sequence(
    *, priming_raw: bytes, measured_raw_by_attempt: Sequence[bytes]
) -> tuple[ValidatedTransportBlock, list[ValidatedTransportBlock]]:
    """Validate a successfully decoded priming TB and five measured TBs.

    Priming is classified first and is returned separately.  A priming NR-CRC
    diagnostic has no decoded wire bytes and therefore bypasses this function;
    its measured packets use :func:`validate_live_measured_sequence` directly.
    For measured packets, decoded ``chunk_index`` is authoritative and an
    attempt-index mismatch is a hard fail.  Priming must never enter assembly.
    """

    priming = validate_transport_block(priming_raw)
    if priming.classification != "priming":
        raise P0ProtocolError(
            "PRIMING_IDENTITY_MISMATCH",
            "Priming.bin decoded as an ordinary data chunk",
        )
    measured = validate_live_measured_sequence(measured_raw_by_attempt)
    return priming, measured


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise P0ProtocolError("INVALID_JSON", f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise P0ProtocolError("INVALID_JSON", f"{path} must contain an object")
    return value


def validate_immutable_profile(profile: dict[str, Any]) -> None:
    """Reject semantic drift in the small checked-in frozen P0 profile."""

    protocol = profile.get("protocol", {})
    fixture = profile.get("fixture", {})
    priming = profile.get("priming", {})
    phy = profile.get("phy", {})
    quantization = profile.get("quantization", {})
    canonical = profile.get("canonical", {})
    historical = profile.get("historical_rx6", {})
    sequence = profile.get("sequence", {})
    expected = {
        "schema_version": (profile.get("schema_version"), 1),
        "protocol.version": (protocol.get("version"), PROTOCOL_VERSION),
        "protocol.data_magic": (protocol.get("data_magic"), DATA_MAGIC.decode()),
        "protocol.priming_magic": (
            protocol.get("priming_magic"), PRIMING_MAGIC.decode()
        ),
        "protocol.header_format": (protocol.get("header_format"), HEADER_STRUCT.format),
        "protocol.header_size_bytes": (protocol.get("header_size_bytes"), HEADER_SIZE),
        "protocol.transport_block_size_bytes": (
            protocol.get("transport_block_size_bytes"), TB_SIZE
        ),
        "protocol.payload_capacity_bytes": (
            protocol.get("payload_capacity_bytes"), PAYLOAD_CAPACITY
        ),
        "protocol.last_flag": (protocol.get("last_flag"), FLAG_LAST),
        "protocol.priming_flag": (protocol.get("priming_flag"), FLAG_PRIMING),
        "fixture.size_bytes": (fixture.get("size_bytes"), FIXTURE_SIZE),
        "fixture.blocks": (fixture.get("blocks"), FIXTURE_BLOCKS),
        "fixture.sha256": (fixture.get("sha256"), FIXTURE_SHA256),
        "fixture.file_id_hex": (fixture.get("file_id_hex"), FIXTURE_FILE_ID.hex()),
        "priming.payload_source": (priming.get("payload_source"), "fixture_chunk_0"),
        "priming.payload_length": (priming.get("payload_length"), PAYLOAD_CAPACITY),
        "priming.chunk_index": (priming.get("chunk_index"), PRIMING_CHUNK_INDEX),
        "priming.total_chunks": (priming.get("total_chunks"), 0),
        "priming.original_file_size": (priming.get("original_file_size"), 0),
        "priming.file_id_hex": (priming.get("file_id_hex"), "00" * 16),
        "priming.reserved0": (priming.get("reserved0"), 0),
        "priming.reserved1": (priming.get("reserved1"), 0),
        "phy.tx_split": (phy.get("tx_split"), "SPLIT7_2x"),
        "phy.rx_split": (phy.get("rx_split"), "SPLIT6"),
        "phy.rf_center_mhz": (phy.get("rf_center_mhz"), 2400),
        "phy.xm655_path": (phy.get("xm655_path"), "MFB"),
        "phy.xm655_nominal_band_mhz": (
            phy.get("xm655_nominal_band_mhz"), [1000, 4000]
        ),
        "phy.tx_port_label": (phy.get("tx_port_label"), "MFB_DAC_01"),
        "phy.rx_port_label": (phy.get("rx_port_label"), "MFB_ADC_01"),
        "phy.conducted_connection": (
            phy.get("conducted_connection"),
            "MFB_DAC_01 -> SMA cable -> 20 dB inline attenuator -> "
            "SMA cable -> MFB_ADC_01",
        ),
        "phy.modulation": (phy.get("modulation"), "QPSK"),
        "phy.n_re": (phy.get("n_re"), 145),
        "phy.active_subcarriers": (phy.get("active_subcarriers"), 1740),
        "phy.code_rate_x1024": (phy.get("code_rate_x1024"), 490),
        "phy.bandwidth_mode": (phy.get("bandwidth_mode"), "BW_MODE_HIGH"),
        "phy.expected_rx6_capture_bytes": (
            phy.get("expected_rx6_capture_bytes"), 2904
        ),
        "phy.measured_packets": (phy.get("measured_packets"), 5),
        "quantization.scale": (quantization.get("scale"), 16384.0),
        "quantization.rounding": (
            quantization.get("rounding"), "sign(x)*floor(abs(x)+0.5)"
        ),
        "quantization.saturation_min": (quantization.get("saturation_min"), -32768),
        "quantization.saturation_max": (quantization.get("saturation_max"), 32767),
        "quantization.tx7_2x_waveform_bytes": (
            quantization.get("tx7_2x_waveform_bytes"), 97440
        ),
        "canonical.mat_sha256": (
            canonical.get("mat_sha256"),
            "8a371386b7c9e1258d751aedeb7b5a25ce4e886653f219aebc9b653379737262",
        ),
        "canonical.tx7_2x_text_sha256": (
            canonical.get("tx7_2x_text_sha256"),
            "fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c",
        ),
        "canonical.tx7_2x_binary_sha256": (
            canonical.get("tx7_2x_binary_sha256"),
            "b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b",
        ),
        "canonical.ssb_sha256": (
            canonical.get("ssb_sha256"),
            "2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175",
        ),
        "historical_rx6.capture_sha256": (
            historical.get("capture_sha256"),
            "f30f82d7a24a36e621abeaeb652c8d6c22afe9eb95247969d60cb4920ef11877",
        ),
        "historical_rx6.canonical_tb_sha256": (
            historical.get("canonical_tb_sha256"),
            "abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b",
        ),
        "sequence.priming_entries": (sequence.get("priming_entries"), 1),
        "sequence.measured_entries": (sequence.get("measured_entries"), 5),
        "sequence.capture_names": (
            sequence.get("capture_names"),
            ["Priming.bin", *[f"Packet_{index}.bin" for index in range(5)]],
        ),
    }
    mismatches = [
        f"{name}: expected {wanted!r}, received {actual!r}"
        for name, (actual, wanted) in expected.items()
        if actual != wanted
    ]
    if mismatches:
        raise P0ProtocolError("IMMUTABLE_PROFILE_MISMATCH", "; ".join(mismatches))


def assemble_anti_copy(
    *,
    assembly_profile_path: Path,
    received_manifest_path: Path,
    decoded_tbs_dir: Path,
    output_path: Path,
    tb_size: int = TB_SIZE,
) -> AssemblyResult:
    """Assemble only validated decoded TBs using a sanitized profile.

    The assembler never receives an original/source path.  Chunk identity comes
    solely from each decoded wire header; filenames and attempt order are not
    used for identity.
    """

    capacity = payload_capacity_for(tb_size)
    isolation_root = assembly_profile_path.parent.resolve()
    if assembly_profile_path.is_symlink() or received_manifest_path.is_symlink():
        raise P0ProtocolError("ANTI_COPY_PATH", "manifest symlinks are forbidden")
    if received_manifest_path.parent.resolve() != isolation_root:
        raise P0ProtocolError("ANTI_COPY_PATH", "receive manifest is outside isolation root")
    if decoded_tbs_dir.parent.resolve() != isolation_root or decoded_tbs_dir.is_symlink():
        raise P0ProtocolError("ANTI_COPY_PATH", "decoded TB directory is not isolated")
    try:
        output_path.parent.resolve().relative_to(isolation_root)
    except ValueError as error:
        raise P0ProtocolError("ANTI_COPY_PATH", "output is outside isolation root") from error

    profile = _load_json(assembly_profile_path)
    manifest = _load_json(received_manifest_path)
    if profile.get("schema_version") != 1:
        raise P0ProtocolError("INVALID_ASSEMBLY_PROFILE", "unsupported schema")
    protocol = profile.get("protocol")
    if protocol is not None or tb_size != TB_SIZE:
        expected_protocol = dict(header_size=HEADER_SIZE,
                                 transport_block_size=tb_size, payload_capacity=capacity)
        if not isinstance(protocol, dict) or any(protocol.get(k) != v for k, v in expected_protocol.items()):
            raise P0ProtocolError("ASSEMBLY_FRAMING_CONFLICT", "assembly profile differs from explicit TB/header/capacity contract")
    digest = str(profile.get("profile_digest_identifier", ""))
    manifest_digest = str(manifest.get("profile_digest_identifier", ""))
    if manifest_digest != digest:
        raise P0ProtocolError(
            "PROFILE_DIGEST_MISMATCH", "receive manifest uses a different pinned profile"
        )
    expected = profile.get("expected_file")
    if not isinstance(expected, dict):
        raise P0ProtocolError("INVALID_ASSEMBLY_PROFILE", "expected_file is missing")
    if not decoded_tbs_dir.is_dir():
        raise P0ProtocolError("MISSING_DECODED_DIR", str(decoded_tbs_dir))
    paths = sorted(path for path in decoded_tbs_dir.iterdir() if path.is_file())
    if not paths:
        raise P0ProtocolError("NO_DATA_CHUNKS", "decoded_valid_TBs is empty")
    if any(path.is_symlink() for path in paths):
        raise P0ProtocolError("ANTI_COPY_PATH", "decoded TB symlinks are forbidden")
    blocks, duplicate_count = collect_data_chunks((path.read_bytes() for path in paths), tb_size=tb_size)

    first = blocks[0].header
    checks = {
        "file_id": first.file_id.hex(),
        "total_chunks": first.total_chunks,
        "original_file_size": first.original_file_size,
    }
    for name, actual in checks.items():
        if actual != expected.get(name):
            raise P0ProtocolError(
                "EXPECTED_FILE_MISMATCH",
                f"{name} expected {expected.get(name)!r}, decoded {actual!r}",
            )
    assembled = b"".join(block.payload for block in blocks)
    if len(assembled) != first.original_file_size:
        raise P0ProtocolError(
            "ASSEMBLED_SIZE_MISMATCH",
            f"expected {first.original_file_size}, assembled {len(assembled)}",
        )
    digest_value = sha256_bytes(assembled)
    if digest_value != expected.get("sha256"):
        raise P0ProtocolError(
            "ASSEMBLED_SHA256_MISMATCH",
            f"expected {expected.get('sha256')}, assembled {digest_value}",
        )
    if output_path.exists():
        raise P0ProtocolError("REFUSE_OVERWRITE", str(output_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("xb") as stream:
        stream.write(assembled)
        stream.flush()
        os.fsync(stream.fileno())
    _fsync_directory(output_path.parent)
    return AssemblyResult(
        output_path=output_path,
        sha256=digest_value,
        size_bytes=len(assembled),
        file_id=first.file_id.hex(),
        total_chunks=first.total_chunks,
        exact_duplicate_count=duplicate_count,
    )


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class AtomicCampaign:
    """Create and atomically publish one new ``<campaign>.partial`` tree."""

    def __init__(self, final_directory: Path):
        self.final_directory = final_directory
        self.partial_directory = Path(f"{final_directory}.partial")
        if self.final_directory.exists() or self.partial_directory.exists():
            raise P0ProtocolError(
                "REFUSE_OVERWRITE",
                f"campaign path already exists: {self.final_directory}",
            )
        self.final_directory.parent.mkdir(parents=True, exist_ok=True)
        self.partial_directory.mkdir()
        _fsync_directory(self.final_directory.parent)

    def _target(self, relative_path: str | Path) -> Path:
        relative = Path(relative_path)
        if relative.is_absolute() or ".." in relative.parts:
            raise P0ProtocolError("INVALID_RELATIVE_PATH", str(relative))
        target = self.partial_directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def write_bytes(self, relative_path: str | Path, content: bytes) -> Path:
        target = self._target(relative_path)
        if target.exists():
            raise P0ProtocolError("REFUSE_OVERWRITE", str(target))
        with target.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        _fsync_directory(target.parent)
        return target

    def write_json(self, relative_path: str | Path, content: dict[str, Any]) -> Path:
        payload = (json.dumps(content, indent=2, sort_keys=True) + "\n").encode("utf-8")
        return self.write_bytes(relative_path, payload)

    def fail(self, *, failure_stage: str, message: str, exit_code: int = 1) -> Path:
        marker = self.write_json(
            "FAILED.json",
            {
                "status": "FAILED",
                "failure_stage": failure_stage,
                "message": message,
                "exit_code": exit_code,
            },
        )
        _fsync_directory(self.partial_directory)
        return marker

    def finalize_success(self, summary: dict[str, Any]) -> Path:
        if (self.partial_directory / "FAILED.json").exists():
            raise P0ProtocolError("FAILED_CAMPAIGN", "cannot finalize a failed campaign")
        self.write_json("SUCCESS.json", {"status": "SUCCESS", **summary})
        _fsync_directory(self.partial_directory)
        if self.final_directory.exists():
            raise P0ProtocolError("REFUSE_OVERWRITE", str(self.final_directory))
        os.rename(self.partial_directory, self.final_directory)
        _fsync_directory(self.final_directory.parent)
        return self.final_directory


def prepare_fixture_campaign(
    *, profile_path: Path, expected_profile_sha256: str, output_directory: Path
) -> Path:
    actual_profile_sha256 = sha256_file(profile_path)
    if actual_profile_sha256 != expected_profile_sha256.lower():
        raise P0ProtocolError(
            "PROFILE_DIGEST_MISMATCH",
            f"expected {expected_profile_sha256}, calculated {actual_profile_sha256}",
        )
    # Parsing proves the pinned profile is syntactically an object.  Frozen
    # field-level values are independently enforced by this module and tests.
    profile = _load_json(profile_path)
    validate_immutable_profile(profile)
    fixture = generate_fixture()
    priming, measured = build_fixture_transport_blocks()
    campaign = AtomicCampaign(output_directory)
    try:
        campaign.write_bytes("fixture.bin", fixture)
        campaign.write_bytes("transport_blocks/Priming.tb", priming)
        for index, raw in enumerate(measured):
            campaign.write_bytes(f"transport_blocks/Packet_{index}.tb", raw)
        campaign.write_json(
            "assembly_profile.json", sanitized_assembly_profile(actual_profile_sha256)
        )
        campaign.write_json("fixture_manifest.json", fixture_metadata())
        return campaign.finalize_success(
            {
                "stage": "protocol_fixture",
                "profile_sha256": actual_profile_sha256,
                "hardware_accessed": False,
                "transmitted_waveforms": 0,
            }
        )
    except Exception as error:
        if not (campaign.partial_directory / "FAILED.json").exists():
            campaign.fail(failure_stage="protocol_fixture", message=str(error))
        raise


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    prepare = subparsers.add_parser("prepare-fixture")
    prepare.add_argument("--profile", type=Path, required=True)
    prepare.add_argument("--profile-sha256", required=True)
    prepare.add_argument("--output-directory", type=Path, required=True)
    assemble = subparsers.add_parser("assemble")
    assemble.add_argument("--assembly-profile", type=Path, required=True)
    assemble.add_argument("--received-manifest", type=Path, required=True)
    assemble.add_argument("--decoded-tbs-directory", type=Path, required=True)
    assemble.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    arguments = _parse_arguments()
    if arguments.command == "prepare-fixture":
        output = prepare_fixture_campaign(
            profile_path=arguments.profile,
            expected_profile_sha256=arguments.profile_sha256,
            output_directory=arguments.output_directory,
        )
        print(output)
        return 0
    result = assemble_anti_copy(
        assembly_profile_path=arguments.assembly_profile,
        received_manifest_path=arguments.received_manifest,
        decoded_tbs_dir=arguments.decoded_tbs_directory,
        output_path=arguments.output,
    )
    print(json.dumps(dataclasses.asdict(result), default=str, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
