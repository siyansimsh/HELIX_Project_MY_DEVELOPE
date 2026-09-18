#!/usr/bin/env python3
"""Host-only RX-stage and packet observability report.

This tool never opens a socket and never contacts an RFSoC.  It inventories a
preserved HELIX result directory, reads existing analysis/transport sidecars,
computes conservative raw-packet statistics, and optionally compares packets
with a separately preserved reference result.  It deliberately reports
``OBSERVABILITY_GAP`` when a stage export is absent instead of inferring an
internal FPGA cause from a later-stage failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path
from typing import Any, Iterable


PACKET_RE = re.compile(r"Packet_(\d+)\.bin$")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"JSON root must be an object: {path}")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def resolve_manifest(manifest: Path | None, result_dir: Path | None) -> tuple[Path, Path]:
    if (manifest is None) == (result_dir is None):
        raise SystemExit("provide exactly one of --manifest or --result-dir")
    if manifest is not None:
        manifest = manifest.resolve()
        if not manifest.is_file():
            raise SystemExit(f"manifest does not exist: {manifest}")
        return manifest.parent, manifest
    assert result_dir is not None
    result_dir = result_dir.resolve()
    manifest = result_dir / "manifest.json"
    if not manifest.is_file():
        raise SystemExit(f"manifest does not exist: {manifest}")
    return result_dir, manifest


def path_from_manifest(value: str, result_dir: Path) -> Path:
    candidate = Path(value)
    if candidate.is_file():
        return candidate.resolve()
    repo_relative = Path.cwd() / candidate
    if repo_relative.is_file():
        return repo_relative.resolve()
    result_relative = result_dir / candidate
    if result_relative.is_file():
        return result_relative.resolve()
    return candidate


def packet_paths(manifest: dict[str, Any], result_dir: Path) -> list[tuple[int, Path]]:
    listed = manifest.get("files", {}).get("packets", [])
    candidates: list[Path] = []
    if isinstance(listed, list):
        candidates.extend(
            path_from_manifest(str(value), result_dir)
            for value in listed
            if isinstance(value, str)
        )
    if not candidates:
        candidates.extend((result_dir / "raw").glob("Packet_*.bin"))

    indexed: dict[int, Path] = {}
    for path in candidates:
        match = PACKET_RE.search(path.name)
        if match and path.is_file():
            indexed[int(match.group(1))] = path.resolve()
    return sorted(indexed.items())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mean_and_rms(values: Iterable[float]) -> tuple[float, float, int]:
    total = 0.0
    squares = 0.0
    count = 0
    for value in values:
        total += value
        squares += value * value
        count += 1
    if count == 0:
        return 0.0, 0.0, 0
    return total / count, math.sqrt(squares / count), count


def raw_stats(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    byte_values = list(data)
    byte_mean, byte_rms, byte_count = mean_and_rms(byte_values)
    result: dict[str, Any] = {
        "bytes": len(data),
        "sha256": sha256_file(path),
        "uint8_min": min(byte_values) if byte_values else None,
        "uint8_max": max(byte_values) if byte_values else None,
        "uint8_mean": byte_mean,
        "uint8_rms": byte_rms,
        "uint8_count": byte_count,
    }
    if len(data) % 2 == 0 and data:
        int16_values = struct.unpack("<" + "h" * (len(data) // 2), data)
        abs_values = [abs(value) for value in int16_values]
        _, int16_rms, _ = mean_and_rms(float(value) for value in int16_values)
        result.update(
            {
                "int16_le_peak_abs": max(abs_values),
                "int16_le_rms": int16_rms,
                "int16_le_clip_ratio": sum(
                    value in (-32768, 32767) for value in int16_values
                )
                / len(int16_values),
                "int16_le_count": len(int16_values),
            }
        )
    else:
        result["int16_le_note"] = "not computed: odd byte count"
    return result


def transport_path(result_dir: Path, index: int) -> Path:
    return result_dir / "transport" / f"Packet_{index}_transport.json"


def load_transport(result_dir: Path, index: int) -> dict[str, Any] | None:
    path = transport_path(result_dir, index)
    return load_json(path) if path.is_file() else None


def transport_summary(report: dict[str, Any] | None) -> dict[str, Any]:
    if report is None:
        return {"status": "OBSERVABILITY_GAP", "source": None}
    receive = report.get("receive", {})
    datagrams = report.get("datagrams", [])
    nic = report.get("nic", {})
    return {
        "status": receive.get("status", "unknown"),
        "source": "transport/*_transport.json",
        "expected_bytes": receive.get("expected_bytes"),
        "received_bytes": receive.get("received_bytes"),
        "expected_datagram_count": receive.get("expected_datagram_count"),
        "observed_datagram_count": receive.get("observed_datagram_count"),
        "expected_fragment_lengths": receive.get("expected_fragment_lengths", []),
        "socket_counters": receive.get("socket_counters", {}),
        "datagram_records": len(datagrams) if isinstance(datagrams, list) else 0,
        "nic_delta": nic.get("delta", {}),
        "desynchronized": receive.get("desynchronized"),
    }


def analysis_candidates(result_dir: Path) -> dict[str, Path]:
    return {
        "rx6": result_dir / "analysis" / "split6" / "summary.json",
        "rx7_2x": result_dir / "analysis" / "split7_2x" / "summary.json",
        "rx8": result_dir / "analysis" / "rx8_visibility" / "summary.json",
    }


def stage_inventory(
    manifest: dict[str, Any],
    result_dir: Path,
    packet_count: int,
    transport_count: int,
    analyses: dict[str, Path],
) -> list[dict[str, Any]]:
    phy = manifest.get("phy", {})
    split = str(phy.get("rx_split", "UNKNOWN")).upper()
    metadata = manifest.get("metadata_flags", {})
    ce_files = manifest.get("files", {}).get("channel_estimation", [])
    ce_available = isinstance(ce_files, list) and bool(ce_files)

    def status(available: bool, partial: bool = False) -> str:
        if available:
            return "AVAILABLE"
        if partial:
            return "PARTIAL"
        return "OBSERVABILITY_GAP"

    return [
        {
            "stage": "rx8_time_domain_iq",
            "status": status(split == "SPLIT8" and packet_count > 0),
            "source": "raw/Packet_*.bin" if split == "SPLIT8" and packet_count else None,
            "shape_contract": "SPLIT8-dependent; manifest capture.rx_bytes_per_packet",
            "limitation": "PSS/SSB-gated export, not a free-running ADC capture",
        },
        {
            "stage": "pss_ssb_synchronization",
            "status": status(analyses["rx8"].is_file()),
            "source": str(analyses["rx8"].relative_to(result_dir))
            if analyses["rx8"].is_file()
            else None,
            "shape_contract": "analyzer-specific trace/summary",
            "limitation": "detector trace/state is unavailable unless exported by the RX8 analyzer",
        },
        {
            "stage": "rx7_2x_ofdm_grid",
            "status": status(analyses["rx7_2x"].is_file(), split == "SPLIT7_2X" and packet_count > 0),
            "source": str(analyses["rx7_2x"].relative_to(result_dir))
            if analyses["rx7_2x"].is_file()
            else ("raw/Packet_*.bin" if split == "SPLIT7_2X" and packet_count else None),
            "shape_contract": "n_re*12 x 14 complex-int16 grid; expected bytes from manifest",
            "limitation": "raw export alone does not expose upstream AXIS/TLAST/lane state",
        },
        {
            "stage": "dmrs_channel_estimation",
            "status": status(analyses["rx7_2x"].is_file() or ce_available),
            "source": "split7_2x summary or files.channel_estimation" if analyses["rx7_2x"].is_file() or ce_available else None,
            "shape_contract": "manifest capture.channel_estimation_bytes_per_packet when enabled",
            "limitation": "no independent FPGA-side DM-RS tap is implied",
        },
        {
            "stage": "mmse_equalization_phase_tracking",
            "status": status(analyses["rx7_2x"].is_file()),
            "source": str(analyses["rx7_2x"].relative_to(result_dir))
            if analyses["rx7_2x"].is_file()
            else None,
            "shape_contract": "analyzer-defined equalized symbols/EVM/CPE products",
            "limitation": "host-derived products are downstream of exported grid",
        },
        {
            "stage": "demapper_llr",
            "status": "OBSERVABILITY_GAP",
            "source": None,
            "shape_contract": "not exported in current result contract",
            "limitation": "do not infer LLR behavior from CRC alone",
        },
        {
            "stage": "ldpc_rx6",
            "status": status(analyses["rx6"].is_file(), split == "SPLIT6" and packet_count > 0),
            "source": str(analyses["rx6"].relative_to(result_dir))
            if analyses["rx6"].is_file()
            else ("raw/Packet_*.bin" if split == "SPLIT6" and packet_count else None),
            "shape_contract": "analyzer-defined transport-block bits/CRC/BER",
            "limitation": "first FPGA-internal divergence is not observable from RX6 raw export",
        },
        {
            "stage": "host_transport",
            "status": status(transport_count == packet_count and packet_count > 0,
                               0 < transport_count < packet_count),
            "source": "transport/Packet_*_transport.json" if transport_count else None,
            "shape_contract": "exact ordered datagram lengths derived from rx bytes and MSS",
            "limitation": "historical captures without sidecars retain a transport observability gap",
        },
    ]


def compare_packets(
    result_dir: Path, reference_dir: Path, packets: list[tuple[int, Path]]
) -> dict[str, Any]:
    reference_manifest = reference_dir / "manifest.json"
    if not reference_manifest.is_file():
        raise SystemExit(f"reference manifest does not exist: {reference_manifest}")
    reference = dict(packet_paths(load_json(reference_manifest), reference_dir))
    comparisons: list[dict[str, Any]] = []
    for index, path in packets:
        other = reference.get(index)
        if other is None:
            comparisons.append({"packet_index": index, "status": "missing_reference"})
            continue
        left = path.read_bytes()
        right = other.read_bytes()
        differing_positions = [
            position + 1
            for position, (a, b) in enumerate(zip(left, right))
            if a != b
        ]
        length_delta = len(left) != len(right)
        common = min(len(left), len(right))
        differing_bytes = len(differing_positions) + abs(len(left) - len(right))
        bit_errors = sum(
            (left[position] ^ right[position]).bit_count() for position in range(common)
        )
        comparisons.append(
            {
                "packet_index": index,
                "status": "different" if differing_bytes or length_delta else "identical",
                "capture_bytes": len(left),
                "reference_bytes": len(right),
                "differing_bytes": differing_bytes,
                "bit_errors": bit_errors,
                "first_differing_byte_1based": differing_positions[0]
                if differing_positions
                else (common + 1 if length_delta else None),
                "last_differing_byte_1based": differing_positions[-1]
                if differing_positions
                else (max(len(left), len(right)) if length_delta else None),
                "capture_sha256": sha256_file(path),
                "reference_sha256": sha256_file(other),
            }
        )
    different = [item for item in comparisons if item.get("status") == "different"]
    return {
        "reference_result_dir": str(reference_dir),
        "packets": comparisons,
        "identical_packet_count": sum(item.get("status") == "identical" for item in comparisons),
        "different_packet_count": len(different),
        "earliest_exported_divergence": (
            f"raw Packet_{different[0]['packet_index']}.bin"
            if different
            else None
        ),
        "interpretation": (
            "Difference is confirmed at the compared exported packet boundary; "
            "the first FPGA-internal stage remains undetermined."
            if different
            else "No byte-level divergence was found in the compared packet indices."
        ),
    }


def make_report(summary: dict[str, Any]) -> str:
    lines = [
        "HELIX RX observability report",
        "hardware_accessed=false",
        f"manifest={summary['manifest']}",
        "",
        "Stages:",
        "stage | status | source",
        "--- | --- | ---",
    ]
    for stage in summary["stages"]:
        lines.append(
            f"{stage['stage']} | {stage['status']} | {stage.get('source') or 'none'}"
        )
    lines.extend(["", "Packets:", "index | bytes | sha256 | transport", "---: | ---: | --- | ---"])
    for packet in summary["packets"]:
        lines.append(
            f"{packet['packet_index']} | {packet['raw']['bytes']} | "
            f"{packet['raw']['sha256']} | {packet['transport']['status']}"
        )
    if summary.get("pair_comparison"):
        pair = summary["pair_comparison"]
        lines.extend(
            [
                "",
                "Paired comparison:",
                pair["interpretation"],
                f"identical={pair['identical_packet_count']}; different={pair['different_packet_count']}",
            ]
        )
    lines.extend(
        [
            "",
            "Boundary:",
            "This report identifies exported evidence and gaps only; it does not assign an internal FPGA root cause.",
        ]
    )
    return "\n".join(lines) + "\n"


def analyze(
    manifest_path: Path,
    result_dir: Path,
    output_dir: Path,
    reference_dir: Path | None,
    overwrite: bool,
) -> dict[str, Any]:
    if not overwrite and any((output_dir / name).exists() for name in ("summary.json", "report.txt")):
        raise SystemExit(f"refusing to overwrite existing RX pipeline analysis: {output_dir}")
    manifest = load_json(manifest_path)
    packets = packet_paths(manifest, result_dir)
    transport_reports = {
        index: load_transport(result_dir, index) for index, _ in packets
    }
    transport_count = sum(report is not None for report in transport_reports.values())
    analyses = analysis_candidates(result_dir)
    packet_rows = [
        {
            "packet_index": index,
            "path": str(path),
            "raw": raw_stats(path),
            "transport": transport_summary(transport_reports[index]),
        }
        for index, path in packets
    ]
    summary: dict[str, Any] = {
        "schema_version": 1,
        "analyzer": "tools/analyze_rx_pipeline.py",
        "hardware_accessed": False,
        "manifest": str(manifest_path),
        "result_dir": str(result_dir),
        "configuration": {
            "rf": manifest.get("rf", {}),
            "phy": manifest.get("phy", {}),
            "capture": manifest.get("capture", {}),
            "streaming": manifest.get("streaming", {}),
        },
        "packets": packet_rows,
        "stages": stage_inventory(
            manifest, result_dir, len(packets), transport_count, analyses
        ),
        "source_analysis": {
            name: str(path) if path.is_file() else None
            for name, path in analyses.items()
        },
        "conclusion": {
            "earliest_confirmed_stage": None,
            "unresolved": [
                "FPGA internal RX stage before the exported split payload",
                "PSS/AGC/packet-sync state unless an explicit trace is exported",
                "LLR values unless an explicit LLR sidecar is exported",
            ],
        },
    }
    if reference_dir is not None:
        summary["pair_comparison"] = compare_packets(
            result_dir, reference_dir.resolve(), packets
        )
        summary["conclusion"]["earliest_confirmed_stage"] = summary[
            "pair_comparison"
        ]["earliest_exported_divergence"]
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "summary.json", summary)
    (output_dir / "report.txt").write_text(make_report(summary), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path)
    source.add_argument("--result-dir", type=Path)
    parser.add_argument("--reference-result-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    result_dir, manifest = resolve_manifest(args.manifest, args.result_dir)
    output_dir = args.output_dir or result_dir / "analysis" / "rx_pipeline"
    summary = analyze(
        manifest,
        result_dir,
        output_dir.resolve(),
        args.reference_result_dir,
        args.overwrite,
    )
    print(json.dumps({
        "hardware_accessed": summary["hardware_accessed"],
        "output_dir": str(output_dir.resolve()),
        "packet_count": len(summary["packets"]),
        "stage_count": len(summary["stages"]),
        "pair_comparison": summary.get("pair_comparison"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
