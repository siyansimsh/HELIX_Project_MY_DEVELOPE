#!/usr/bin/env python3
"""Create a staged, synthetic canonical run for watcher validation; no sockets/RF."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np

TOOL_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BYTES = 97_440
ROWS, COLUMNS = 1740, 14


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".publishing")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def mat_element(kind: int, data: bytes) -> bytes:
    return struct.pack("<II", kind, len(data)) + data + b"\0" * (-len(data) % 8)


def write_numeric_mat(path: Path, arrays: dict[str, np.ndarray]) -> None:
    header = (b"MATLAB 5.0 MAT-file, SYNTHETIC HELIX PHASE 1.5 FIXTURE".ljust(116, b" ")
              + b"\0" * 8 + b"\0\1IM")
    chunks = []
    for name, value in arrays.items():
        array = np.asarray(value)
        if array.ndim == 0:
            array = array.reshape(1, 1)
        if array.ndim == 1:
            array = array[:, None]
        complex_flag = 0x800 if np.iscomplexobj(array) else 0
        body = mat_element(6, struct.pack("<II", 6 | complex_flag, 0))
        body += mat_element(5, np.array(array.shape, dtype="<i4").tobytes())
        body += mat_element(1, name.encode())
        body += mat_element(9, array.real.astype("<f8").tobytes(order="F"))
        if complex_flag:
            body += mat_element(9, array.imag.astype("<f8").tobytes(order="F"))
        chunks.append(mat_element(14, body))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".publishing")
    temporary.write_bytes(header + b"".join(chunks))
    temporary.replace(path)


def wait(seconds: float) -> None:
    if seconds:
        time.sleep(seconds)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="New campaign directory below tools/helix_live_monitor/output")
    parser.add_argument("--stage-seconds", type=float, default=1.0,
                        help="Pause after each publication stage (default: 1.0)")
    args = parser.parse_args()
    if not 0 <= args.stage_seconds <= 30:
        parser.error("--stage-seconds must be between 0 and 30")
    target = args.output.resolve()
    try:
        target.relative_to((TOOL_ROOT / "output").resolve())
    except ValueError:
        parser.error("--output must be below tools/helix_live_monitor/output")
    if target.exists():
        parser.error("--output already exists; refusing to overwrite staged evidence")

    run = target / "run_01"
    engine = run / "engine"
    raw_dir, transport_dir = engine / "raw", engine / "transport"
    raw_dir.mkdir(parents=True)
    transport_dir.mkdir(parents=True)
    print("WAITING: created empty synthetic run", flush=True)
    wait(args.stage_seconds)

    manifest = {
        "schema_version": 10,
        "experiment_name": "FRESH015 SYNTHETIC FILE-PUBLICATION FIXTURE — NOT RF",
        "mode": "loopback", "dry_run": True,
        "control": {"protocol": "synthetic-fresh015-exact4900-bwlow-10392-completion-barrier"},
        "rf": {"center_frequency_mhz": 4900},
        "phy": {"rx_split": "SPLIT7_2x", "tx_split": "SPLIT7_2x", "n_re": 145,
                "modulation": "QPSK", "code_rate": "490/1024",
                "bandwidth_mode": "BW_MODE_LOW"},
        "capture": {"expected_rx_bytes_per_packet": EXPECTED_BYTES,
                    "rx_bytes_per_packet": EXPECTED_BYTES, "requested_packets": 1,
                    "received_packets": 1, "receive_failures": 0, "status": "complete"},
        "metadata_flags": {"channel_estimation": False, "energy": False, "cfo": False},
        "measurements": {"signal_power": [], "noise_power": [], "cfo_hz": []},
    }
    write_json(engine / "manifest.json", manifest)
    write_json(engine / "stage_evidence.json", {
        "campaign_id": "SYNTHETIC_PHASE15", "runtime_ssb_delay": 10392,
        "capture_status": "synthetic_progressive_publication"})
    transport_path = transport_dir / "Packet_0_transport.json"
    transport = {
        "packet_index_zero_based": 0, "profile": {"rx_split": "SPLIT7_2x", "n_re": 145},
        "receive": {"status": "timeout_no_data", "expected_bytes": EXPECTED_BYTES,
                    "received_bytes": 0, "observed_datagram_count": 0,
                    "expected_datagram_count": 12},
        "datagrams": [],
    }
    write_json(transport_path, transport)
    print("NO DATA: published a synthetic zero-byte timeout receipt", flush=True)
    wait(args.stage_seconds)

    rng = np.random.default_rng(60915)
    qpsk = ((2 * rng.integers(0, 2, (ROWS, COLUMNS)) - 1)
            + 1j * (2 * rng.integers(0, 2, (ROWS, COLUMNS)) - 1)) / np.sqrt(2)
    k = np.arange(ROWS)
    channel = ((0.9 + 0.2 * np.cos(2 * np.pi * k / ROWS))
               * np.exp(1j * 3 * np.pi * k / ROWS))[:, None]
    grid = qpsk * channel
    samples = np.rint(grid.reshape(-1, order="F") * 1024).astype(np.complex64)
    pairs = samples.reshape(-1, 2)
    raw = np.column_stack((pairs.real, pairs.imag)).astype("<i2").tobytes()
    assert len(raw) == EXPECTED_BYTES
    raw_path = raw_dir / "Packet_0.bin"
    raw_path.write_bytes(raw[:16_384])
    transport["receive"].update(status="partial", received_bytes=16_384,
                                observed_datagram_count=2)
    transport["datagrams"] = [{"monotonic_timestamp_ns": 1000},
                              {"monotonic_timestamp_ns": 2000}]
    write_json(transport_path, transport)
    print("PARTIAL: published 16,384-byte Packet_0 and transport receipt", flush=True)
    wait(args.stage_seconds)

    temporary_raw = raw_path.with_suffix(".publishing")
    temporary_raw.write_bytes(raw)
    temporary_raw.replace(raw_path)
    transport["receive"].update(status="complete", received_bytes=EXPECTED_BYTES,
                                observed_datagram_count=12)
    transport["datagrams"] = [{"monotonic_timestamp_ns": 1000 + i * 1000}
                              for i in range(12)]
    write_json(transport_path, transport)
    print("COMPLETE RAW GRID: published exact 97,440-byte Packet_0", flush=True)
    wait(args.stage_seconds)

    channel_path = run / "decode" / "canonical" / "channel" / "Packet_0_channel.mat"
    write_numeric_mat(channel_path, {
        "packet_index": np.array(0), "estChannelGrid": np.tile(channel, (1, COLUMNS)),
        "equalizedPDSCH": qpsk.reshape(-1), "noiseVariance": np.array(0.0025),
        "snrDbUnitSignalAssumption": np.array(26.0206),
    })
    summary_path = run / "decode" / "canonical" / "summary.json"
    write_json(summary_path, {
        "schema_version": 1,
        "configuration": {"n_re": 145, "active_subcarriers": ROWS,
                          "symbols_per_slot": COLUMNS, "grid_scaling": 1024,
                          "expected_grid_bytes": EXPECTED_BYTES},
        "packets": [{"packet_index": 0, "status": "decoded",
                     "raw_sha256": digest(raw_path),
                     "channel_product": str(channel_path.resolve())}],
    })
    payload = bytes((i * 17) % 256 for i in range(2688))
    decoded_path = run / "decode" / "decoded_payload_msb_first.bin"
    reference_path = run / "decode" / "reference_payload_msb_first.bin"
    decoded_path.write_bytes(payload)
    reference_path.write_bytes(payload)
    fixed_path = run / "decode" / "FIXED_10392_BARRIER_REPRO_RESULT.json"
    fixed = {
        "schema_version": 1, "review_fixture": True,
        "identity": {"raw_grid_sha256": digest(raw_path),
                     "manifest_sha256": digest(engine / "manifest.json"),
                     "transport_receipt_sha256": digest(transport_path),
                     "canonical_summary_sha256": digest(summary_path)},
        "raw_format_gate": {"pass": True, "bytes": EXPECTED_BYTES,
                            "byte_order": "little-endian", "component_type": "int16",
                            "beat_order": "I0 I1 Q0 Q1",
                            "int16_components": ROWS * COLUMNS * 2,
                            "complex_samples": ROWS * COLUMNS,
                            "grid_rows": ROWS, "grid_columns": COLUMNS,
                            "grid_scaling": 1024, "alternate_formats_tried": 0},
        "channel_equalization": {"dmrs_raw_normalized_correlation": 0.20,
                                 "dmrs_equalized_normalized_correlation": 0.995,
                                 "qpsk_exact_reference_evm_rms_percent": 4.2,
                                 "qpsk_exact_reference_evm_per_symbol_percent": [4.2] * COLUMNS},
        "ldpc": {"cb_crc_pass": [True, True, True], "all_cb_crc_pass": True,
                 "tb_crc_pass": True},
        "bit_exact": {"decoded_payload_path": str(decoded_path.resolve()),
                      "decoded_payload_sha256": digest(decoded_path),
                      "reference_payload_path": str(reference_path.resolve()),
                      "reference_payload_sha256": digest(reference_path),
                      "payload_bit_exact": True, "error_bit_count": 0, "ber": 0.0},
        "terminal_result": "SYNTHETIC_FIXED_DECODE_PASS",
    }
    write_json(fixed_path, fixed)
    write_json(run / "RUN_PASS.json", {
        "schema_version": 1, "status": "SYNTHETIC_FIXTURE_PASS",
        "barrier": {"pre_priming_zero": True, "post_priming_one": True,
                    "transition_before_measured_reservation": True},
        "evidence_sha256": {"fixed_decode": digest(fixed_path)},
    })
    print("DECODED RESULT: published canonical MAT, fixed metrics, CRC and payload evidence", flush=True)
    wait(args.stage_seconds)
    print(str(target), flush=True)
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
