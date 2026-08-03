#!/usr/bin/env python3
"""Compare nominal and +3 dB RX8 conducted captures without rewriting them."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path


EXPECTED_PACKETS = 5
EXPECTED_BYTES = 123_792
EXPECTED_GAIN_DB = 3.0
LINEAR_RESPONSE_MIN_DB = 2.0
LINEAR_RESPONSE_MAX_DB = 4.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_capture(result_dir: Path) -> dict:
    manifest_path = result_dir / "manifest.json"
    analysis_path = result_dir / "analysis/rx8_visibility/summary.json"
    if not manifest_path.is_file() or not analysis_path.is_file():
        raise ValueError(f"missing manifest or RX8 summary below {result_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    rf = manifest.get("rf", {})
    phy = manifest.get("phy", {})
    capture = manifest.get("capture", {})
    if rf.get("environment") != "conducted" or rf.get("attenuation_db") != 20:
        raise ValueError(f"{result_dir}: expected conducted 20 dB capture")
    expected_phy = {
        "rx_split": "SPLIT8",
        "tx_split": "SPLIT7_2x",
        "modulation": "QPSK",
        "code_rate": "490/1024",
        "n_re": 145,
        "bandwidth_mode": "BW_MODE_HIGH",
    }
    for key, expected in expected_phy.items():
        if phy.get(key) != expected:
            raise ValueError(f"{result_dir}: phy.{key} expected {expected!r}")
    if capture.get("expected_rx_bytes_per_packet") != EXPECTED_BYTES:
        raise ValueError(f"{result_dir}: wrong RX8 byte contract")
    packets = analysis.get("packets", [])
    powers = [float(packet["mean_power_full_scale"]) for packet in packets]
    if not powers:
        aggregate_power = None
        aggregate_rms = None
        aggregate_dbfs = None
    else:
        aggregate_power = sum(powers) / len(powers)
        aggregate_rms = math.sqrt(aggregate_power)
        aggregate_dbfs = 10.0 * math.log10(aggregate_power)
    provenance = manifest.get("control", {}).get("provenance", {})
    return {
        "result_dir": str(result_dir.resolve()),
        "manifest_sha256": sha256(manifest_path),
        "experiment_name": manifest.get("experiment_name"),
        "boot_session_id": manifest.get("control", {}).get("boot_session_id"),
        "tx_data_root": manifest.get("waveforms", {}).get("tx_data_root"),
        "ssb_sha256": provenance.get("actual_ssb_sha256"),
        "tx_sha256": provenance.get("actual_tx_sha256"),
        "catalog_sha256": provenance.get("waveform_catalog_sha256"),
        "requested_packets": int(capture.get("requested_packets", 0)),
        "received_packets": int(capture.get("received_packets", 0)),
        "transmitted_waveforms": int(capture.get("transmitted_waveforms", 0)),
        "analysis_classification": analysis.get("conclusion", {}).get("classification"),
        "aggregate_rms_full_scale": aggregate_rms,
        "aggregate_mean_power_full_scale": aggregate_power,
        "aggregate_mean_power_dbfs": aggregate_dbfs,
        "peak_magnitude_full_scale": max(
            (float(packet["peak_magnitude_full_scale"]) for packet in packets),
            default=None,
        ),
        "saturation_int16_count": sum(
            int(packet["saturation_int16_count"]) for packet in packets
        ),
        "near_full_scale_int16_count": sum(
            int(packet["near_full_scale_int16_count"]) for packet in packets
        ),
        "packets": packets,
    }


def report(summary: dict) -> str:
    nominal = summary["nominal_0db"]
    boosted = summary["boosted_plus3db"]
    comparison = summary["comparison"]
    def metric(value: float | None, digits: int = 6) -> str:
        return "—" if value is None else f"{value:.{digits}f}"
    lines = [
        "# G10 5.25 GHz conducted +3 dB linearity/headroom control",
        "",
        f"- Classification: `{comparison['classification']}`",
        f"- Nominal result: `{nominal['result_dir']}`",
        f"- +3 dB result: `{boosted['result_dir']}`",
        "",
        "| Cell | RX8 | Aggregate RMS FS | Mean power dBFS | Peak FS | Saturation | Near full scale |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| nominal 0 dB | {nominal['received_packets']}/{nominal['requested_packets']} | "
        f"{metric(nominal['aggregate_rms_full_scale'])} | {metric(nominal['aggregate_mean_power_dbfs'], 3)} | "
        f"{metric(nominal['peak_magnitude_full_scale'])} | {nominal['saturation_int16_count']} | "
        f"{nominal['near_full_scale_int16_count']} |",
        f"| boosted +3 dB | {boosted['received_packets']}/{boosted['requested_packets']} | "
        f"{metric(boosted['aggregate_rms_full_scale'])} | {metric(boosted['aggregate_mean_power_dbfs'], 3)} | "
        f"{metric(boosted['peak_magnitude_full_scale'])} | {boosted['saturation_int16_count']} | "
        f"{boosted['near_full_scale_int16_count']} |",
        "",
        f"Observed saved-RX8 power delta: **{metric(comparison['observed_power_delta_db'], 3)} dB**.",
        "",
        "## Interpretation boundary",
        "",
        "The +3 dB artifacts scale both SSB and TX7.2x grid. RX8 is PSS-gated and the current receiver configuration",
        "enables the PL AGC (`RX AGC = 0x80000320`). Therefore an exact +3 dB change in saved RX8 amplitude is",
        "not guaranteed even when the DAC/RF chain is linear. This control can prove artifact selection, PSS visibility,",
        "and post-export clipping/headroom; it is not a calibrated RF output-power measurement. A spectrum analyzer or",
        "power meter remains the decisive instrument for absolute radiated/conducted RF power.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nominal_result", type=Path)
    parser.add_argument("boosted_result", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    nominal_dir = args.nominal_result.resolve()
    boosted_dir = args.boosted_result.resolve()
    output = (args.output_dir or boosted_dir / "analysis/rx8_linearity_pair").resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"refusing to overwrite pair analysis: {output}")
    output.mkdir(parents=True, exist_ok=True)

    nominal = load_capture(nominal_dir)
    boosted = load_capture(boosted_dir)
    if nominal["boot_session_id"] != boosted["boot_session_id"]:
        raise ValueError("paired captures do not share one boot_session_id")
    nominal_power = nominal["aggregate_mean_power_full_scale"]
    boosted_power = boosted["aggregate_mean_power_full_scale"]
    delta_db = (
        10.0 * math.log10(boosted_power / nominal_power)
        if nominal_power and boosted_power else None
    )
    complete = all(
        cell["requested_packets"] == EXPECTED_PACKETS
        and cell["received_packets"] == EXPECTED_PACKETS
        and cell["transmitted_waveforms"] == EXPECTED_PACKETS + 1
        for cell in (nominal, boosted)
    )
    no_clipping = all(
        cell["saturation_int16_count"] == 0
        and cell["near_full_scale_int16_count"] == 0
        for cell in (nominal, boosted)
    )
    within_linear_window = (
        delta_db is not None
        and LINEAR_RESPONSE_MIN_DB <= delta_db <= LINEAR_RESPONSE_MAX_DB
    )
    if not complete:
        classification = "INCOMPLETE_PSS_GATED_RX8_PAIR"
    elif not no_clipping:
        classification = "POST_EXPORT_HEADROOM_FAIL"
    elif within_linear_window:
        classification = "PASS_RX8_POWER_RESPONSE_PLUS3DB_NO_CLIPPING"
    else:
        classification = "PASS_HEADROOM_RX8_GAIN_RESPONSE_AGC_CONFOUNDED"
    summary = {
        "schema_version": 1,
        "analyzer": "scripts/analyze_rx8_linearity_pair.py",
        "analyzer_sha256": sha256(Path(__file__).resolve()),
        "nominal_0db": nominal,
        "boosted_plus3db": boosted,
        "comparison": {
            "expected_artifact_gain_db": EXPECTED_GAIN_DB,
            "observed_power_delta_db": delta_db,
            "linear_response_window_db": [LINEAR_RESPONSE_MIN_DB, LINEAR_RESPONSE_MAX_DB],
            "both_cells_complete": complete,
            "no_saved_rx8_clipping": no_clipping,
            "within_linear_response_window": within_linear_window,
            "agc_enabled_confounder": True,
            "classification": classification,
        },
    }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            "cell", "result_dir", "received_packets", "aggregate_rms_full_scale",
            "aggregate_mean_power_dbfs", "peak_magnitude_full_scale",
            "saturation_int16_count", "near_full_scale_int16_count", "ssb_sha256", "tx_sha256",
        ])
        writer.writeheader()
        for cell_name, cell in (("nominal_0db", nominal), ("boosted_plus3db", boosted)):
            writer.writerow({"cell": cell_name, **{key: cell.get(key) for key in writer.fieldnames if key != "cell"}})
    (output / "report.md").write_text(report(summary), encoding="utf-8")
    print(f"G10 paired RX8 analysis: {classification}")
    print(f"Wrote {output / 'summary.json'}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"G10 pair analysis error: {error}", file=sys.stderr)
        raise SystemExit(2)
