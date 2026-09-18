#!/usr/bin/env python3
"""Build a deterministic, machine-readable HELIX waveform catalog.

This tool performs host-only validation: paths, sizes, SHA-256, sample counts,
strict int16 text parsing, and a parity implementation of the HELIX
getTBS/getSCHInfo RX6 length model. MATLAB semantic validation of the
referenced simParameters and an independent cross-check of that model are
performed separately by matlab/validate_waveform_catalog.m.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


MODULATIONS = ("QPSK", "16QAM", "64QAM", "256QAM")
MODULATION_ORDERS = {"QPSK": 2, "16QAM": 4, "64QAM": 6, "256QAM": 8}
RX6_QPSK_SUPPORT = "SUPPORTED_CURRENT_QPSK_ONLY_DEMAPPER"
RX6_HIGHER_QAM_BLOCK = "BLOCKED_CURRENT_RX6_DEMAPPER_QPSK_ONLY"
NORMAL_SPLITS = {
    "SPLIT7_3": "slotFR2_CH1_7.3_TX1.txt",
    "SPLIT7_2": "slotFR2_CH1_7.2_TX1.txt",
    "SPLIT7_2x": "slotFR2_CH1_7.2x_TX1.txt",
    "SPLIT8": "slotFR2_CH1_8_TX1.txt",
}
ACCELERATOR_SPLITS = {
    "FFT_ACCEL": "slotFR2_CH1_FFT_ACCEL_TX1.txt",
    "LDPC_ACCEL": "slotFR2_CH1_LDPC_ACCEL_TX1.txt",
}
PROFILE_PATTERN = re.compile(r"^N_RE_(\d+)_RATE_(\d+)$")
TBS_TABLE = (
    24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120, 128, 136,
    144, 152, 160, 168, 176, 184, 192, 208, 224, 240, 256, 272, 288,
    304, 320, 336, 352, 368, 384, 408, 432, 456, 480, 504, 528, 552,
    576, 608, 640, 672, 704, 736, 768, 808, 848, 888, 928, 984, 1032,
    1064, 1128, 1160, 1192, 1224, 1256, 1288, 1320, 1352, 1416, 1480,
    1544, 1608, 1672, 1736, 1800, 1864, 1928, 2024, 2088, 2152, 2216,
    2280, 2408, 2472, 2536, 2600, 2664, 2728, 2792, 2856, 2976, 3104,
    3240, 3368, 3496, 3624, 3752, 3824,
)
LIFTING_SIZES = (
    2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32,
    36, 40, 44, 48, 52, 56, 60, 64, 72, 80, 88, 96, 104, 112, 120,
    128, 144, 160, 176, 192, 208, 224, 240, 256, 288, 320, 352, 384,
)


def helix_rx6_model(
    modulation: str,
    n_re: int,
    code_rate_x1024: int,
) -> dict[str, Any]:
    """Mirror lib/radio_control.cpp getTBS and getSCHInfo without hardware."""
    rate = code_rate_x1024 / 1024.0
    modulation_order = MODULATION_ORDERS[modulation]
    n_re_total = int(min(156.0, 164.0 - 6.0) * n_re)
    n_info = int(modulation_order * n_re_total * rate)
    if n_info <= 3824:
        n = max(3, math.floor(math.log2(n_info)) - 6)
        n_info_quantized = max(24, (1 << n) * (n_info // (1 << n)))
        transport_block_bits = next(
            (value for value in TBS_TABLE if value >= n_info_quantized),
            TBS_TABLE[-1],
        )
    else:
        n = math.floor(math.log2(n_info - 24)) - 5
        scale = 1 << n
        # std::round for this positive quantity is floor(x + 0.5).
        n_info_quantized = max(
            3840,
            scale * math.floor(((n_info - 24.0) / scale) + 0.5),
        )
        if rate <= 0.25:
            tbs_segments = math.ceil((n_info_quantized + 24.0) / 3816.0)
        elif n_info_quantized > 8424:
            tbs_segments = math.ceil((n_info_quantized + 24.0) / 8424.0)
        else:
            tbs_segments = 1
        transport_block_bits = int(
            8 * tbs_segments
            * math.ceil((n_info_quantized + 24.0) / (8.0 * tbs_segments))
            - 24
        )

    base_graph = 2 if (
        transport_block_bits <= 292
        or (transport_block_bits <= 3824 and rate <= 0.67)
        or rate <= 0.25
    ) else 1
    block_with_crc = transport_block_bits + (
        24 if transport_block_bits > 3824 else 16
    )
    maximum_code_block = 8448 if base_graph == 1 else 3840
    if block_with_crc <= maximum_code_block:
        code_blocks = 1
        segmented_bits = block_with_crc
    else:
        code_blocks = math.ceil(block_with_crc / (maximum_code_block - 24))
        segmented_bits = block_with_crc + code_blocks * 24
    bits_per_block = math.ceil(segmented_bits / code_blocks)
    if base_graph == 1:
        kb = 22
    elif block_with_crc > 640:
        kb = 10
    elif block_with_crc > 560:
        kb = 9
    elif block_with_crc > 192:
        kb = 8
    else:
        kb = 6
    lifting_size = next(value for value in LIFTING_SIZES
                        if kb * value >= bits_per_block)
    ldpc_k = (22 if base_graph == 1 else 10) * lifting_size
    expected_rx6_bytes = ldpc_k * code_blocks // 8
    return {
        "source": "HELIX_getTBS_getSCHInfo_host_parity_model",
        "transport_block_bits": transport_block_bits,
        "ldpc_base_graph": base_graph,
        "ldpc_k": ldpc_k,
        "ldpc_c": code_blocks,
        "expected_rx6_bytes": expected_rx6_bytes,
        "validation": "HOST_MODEL_PASS_MATLAB_CROSSCHECK_PENDING",
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def relative(path: Path | None, root: Path) -> str | None:
    if path is None:
        return None
    return path.resolve().relative_to(root.resolve()).as_posix()


def binary_metadata(path: Path | None, root: Path) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    return {
        "path": relative(path, root),
        "file_size_bytes": path.stat().st_size,
        "sha256": sha256(path),
    }


def waveform_metadata(
    path: Path | None,
    root: Path,
    cache: dict[Path, dict[str, Any]],
) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    resolved = path.resolve()
    if resolved in cache:
        return cache[resolved]

    sample_count = 0
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            text = line.strip()
            if not text or not re.fullmatch(r"[+-]?\d+", text):
                raise ValueError(
                    f"{relative(path, root)}:{line_number}: invalid int16 text value"
                )
            value = int(text)
            if value < -32768 or value > 32767:
                raise ValueError(
                    f"{relative(path, root)}:{line_number}: value outside int16"
                )
            sample_count += 1
    if sample_count == 0:
        raise ValueError(f"{relative(path, root)}: empty waveform")

    metadata = {
        "path": relative(path, root),
        "file_size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "sample_count_int16": sample_count,
        "payload_bytes_int16": sample_count * 2,
        "format_validation": "PASS_STRICT_INT16_TEXT",
    }
    cache[resolved] = metadata
    return metadata


def normal_reference(profile_dir: Path, n_re: int) -> Path | None:
    candidates = (
        profile_dir / "slotFR2_CH1.mat",
        profile_dir / f"slotFR2_CH1_NRE{n_re}.mat",
    )
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def decoder_status(modulation: str, code_rate_x1024: int, present: bool) -> str:
    if not present:
        return "NOT_APPLICABLE_TX_ARTIFACT_MISSING"
    if modulation != "QPSK":
        return RX6_HIGHER_QAM_BLOCK
    if modulation == "QPSK" and code_rate_x1024 == 490:
        return "READY_EXISTING_RX6_REPLAY"
    return "MAPPING_IMPLEMENTED_OFFLINE_SELF_TEST_PENDING"


def pilot_status(modulation: str, code_rate_x1024: int, present: bool) -> str:
    if not present:
        return "MISSING_ARTIFACT"
    if modulation != "QPSK":
        return RX6_HIGHER_QAM_BLOCK
    if modulation == "QPSK" and code_rate_x1024 == 490:
        return "READY_AFTER_BUILD_AND_PHYSICAL_CONFIRMATION"
    return "BLOCKED_OFFLINE_SELF_TEST"


def rx6_hardware_decode_support(modulation: str) -> str:
    if modulation == "QPSK":
        return RX6_QPSK_SUPPORT
    return RX6_HIGHER_QAM_BLOCK


def rx7_2x_software_decoder_support(
    modulation: str,
    code_rate_x1024: int,
    present: bool,
) -> str:
    if not present:
        return "NOT_APPLICABLE_TX_ARTIFACT_MISSING"
    if modulation == "QPSK" and code_rate_x1024 == 490:
        return "READY_HOST_QPSK_5_PACKET_STRICT_REGRESSION"
    return "CONSTRUCTION_READY_FIRST_HARDWARE_PILOT_REQUIRED"


def bounded_bw_low_profiles(repo_root: Path) -> list[dict[str, Any]]:
    """Catalog explicitly allow-listed non-default bandwidth profiles.

    These profiles are intentionally not discovered by walking TX_data:
    each one has an isolated artifact root and an exact, reviewed profile
    document.  Missing or malformed profile documents therefore fail the
    catalog build instead of silently widening the hardware campaign.
    """
    profile_names = (
        "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6.json",
        "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6.json",
        "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x.json",
        "5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json",
    )
    entries: list[dict[str, Any]] = []
    for profile_name in profile_names:
        profile_path = (
            repo_root
            / "experiments"
            / "waveform_profiles"
            / profile_name
        )
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        rf = profile["rf"]
        phy = profile["phy"]
        antenna_band = None
        if (
            "antenna_operating_min_mhz" in rf
            and "antenna_operating_max_mhz" in rf
        ):
            antenna_band = [
                rf["antenna_operating_min_mhz"],
                rf["antenna_operating_max_mhz"],
            ]
        entries.append({
            "profile_id": profile["profile_id"],
            "profile_path": relative(profile_path, repo_root),
            "profile_sha256": sha256(profile_path),
            "rf_profile": rf["profile"],
            "center_frequency_mhz": rf["center_frequency_mhz"],
            "rfdc_sample_rate_mhz": rf.get("rfdc_sample_rate_mhz"),
            "physical_nyquist_zone": rf.get("physical_nyquist_zone"),
            "nyquist_api_value": rf.get("nyquist_api_value"),
            "nyquist_parity": rf.get("nyquist_parity"),
            "dac_nco_request_mhz": rf.get("dac_nco_request_mhz"),
            "adc_nco_request_mhz": rf.get("adc_nco_request_mhz"),
            "dac_effective_nco_mhz": rf.get("dac_effective_nco_mhz"),
            "adc_effective_nco_mhz": rf.get("adc_effective_nco_mhz"),
            "expected_dac_nco_word_hex": rf.get(
                "expected_dac_nco_word_hex"
            ),
            "expected_adc_nco_word_hex": rf.get(
                "expected_adc_nco_word_hex"
            ),
            "xm655_path": rf["xm655_path"],
            "antenna_model": rf.get("antenna_model"),
            "antenna_operating_band_mhz": antenna_band,
            "antenna_full_grid_coverage_required": rf.get(
                "antenna_full_grid_coverage_required",
                rf.get("antenna_model") is not None,
            ),
            "intended_rf_environment": rf.get("intended_environment"),
            "physical_port_mapping_status": rf.get(
                "physical_port_mapping_status"
            ),
            "bandwidth_mode": phy["bandwidth_mode"],
            "subcarrier_spacing_khz": phy["subcarrier_spacing_khz"],
            "modulation": phy["modulation"],
            "n_re": phy["n_re"],
            "active_subcarriers": phy["active_subcarriers"],
            "code_rate": phy["code_rate"],
            "tx_split": phy["tx_split"],
            "rx_split": phy["rx_split"],
            "expected_rx_bytes": phy["expected_rx_bytes"],
            "expected_rx6_bytes": (
                phy["expected_rx_bytes"]
                if phy["rx_split"] == "SPLIT6" else None
            ),
            "expected_rx7_2x_bytes": (
                phy["expected_rx_bytes"]
                if phy["rx_split"] == "SPLIT7_2x" else None
            ),
            "host_receiver": profile.get("host_receiver"),
            "nominal_lower_edge_mhz": rf["nominal_lower_edge_mhz"],
            "nominal_upper_edge_mhz": rf["nominal_upper_edge_mhz"],
            "artifact_status": profile["validation"]["status"],
            "hardware_validation_status": profile["hardware_validation_status"],
            "parameter_campaign_status": profile.get(
                "parameter_campaign_status",
                "ONLY_THIS_EXACT_DIAGNOSTIC_CELL_IS_ALLOWLISTED",
            ),
            "unsupported_scope": [
                "other modulation orders",
                "other code rates",
                "other TX or RX splits",
                "accelerator-only artifacts",
            ],
        })
    return entries


def build_catalog(repo_root: Path, tx_root: Path) -> dict[str, Any]:
    cache: dict[Path, dict[str, Any]] = {}
    profiles: list[dict[str, Any]] = []
    cells: list[dict[str, Any]] = []

    for modulation in MODULATIONS:
        modulation_dir = tx_root / modulation
        if not modulation_dir.is_dir():
            continue
        profile_dirs = sorted(
            path for path in modulation_dir.iterdir()
            if path.is_dir() and PROFILE_PATTERN.fullmatch(path.name)
        )
        for profile_dir in profile_dirs:
            match = PROFILE_PATTERN.fullmatch(profile_dir.name)
            assert match is not None
            n_re = int(match.group(1))
            code_rate_x1024 = int(match.group(2))
            if n_re != 145:
                continue

            ssb_path = profile_dir / "slotFR2_CH1_SSB_TX1.txt"
            ssb = waveform_metadata(ssb_path if ssb_path.is_file() else None,
                                    repo_root, cache)
            reference_path = normal_reference(profile_dir, n_re)
            reference = binary_metadata(reference_path, repo_root)
            accelerator_reference_path = profile_dir / "slotFR2_CH1HW_ACCEL.mat"
            accelerator_reference = binary_metadata(
                accelerator_reference_path
                if accelerator_reference_path.is_file() else None,
                repo_root,
            )
            rx6_model = helix_rx6_model(modulation, n_re, code_rate_x1024)

            profile = {
                "modulation": modulation,
                "n_re": n_re,
                "active_subcarriers": n_re * 12,
                "code_rate": f"{code_rate_x1024}/1024",
                "code_rate_x1024": code_rate_x1024,
                "profile_directory": relative(profile_dir, repo_root),
                "expected_bandwidth_mode": "BW_MODE_HIGH",
                "expected_subcarrier_spacing_khz": 240,
                "normal_ssb": ssb,
                "normal_mat_reference": reference,
                "accelerator_mat_reference": accelerator_reference,
                "host_rx6_model": rx6_model,
                "rx6_hardware_decode_support": (
                    rx6_hardware_decode_support(modulation)
                ),
                "matlab_semantic_validation": (
                    "PENDING_REFERENCE_CONSTRUCTION_VALIDATOR_RUN_"
                    "NOT_HARDWARE_SUPPORT"
                ),
            }
            profiles.append(profile)

            for split, filename in NORMAL_SPLITS.items():
                tx_path = profile_dir / filename
                tx_waveform = waveform_metadata(
                    tx_path if tx_path.is_file() else None, repo_root, cache
                )
                present = ssb is not None and tx_waveform is not None and reference is not None
                cells.append({
                    "artifact_class": "normal_tx",
                    "modulation": modulation,
                    "n_re": n_re,
                    "active_subcarriers": n_re * 12,
                    "code_rate": f"{code_rate_x1024}/1024",
                    "code_rate_x1024": code_rate_x1024,
                    "tx_split": split,
                    "bandwidth_mode": "BW_MODE_HIGH",
                    "ssb": ssb,
                    "tx_waveform": tx_waveform,
                    "mat_reference": reference,
                    "host_rx6_model": rx6_model,
                    "rx6_hardware_decode_support": (
                        rx6_hardware_decode_support(modulation)
                    ),
                    "rx7_2x_software_decoder_support": (
                        rx7_2x_software_decoder_support(
                            modulation, code_rate_x1024, present
                        )
                    ),
                    "tx_artifact_status": (
                        "EXACT_ARTIFACT_SET_PRESENT" if present
                        else "MISSING_ARTIFACT"
                    ),
                    "current_selector_support": (
                        "SUPPORTED_EXACT_INTEGER_MAPPING" if tx_waveform is not None
                        else "SELECTOR_MAPPING_EXISTS_ARTIFACT_MISSING"
                    ),
                    "current_decoder_support": decoder_status(
                        modulation, code_rate_x1024, present
                    ),
                    "hardware_pilot_readiness": pilot_status(
                        modulation, code_rate_x1024, present
                    ),
                })

            for split, filename in ACCELERATOR_SPLITS.items():
                tx_path = profile_dir / filename
                if not tx_path.is_file():
                    continue
                cells.append({
                    "artifact_class": "accelerator_only",
                    "modulation": modulation,
                    "n_re": n_re,
                    "active_subcarriers": n_re * 12,
                    "code_rate": f"{code_rate_x1024}/1024",
                    "code_rate_x1024": code_rate_x1024,
                    "tx_split": split,
                    "bandwidth_mode": "BW_MODE_HIGH",
                    "ssb": None,
                    "tx_waveform": waveform_metadata(tx_path, repo_root, cache),
                    "mat_reference": accelerator_reference,
                    "tx_artifact_status": "ACCELERATOR_ARTIFACT_PRESENT",
                    "current_selector_support": "HELPER_ONLY_NORMAL_RUNNER_REJECTS_ACCEL",
                    "current_decoder_support": "NOT_APPLICABLE_NORMAL_RX6",
                    "hardware_pilot_readiness": "NOT_APPLICABLE_NORMAL_TX_CAMPAIGN",
                })

    cells.sort(key=lambda cell: (
        MODULATIONS.index(cell["modulation"]),
        cell["n_re"],
        cell["code_rate_x1024"],
        cell["artifact_class"],
        cell["tx_split"],
    ))
    profiles.sort(key=lambda profile: (
        MODULATIONS.index(profile["modulation"]),
        profile["n_re"],
        profile["code_rate_x1024"],
    ))
    return {
        "schema_version": 1,
        "scope": "repository n_re=145 artifacts; no waveform substitution",
        "generated_by": "experiments/build_waveform_catalog.py",
        "tx_data_root": relative(tx_root, repo_root),
        "terminology": {
            "n_re": "HELIX grid units; active_subcarriers=n_re*12",
            "code_rate": "LDPC code rate; not RFDC sample rate",
            "rfdc_sample_rate_gsps": 3.93216,
        },
        "rx6_hardware_decoder": {
            "capability": "QPSK_ONLY_CURRENT_DESIGN",
            "instantiated_ip": "xilinx.com:user:demapper_top:1.0",
            "register_interface": "NumBLK only; no modulation-order input",
            "source_evidence": [
                "fpga/HELIX.tcl",
                "fpga/IP_REPO/5G_TESTBED/DEMAPPER_5G_IP/src/demapper_top.vhd",
                "fpga/IP_REPO/5G_TESTBED/DEMAPPER_5G_IP/src/demapper_top_wrp.vhd",
                "lib/radio_control.cpp",
            ],
            "scope_note": (
                "MAT reference construction can validate K/C and expected byte "
                "dimensions but cannot make higher-order QAM decodable by RX6."
            ),
        },
        "profiles": profiles,
        "bounded_bw_low_profiles": bounded_bw_low_profiles(repo_root),
        "cells": cells,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--tx-data-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", type=Path,
                        help="Fail if the supplied catalog differs from a fresh audit")
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    tx_root = (args.tx_data_root or repo_root / "matlab" / "TX_data").resolve()
    catalog = build_catalog(repo_root, tx_root)
    payload = json.dumps(catalog, indent=2, sort_keys=False) + "\n"

    if args.check is not None:
        existing = args.check.read_text(encoding="utf-8")
        if existing != payload:
            print(f"catalog drift: {args.check}", file=sys.stderr)
            return 1
        print(f"catalog check PASS: {args.check}")
        return 0
    if args.output is not None:
        args.output.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
