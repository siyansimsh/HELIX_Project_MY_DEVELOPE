#!/usr/bin/env python3
"""Plan or execute one fail-closed HELIX conducted campaign cell.

The default action is plan-only and never contacts hardware. Live execution
requires an exact catalog cell, decoder readiness, one explicit cell/stage,
and a physical 20 dB conducted-path confirmation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


CAMPAIGNS = {
    "joint-sweep": {
        "phase": "phase1_2",
        "result_root": "results/phase1_2_conducted_joint_sweep_20260718",
        "description": (
            "requested seven-cell analysis order; P01 uses RX6 and the "
            "redefined P02 uses RX7.2x frequency-grid software decoding"
        ),
    },
    "code-rate": {
        "phase": "phase1",
        "result_root": "results/phase1_conducted_code_rate_20260718",
        "description": "all exact n_re145 normal-TX code-rate groups",
    },
    "modulation": {
        "phase": "phase2",
        "result_root": "results/phase2_conducted_modulation_20260718",
        "description": "QPSK/16QAM/64QAM/256QAM at code_rate=490/1024",
    },
}
MODULATION_ORDER = {"QPSK": 0, "16QAM": 1, "64QAM": 2, "256QAM": 3}
JOINT_CELL_SEQUENCE = (
    ("QPSK", 490),
    ("16QAM", 490),
    ("16QAM", 900),
    ("64QAM", 490),
    ("64QAM", 900),
    ("256QAM", 490),
    ("256QAM", 900),
)
VALIDATED_BOOT_SHA256 = (
    "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"
)
RX6_QPSK_SUPPORT = "SUPPORTED_CURRENT_QPSK_ONLY_DEMAPPER"
RX7_2X_GRID_BYTES_N145 = 145 * 12 * 14 * 2 * 2
P02_PROFILE = ("16QAM", 490)
P03_PROFILE = ("16QAM", 900)
P04_PROFILE = ("64QAM", 490)
P05_PROFILE = ("64QAM", 900)
P06_PROFILE = ("256QAM", 490)
P07_PROFILE = ("256QAM", 900)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cell_id(cell: dict[str, Any]) -> str:
    split = cell["tx_split"].replace("SPLIT", "TX")
    return (
        f"{cell['modulation']}-n{cell['n_re']}-"
        f"r{cell['code_rate_x1024']}-{split}"
    )


def exact_normal_cells(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    cells = [
        cell for cell in catalog["cells"]
        if cell["artifact_class"] == "normal_tx"
        and cell["n_re"] == 145
        and cell["tx_split"] == "SPLIT7_2x"
        and cell["bandwidth_mode"] == "BW_MODE_HIGH"
        and cell["tx_artifact_status"] == "EXACT_ARTIFACT_SET_PRESENT"
    ]
    return sorted(cells, key=lambda cell: (
        MODULATION_ORDER[cell["modulation"]], cell["code_rate_x1024"]
    ))


def campaign_cells(catalog: dict[str, Any], campaign: str) -> list[dict[str, Any]]:
    cells = exact_normal_cells(catalog)
    if campaign == "joint-sweep":
        by_profile = {
            (cell["modulation"], int(cell["code_rate_x1024"])): cell
            for cell in cells
        }
        missing = [key for key in JOINT_CELL_SEQUENCE if key not in by_profile]
        if missing:
            raise RuntimeError(f"joint-sweep exact cells missing: {missing}")
        cells = [by_profile[key] for key in JOINT_CELL_SEQUENCE]
    if campaign == "modulation":
        cells = [cell for cell in cells if cell["code_rate_x1024"] == 490]
    return cells


def validation_profiles(path: Path | None) -> dict[tuple[str, int, int], str]:
    if path is None or not path.is_file():
        return {}
    report = json.loads(path.read_text(encoding="utf-8"))
    statuses: dict[tuple[str, int, int], str] = {}
    for profile in report.get("profiles", []):
        statuses[(
            profile["modulation"],
            int(profile["n_re"]),
            int(profile["code_rate_x1024"]),
        )] = profile["status"]
    return statuses


def load_rx7_2x_self_test(
    root: Path,
    path: Path | None,
) -> dict[str, Any] | None:
    if path is None:
        return None
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        raise RuntimeError(f"RX7.2x analyzer self-test report missing: {resolved}")
    report = json.loads(resolved.read_text(encoding="utf-8"))
    analyzer = root / "matlab" / "analyze_runner_split7_2x.m"
    if not analyzer.is_file():
        raise RuntimeError(f"RX7.2x analyzer missing: {analyzer}")
    analyzer_hash = sha256(analyzer)
    qpsk = report.get("qpsk_regression", {})
    p02 = report.get("p02_construction", {})
    checks = (
        report.get("status") == "PASS",
        report.get("hardware_accessed") is False,
        report.get("analyzer_sha256") == analyzer_hash,
        qpsk.get("strict_run_pass") is True,
        int(qpsk.get("crc_pass_packets", -1)) == 5,
        int(qpsk.get("wrong_bits", -1)) == 0,
        int(qpsk.get("channel_products", -1)) == 5,
        qpsk.get("overwrite_guard_pass") is True,
        p02.get("modulation") == "16QAM",
        p02.get("code_rate") == "490/1024",
        int(p02.get("transport_block_bits", -1)) == 43032,
        int(p02.get("expected_grid_bytes", -1)) == RX7_2X_GRID_BYTES_N145,
        p02.get("packet_decode_evidence") is False,
    )
    if not all(checks):
        raise RuntimeError(
            f"RX7.2x analyzer self-test report failed semantic checks: {resolved}"
        )
    return {
        "path": resolved.resolve(),
        "sha256": sha256(resolved),
        "analyzer_path": analyzer.resolve(),
        "analyzer_sha256": analyzer_hash,
    }


def load_p02_strict_pass(
    root: Path,
    path: Path | None,
    rx7_self_test: dict[str, Any] | None,
    catalog_path: Path,
    runner_path: Path,
    allow_runner_instrumentation_change: bool,
) -> dict[str, Any] | None:
    if path is None:
        return None
    if rx7_self_test is None:
        raise RuntimeError(
            "--p02-strict-pass-report also requires "
            "--rx7-analyzer-self-test-report"
        )
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        raise RuntimeError(f"P02 strict-pass summary missing: {resolved}")
    report = json.loads(resolved.read_text(encoding="utf-8"))
    manifest_path = Path(str(report.get("manifest_path", "")))
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    manifest_path = manifest_path.resolve()
    if not manifest_path.is_file():
        raise RuntimeError(
            f"P02 strict-pass manifest referenced by summary is missing: "
            f"{manifest_path}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    result_dir = manifest_path.parent
    raw_packets = sorted((result_dir / "raw").glob("Packet_*.bin"))
    channel_dir = Path(str(report.get("files", {}).get("channel_dir", "")))
    if not channel_dir.is_absolute():
        channel_dir = root / channel_dir
    channel_products = sorted(channel_dir.glob("Packet_*_channel.mat"))
    configuration = report.get("configuration", {})
    capture = report.get("capture", {})
    totals = report.get("totals", {})
    provenance = manifest.get("control", {}).get("provenance", {})
    current_runner_sha256 = sha256(runner_path)
    source_runner_sha256 = str(provenance.get("runner_sha256", ""))
    source_runner_provenance_valid = (
        len(source_runner_sha256) == 64
        and source_runner_sha256
        == str(provenance.get("actual_runner_sha256", ""))
    )
    runner_matches_current = source_runner_sha256 == current_runner_sha256
    runner_gate_pass = runner_matches_current or (
        allow_runner_instrumentation_change
        and source_runner_provenance_valid
    )
    phy = manifest.get("phy", {})
    manifest_capture = manifest.get("capture", {})
    requested_packets = int(capture.get("requested_packets", -1))
    checks = (
        report.get("analyzer") == "analyze_runner_split7_2x",
        configuration.get("rx_split") == "SPLIT7_2x",
        configuration.get("tx_split") == "SPLIT7_2x",
        configuration.get("modulation") == "16QAM",
        int(configuration.get("n_re", -1)) == 145,
        int(configuration.get("code_rate_x1024", -1)) == 490,
        int(configuration.get("transport_block_bits", -1)) == 43032,
        int(configuration.get("expected_grid_bytes", -1))
        == RX7_2X_GRID_BYTES_N145,
        configuration.get("analyzer_sha256")
        == rx7_self_test["analyzer_sha256"],
        configuration.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        capture.get("manifest_status") == "complete",
        requested_packets >= 5,
        int(capture.get("transmitted_waveforms", -1))
        == requested_packets + 1,
        int(capture.get("received_packets", -1)) == requested_packets,
        int(capture.get("missing_packets", -1)) == 0,
        int(capture.get("receive_failures", -1)) == 0,
        int(capture.get("warmup_packets", -1)) == 1,
        capture.get("rearm_rx_per_packet") is False,
        int(capture.get("manifest_expected_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        int(capture.get("manifest_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        totals.get("strict_run_pass") is True,
        int(totals.get("packets_discovered", -1)) == requested_packets,
        int(totals.get("packets_decoded", -1)) == requested_packets,
        int(totals.get("packets_failed", -1)) == 0,
        int(totals.get("crc_pass_packets", -1)) == requested_packets,
        int(totals.get("crc_fail_packets", -1)) == 0,
        int(totals.get("total_wrong_bits", -1)) == 0,
        float(totals.get("ber", -1)) == 0.0,
        phy.get("rx_split") == "SPLIT7_2x",
        phy.get("tx_split") == "SPLIT7_2x",
        phy.get("modulation") == "16QAM",
        int(phy.get("n_re", -1)) == 145,
        int(phy.get("code_rate_x1024", -1)) == 490,
        manifest_capture.get("status") == "complete",
        int(manifest_capture.get("requested_packets", -1))
        == requested_packets,
        int(manifest_capture.get("received_packets", -1))
        == requested_packets,
        int(manifest_capture.get("expected_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        int(manifest_capture.get("rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        provenance.get("post_decoder_sha256")
        == rx7_self_test["analyzer_sha256"],
        provenance.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        provenance.get("waveform_catalog_sha256") == sha256(catalog_path),
        runner_gate_pass,
        len(raw_packets) == requested_packets,
        all(
            packet.stat().st_size == RX7_2X_GRID_BYTES_N145
            for packet in raw_packets
        ),
        len(channel_products) == requested_packets,
    )
    if not all(checks):
        raise RuntimeError(
            f"P02 strict-pass report failed semantic/integrity checks: "
            f"{resolved}"
        )
    return {
        "path": resolved.resolve(),
        "sha256": sha256(resolved),
        "manifest_path": manifest_path,
        "manifest_sha256": sha256(manifest_path),
        "source_runner_sha256": source_runner_sha256,
        "current_runner_sha256": current_runner_sha256,
        "runner_changed": not runner_matches_current,
        "runner_instrumentation_change_authorized":
            allow_runner_instrumentation_change,
    }


def load_p03_observation(
    root: Path,
    path: Path | None,
    rx7_self_test: dict[str, Any] | None,
    catalog_path: Path,
    runner_path: Path,
    allow_runner_instrumentation_change: bool,
) -> dict[str, Any] | None:
    if path is None:
        return None
    if rx7_self_test is None:
        raise RuntimeError(
            "--p03-observation-report also requires "
            "--rx7-analyzer-self-test-report"
        )
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        raise RuntimeError(f"P03 observation summary missing: {resolved}")
    report = json.loads(resolved.read_text(encoding="utf-8"))
    manifest_path = Path(str(report.get("manifest_path", "")))
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    manifest_path = manifest_path.resolve()
    if not manifest_path.is_file():
        raise RuntimeError(
            f"P03 manifest referenced by summary is missing: {manifest_path}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    result_dir = manifest_path.parent
    raw_packets = sorted((result_dir / "raw").glob("Packet_*.bin"))
    channel_dir = Path(str(report.get("files", {}).get("channel_dir", "")))
    if not channel_dir.is_absolute():
        channel_dir = root / channel_dir
    channel_products = sorted(channel_dir.glob("Packet_*_channel.mat"))
    configuration = report.get("configuration", {})
    capture = report.get("capture", {})
    totals = report.get("totals", {})
    provenance = manifest.get("control", {}).get("provenance", {})
    current_runner_sha256 = sha256(runner_path)
    source_runner_sha256 = str(provenance.get("runner_sha256", ""))
    source_runner_provenance_valid = (
        len(source_runner_sha256) == 64
        and source_runner_sha256
        == str(provenance.get("actual_runner_sha256", ""))
    )
    runner_matches_current = source_runner_sha256 == current_runner_sha256
    runner_gate_pass = runner_matches_current or (
        allow_runner_instrumentation_change
        and source_runner_provenance_valid
    )
    phy = manifest.get("phy", {})
    checks = (
        report.get("analyzer") == "analyze_runner_split7_2x",
        configuration.get("rx_split") == "SPLIT7_2x",
        configuration.get("tx_split") == "SPLIT7_2x",
        configuration.get("modulation") == "16QAM",
        int(configuration.get("n_re", -1)) == 145,
        int(configuration.get("code_rate_x1024", -1)) == 900,
        int(configuration.get("expected_grid_bytes", -1))
        == RX7_2X_GRID_BYTES_N145,
        configuration.get("analyzer_sha256")
        == rx7_self_test["analyzer_sha256"],
        configuration.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        capture.get("manifest_status") == "complete",
        int(capture.get("requested_packets", -1)) == 5,
        int(capture.get("transmitted_waveforms", -1)) == 6,
        int(capture.get("received_packets", -1)) == 5,
        int(capture.get("missing_packets", -1)) == 0,
        int(capture.get("receive_failures", -1)) == 0,
        int(capture.get("warmup_packets", -1)) == 1,
        int(capture.get("manifest_expected_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        int(capture.get("manifest_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        totals.get("strict_run_pass") is False,
        int(totals.get("packets_discovered", -1)) == 5,
        int(totals.get("packets_decoded", -1)) == 5,
        int(totals.get("packets_failed", -1)) == 0,
        int(totals.get("crc_pass_packets", -1)) < 5,
        int(totals.get("total_wrong_bits", -1)) > 0,
        phy.get("rx_split") == "SPLIT7_2x",
        phy.get("tx_split") == "SPLIT7_2x",
        phy.get("modulation") == "16QAM",
        int(phy.get("n_re", -1)) == 145,
        int(phy.get("code_rate_x1024", -1)) == 900,
        provenance.get("post_decoder_sha256")
        == rx7_self_test["analyzer_sha256"],
        provenance.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        provenance.get("waveform_catalog_sha256") == sha256(catalog_path),
        runner_gate_pass,
        len(raw_packets) == 5,
        all(
            packet.stat().st_size == RX7_2X_GRID_BYTES_N145
            for packet in raw_packets
        ),
        len(channel_products) == 5,
    )
    if not all(checks):
        raise RuntimeError(
            f"P03 observation report failed semantic/integrity checks: "
            f"{resolved}"
        )
    return {
        "path": resolved.resolve(),
        "sha256": sha256(resolved),
        "manifest_path": manifest_path,
        "manifest_sha256": sha256(manifest_path),
        "strict_run_pass": False,
        "crc_pass_packets": int(totals["crc_pass_packets"]),
        "total_wrong_bits": int(totals["total_wrong_bits"]),
        "source_runner_sha256": source_runner_sha256,
        "current_runner_sha256": current_runner_sha256,
        "runner_changed": not runner_matches_current,
        "runner_instrumentation_change_authorized":
            allow_runner_instrumentation_change,
    }


def load_rx7_observation(
    root: Path,
    path: Path | None,
    rx7_self_test: dict[str, Any] | None,
    catalog_path: Path,
    runner_path: Path,
    allow_runner_instrumentation_change: bool,
    expected_modulation: str,
    expected_rate: int,
    label: str,
    expected_strict_pass: bool,
) -> dict[str, Any] | None:
    if path is None:
        return None
    if rx7_self_test is None:
        raise RuntimeError(
            f"--{label.lower()}-observation-report also requires "
            "--rx7-analyzer-self-test-report"
        )
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        raise RuntimeError(f"{label} observation summary missing: {resolved}")
    report = json.loads(resolved.read_text(encoding="utf-8"))
    manifest_path = Path(str(report.get("manifest_path", "")))
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    manifest_path = manifest_path.resolve()
    if not manifest_path.is_file():
        raise RuntimeError(
            f"{label} manifest referenced by summary is missing: {manifest_path}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    result_dir = manifest_path.parent
    raw_packets = sorted((result_dir / "raw").glob("Packet_*.bin"))
    channel_dir = Path(str(report.get("files", {}).get("channel_dir", "")))
    if not channel_dir.is_absolute():
        channel_dir = root / channel_dir
    channel_products = sorted(channel_dir.glob("Packet_*_channel.mat"))
    configuration = report.get("configuration", {})
    capture = report.get("capture", {})
    totals = report.get("totals", {})
    provenance = manifest.get("control", {}).get("provenance", {})
    current_runner_sha256 = sha256(runner_path)
    source_runner_sha256 = str(provenance.get("runner_sha256", ""))
    source_runner_provenance_valid = (
        len(source_runner_sha256) == 64
        and source_runner_sha256
        == str(provenance.get("actual_runner_sha256", ""))
    )
    runner_matches_current = source_runner_sha256 == current_runner_sha256
    runner_gate_pass = runner_matches_current or (
        allow_runner_instrumentation_change
        and source_runner_provenance_valid
    )
    phy = manifest.get("phy", {})
    manifest_capture = manifest.get("capture", {})
    strict_result_checks = (
        int(totals.get("crc_pass_packets", -1)) == 5
        and int(totals.get("crc_fail_packets", -1)) == 0
        and int(totals.get("total_wrong_bits", -1)) == 0
        and float(totals.get("ber", -1)) == 0.0
        if expected_strict_pass else
        int(totals.get("crc_pass_packets", -1)) < 5
        and int(totals.get("total_wrong_bits", -1)) > 0
    )
    checks = (
        report.get("analyzer") == "analyze_runner_split7_2x",
        configuration.get("rx_split") == "SPLIT7_2x",
        configuration.get("tx_split") == "SPLIT7_2x",
        configuration.get("modulation") == expected_modulation,
        int(configuration.get("n_re", -1)) == 145,
        int(configuration.get("code_rate_x1024", -1)) == expected_rate,
        int(configuration.get("expected_grid_bytes", -1))
        == RX7_2X_GRID_BYTES_N145,
        configuration.get("analyzer_sha256")
        == rx7_self_test["analyzer_sha256"],
        configuration.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        capture.get("manifest_status") == "complete",
        int(capture.get("requested_packets", -1)) == 5,
        int(capture.get("transmitted_waveforms", -1)) == 6,
        int(capture.get("received_packets", -1)) == 5,
        int(capture.get("missing_packets", -1)) == 0,
        int(capture.get("receive_failures", -1)) == 0,
        int(capture.get("warmup_packets", -1)) == 1,
        int(capture.get("manifest_expected_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        int(capture.get("manifest_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        totals.get("strict_run_pass") is expected_strict_pass,
        int(totals.get("packets_discovered", -1)) == 5,
        int(totals.get("packets_decoded", -1)) == 5,
        int(totals.get("packets_failed", -1)) == 0,
        strict_result_checks,
        phy.get("rx_split") == "SPLIT7_2x",
        phy.get("tx_split") == "SPLIT7_2x",
        phy.get("modulation") == expected_modulation,
        int(phy.get("n_re", -1)) == 145,
        int(phy.get("code_rate_x1024", -1)) == expected_rate,
        manifest_capture.get("status") == "complete",
        int(manifest_capture.get("expected_rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        int(manifest_capture.get("rx_bytes_per_packet", -1))
        == RX7_2X_GRID_BYTES_N145,
        provenance.get("post_decoder_sha256")
        == rx7_self_test["analyzer_sha256"],
        provenance.get("decoder_self_test_sha256")
        == rx7_self_test["sha256"],
        provenance.get("waveform_catalog_sha256") == sha256(catalog_path),
        runner_gate_pass,
        len(raw_packets) == 5,
        all(
            packet.stat().st_size == RX7_2X_GRID_BYTES_N145
            for packet in raw_packets
        ),
        len(channel_products) == 5,
    )
    if not all(checks):
        raise RuntimeError(
            f"{label} observation report failed semantic/integrity checks: "
            f"{resolved}"
        )
    return {
        "path": resolved.resolve(),
        "sha256": sha256(resolved),
        "manifest_path": manifest_path,
        "manifest_sha256": sha256(manifest_path),
        "strict_run_pass": expected_strict_pass,
        "crc_pass_packets": int(totals["crc_pass_packets"]),
        "total_wrong_bits": int(totals["total_wrong_bits"]),
        "source_runner_sha256": source_runner_sha256,
        "current_runner_sha256": current_runner_sha256,
        "runner_changed": not runner_matches_current,
        "runner_instrumentation_change_authorized":
            allow_runner_instrumentation_change,
    }


def load_p05_sensitivity(
    root: Path,
    path: Path | None,
    p05_observation: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if path is None:
        return None
    if p05_observation is None:
        raise RuntimeError(
            "--p05-sensitivity-report also requires "
            "--p05-observation-report"
        )
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        raise RuntimeError(f"P05 sensitivity report missing: {resolved}")
    report = json.loads(resolved.read_text(encoding="utf-8"))
    profile = report.get("profile", {})
    baseline = report.get("baseline", {})
    best = report.get("best", {})
    configurations = report.get("configurations", [])
    profile_packets = int(profile.get("packets", -1))
    selected_indices = profile.get("packet_indices_zero_based")
    if selected_indices is None:
        selected_indices = list(range(profile_packets))
    selected_indices = [int(value) for value in selected_indices]
    canonical_path = Path(str(report.get("canonical_summary_path", "")))
    if not canonical_path.is_absolute():
        canonical_path = root / canonical_path
    canonical_path = canonical_path.resolve()
    if not canonical_path.is_file():
        raise RuntimeError(
            f"P05 sensitivity canonical summary missing: {canonical_path}"
        )
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    canonical_packets = {
        int(packet.get("packet_index", -1)): packet
        for packet in canonical.get("packets", [])
    }
    selected_canonical = [
        canonical_packets[index]
        for index in selected_indices
        if index in canonical_packets
    ]
    iteration_counts = sorted(
        int(value) for value in report.get("iteration_counts", [])
    )
    llr_scales = sorted(
        float(value) for value in report.get("llr_scales", [])
    )
    weight_modes = sorted(report.get("weight_modes", []))
    selected_crc_pass_packets = sum(
        bool(packet.get("crc_pass")) for packet in selected_canonical
    )
    selected_wrong_bits = sum(
        int(packet.get("wrong_bits", -1))
        for packet in selected_canonical
    )
    selected_decoded_bits = sum(
        int(packet.get("decoded_bits", -1))
        for packet in selected_canonical
    )
    checks = (
        report.get("analyzer")
        == "analyze_split7_2x_ldpc_sensitivity",
        report.get("hardware_accessed") is False,
        report.get("baseline_reproduced") is True,
        report.get("any_strict_pass") is False,
        profile.get("modulation") == "64QAM",
        int(profile.get("n_re", -1)) == 145,
        profile.get("code_rate") == "900/1024",
        int(profile.get("transport_block_bits", -1)) == 118896,
        4 <= profile_packets <= 5,
        len(selected_indices) == profile_packets,
        len(set(selected_indices)) == profile_packets,
        len(selected_canonical) == profile_packets,
        report.get("canonical_summary_sha256")
        == p05_observation["sha256"],
        sha256(canonical_path) == p05_observation["sha256"],
        report.get("manifest_sha256")
        == p05_observation["manifest_sha256"],
        baseline.get("weight_mode") == "unweighted",
        int(baseline.get("iterations", -1)) == 10,
        float(baseline.get("llr_scale", -1)) == 1.0,
        int(baseline.get("crc_pass_packets", -1))
        == selected_crc_pass_packets,
        int(baseline.get("total_wrong_bits", -1))
        == selected_wrong_bits,
        int(baseline.get("total_decoded_bits", -1))
        == selected_decoded_bits,
        int(best.get("crc_pass_packets", -1)) < profile_packets,
        best.get("strict_pass") is False,
        len(configurations)
        == len(iteration_counts) * len(llr_scales) * len(weight_modes),
        10 in iteration_counts,
        1.0 in llr_scales,
        min(iteration_counts, default=0) >= 1,
        max(iteration_counts, default=0) >= 10,
        min(llr_scales, default=1.0) < 1.0,
        max(llr_scales, default=1.0) > 1.0,
        weight_modes == ["csi_weighted", "unweighted"],
    )
    if not all(checks):
        raise RuntimeError(
            f"P05 sensitivity report failed semantic/integrity checks: "
            f"{resolved}"
        )
    return {
        "path": resolved.resolve(),
        "sha256": sha256(resolved),
        "any_strict_pass": False,
        "best_crc_pass_packets": int(best["crc_pass_packets"]),
        "best_total_wrong_bits": int(best["total_wrong_bits"]),
        "selected_packet_indices_zero_based": selected_indices,
    }


def rx6_decoder_ready(
    cell: dict[str, Any],
    validation: dict[tuple[str, int, int], str],
) -> tuple[bool, str]:
    hardware_support = cell.get("rx6_hardware_decode_support")
    if hardware_support != RX6_QPSK_SUPPORT:
        return False, (
            "current RX6 FPGA demapper is QPSK-only; offline MAT validation "
            "cannot enable higher-order QAM hardware decode"
        )
    if cell["current_decoder_support"] == "READY_EXISTING_RX6_REPLAY":
        return True, "existing RX6 replay evidence"
    key = (cell["modulation"], int(cell["n_re"]), int(cell["code_rate_x1024"]))
    if validation.get(key) == "PASS":
        return True, "MATLAB offline catalog self-test PASS"
    return False, "MATLAB offline catalog self-test pending"


def acquisition_contract(
    campaign: str,
    position: int | None,
    cell: dict[str, Any],
    validation: dict[tuple[str, int, int], str],
    rx7_self_test: dict[str, Any] | None,
    p02_strict_pass: dict[str, Any] | None,
    p03_observation: dict[str, Any] | None,
    authorize_after_p03_fail: bool,
    p04_observation: dict[str, Any] | None,
    authorize_after_p04_fail: bool,
    p05_observation: dict[str, Any] | None,
    p05_sensitivity: dict[str, Any] | None,
    authorize_after_p05_fail: bool,
    p06_strict_pass: dict[str, Any] | None,
    authorize_p07: bool,
) -> dict[str, Any]:
    if campaign != "joint-sweep" or position is None:
        return {
            "rx_split": "planning-view-only",
            "expected_rx_bytes": None,
            "decoder_name": "none",
            "decoder_path": None,
            "self_test": None,
            "ready": False,
            "reason": "host-only analysis view; hardware execution is disabled",
        }
    if position == 1:
        ready, reason = rx6_decoder_ready(cell, validation)
        return {
            "rx_split": "6",
            "expected_rx_bytes": int(
                cell["host_rx6_model"]["expected_rx6_bytes"]
            ),
            "decoder_name": "analyze_runner_split6",
            "decoder_path": "matlab/analyze_runner_split6.m",
            "self_test": None,
            "ready": ready,
            "reason": reason,
        }
    if position == 2:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P02_PROFILE:
            raise RuntimeError("joint-sweep position 2 is not the declared P02 profile")
        ready = rx7_self_test is not None
        reason = (
            "RX7.2x analyzer host-only QPSK regression PASS and P02 "
            "16QAM construction PASS; first 16QAM hardware pilot required"
            if ready else
            "requires explicit --rx7-analyzer-self-test-report"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "ready": ready,
            "reason": reason,
        }
    if position == 3:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P03_PROFILE:
            raise RuntimeError("joint-sweep position 3 is not the declared P03 profile")
        ready = rx7_self_test is not None and p02_strict_pass is not None
        reason = (
            "P02 RX7.2x strict PASS integrity-verified and operator "
            "authorized this P03 pilot"
            if ready else
            "requires explicit RX7.2x self-test and P02 strict-pass reports"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "prior_gate": p02_strict_pass,
            "ready": ready,
            "reason": reason,
        }
    if position == 4:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P04_PROFILE:
            raise RuntimeError("joint-sweep position 4 is not the declared P04 profile")
        ready = (
            rx7_self_test is not None
            and p02_strict_pass is not None
            and p03_observation is not None
            and authorize_after_p03_fail
        )
        reason = (
            "P03 transport-complete strict-fail observation integrity-verified; "
            "operator explicitly authorized exploratory continuation to P04"
            if ready else
            "requires P02 strict PASS, P03 observation report, and explicit "
            "--authorize-after-p03-fail"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "prior_gate": p03_observation,
            "ready": ready,
            "reason": reason,
        }
    if position == 5:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P05_PROFILE:
            raise RuntimeError("joint-sweep position 5 is not the declared P05 profile")
        ready = (
            rx7_self_test is not None
            and p02_strict_pass is not None
            and p04_observation is not None
            and authorize_after_p04_fail
        )
        reason = (
            "P04 transport-complete near-pass strict-fail observation "
            "integrity-verified; operator explicitly authorized P05"
            if ready else
            "requires P02 strict PASS, P04 observation report, and explicit "
            "--authorize-after-p04-fail"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "prior_gate": p04_observation,
            "ready": ready,
            "reason": reason,
        }
    if position == 6:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P06_PROFILE:
            raise RuntimeError("joint-sweep position 6 is not the declared P06 profile")
        ready = (
            rx7_self_test is not None
            and p02_strict_pass is not None
            and p05_observation is not None
            and p05_sensitivity is not None
            and authorize_after_p05_fail
        )
        reason = (
            "P05 transport-complete strict-fail and host-only LDPC/LLR "
            "sensitivity reports integrity-verified; operator authorized P06"
            if ready else
            "requires P05 observation and sensitivity reports plus explicit "
            "--authorize-after-p05-fail"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "prior_gate": p05_observation,
            "sensitivity_gate": p05_sensitivity,
            "ready": ready,
            "reason": reason,
        }
    if position == 7:
        if (cell["modulation"], int(cell["code_rate_x1024"])) != P07_PROFILE:
            raise RuntimeError("joint-sweep position 7 is not the declared P07 profile")
        ready = (
            rx7_self_test is not None
            and p02_strict_pass is not None
            and p06_strict_pass is not None
            and authorize_p07
        )
        reason = (
            "P06 RX7.2x strict PASS integrity-verified and operator "
            "explicitly authorized the paired P07 first pilot"
            if ready else
            "requires P06 strict-pass report and explicit --authorize-p07"
        )
        return {
            "rx_split": "7.2x",
            "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
            "decoder_name": "analyze_runner_split7_2x",
            "decoder_path": "matlab/analyze_runner_split7_2x.m",
            "self_test": rx7_self_test,
            "prior_gate": p06_strict_pass,
            "ready": ready,
            "reason": reason,
        }
    return {
        "rx_split": "7.2x",
        "expected_rx_bytes": RX7_2X_GRID_BYTES_N145,
        "decoder_name": "analyze_runner_split7_2x",
        "decoder_path": "matlab/analyze_runner_split7_2x.m",
        "self_test": rx7_self_test,
        "prior_gate": p02_strict_pass,
        "ready": False,
        "reason": "held until the preceding pilot achieves strict PASS and operator authorizes continuation",
    }


def verify_artifact(root: Path, metadata: dict[str, Any], label: str) -> Path:
    path = root / metadata["path"]
    if not path.is_file():
        raise RuntimeError(f"{label} missing: {path}")
    if path.stat().st_size != metadata["file_size_bytes"]:
        raise RuntimeError(f"{label} size drift: {path}")
    actual_hash = sha256(path)
    if actual_hash != metadata["sha256"]:
        raise RuntimeError(f"{label} SHA-256 drift: {path}")
    return path


def split_cli(split: str) -> str:
    return {
        "SPLIT7_3": "7.3",
        "SPLIT7_2": "7.2",
        "SPLIT7_2x": "7.2x",
        "SPLIT8": "8",
    }[split]


DEFAULT_CONDUCTED_OPERATOR_NOTE = (
    "operator-confirmed conducted path: MFB_DAC_01 -> SMA cable -> DC block -> "
    "fixed 20 dB 50 ohm attenuator -> SMA cable -> MFB_ADC_01"
)


def is_placeholder(value: str) -> bool:
    normalized = value.strip()
    return normalized.startswith("<") or normalized.startswith("REPLACE_")


def runner_command(
    root: Path,
    runner: Path,
    catalog_path: Path,
    campaign: str,
    cell: dict[str, Any],
    acquisition: dict[str, Any],
    stage: str,
    replicate: int,
    boot_session_id: str,
    attenuator_id: str,
    boot_image_sha256: str,
    operator_note: str,
    sequence_position: int | None,
    fresh_boot_confirmed: bool,
    initial_rx_settle_us: int,
    rearm_rx_per_packet: bool,
    rearm_before_first_packet: bool,
    rx_rearm_us: int,
    control_tag: str | None,
) -> list[str]:
    campaign_info = CAMPAIGNS[campaign]
    packets = 5 if stage == "pilot" else 20
    suffix = "pilot" if stage == "pilot" else f"full_rep{replicate}"
    if acquisition["rx_split"] == "7.2x":
        suffix += "_rx7grid"
    if initial_rx_settle_us > 0:
        suffix += f"_diag_initialrx{initial_rx_settle_us}us"
    if rearm_rx_per_packet:
        suffix += f"_diag_rxrearm{rx_rearm_us}us"
    if rearm_before_first_packet:
        suffix += "_diag_rxrearmfirst"
    if control_tag is not None:
        suffix += f"_control_{control_tag}"
    position_tag = f"_p{sequence_position:02d}" if sequence_position else ""
    name = (
        f"{campaign_info['phase']}_{campaign}{position_tag}_"
        f"{cell_id(cell)}_{suffix}"
    )
    runner_hash = sha256(runner)
    verify_artifact(root, cell["ssb"], "SSB")
    verify_artifact(root, cell["tx_waveform"], "TX waveform")
    verify_artifact(root, cell["mat_reference"], "MAT reference")
    decoder_path = root / acquisition["decoder_path"]
    if not decoder_path.is_file():
        raise RuntimeError(f"post-run decoder missing: {decoder_path}")
    decoder_hash = sha256(decoder_path)
    self_test = acquisition["self_test"]
    prior_gate = acquisition.get("prior_gate")
    sensitivity_gate = acquisition.get("sensitivity_gate")
    sequence_label = sequence_position if sequence_position is not None else "view"
    operator_note = operator_note.strip() or DEFAULT_CONDUCTED_OPERATOR_NOTE
    run_note = (
        f"{operator_note}; campaign={campaign}; stage={stage}; "
        f"replicate={replicate}; sequence_position={sequence_label}; "
        f"control_tag={control_tag if control_tag else 'none'}; "
        f"rx_split={acquisition['rx_split']}; "
        f"expected_rx_bytes={acquisition['expected_rx_bytes']}; "
        f"post_decoder={acquisition['decoder_name']}; "
        f"post_decoder_sha256={decoder_hash}; "
        f"decoder_self_test_sha256={self_test['sha256'] if self_test else 'none'}; "
        f"prior_gate_summary_sha256="
        f"{prior_gate['sha256'] if prior_gate else 'none'}; "
        f"prior_gate_manifest_sha256="
        f"{prior_gate['manifest_sha256'] if prior_gate else 'none'}; "
        f"sensitivity_gate_sha256="
        f"{sensitivity_gate['sha256'] if sensitivity_gate else 'none'}; "
        f"prior_gate_runner_sha256="
        f"{prior_gate.get('source_runner_sha256', 'none') if prior_gate else 'none'}; "
        f"current_runner_sha256={runner_hash}; "
        f"runner_instrumentation_change_authorized="
        f"{str(prior_gate.get('runner_instrumentation_change_authorized', False)).lower() if prior_gate else 'false'}; "
        f"conducted=20dB; per_packet_rx_rearm={str(rearm_rx_per_packet).lower()}; "
        f"rearm_before_first_packet={str(rearm_before_first_packet).lower()}; "
        f"rx_rearm_us={rx_rearm_us}"
    )
    command = [
        str(runner),
        "--mode", "loopback",
        "--name", name,
        "--result-root", str(root / campaign_info["result_root"]),
        "--rf-profile", "2p4-mfb",
        "--network-interface", "enp2s0",
        "--rf-path-confirmed",
        "--rf-environment", "conducted",
        "--attenuation-db", "20",
        "--rx-split", acquisition["rx_split"],
        "--tx-split", split_cli(cell["tx_split"]),
        "--expected-rx-bytes", str(acquisition["expected_rx_bytes"]),
        "--mod", cell["modulation"],
        "--n-re", str(cell["n_re"]),
        "--code-rate", cell["code_rate"],
        "--bandwidth", "high",
        "--warmup-packets", "1",
        "--initial-rx-settle-us", str(initial_rx_settle_us),
        "--rx-rearm-us", str(rx_rearm_us),
        "--packets", str(packets),
        "--radio-tx-mss", str((1 << 35) - 1),
        "--require-all-packets",
        "--replicate-id", (
            control_tag if control_tag is not None else f"{stage}_{replicate}"
        ),
    ]
    if sequence_position is not None:
        command.extend(["--sequence-position", str(sequence_position)])
    if rearm_rx_per_packet:
        command.append("--rearm-rx-per-packet")
    if rearm_before_first_packet:
        command.append("--rearm-before-first-packet")
    if fresh_boot_confirmed:
        command.append("--fresh-boot-confirmed")
    if boot_session_id.strip():
        command.extend(["--boot-session-id", boot_session_id])
    if attenuator_id.strip():
        command.extend(["--attenuator-id", attenuator_id])
    command.extend([
        "--boot-image-sha256", boot_image_sha256,
        "--runner-sha256", runner_hash,
        "--ssb-sha256", cell["ssb"]["sha256"],
        "--tx-sha256", cell["tx_waveform"]["sha256"],
        "--mat-reference-sha256", cell["mat_reference"]["sha256"],
        "--waveform-catalog-sha256", sha256(catalog_path),
        "--post-decoder-sha256", decoder_hash,
        "--run-note", run_note,
    ])
    if self_test is not None:
        command.extend([
            "--decoder-self-test-sha256", self_test["sha256"],
        ])
    return command


def print_matrix(
    campaign: str,
    cells: list[dict[str, Any]],
    validation: dict[tuple[str, int, int], str],
    rx7_self_test: dict[str, Any] | None,
    p02_strict_pass: dict[str, Any] | None,
    p03_observation: dict[str, Any] | None,
    authorize_after_p03_fail: bool,
    p04_observation: dict[str, Any] | None,
    authorize_after_p04_fail: bool,
    p05_observation: dict[str, Any] | None,
    p05_sensitivity: dict[str, Any] | None,
    authorize_after_p05_fail: bool,
    p06_strict_pass: dict[str, Any] | None,
    authorize_p07: bool,
) -> None:
    print(
        "position\tcell_id\tmodulation\tcode_rate\trx_split\t"
        "expected_rx_bytes\tartifact\tpost_decoder\thardware_pilot\treason"
    )
    for position, cell in enumerate(cells, start=1):
        contract_position = position if campaign == "joint-sweep" else None
        contract = acquisition_contract(
            campaign, contract_position, cell, validation, rx7_self_test,
            p02_strict_pass, p03_observation, authorize_after_p03_fail,
            p04_observation, authorize_after_p04_fail,
            p05_observation, p05_sensitivity, authorize_after_p05_fail,
            p06_strict_pass, authorize_p07,
        )
        expected = (
            str(contract["expected_rx_bytes"])
            if contract["expected_rx_bytes"] is not None else "N/A"
        )
        print(
            f"{position}\t{cell_id(cell)}\t{cell['modulation']}\t"
            f"{cell['code_rate']}\t{contract['rx_split']}\t{expected}\t"
            f"EXACT_PRESENT\t{contract['decoder_name']}\t"
            f"{'READY' if contract['ready'] else 'BLOCKED'}\t"
            f"{contract['reason']}"
        )


def print_hardware_pilot_commands(
    cells: list[dict[str, Any]],
    rx7_self_test: dict[str, Any] | None,
    p02_strict_pass: dict[str, Any] | None,
    p03_observation: dict[str, Any] | None,
    p04_observation: dict[str, Any] | None,
    p05_observation: dict[str, Any] | None,
    p05_sensitivity: dict[str, Any] | None,
    p06_strict_pass: dict[str, Any] | None,
) -> None:
    script = Path(__file__).resolve()
    root = script.parents[1]
    catalog = script.with_name("waveform_catalog.json")
    validation_report = (
        root / "results" / "host_validation_20260718"
        / "waveform_catalog_validation.json"
    )
    for position, cell in enumerate(cells, start=1):
        command = [
            "python3", str(script),
            "--campaign", "joint-sweep",
            "--catalog", str(catalog),
            "--validation-report", str(validation_report),
            "--runner", str(root / "build" / "experiment_runner"),
            "--cell", cell_id(cell),
            "--stage", "pilot",
            "--replicate", "1",
            "--sequence-position", str(position),
            "--execute",
            "--confirm-conducted-20db",
            "--fresh-boot-confirmed",
            "--boot-image-sha256", VALIDATED_BOOT_SHA256,
        ]
        if position >= 2:
            report_path = (
                str(rx7_self_test["path"])
                if rx7_self_test is not None else
                "RX7_ANALYZER_SELF_TEST_REPORT"
            )
            command.extend([
                "--rx7-analyzer-self-test-report", report_path,
            ])
        if position >= 3:
            p02_report_path = (
                str(p02_strict_pass["path"])
                if p02_strict_pass is not None else
                "P02_STRICT_PASS_SUMMARY"
            )
            command.extend([
                "--p02-strict-pass-report", p02_report_path,
            ])
        if position >= 4:
            p03_report_path = (
                str(p03_observation["path"])
                if p03_observation is not None else
                "P03_OBSERVATION_SUMMARY"
            )
            command.extend([
                "--p03-observation-report", p03_report_path,
                "--authorize-after-p03-fail",
            ])
        if position >= 5:
            p04_report_path = (
                str(p04_observation["path"])
                if p04_observation is not None else
                "P04_OBSERVATION_SUMMARY"
            )
            command.extend([
                "--p04-observation-report", p04_report_path,
                "--authorize-after-p04-fail",
            ])
        if position >= 6:
            p05_report_path = (
                str(p05_observation["path"])
                if p05_observation is not None else
                "P05_OBSERVATION_SUMMARY"
            )
            sensitivity_report_path = (
                str(p05_sensitivity["path"])
                if p05_sensitivity is not None else
                "P05_SENSITIVITY_SUMMARY"
            )
            command.extend([
                "--p05-observation-report", p05_report_path,
                "--p05-sensitivity-report", sensitivity_report_path,
                "--authorize-after-p05-fail",
            ])
        if position >= 7:
            p06_report_path = (
                str(p06_strict_pass["path"])
                if p06_strict_pass is not None else
                "P06_STRICT_PASS_SUMMARY"
            )
            command.extend([
                "--p06-strict-pass-report", p06_report_path,
                "--authorize-p07",
            ])
        print(shlex.join(command))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", choices=CAMPAIGNS, required=True)
    parser.add_argument("--catalog", type=Path,
                        default=Path(__file__).with_name("waveform_catalog.json"))
    parser.add_argument(
        "--validation-report", type=Path,
        default=Path(__file__).resolve().parents[1]
        / "results" / "host_validation_20260718"
        / "waveform_catalog_validation.json",
    )
    parser.add_argument(
        "--rx7-analyzer-self-test-report", type=Path,
        help=(
            "Explicit host-only RX7.2x analyzer self-test report; required "
            "to release the redefined P02 pilot"
        ),
    )
    parser.add_argument(
        "--p02-strict-pass-report", type=Path,
        help=(
            "Explicit analyze_runner_split7_2x summary from the strict P02 "
            "hardware pilot; required to release P03"
        ),
    )
    parser.add_argument(
        "--p03-observation-report", type=Path,
        help=(
            "Explicit transport-complete analyze_runner_split7_2x summary "
            "from P03; required for audited continuation after its strict fail"
        ),
    )
    parser.add_argument(
        "--authorize-after-p03-fail", action="store_true",
        help="Record the operator's explicit authorization to continue to P04",
    )
    parser.add_argument(
        "--p04-observation-report", type=Path,
        help=(
            "Explicit transport-complete analyze_runner_split7_2x summary "
            "from P04; required for audited continuation after its strict fail"
        ),
    )
    parser.add_argument(
        "--authorize-after-p04-fail", action="store_true",
        help="Record the operator's explicit authorization to continue to P05",
    )
    parser.add_argument(
        "--p05-observation-report", type=Path,
        help=(
            "Explicit transport-complete analyze_runner_split7_2x summary "
            "from P05; required for audited continuation after its strict fail"
        ),
    )
    parser.add_argument(
        "--p05-sensitivity-report", type=Path,
        help=(
            "Explicit host-only LDPC iteration/LLR sensitivity summary for "
            "the same P05 capture"
        ),
    )
    parser.add_argument(
        "--authorize-after-p05-fail", action="store_true",
        help="Record the operator's explicit authorization to continue to P06",
    )
    parser.add_argument(
        "--p06-strict-pass-report", type=Path,
        help=(
            "Explicit strict-pass analyze_runner_split7_2x summary from "
            "P06 256QAM/490; required to release P07"
        ),
    )
    parser.add_argument(
        "--authorize-p07", action="store_true",
        help="Record the operator's explicit authorization for the P07 pilot",
    )
    parser.add_argument("--cell")
    parser.add_argument("--sequence-position", type=int)
    parser.add_argument("--print-pilot-commands", action="store_true")
    parser.add_argument("--stage", choices=("pilot", "full"), default="pilot")
    parser.add_argument("--replicate", type=int, default=1)
    parser.add_argument(
        "--control-tag",
        help=(
            "Optional auditable control label appended to the unique result "
            "name and used as replicate_id; letters, digits, '_' and '-' only"
        ),
    )
    parser.add_argument("--runner", type=Path,
                        default=Path(__file__).resolve().parents[1] / "build" / "experiment_runner")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm-conducted-20db", action="store_true")
    parser.add_argument("--confirm-pilot-pass", action="store_true")
    parser.add_argument("--fresh-boot-confirmed", action="store_true")
    parser.add_argument("--initial-rx-settle-us", type=int, default=0)
    parser.add_argument("--rearm-rx-per-packet", action="store_true")
    parser.add_argument("--rearm-before-first-packet", action="store_true")
    parser.add_argument(
        "--allow-runner-instrumentation-change",
        action="store_true",
        help=(
            "Explicitly authorize a current runner hash change while still "
            "requiring the prior capture's stored/actual runner provenance "
            "and all waveform/decoder/result integrity checks"
        ),
    )
    parser.add_argument("--rx-rearm-us", type=int, default=100)
    parser.add_argument(
        "--boot-session-id", default="",
        help="Optional override; the runner generates a run-scoped identity when omitted",
    )
    parser.add_argument(
        "--attenuator-id", default="",
        help="Optional override; the runner records a fixed dB/50-ohm descriptor when omitted",
    )
    parser.add_argument("--boot-image-sha256", default=VALIDATED_BOOT_SHA256)
    parser.add_argument(
        "--operator-note", default="",
        help="Optional context note; the fixed conducted path note is generated when omitted",
    )
    args = parser.parse_args()
    if args.rearm_before_first_packet and not args.rearm_rx_per_packet:
        raise RuntimeError(
            "--rearm-before-first-packet requires --rearm-rx-per-packet"
        )
    if args.control_tag is not None and (
        not 1 <= len(args.control_tag) <= 64
        or any(
            not (character.isalnum() or character in "_-")
            for character in args.control_tag
        )
    ):
        raise RuntimeError(
            "--control-tag must contain 1-64 letters, digits, '_' or '-'"
        )

    root = Path(__file__).resolve().parents[1]
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    cells = campaign_cells(catalog, args.campaign)
    validation = validation_profiles(args.validation_report)
    rx7_self_test = load_rx7_2x_self_test(
        root, args.rx7_analyzer_self_test_report
    )
    runner_for_gate = (
        args.runner if args.runner.is_absolute() else root / args.runner
    )
    p02_strict_pass = load_p02_strict_pass(
        root, args.p02_strict_pass_report, rx7_self_test,
        args.catalog.resolve(), runner_for_gate.resolve(),
        args.allow_runner_instrumentation_change,
    )
    p03_observation = load_p03_observation(
        root, args.p03_observation_report, rx7_self_test,
        args.catalog.resolve(), runner_for_gate.resolve(),
        args.allow_runner_instrumentation_change,
    )
    p04_observation = load_rx7_observation(
        root, args.p04_observation_report, rx7_self_test,
        args.catalog.resolve(), runner_for_gate.resolve(),
        args.allow_runner_instrumentation_change,
        "64QAM", 490, "P04", False,
    )
    p05_observation = load_rx7_observation(
        root, args.p05_observation_report, rx7_self_test,
        args.catalog.resolve(), runner_for_gate.resolve(),
        args.allow_runner_instrumentation_change,
        "64QAM", 900, "P05", False,
    )
    p05_sensitivity = load_p05_sensitivity(
        root, args.p05_sensitivity_report, p05_observation
    )
    p06_strict_pass = load_rx7_observation(
        root, args.p06_strict_pass_report, rx7_self_test,
        args.catalog.resolve(), runner_for_gate.resolve(),
        args.allow_runner_instrumentation_change,
        "256QAM", 490, "P06", True,
    )

    if args.cell is None:
        print(f"{args.campaign}: {CAMPAIGNS[args.campaign]['description']}")
        print_matrix(
            args.campaign, cells, validation, rx7_self_test,
            p02_strict_pass, p03_observation,
            args.authorize_after_p03_fail, p04_observation,
            args.authorize_after_p04_fail, p05_observation,
            p05_sensitivity, args.authorize_after_p05_fail,
            p06_strict_pass, args.authorize_p07,
        )
        if args.print_pilot_commands:
            if args.campaign != "joint-sweep":
                raise RuntimeError(
                    "--print-pilot-commands requires --campaign joint-sweep"
                )
            print("\nFuture hardware commands (printed only; not executed):")
            print_hardware_pilot_commands(
                cells, rx7_self_test, p02_strict_pass, p03_observation,
                p04_observation, p05_observation, p05_sensitivity,
                p06_strict_pass,
            )
        print("\nPlan only: no hardware command was executed.")
        print("Select exactly one --cell and add --execute only after physical confirmation.")
        return 0

    matches = [cell for cell in cells if cell_id(cell) == args.cell]
    if len(matches) != 1:
        valid = ", ".join(cell_id(cell) for cell in cells)
        raise RuntimeError(f"unknown or ambiguous --cell {args.cell}; valid cells: {valid}")
    cell = matches[0]
    expected_position = None
    if args.campaign == "joint-sweep":
        expected_position = cells.index(cell) + 1
        if args.sequence_position != expected_position:
            raise RuntimeError(
                f"{args.cell} requires --sequence-position {expected_position}"
            )
    elif args.sequence_position is not None:
        raise RuntimeError("--sequence-position is reserved for joint-sweep")
    acquisition = acquisition_contract(
        args.campaign, expected_position, cell, validation, rx7_self_test,
        p02_strict_pass, p03_observation,
        args.authorize_after_p03_fail, p04_observation,
        args.authorize_after_p04_fail, p05_observation,
        p05_sensitivity, args.authorize_after_p05_fail,
        p06_strict_pass, args.authorize_p07,
    )
    ready = acquisition["ready"]
    reason = acquisition["reason"]
    if args.replicate not in (1, 2, 3):
        raise RuntimeError("--replicate must be 1, 2, or 3")
    if not ready:
        print(f"cell readiness: {reason}")
        print(f"execution gate: BLOCKED: {reason}")
        print("low-level runner command: WITHHELD for blocked cell")
        if args.execute:
            raise RuntimeError(f"{args.cell} is not pilot-ready: {reason}")
        print("Plan only: no hardware command was executed.")
        return 0
    if not args.runner.is_file():
        raise RuntimeError(f"runner does not exist: {args.runner}")

    command = runner_command(
        root, args.runner.resolve(), args.catalog.resolve(), args.campaign,
        cell, acquisition, args.stage,
        args.replicate, args.boot_session_id, args.attenuator_id,
        args.boot_image_sha256, args.operator_note, expected_position,
        args.fresh_boot_confirmed, args.initial_rx_settle_us,
        args.rearm_rx_per_packet, args.rearm_before_first_packet,
        args.rx_rearm_us, args.control_tag,
    )
    print(f"cell readiness: {reason}")
    print(shlex.join(command))
    print(
        "post-run decoder: matlab -batch \"addpath('matlab'); "
        f"{acquisition['decoder_name']}('RESULT_DIR')\""
    )
    if not args.execute:
        print("Plan only: no hardware command was executed.")
        return 0

    if args.campaign != "joint-sweep":
        raise RuntimeError(
            "hardware execution is reserved for the ordered joint-sweep; "
            "code-rate and modulation are host-only views"
        )
    if args.stage == "full" and not args.confirm_pilot_pass:
        raise RuntimeError("full run requires --confirm-pilot-pass")
    if not args.confirm_conducted_20db:
        raise RuntimeError("--execute requires --confirm-conducted-20db")
    if any(
        is_placeholder(value)
        for value in (args.boot_session_id, args.attenuator_id, args.operator_note)
        if value.strip()
    ):
        raise RuntimeError(
            "--execute does not accept placeholder provenance values; omit the "
            "BOOT/session, attenuator, and operator-note options to use automatic provenance"
        )
    if args.boot_image_sha256 != VALIDATED_BOOT_SHA256:
        raise RuntimeError("active BOOT hash differs from the validated Direct-RF image")

    completed = subprocess.run(command, cwd=root, check=False)
    return completed.returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
