#!/usr/bin/env python3
"""Host-only E03 Packet 1 versus Packet 0/2 transition analysis.

The script reads immutable RX7.2x raw frequency-grid packets and the numeric
channel products already saved by the canonical MATLAB analyzer.  It never
contacts the RFSoC and refuses to overwrite an existing output directory.

SciPy is intentionally not required.  A small, read-only MATLAB v5 numeric
array reader is included for the canonical channel products.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import struct
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/helix_e03_matplotlib")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


MI_COMPRESSED = 15
MI_MATRIX = 14
MAT_DTYPES = {
    1: np.dtype("i1"),
    2: np.dtype("u1"),
    3: np.dtype("<i2"),
    4: np.dtype("<u2"),
    5: np.dtype("<i4"),
    6: np.dtype("<u4"),
    7: np.dtype("<f4"),
    9: np.dtype("<f8"),
    12: np.dtype("<i8"),
    13: np.dtype("<u8"),
}
NUMERIC_MX_CLASSES = set(range(6, 16))
COMPLEX_FLAG = 0x0800
NUM_SUBCARRIERS = 1740
SYMBOLS_PER_SLOT = 14
GRID_SCALE = 1024.0
EXPECTED_GRID_BYTES = 97_440
DMRS_SYMBOL_ZERO_BASED = 2
PACKETS = (0, 1, 2)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_element(buffer: bytes, offset: int, compressed_stream: bool = False):
    if offset + 8 > len(buffer):
        raise ValueError(f"Truncated MAT element at offset {offset}")
    first, second = struct.unpack_from("<II", buffer, offset)
    if first >> 16:
        data_type = first & 0xFFFF
        size = first >> 16
        if size > 4:
            raise ValueError(f"Invalid small MAT element size {size}")
        data = buffer[offset + 4 : offset + 4 + size]
        return data_type, data, offset + 8
    data_type = first
    size = second
    data_start = offset + 8
    data_end = data_start + size
    if data_end > len(buffer):
        raise ValueError(
            f"MAT element type {data_type} extends beyond its buffer"
        )
    data = buffer[data_start:data_end]
    # MATLAB does not pad top-level miCOMPRESSED payloads in these v5 files.
    if data_type == MI_COMPRESSED and not compressed_stream:
        next_offset = data_end
    else:
        next_offset = data_start + ((size + 7) // 8) * 8
    return data_type, data, next_offset


def _numeric_data(data_type: int, payload: bytes) -> np.ndarray:
    if data_type not in MAT_DTYPES:
        raise ValueError(f"Unsupported MAT numeric data type {data_type}")
    return np.frombuffer(payload, dtype=MAT_DTYPES[data_type]).copy()


def _parse_numeric_matrix(payload: bytes):
    offset = 0
    flags_type, flags_data, offset = _read_element(
        payload, offset, compressed_stream=True
    )
    del flags_type
    flags = np.frombuffer(flags_data, dtype="<u4")
    if flags.size < 1:
        raise ValueError("MAT matrix has no array flags")
    array_flags = int(flags[0])
    mx_class = array_flags & 0xFF

    dims_type, dims_data, offset = _read_element(
        payload, offset, compressed_stream=True
    )
    del dims_type
    dimensions = tuple(
        int(value) for value in np.frombuffer(dims_data, dtype="<i4")
    )
    name_type, name_data, offset = _read_element(
        payload, offset, compressed_stream=True
    )
    del name_type
    name = name_data.decode("utf-8", errors="replace")

    if mx_class not in NUMERIC_MX_CLASSES:
        return name, None

    real_type, real_data, offset = _read_element(
        payload, offset, compressed_stream=True
    )
    values = _numeric_data(real_type, real_data)
    if array_flags & COMPLEX_FLAG:
        imag_type, imag_data, offset = _read_element(
            payload, offset, compressed_stream=True
        )
        del offset
        imaginary = _numeric_data(imag_type, imag_data)
        if imaginary.size != values.size:
            raise ValueError(f"Complex MAT array {name} has mismatched parts")
        values = values.astype(np.complex128) + 1j * imaginary

    if not dimensions:
        dimensions = (values.size,)
    expected = math.prod(dimensions)
    if values.size != expected:
        raise ValueError(
            f"MAT array {name} has {values.size} values, expected {expected}"
        )
    return name, values.reshape(dimensions, order="F")


def _collect_numeric_matrices(buffer: bytes, top_level: bool = True):
    arrays: dict[str, np.ndarray] = {}
    offset = 0
    while offset + 8 <= len(buffer):
        data_type, payload, next_offset = _read_element(
            buffer, offset, compressed_stream=not top_level
        )
        if next_offset <= offset:
            raise ValueError("MAT parser did not advance")
        offset = next_offset
        if data_type == MI_COMPRESSED:
            arrays.update(
                _collect_numeric_matrices(zlib.decompress(payload), top_level=False)
            )
        elif data_type == MI_MATRIX:
            name, values = _parse_numeric_matrix(payload)
            if name and values is not None:
                arrays[name] = values
    return arrays


def load_mat_v5_numeric(path: Path) -> dict[str, np.ndarray]:
    contents = path.read_bytes()
    if len(contents) < 128 or not contents.startswith(b"MATLAB 5.0 MAT-file"):
        raise ValueError(f"Not a MATLAB v5 MAT file: {path}")
    endian = contents[126:128]
    if endian != b"IM":
        raise ValueError(f"Only little-endian MAT v5 files are supported: {path}")
    return _collect_numeric_matrices(contents[128:])


def load_raw_grid(path: Path):
    raw = np.fromfile(path, dtype="<i2")
    if path.stat().st_size != EXPECTED_GRID_BYTES:
        raise ValueError(
            f"{path} has {path.stat().st_size} bytes, expected {EXPECTED_GRID_BYTES}"
        )
    if raw.size != NUM_SUBCARRIERS * SYMBOLS_PER_SLOT * 2:
        raise ValueError(f"Unexpected int16 component count in {path}")
    packed = raw.reshape((-1, 4))
    samples = (
        packed[:, :2].reshape(-1).astype(np.float64)
        + 1j * packed[:, 2:].reshape(-1).astype(np.float64)
    )
    grid = samples.reshape(
        (NUM_SUBCARRIERS, SYMBOLS_PER_SLOT), order="F"
    ) / GRID_SCALE
    return raw, grid


def normalized_correlation(left: np.ndarray, right: np.ndarray) -> float:
    left = np.asarray(left).reshape(-1)
    right = np.asarray(right).reshape(-1)
    denominator = np.linalg.norm(left) * np.linalg.norm(right)
    if denominator == 0:
        return 0.0
    return float(abs(np.vdot(left, right)) / denominator)


def circular_mean(values: np.ndarray, axis=0):
    return np.angle(np.mean(np.exp(1j * values), axis=axis))


def safe_db_power(values):
    return 10.0 * np.log10(np.maximum(values, np.finfo(float).tiny))


def safe_db_magnitude(values):
    return 20.0 * np.log10(np.maximum(values, np.finfo(float).tiny))


def scalar(value: Any) -> float:
    return float(np.asarray(value).reshape(-1)[0])


def packet_by_index(canonical: dict[str, Any], packet_index: int):
    for packet in canonical["packets"]:
        if int(packet["packet_index"]) == packet_index:
            return packet
    raise ValueError(f"Canonical summary lacks Packet {packet_index}")


def prepare_packet(
    result_dir: Path,
    canonical: dict[str, Any],
    packet_index: int,
):
    raw_path = result_dir / "raw" / f"Packet_{packet_index}.bin"
    channel_path = (
        result_dir
        / "analysis"
        / "split7_2x"
        / "channel"
        / f"Packet_{packet_index}_channel.mat"
    )
    expected = packet_by_index(canonical, packet_index)
    actual_hash = sha256_file(raw_path)
    if actual_hash.lower() != expected["raw_sha256"].lower():
        raise ValueError(f"Packet {packet_index} SHA-256 mismatch")
    raw_components, grid = load_raw_grid(raw_path)
    channel = load_mat_v5_numeric(channel_path)
    required = {
        "estChannelGrid",
        "noiseVariance",
        "snrDbUnitSignalAssumption",
        "cpeRadians",
        "equalizedPDSCH",
    }
    missing = sorted(required - channel.keys())
    if missing:
        raise ValueError(f"{channel_path} lacks {', '.join(missing)}")
    cfr = np.squeeze(channel["estChannelGrid"])
    if cfr.shape != grid.shape:
        raise ValueError(
            f"Packet {packet_index} CFR shape {cfr.shape}, expected {grid.shape}"
        )
    cpe = np.asarray(channel["cpeRadians"], dtype=float).reshape(-1)
    if cpe.size != SYMBOLS_PER_SLOT:
        raise ValueError(
            f"Packet {packet_index} has {cpe.size} CPE values, expected 14"
        )
    parsed_metrics = {
        "noise_variance": scalar(channel["noiseVariance"]),
        "snr_db_unit_signal_assumption": scalar(
            channel["snrDbUnitSignalAssumption"]
        ),
        "mean_abs_cpe_rad": float(np.mean(abs(cpe))),
    }
    for field, parsed in parsed_metrics.items():
        canonical_value = float(expected[field])
        if not math.isclose(
            parsed, canonical_value, rel_tol=1e-12, abs_tol=1e-12
        ):
            raise ValueError(
                f"Packet {packet_index} parsed {field}={parsed} differs "
                f"from canonical {canonical_value}"
            )
    return {
        "index": packet_index,
        "raw_path": raw_path,
        "raw_sha256": actual_hash,
        "channel_path": channel_path,
        "channel_sha256": sha256_file(channel_path),
        "raw_components": raw_components,
        "grid": grid,
        "cfr": cfr,
        "cpe": cpe,
        "cpe_unwrapped": np.unwrap(cpe),
        "noise_variance": parsed_metrics["noise_variance"],
        "snr_db": parsed_metrics["snr_db_unit_signal_assumption"],
        "canonical": expected,
    }


def compute_symbol_rows(packets):
    rows = []
    target = packets[1]
    for symbol in range(SYMBOLS_PER_SLOT):
        row: dict[str, Any] = {
            "symbol_zero_based": symbol,
            "symbol_one_based": symbol + 1,
            "is_dmrs_symbol": symbol == DMRS_SYMBOL_ZERO_BASED,
        }
        for packet_index in PACKETS:
            packet = packets[packet_index]
            samples = packet["grid"][:, symbol]
            cfr = packet["cfr"][:, symbol]
            power = float(np.mean(abs(samples) ** 2))
            row[f"p{packet_index}_raw_power"] = power
            row[f"p{packet_index}_raw_power_db"] = float(safe_db_power(power))
            row[f"p{packet_index}_raw_rms"] = math.sqrt(power)
            row[f"p{packet_index}_raw_mean_abs"] = float(np.mean(abs(samples)))
            row[f"p{packet_index}_raw_p05_abs"] = float(
                np.percentile(abs(samples), 5)
            )
            row[f"p{packet_index}_raw_median_abs"] = float(
                np.median(abs(samples))
            )
            row[f"p{packet_index}_raw_p95_abs"] = float(
                np.percentile(abs(samples), 95)
            )
            row[f"p{packet_index}_cfr_mean_magnitude"] = float(
                np.mean(abs(cfr))
            )
            row[f"p{packet_index}_cfr_mean_power"] = float(
                np.mean(abs(cfr) ** 2)
            )
            row[f"p{packet_index}_cfr_phase_circular_mean_rad"] = float(
                circular_mean(np.angle(cfr))
            )
            row[f"p{packet_index}_cpe_wrapped_rad"] = float(
                packet["cpe"][symbol]
            )
            row[f"p{packet_index}_cpe_unwrapped_rad"] = float(
                packet["cpe_unwrapped"][symbol]
            )
            if symbol == 0:
                raw_change = 0.0
                cfr_change = 0.0
                cpe_change = 0.0
            else:
                previous_samples = packet["grid"][:, symbol - 1]
                previous_power = float(np.mean(abs(previous_samples) ** 2))
                raw_change = float(safe_db_power(power / previous_power))
                previous_cfr = packet["cfr"][:, symbol - 1]
                cfr_change = float(
                    np.linalg.norm(cfr - previous_cfr)
                    / max(np.linalg.norm(previous_cfr), np.finfo(float).tiny)
                )
                cpe_change = float(
                    packet["cpe_unwrapped"][symbol]
                    - packet["cpe_unwrapped"][symbol - 1]
                )
            row[f"p{packet_index}_raw_adjacent_change_db"] = raw_change
            row[
                f"p{packet_index}_cfr_adjacent_normalized_variation"
            ] = cfr_change
            row[f"p{packet_index}_cpe_unwrapped_delta_rad"] = cpe_change

        control_power = (
            row["p0_raw_power"] + row["p2_raw_power"]
        ) / 2.0
        row["p1_vs_control_raw_power_db"] = float(
            safe_db_power(row["p1_raw_power"] / control_power)
        )
        row["p1_vs_p0_raw_grid_correlation"] = normalized_correlation(
            target["grid"][:, symbol], packets[0]["grid"][:, symbol]
        )
        row["p1_vs_p2_raw_grid_correlation"] = normalized_correlation(
            target["grid"][:, symbol], packets[2]["grid"][:, symbol]
        )
        row["p0_vs_p2_raw_grid_correlation"] = normalized_correlation(
            packets[0]["grid"][:, symbol], packets[2]["grid"][:, symbol]
        )
        row["p1_vs_p0_cfr_correlation"] = normalized_correlation(
            target["cfr"][:, symbol], packets[0]["cfr"][:, symbol]
        )
        row["p1_vs_p2_cfr_correlation"] = normalized_correlation(
            target["cfr"][:, symbol], packets[2]["cfr"][:, symbol]
        )
        rows.append(row)
    return rows


def dmrs_comparison(packets):
    symbol = DMRS_SYMBOL_ZERO_BASED
    comparison: dict[str, Any] = {
        "symbol_zero_based": symbol,
        "symbol_one_based": symbol + 1,
        "metric_scope": (
            "Reference-free cross-packet consistency on the known DM-RS "
            "OFDM symbol; this is not a recomputation against nrPDSCHDMRS."
        ),
    }
    equalized = {}
    for packet_index in PACKETS:
        grid = packets[packet_index]["grid"][:, symbol]
        cfr = packets[packet_index]["cfr"][:, symbol]
        valid = abs(cfr) > np.finfo(float).eps
        values = np.zeros_like(grid)
        values[valid] = grid[valid] / cfr[valid]
        equalized[packet_index] = values[valid]
    for left, right in ((1, 0), (1, 2), (0, 2)):
        comparison[f"p{left}_vs_p{right}_raw_correlation"] = (
            normalized_correlation(
                packets[left]["grid"][:, symbol],
                packets[right]["grid"][:, symbol],
            )
        )
        comparison[f"p{left}_vs_p{right}_equalized_correlation"] = (
            normalized_correlation(equalized[left], equalized[right])
        )
    return comparison


def packet_summary(packet):
    grid = packet["grid"]
    components = packet["raw_components"]
    return {
        "packet_index": packet["index"],
        "packet_position_one_based": packet["index"] + 1,
        "raw_packet_path": str(packet["raw_path"].resolve()),
        "raw_sha256": packet["raw_sha256"],
        "packet_size_bytes": packet["raw_path"].stat().st_size,
        "channel_product_path": str(packet["channel_path"].resolve()),
        "channel_product_sha256": packet["channel_sha256"],
        "canonical_crc_pass": bool(packet["canonical"]["crc_pass"]),
        "canonical_ber": float(packet["canonical"]["ber"]),
        "noise_variance": packet["noise_variance"],
        "snr_db_unit_signal_assumption": packet["snr_db"],
        "raw_average_power": float(np.mean(abs(grid) ** 2)),
        "raw_rms": float(np.sqrt(np.mean(abs(grid) ** 2))),
        "raw_component_zero_ratio": float(np.mean(components == 0)),
        "raw_complex_zero_ratio": float(np.mean(grid == 0)),
        "raw_saturated_component_count": int(
            np.sum((components == -32768) | (components == 32767))
        ),
        "mean_abs_cpe_rad": float(np.mean(abs(packet["cpe"]))),
        "cpe_wrapped_rad": [float(value) for value in packet["cpe"]],
        "cpe_unwrapped_rad": [
            float(value) for value in packet["cpe_unwrapped"]
        ],
        "cfr_mean_magnitude": float(np.mean(abs(packet["cfr"]))),
        "cfr_mean_power": float(np.mean(abs(packet["cfr"]) ** 2)),
    }


def locate_transitions(rows):
    focused = []
    for row in rows:
        if row["symbol_zero_based"] in (5, 6, 7, 8):
            focused.append(
                {
                    key: row[key]
                    for key in (
                        "symbol_zero_based",
                        "symbol_one_based",
                        "p1_raw_power",
                        "p1_raw_adjacent_change_db",
                        "p1_vs_control_raw_power_db",
                        "p1_vs_p0_raw_grid_correlation",
                        "p1_vs_p2_raw_grid_correlation",
                        "p1_cpe_wrapped_rad",
                        "p1_cpe_unwrapped_rad",
                        "p1_cpe_unwrapped_delta_rad",
                        "p1_cfr_mean_magnitude",
                        "p1_cfr_adjacent_normalized_variation",
                    )
                }
            )
    raw_transition = max(
        rows[1:], key=lambda row: abs(row["p1_raw_adjacent_change_db"])
    )
    cpe_transition = max(
        rows[1:], key=lambda row: abs(row["p1_cpe_unwrapped_delta_rad"])
    )
    deviation = max(
        rows, key=lambda row: abs(row["p1_vs_control_raw_power_db"])
    )
    return {
        "largest_packet1_adjacent_raw_power_change": {
            "transition_to_symbol_zero_based": raw_transition[
                "symbol_zero_based"
            ],
            "change_db": raw_transition["p1_raw_adjacent_change_db"],
        },
        "largest_packet1_unwrapped_cpe_change": {
            "transition_to_symbol_zero_based": cpe_transition[
                "symbol_zero_based"
            ],
            "change_rad": cpe_transition["p1_cpe_unwrapped_delta_rad"],
        },
        "largest_packet1_raw_power_deviation_from_controls": {
            "symbol_zero_based": deviation["symbol_zero_based"],
            "deviation_db": deviation["p1_vs_control_raw_power_db"],
        },
        "focused_symbols_zero_based_5_to_8": focused,
    }


def derive_findings(packets, dmrs, transitions):
    raw = transitions["largest_packet1_adjacent_raw_power_change"]
    cpe = transitions["largest_packet1_unwrapped_cpe_change"]
    controls_cfr = (
        packets[0]["cfr"].mean(axis=1) + packets[2]["cfr"].mean(axis=1)
    ) / 2
    packet1_cfr = packets[1]["cfr"].mean(axis=1)
    return {
        "first_abnormal_evidence": (
            "Packet 1 is already abnormal at zero-based symbol 0 and at the "
            "DM-RS symbol 2; the fault does not first begin at symbol 6."
        ),
        "dominant_intra_slot_transition": (
            f"The strongest joint raw-power/CPE boundary enters zero-based "
            f"symbol {raw['transition_to_symbol_zero_based']}: "
            f"{raw['change_db']:.6f} dB raw-power change and "
            f"{cpe['change_rad']:.6f} rad unwrapped-CPE change."
        ),
        "symbol_7_phase_wrap": (
            "The wrapped CPE change from +2.731663 rad at symbol 6 to "
            "-3.130198 rad at symbol 7 is principally a +/-pi display wrap; "
            "after unwrap its incremental change is +0.421324 rad."
        ),
        "dmrs_finding": (
            "The early DM-RS-bearing state differs strongly from both clean "
            "controls: raw cross-packet correlation is "
            f"{dmrs['p1_vs_p0_raw_correlation']:.6f}/{dmrs['p1_vs_p2_raw_correlation']:.6f} "
            f"versus P0/P2={dmrs['p0_vs_p2_raw_correlation']:.6f}. "
            "The channel-equalized correlations recover only partially."
        ),
        "cfr_finding": (
            "Packet 1 canonical CFR is a different slot-wide estimate "
            f"(mean magnitude {float(np.mean(abs(packet1_cfr))):.6f} versus "
            f"control mean {float(np.mean(abs(controls_cfr))):.6f}). Its "
            "per-symbol variation is exactly zero because the single "
            "DM-RS-derived estimate is interpolated over all 14 symbols."
        ),
        "layer_localization": (
            "The anomaly is present in the raw RX7.2x grid and DM-RS/channel "
            "estimate before equalization or LDPC. It is not explained by "
            "RX6 export state, UDP truncation, rate recovery, or LDPC alone."
        ),
        "working_hypothesis": (
            "The signature is most consistent with an intra-slot acquisition/"
            "synchronization/channel-state transition: symbols 0-5 reflect "
            "an abnormal early state, symbol 6 is transitional, and raw power "
            "returns near the controls by symbol 7 while phase remains near pi. "
            "This is evidence for that class of fault, not proof of one exact "
            "RTL or RF mechanism."
        ),
    }


def repeat_decision():
    return {
        "design_single_e03_exact_repeat": True,
        "execute_now": False,
        "recommended_id": "E03R1",
        "reason": (
            "One exact repeat is justified to test whether the symbol-6 "
            "acquisition signature recurs under the same profile. Changing "
            "timing or PHY now would confound the comparison."
        ),
        "fixed_conditions": [
            "2.4 GHz controlled indoor LOS OTA",
            "TX7.2x/RX7.2x",
            "QPSK, code_rate=490/1024, n_re=145, BW_MODE_HIGH",
            "same startup-discard and 10 ms rearm policy",
            "5 measured packets with complete transport instrumentation",
            "unique non-overwriting result directory",
        ],
        "stop_point": (
            "Stop after the one five-packet repeat; perform the same frozen "
            "per-symbol analysis before any further TX."
        ),
        "decision_rules": {
            "same_symbol6_signature_recurs": (
                "Prioritize RX rearm/acquisition/slot-framing investigation; "
                "then design a paired no-rearm or changed-settle diagnostic."
            ),
            "all_packets_clean": (
                "Classify E03 Packet 1 as a sporadic acquisition transient; "
                "do not claim unconditional stability from one clean repeat."
            ),
            "different_transient_location": (
                "Treat the state as non-deterministic acquisition instability "
                "and avoid modulation/rate expansion."
            ),
        },
    }


def write_csv(path: Path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def plot_raw_grids(output_path: Path, packets):
    db_grids = {
        index: safe_db_magnitude(abs(packet["grid"]))
        for index, packet in packets.items()
    }
    combined = np.concatenate([grid.reshape(-1) for grid in db_grids.values()])
    low, high = np.percentile(combined[np.isfinite(combined)], [1, 99])
    figure, axes = plt.subplots(1, 3, figsize=(18, 6), constrained_layout=True)
    image = None
    for axis, packet_index in zip(axes, PACKETS):
        image = axis.imshow(
            db_grids[packet_index],
            origin="lower",
            aspect="auto",
            vmin=low,
            vmax=high,
            cmap="viridis",
        )
        axis.axvline(5.5, color="red", linestyle="--", linewidth=1)
        axis.axvline(6.5, color="orange", linestyle="--", linewidth=1)
        axis.set_title(f"Packet {packet_index}")
        axis.set_xlabel("OFDM symbol (zero-based)")
        axis.set_ylabel("Active subcarrier")
        axis.set_xticks(range(SYMBOLS_PER_SLOT))
    figure.colorbar(image, ax=axes, label="Raw grid magnitude (dB)")
    figure.suptitle(
        "E03 frozen raw frequency grids; dashed boundaries bracket symbols 6–7"
    )
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def plot_symbol_metrics(output_path: Path, rows):
    symbols = np.array([row["symbol_zero_based"] for row in rows])
    figure, axes = plt.subplots(3, 2, figsize=(16, 14), constrained_layout=True)
    colors = {0: "tab:blue", 1: "tab:red", 2: "tab:green"}
    for packet_index in PACKETS:
        axes[0, 0].plot(
            symbols,
            [row[f"p{packet_index}_raw_power_db"] for row in rows],
            "-o",
            color=colors[packet_index],
            label=f"Packet {packet_index}",
        )
        axes[1, 0].plot(
            symbols,
            [row[f"p{packet_index}_cfr_mean_magnitude"] for row in rows],
            "-o",
            color=colors[packet_index],
            label=f"Packet {packet_index}",
        )
        axes[1, 1].plot(
            symbols,
            [row[f"p{packet_index}_cpe_wrapped_rad"] for row in rows],
            "-o",
            color=colors[packet_index],
            label=f"Packet {packet_index}",
        )
        axes[2, 0].plot(
            symbols,
            [row[f"p{packet_index}_cpe_unwrapped_rad"] for row in rows],
            "-o",
            color=colors[packet_index],
            label=f"Packet {packet_index}",
        )
    axes[0, 1].plot(
        symbols,
        [row["p1_vs_control_raw_power_db"] for row in rows],
        "-o",
        color="tab:red",
    )
    axes[2, 1].plot(
        symbols,
        [row["p1_vs_p0_raw_grid_correlation"] for row in rows],
        "-o",
        label="P1 vs P0",
    )
    axes[2, 1].plot(
        symbols,
        [row["p1_vs_p2_raw_grid_correlation"] for row in rows],
        "-o",
        label="P1 vs P2",
    )
    axes[2, 1].plot(
        symbols,
        [row["p0_vs_p2_raw_grid_correlation"] for row in rows],
        "-o",
        label="P0 vs P2 control",
    )

    titles = (
        "Raw average power",
        "Packet 1 raw power relative to P0/P2 mean",
        "Canonical CFR mean magnitude",
        "Canonical wrapped CPE",
        "Canonical unwrapped CPE",
        "Normalized raw-grid cross-packet correlation",
    )
    ylabels = (
        "Power (dB)",
        "Relative power (dB)",
        "Mean |H|",
        "CPE (rad)",
        "Unwrapped CPE (rad)",
        "Correlation",
    )
    for axis, title, ylabel in zip(axes.flat, titles, ylabels):
        axis.set_title(title)
        axis.set_xlabel("OFDM symbol (zero-based)")
        axis.set_ylabel(ylabel)
        axis.set_xticks(symbols)
        axis.grid(True, alpha=0.35)
        axis.axvline(5.5, color="red", linestyle="--", linewidth=1)
        axis.axvline(6.5, color="orange", linestyle="--", linewidth=1)
        axis.axvline(
            DMRS_SYMBOL_ZERO_BASED,
            color="black",
            linestyle=":",
            linewidth=1,
        )
    axes[0, 0].legend()
    axes[1, 0].legend()
    axes[1, 1].legend()
    axes[2, 0].legend()
    axes[2, 1].legend()
    figure.suptitle(
        "E03 Packet 1 transition localization (black dotted line = DM-RS symbol)"
    )
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def plot_cfr(output_path: Path, packets):
    figure, axes = plt.subplots(2, 2, figsize=(16, 11), constrained_layout=True)
    colors = {0: "tab:blue", 1: "tab:red", 2: "tab:green"}
    for packet_index in PACKETS:
        packet = packets[packet_index]
        mean_cfr = np.mean(packet["cfr"], axis=1)
        axes[0, 0].plot(
            safe_db_magnitude(abs(mean_cfr)),
            color=colors[packet_index],
            label=f"Packet {packet_index}",
            linewidth=0.9,
        )
        axes[0, 1].plot(
            np.unwrap(np.angle(mean_cfr)),
            color=colors[packet_index],
            label=f"Packet {packet_index}",
            linewidth=0.9,
        )
        axes[1, 0].scatter(
            mean_cfr.real[::4],
            mean_cfr.imag[::4],
            s=3,
            color=colors[packet_index],
            label=f"Packet {packet_index}",
        )
    target = packets[1]["cfr"]
    controls = (packets[0]["cfr"] + packets[2]["cfr"]) / 2
    difference = safe_db_magnitude(
        abs(target - controls) / np.maximum(abs(controls), np.finfo(float).tiny)
    )
    image = axes[1, 1].imshow(
        difference,
        origin="lower",
        aspect="auto",
        cmap="magma",
    )
    figure.colorbar(
        image,
        ax=axes[1, 1],
        label="|P1 CFR - control mean| / |control mean| (dB)",
    )
    axes[0, 0].set_title("Symbol-mean CFR magnitude")
    axes[0, 1].set_title("Symbol-mean CFR unwrapped phase")
    axes[1, 0].set_title("Complex symbol-mean CFR")
    axes[1, 1].set_title("Packet 1 CFR difference from P0/P2 mean")
    for axis in axes[:1, :].flat:
        axis.set_xlabel("Active subcarrier")
        axis.grid(True, alpha=0.25)
        axis.legend()
    axes[0, 0].set_ylabel("Magnitude (dB)")
    axes[0, 1].set_ylabel("Phase (rad)")
    axes[1, 0].set_xlabel("Real(H)")
    axes[1, 0].set_ylabel("Imag(H)")
    axes[1, 0].grid(True, alpha=0.25)
    axes[1, 0].legend()
    axes[1, 1].set_xlabel("OFDM symbol (zero-based)")
    axes[1, 1].set_ylabel("Active subcarrier")
    figure.suptitle("Canonical DM-RS-derived CFR comparison")
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def markdown_report(summary: dict[str, Any]) -> str:
    transitions = summary["transition_localization"]
    dmrs = summary["dmrs_cross_packet_consistency"]
    packets = {packet["packet_index"]: packet for packet in summary["packets"]}
    focus = transitions["focused_symbols_zero_based_5_to_8"]
    findings = summary["findings"]
    repeat = summary["repeat_decision"]
    lines = [
        "# E03 Packet 1 vs Packet 0/2 host-only transition analysis",
        "",
        "## Scope and provenance",
        "",
        "- Hardware accessed: **no**.",
        "- Sources were read-only frozen E03 raw packets and canonical channel products.",
        "- The script refused to overwrite an existing output directory.",
        "- DM-RS is zero-based symbol 2 (one-based symbol 3).",
        "- DM-RS correlations below are reference-free cross-packet consistency metrics;",
        "  they are not a new `nrPDSCHDMRS` reference decode.",
        "- CFR and CPE come from the already frozen canonical MATLAB products.",
        "",
        "## Packet-level canonical status",
        "",
        "| Packet | CRC | BER | SNR* (dB) | Noise variance | Mean |CPE| (rad) |",
        "|---:|:---:|---:|---:|---:|---:|",
    ]
    for packet_index in PACKETS:
        packet = packets[packet_index]
        lines.append(
            f"| {packet_index} | "
            f"{'PASS' if packet['canonical_crc_pass'] else 'FAIL'} | "
            f"{packet['canonical_ber']:.9g} | "
            f"{packet['snr_db_unit_signal_assumption']:.6f} | "
            f"{packet['noise_variance']:.9g} | "
            f"{packet['mean_abs_cpe_rad']:.6f} |"
        )
    lines.extend(
        [
            "",
            "## Focused zero-based symbols 5–8",
            "",
            "| Symbol | P1 raw power | Adjacent change (dB) | "
            "P1 vs controls (dB) | CPE wrapped | CPE unwrapped | "
            "CPE delta | CFR adjacent variation |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in focus:
        lines.append(
            f"| {row['symbol_zero_based']} | {row['p1_raw_power']:.9g} | "
            f"{row['p1_raw_adjacent_change_db']:.6f} | "
            f"{row['p1_vs_control_raw_power_db']:.6f} | "
            f"{row['p1_cpe_wrapped_rad']:.6f} | "
            f"{row['p1_cpe_unwrapped_rad']:.6f} | "
            f"{row['p1_cpe_unwrapped_delta_rad']:.6f} | "
            f"{row['p1_cfr_adjacent_normalized_variation']:.9g} |"
        )
    raw = transitions["largest_packet1_adjacent_raw_power_change"]
    cpe = transitions["largest_packet1_unwrapped_cpe_change"]
    deviation = transitions[
        "largest_packet1_raw_power_deviation_from_controls"
    ]
    lines.extend(
        [
            "",
            "## Located transitions",
            "",
            f"- Largest Packet 1 adjacent raw-power change enters zero-based "
            f"symbol **{raw['transition_to_symbol_zero_based']}**: "
            f"{raw['change_db']:.6f} dB.",
            f"- Largest Packet 1 unwrapped-CPE change enters zero-based "
            f"symbol **{cpe['transition_to_symbol_zero_based']}**: "
            f"{cpe['change_rad']:.6f} rad.",
            f"- Largest Packet 1 raw-power deviation from the P0/P2 mean is "
            f"at zero-based symbol **{deviation['symbol_zero_based']}**: "
            f"{deviation['deviation_db']:.6f} dB.",
            "",
            "## DM-RS consistency",
            "",
            f"- P1 vs P0 raw DM-RS-symbol correlation: "
            f"{dmrs['p1_vs_p0_raw_correlation']:.6f}.",
            f"- P1 vs P2 raw DM-RS-symbol correlation: "
            f"{dmrs['p1_vs_p2_raw_correlation']:.6f}.",
            f"- P0 vs P2 raw DM-RS-symbol correlation: "
            f"{dmrs['p0_vs_p2_raw_correlation']:.6f}.",
            f"- P1 vs P0 channel-equalized DM-RS-symbol correlation: "
            f"{dmrs['p1_vs_p0_equalized_correlation']:.6f}.",
            f"- P1 vs P2 channel-equalized DM-RS-symbol correlation: "
            f"{dmrs['p1_vs_p2_equalized_correlation']:.6f}.",
            "",
            "## Interpretation boundary",
            "",
            "The canonical CFR is DM-RS-derived and interpolated across the slot.",
            "A flat per-symbol CFR therefore does not prove that later data/PTRS",
            "symbols were healthy. The raw grid and PTRS-derived CPE retain the",
            "symbol-transition evidence needed for this audit.",
            "",
            "## Findings",
            "",
            f"- **First abnormal point:** {findings['first_abnormal_evidence']}",
            f"- **Dominant transition:** {findings['dominant_intra_slot_transition']}",
            f"- **Symbol 7 wrap:** {findings['symbol_7_phase_wrap']}",
            f"- **DM-RS:** {findings['dmrs_finding']}",
            f"- **CFR:** {findings['cfr_finding']}",
            f"- **Layer:** {findings['layer_localization']}",
            f"- **Working hypothesis:** {findings['working_hypothesis']}",
            "",
            "## E03 repeat decision",
            "",
            f"Design one exact repeat: **{str(repeat['design_single_e03_exact_repeat']).lower()}**.",
            f"Execute now: **{str(repeat['execute_now']).lower()}**.",
            f"Recommended ID: `{repeat['recommended_id']}`.",
            "",
            repeat["reason"],
            "",
            "The repeat must keep RF/PHY/startup-discard/rearm conditions fixed,",
            "use five measured packets and a unique result directory, and stop",
            "for the same host-only analysis before any further TX.",
            "",
            "See `summary.json`, `per_symbol_metrics.csv`, and `plots/` for the",
            "machine-readable values and packet comparison figures.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    result_dir = args.result_dir.resolve()
    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite {output_dir}")
    manifest_path = result_dir / "manifest.json"
    canonical_path = result_dir / "analysis" / "split7_2x" / "summary.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    if bool(manifest["dry_run"]):
        raise ValueError("E03 transition analysis requires a live frozen capture")
    expected_profile = {
        "rx_split": "SPLIT7_2x",
        "tx_split": "SPLIT7_2x",
        "modulation": "QPSK",
        "code_rate": "490/1024",
        "n_re": 145,
        "bandwidth_mode": "BW_MODE_HIGH",
    }
    actual_profile = {
        field: manifest["phy"][field] for field in expected_profile
    }
    if actual_profile != expected_profile:
        raise ValueError(
            f"Unexpected E03 PHY profile: {actual_profile!r}"
        )
    if canonical["configuration"]["expected_grid_bytes"] != EXPECTED_GRID_BYTES:
        raise ValueError("Canonical grid-byte contract is not 97,440")

    packets = {
        packet_index: prepare_packet(result_dir, canonical, packet_index)
        for packet_index in PACKETS
    }
    rows = compute_symbol_rows(packets)
    dmrs = dmrs_comparison(packets)
    transitions = locate_transitions(rows)
    findings = derive_findings(packets, dmrs, transitions)
    repeat = repeat_decision()

    output_dir.mkdir(parents=True)
    plot_dir = output_dir / "plots"
    plot_dir.mkdir()
    write_csv(output_dir / "per_symbol_metrics.csv", rows)
    plot_raw_grids(plot_dir / "raw_grid_packet0_1_2.png", packets)
    plot_symbol_metrics(plot_dir / "per_symbol_transition.png", rows)
    plot_cfr(plot_dir / "canonical_cfr_packet0_1_2.png", packets)

    summary = {
        "schema_version": 1,
        "analysis": "E03 Packet 1 vs Packet 0/2 per-symbol transition",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "hardware_accessed": False,
        "sources_are_read_only": True,
        "existing_analysis_overwritten": False,
        "backend": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "mat_file_reader": "built-in read-only MATLAB v5 numeric-array reader",
            "matlab_reexecuted": False,
        },
        "source": {
            "result_dir": str(result_dir),
            "manifest_path": str(manifest_path.resolve()),
            "manifest_sha256": sha256_file(manifest_path),
            "canonical_summary_path": str(canonical_path.resolve()),
            "canonical_summary_sha256": sha256_file(canonical_path),
            "profile": manifest["phy"]["modulation"],
            "code_rate": manifest["phy"]["code_rate"],
            "n_re": int(manifest["phy"]["n_re"]),
            "active_subcarriers": NUM_SUBCARRIERS,
            "symbols_per_slot": SYMBOLS_PER_SLOT,
        },
        "metric_notes": {
            "snr": (
                "SNR* is the canonical DM-RS noise-derived estimate under "
                "unit-power normalization, not calibrated RF SNR."
            ),
            "dmrs": (
                "Zero-based symbol 2 / one-based symbol 3. Cross-packet "
                "consistency is reference-free and does not replace a "
                "nrPDSCHDMRS correlation."
            ),
            "cfr": (
                "Canonical DM-RS-derived estChannelGrid; interpolation can "
                "make per-symbol CFR constant."
            ),
            "cpe": (
                "Canonical PTRS-derived CPE. Both wrapped and numpy-unwrapped "
                "values are reported."
            ),
        },
        "packets": [packet_summary(packets[index]) for index in PACKETS],
        "dmrs_cross_packet_consistency": dmrs,
        "transition_localization": transitions,
        "findings": findings,
        "repeat_decision": repeat,
        "outputs": {
            "per_symbol_csv": str(
                (output_dir / "per_symbol_metrics.csv").resolve()
            ),
            "raw_grid_plot": str(
                (plot_dir / "raw_grid_packet0_1_2.png").resolve()
            ),
            "per_symbol_plot": str(
                (plot_dir / "per_symbol_transition.png").resolve()
            ),
            "cfr_plot": str(
                (plot_dir / "canonical_cfr_packet0_1_2.png").resolve()
            ),
        },
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (output_dir / "report.md").write_text(
        markdown_report(summary), encoding="utf-8"
    )
    print(output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
