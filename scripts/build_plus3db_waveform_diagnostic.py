#!/usr/bin/env python3
"""Build and validate the isolated HELIX +3 dB TX diagnostic artifacts.

The original repository waveforms are read-only inputs.  Generated files live
under a separate TX-data root with the same selector-compatible directory and
filenames.  Generation is deterministic and refuses to replace an existing
file unless its bytes already match the expected output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path


GAIN_DB = 3.0
GAIN_LINEAR = 10.0 ** (GAIN_DB / 20.0)
PROFILE_RELATIVE = Path("QPSK/N_RE_145_RATE_490")
SSB_NAME = "slotFR2_CH1_SSB_TX1.txt"
TX_NAME = "slotFR2_CH1_7.2x_TX1.txt"
REFERENCE_NAME = "slotFR2_CH1_NRE145.mat"
CATALOG_RELATIVE = Path(
    "experiments/waveform_catalogs/"
    "5p25_qpsk_n145_r490_bw_high_tx7_2x_rx8_plus3db.json"
)


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def strict_int16(path: Path) -> list[int]:
    values: list[int] = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            text = line.strip()
            if not text or (text[0] in "+-" and not text[1:].isdigit()) or (
                text[0] not in "+-" and not text.isdigit()
            ):
                raise ValueError(f"{path}:{line_number}: not a strict integer")
            value = int(text)
            if not -32768 <= value <= 32767:
                raise ValueError(f"{path}:{line_number}: outside int16")
            values.append(value)
    if not values:
        raise ValueError(f"{path}: empty waveform")
    return values


def round_half_away_from_zero(value: float) -> int:
    return int(math.copysign(math.floor(abs(value) + 0.5), value))


def scale(values: list[int]) -> list[int]:
    scaled = [round_half_away_from_zero(value * GAIN_LINEAR) for value in values]
    if any(value < -32768 or value > 32767 for value in scaled):
        raise ValueError("+3 dB scaling would clip int16; refusing generation")
    return scaled


def text_payload(values: list[int]) -> bytes:
    return ("\n".join(str(value) for value in values) + "\n").encode("utf-8")


def rms(values: list[int]) -> float:
    return math.sqrt(sum(value * value for value in values) / len(values))


def relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def artifact_metrics(
    repo: Path,
    source: Path,
    output: Path,
    source_values: list[int],
    output_values: list[int],
) -> dict:
    source_rms = rms(source_values)
    output_rms = rms(output_values)
    source_peak = max(abs(value) for value in source_values)
    output_peak = max(abs(value) for value in output_values)
    nonzero_pairs = [
        (before, after)
        for before, after in zip(source_values, output_values)
        if before != 0
    ]
    maximum_quantization_error = max(
        abs(after - before * GAIN_LINEAR) for before, after in nonzero_pairs
    )
    return {
        "source_path": relative(source, repo),
        "source_sha256": sha256(source),
        "path": relative(output, repo),
        "sha256": sha256(output),
        "file_size_bytes": output.stat().st_size,
        "sample_count_int16": len(output_values),
        "payload_bytes_int16": len(output_values) * 2,
        "source_min": min(source_values),
        "source_max": max(source_values),
        "output_min": min(output_values),
        "output_max": max(output_values),
        "source_peak_abs": source_peak,
        "output_peak_abs": output_peak,
        "source_rms": source_rms,
        "output_rms": output_rms,
        "measured_rms_gain_db": 20.0 * math.log10(output_rms / source_rms),
        "remaining_int16_peak_headroom_db": 20.0 * math.log10(32767.0 / output_peak),
        "zero_samples_preserved": all(
            (before == 0) == (after == 0)
            for before, after in zip(source_values, output_values)
        ),
        "sign_preserved": all(before * after > 0 for before, after in nonzero_pairs),
        "maximum_rounding_error_lsb": maximum_quantization_error,
        "saturation_count": sum(value in (-32768, 32767) for value in output_values),
        "validation": "PASS_STRICT_INT16_DETERMINISTIC_PLUS3DB",
    }


def install_exact(path: Path, payload: bytes, generate: bool) -> None:
    if path.exists():
        if not path.is_file() or path.read_bytes() != payload:
            raise ValueError(f"refusing to overwrite non-matching artifact: {path}")
        return
    if not generate:
        raise ValueError(f"missing generated artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def install_reference(source: Path, output: Path, generate: bool) -> None:
    if output.exists():
        if not output.is_file() or sha256(output) != sha256(source):
            raise ValueError(f"refusing to overwrite non-matching reference: {output}")
        return
    if not generate:
        raise ValueError(f"missing copied MATLAB reference: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output)


def make_catalog(repo: Path, source_root: Path, output_root: Path) -> dict:
    source_dir = source_root / PROFILE_RELATIVE
    output_dir = output_root / PROFILE_RELATIVE
    ssb_source = source_dir / SSB_NAME
    tx_source = source_dir / TX_NAME
    reference_source = source_dir / REFERENCE_NAME
    ssb_output = output_dir / SSB_NAME
    tx_output = output_dir / TX_NAME
    reference_output = output_dir / REFERENCE_NAME

    ssb_before = strict_int16(ssb_source)
    tx_before = strict_int16(tx_source)
    ssb_after = strict_int16(ssb_output)
    tx_after = strict_int16(tx_output)
    expected_ssb = scale(ssb_before)
    expected_tx = scale(tx_before)
    if ssb_after != expected_ssb or tx_after != expected_tx:
        raise ValueError("generated waveform differs from deterministic +3 dB scaling")
    if sha256(reference_output) != sha256(reference_source):
        raise ValueError("copied MATLAB reference differs from source")

    return {
        "schema_version": 1,
        "catalog_id": "5p25_qpsk_n145_r490_bw_high_tx7_2x_rx8_plus3db",
        "scope": "isolated host-generated amplitude diagnostic; original artifacts unchanged",
        "generated_by": "scripts/build_plus3db_waveform_diagnostic.py",
        "gain": {
            "requested_db": GAIN_DB,
            "linear_voltage_factor": GAIN_LINEAR,
            "rounding": "nearest_integer_half_away_from_zero",
            "clipping": "forbidden",
        },
        "selector": {
            "tx_data_root": relative(output_root, repo),
            "rf_profile": "5p25-hfb-5to6",
            "bandwidth_mode": "BW_MODE_HIGH",
            "modulation": "QPSK",
            "n_re_grid_units": 145,
            "active_subcarriers": 1740,
            "code_rate": "490/1024",
            "tx_split": "SPLIT7_2x",
            "rx_split": "SPLIT8",
        },
        "artifacts": {
            "ssb": artifact_metrics(repo, ssb_source, ssb_output, ssb_before, ssb_after),
            "tx": artifact_metrics(repo, tx_source, tx_output, tx_before, tx_after),
            "mat_reference": {
                "source_path": relative(reference_source, repo),
                "path": relative(reference_output, repo),
                "sha256": sha256(reference_output),
                "file_size_bytes": reference_output.stat().st_size,
                "validation": "PASS_BYTE_IDENTICAL_COPY",
            },
        },
        "host_validation": {
            "status": "PASS_HOST_ONLY",
            "original_artifacts_modified": False,
            "hardware_validation_status": "NOT_RUN",
            "interpretation": (
                "Digital artifact amplitude is +3 dB. Conducted RX8 comparison is required "
                "before inferring analogue RF output gain or authorizing OTA use."
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--check", action="store_true", help="validate only; do not create missing files")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    source_root = (args.source_root or repo / "matlab/TX_data").resolve()
    output_root = (args.output_root or repo / "matlab/TX_data_DIAGNOSTIC_PLUS3DB").resolve()
    source_dir = source_root / PROFILE_RELATIVE
    output_dir = output_root / PROFILE_RELATIVE
    generate = not args.check

    sources = {
        SSB_NAME: source_dir / SSB_NAME,
        TX_NAME: source_dir / TX_NAME,
        REFERENCE_NAME: source_dir / REFERENCE_NAME,
    }
    for path in sources.values():
        if not path.is_file():
            raise ValueError(f"missing source artifact: {path}")

    for name in (SSB_NAME, TX_NAME):
        values = strict_int16(sources[name])
        install_exact(output_dir / name, text_payload(scale(values)), generate)
    install_reference(sources[REFERENCE_NAME], output_dir / REFERENCE_NAME, generate)

    catalog = make_catalog(repo, source_root, output_root)
    catalog_path = repo / CATALOG_RELATIVE
    catalog_payload = (json.dumps(catalog, indent=2, sort_keys=False) + "\n").encode("utf-8")
    install_exact(catalog_path, catalog_payload, generate)

    status = "catalog validation PASS" if args.check else "generation and validation PASS"
    print(f"+3 dB diagnostic {status}: {catalog_path}")
    print(f"tx_data_root={output_root}")
    for label in ("ssb", "tx"):
        item = catalog["artifacts"][label]
        print(
            f"{label}: samples={item['sample_count_int16']} peak={item['output_peak_abs']} "
            f"rms_gain_db={item['measured_rms_gain_db']:.6f} "
            f"headroom_db={item['remaining_int16_peak_headroom_db']:.6f} "
            f"sha256={item['sha256']}"
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        print(f"+3 dB diagnostic validation FAIL: {error}", file=sys.stderr)
        raise SystemExit(2)
