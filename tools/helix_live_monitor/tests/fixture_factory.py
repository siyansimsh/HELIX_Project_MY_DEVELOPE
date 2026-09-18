"""Small, explicitly fabricated file fixtures; never hardware evidence."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def pack_quad(values: np.ndarray) -> bytes:
    pairs = values.reshape(-1, 2)
    return np.column_stack((pairs.real, pairs.imag)).astype("<i2").tobytes()


def fixture(root: Path, n_re: int = 1) -> np.ndarray:
    for directory in ("raw", "transport", "metadata"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    size = n_re * 12 * 14
    # Deliberately asymmetric I/Q and column boundaries detect swaps/transposes.
    values = (np.arange(size) % 30000 - 200) + 1j * (500 - np.arange(size) % 30000)
    raw = pack_quad(values)
    (root / "raw/Packet_0.bin").write_bytes(raw)
    write_json(root / "manifest.json", {
        "schema_version": 10, "dry_run": True, "mode": "loopback",
        "experiment_name": "FABRICATED UNIT TEST FIXTURE — NOT RF",
        "phy": {"rx_split": "SPLIT7_2x", "tx_split": "SPLIT7_2x", "n_re": n_re,
                "modulation": "QPSK", "code_rate": "490/1024", "bandwidth_mode": "BW_MODE_LOW"},
        "rf": {"center_frequency_mhz": 4900},
        "capture": {"expected_rx_bytes_per_packet": len(raw), "rx_bytes_per_packet": len(raw),
                    "requested_packets": 1, "received_packets": 1, "receive_failures": 0,
                    "status": "complete"},
        "metadata_flags": {"channel_estimation": False, "energy": False, "cfo": False},
        "measurements": {"signal_power": [], "noise_power": [], "cfo_hz": []},
    })
    write_json(root / "transport/Packet_0_transport.json", {
        "packet_index_zero_based": 0, "profile": {"rx_split": "SPLIT7_2x", "n_re": n_re},
        "receive": {"status": "complete", "expected_bytes": len(raw), "received_bytes": len(raw),
                    "observed_datagram_count": 1, "expected_datagram_count": 1},
        "datagrams": [{"monotonic_timestamp_ns": 123456789}],
    })
    return values.reshape((n_re * 12, 14), order="F") / 1024


def numeric_mat(path: Path, arrays: dict[str, np.ndarray]) -> None:
    """Minimal MATLAB v5 fixture writer, not a production parser."""
    def element(kind: int, data: bytes) -> bytes:
        return struct.pack("<II", kind, len(data)) + data + b"\0" * (-len(data) % 8)
    header = b"MATLAB 5.0 MAT-file, FABRICATED HELIX TEST FIXTURE".ljust(116, b" ") + b"\0" * 8 + b"\0\1IM"
    chunks = []
    for name, array in arrays.items():
        array = np.asarray(array)
        if array.ndim == 0:
            array = array.reshape(1, 1)
        if array.ndim == 1:
            array = array[:, None]
        complex_flag = 0x800 if np.iscomplexobj(array) else 0
        body = element(6, struct.pack("<II", 6 | complex_flag, 0))
        body += element(5, np.array(array.shape, dtype="<i4").tobytes())
        body += element(1, name.encode())
        body += element(9, array.real.astype("<f8").tobytes(order="F"))
        if complex_flag:
            body += element(9, array.imag.astype("<f8").tobytes(order="F"))
        chunks.append(element(14, body))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + b"".join(chunks))
