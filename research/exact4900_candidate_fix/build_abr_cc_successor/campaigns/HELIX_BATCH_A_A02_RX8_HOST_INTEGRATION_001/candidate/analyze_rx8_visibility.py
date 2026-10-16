#!/usr/bin/env python3
"""Non-destructive RX8 time-domain visibility/energy analysis.

RX8 is a slot-aligned time-domain export, but it is gated in the current PL
by the PSS-energy acquisition event.  A received RX8 packet therefore proves
that the RF/ADC/PSS path reached the RX8 export point.  Conversely, an empty
RX8 capture only proves that no such gated export reached the host; it cannot
by itself prove that the analogue ADC input contained zero RF energy.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

EXPECTED_BYTES = 123_776
INT16_FULL_SCALE = 32768.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def relative(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path.resolve())


def load_manifest(result_dir: Path) -> tuple[dict, Path]:
    manifest_path = result_dir / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    phy = manifest.get("phy", {})
    capture = manifest.get("capture", {})
    if phy.get("rx_split") != "SPLIT8":
        raise ValueError("RX8 visibility analysis requires manifest phy.rx_split=SPLIT8")
    for name in ("expected_rx_bytes_per_packet", "rx_bytes_per_packet"):
        observed = capture.get(name)
        if observed != EXPECTED_BYTES:
            raise ValueError(f"manifest capture.{name} must equal {EXPECTED_BYTES}, got {observed!r}")
    return manifest, manifest_path


def packet_index(path: Path) -> int:
    stem = path.stem
    if not stem.startswith("Packet_"):
        raise ValueError(f"unexpected packet filename: {path.name}")
    return int(stem.removeprefix("Packet_"))


def unpack_iq(path: Path) -> np.ndarray:
    actual_bytes = path.stat().st_size
    if actual_bytes != EXPECTED_BYTES:
        raise ValueError(f"{path.name}: expected {EXPECTED_BYTES} bytes, got {actual_bytes}")
    words = np.fromfile(path, dtype="<i2")
    if words.size * 2 != EXPECTED_BYTES:
        raise ValueError(f"{path.name}: expected {EXPECTED_BYTES} bytes, got {words.size * 2}")
    if words.size % 4:
        raise ValueError(f"{path.name}: int16 word count is not divisible by four")
    lanes = words.reshape(-1, 4)
    # FPGA beat order: I0, I1, Q0, Q1.  The order matches split8_decoding.m.
    in_phase = lanes[:, :2].reshape(-1).astype(np.float64)
    quadrature = lanes[:, 2:].reshape(-1).astype(np.float64)
    return (in_phase + 1j * quadrature) / INT16_FULL_SCALE


def dbfs(power: float) -> float | None:
    if not math.isfinite(power) or power <= 0:
        return None
    return 10.0 * math.log10(power)


def packet_metrics(path: Path, result_dir: Path) -> tuple[dict, np.ndarray]:
    samples = unpack_iq(path)
    raw_words = np.fromfile(path, dtype="<i2")
    magnitude = np.abs(samples)
    power = np.abs(samples) ** 2
    fft_length = min(16384, samples.size)
    fft_input = samples[:fft_length] * np.hanning(fft_length)
    fft_power = np.abs(np.fft.fftshift(np.fft.fft(fft_input))) ** 2
    peak_bin = int(np.argmax(fft_power))
    peak_frequency_normalized = (peak_bin - fft_length / 2) / fft_length
    metrics = {
        "packet_index": packet_index(path),
        "file": relative(path, result_dir),
        "raw_sha256": sha256(path),
        "bytes": int(path.stat().st_size),
        "int16_words": int(raw_words.size),
        "complex_samples": int(samples.size),
        "zero_complex_sample_ratio": float(np.mean((samples.real == 0) & (samples.imag == 0))),
        "rms_full_scale": float(math.sqrt(float(np.mean(power)))),
        "mean_power_full_scale": float(np.mean(power)),
        "mean_power_dbfs": dbfs(float(np.mean(power))),
        "peak_magnitude_full_scale": float(np.max(magnitude)),
        "max_abs_i_int16": int(np.max(np.abs(raw_words.reshape(-1, 4)[:, :2]))),
        "max_abs_q_int16": int(np.max(np.abs(raw_words.reshape(-1, 4)[:, 2:]))),
        "saturation_int16_count": int(np.count_nonzero((raw_words == -32768) | (raw_words == 32767))),
        "near_full_scale_int16_count": int(np.count_nonzero(np.abs(raw_words) >= 32440)),
        "fft_length": int(fft_length),
        "dominant_frequency_cycles_per_sample": float(peak_frequency_normalized),
    }
    return metrics, samples


def plot_packet(samples: np.ndarray, metrics: dict, output: Path) -> None:
    fft_length = min(16384, samples.size)
    spectrum = np.fft.fftshift(np.fft.fft(samples[:fft_length] * np.hanning(fft_length)))
    spectrum_db = 20 * np.log10(np.maximum(np.abs(spectrum), 1e-12))
    frequency = np.fft.fftshift(np.fft.fftfreq(fft_length, d=1.0))
    preview = min(4096, samples.size)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    axes[0, 0].plot(np.arange(preview), samples.real[:preview], label="I", linewidth=0.7)
    axes[0, 0].plot(np.arange(preview), samples.imag[:preview], label="Q", linewidth=0.7)
    axes[0, 0].set(title="RX8 time-domain preview", xlabel="sample", ylabel="full-scale")
    axes[0, 0].legend(loc="upper right")
    axes[0, 1].plot(frequency, spectrum_db, linewidth=0.7)
    axes[0, 1].set(title="Windowed raw spectrum", xlabel="cycles/sample", ylabel="relative dB")
    axes[1, 0].hist(np.abs(samples), bins=100)
    axes[1, 0].set(title="Magnitude distribution", xlabel="full-scale magnitude", ylabel="count")
    axes[1, 1].plot(samples.real[:preview], samples.imag[:preview], ".", markersize=1, alpha=0.35)
    axes[1, 1].set(title="Raw RX8 I/Q (not equalized)", xlabel="I", ylabel="Q", aspect="equal")
    fig.suptitle(
        f"RX8 Packet {metrics['packet_index']} | RMS {metrics['rms_full_scale']:.5f} FS | "
        f"power {metrics['mean_power_dbfs'] if metrics['mean_power_dbfs'] is not None else '-inf'} dBFS",
        fontsize=12,
    )
    fig.savefig(output, dpi=150)
    plt.close(fig)


def write_report(summary: dict, output: Path) -> None:
    visibility = summary["conclusion"]
    lines = [
        "# RX8 raw-RX / energy visibility diagnostic",
        "",
        f"- Result: `{visibility['classification']}`",
        f"- RX8 complete packets: {summary['capture']['received_packets']}/{summary['capture']['requested_packets']}",
        f"- Exact RX8 payload contract: {EXPECTED_BYTES} bytes = 15,474 64-bit beats = 30,948 complex int16 samples.",
        "",
        "## Interpretation boundary",
        "",
        "RX8 in this image is a **PSS/SSB-gated, slot-aligned time-domain export**, not a free-running ADC sample stream.",
        "A saved RX8 packet proves that the live RF/ADC/PSS path reached the RX8 export point. No saved RX8 packet",
        "localizes the failure before that export point, but does **not** prove that analogue ADC input energy was exactly zero.",
        "No host-only option can bypass this PL gate; an unconditional ADC capture requires a separately authorized PL/firmware capture-path change.",
        "",
        "## Packet energy",
        "",
        "| Packet | RMS (FS) | Mean power (dBFS) | Peak (FS) | Saturated int16 words | Raw SHA-256 |",
        "|---:|---:|---:|---:|---:|---|",
    ]
    for item in summary["packets"]:
        lines.append(
            f"| {item['packet_index']} | {item['rms_full_scale']:.6f} | "
            f"{item['mean_power_dbfs'] if item['mean_power_dbfs'] is not None else '-inf'} | "
            f"{item['peak_magnitude_full_scale']:.6f} | {item['saturation_int16_count']} | {item['raw_sha256']} |"
        )
    if not summary["packets"]:
        lines.append("| — | — | — | — | — | — |")
    lines.extend([
        "",
        "`mean_power_dbfs` is derived from the saved int16 RX8 samples. It is a digital full-scale statistic, not calibrated ADC dBm or RF received power.",
        "",
    ])
    output.write_text("\n".join(lines), encoding="utf-8")


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--overwrite", action="store_true", help="allow overwriting only this analyzer's output directory")
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    result_dir = args.result_dir.resolve()
    manifest, manifest_path = load_manifest(result_dir)
    output_dir = (args.output_dir or result_dir / "analysis" / "rx8_visibility").resolve()
    if output_dir.exists() and any(output_dir.iterdir()) and not args.overwrite:
        raise ValueError(f"refusing to overwrite existing analysis output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_dir = result_dir / "raw"
    packet_paths = sorted(raw_dir.glob("Packet_*.bin"), key=packet_index) if raw_dir.is_dir() else []
    metrics: list[dict] = []
    for path in packet_paths:
        item, samples = packet_metrics(path, result_dir)
        plot_packet(samples, item, output_dir / f"Packet_{item['packet_index']}_raw_visibility.png")
        metrics.append(item)

    capture = manifest.get("capture", {})
    received = int(capture.get("received_packets", 0))
    requested = int(capture.get("requested_packets", 0))
    if metrics:
        classification = "RX8_SLOT_VISIBLE_PSS_GATED_EXPORT"
        conclusion = "At least one PSS-gated RX8 time-domain slot reached the host; inspect its raw digital energy statistics and plots."
    else:
        classification = "NO_RX8_SLOT_EXPORT_PSS_GATED"
        conclusion = "No complete RX8 slot reached the host. This is before RX8 export and is inconclusive about absolute analogue ADC input energy."
    summary = {
        "schema_version": 1,
        "analyzer": "scripts/analyze_rx8_visibility.py",
        "analyzer_sha256": sha256(Path(__file__).resolve()),
        "result_dir": str(result_dir),
        "manifest": relative(manifest_path, result_dir),
        "configuration": {
            "rf_profile": manifest.get("rf", {}).get("profile"),
            "center_frequency_mhz": manifest.get("rf", {}).get("center_frequency_mhz"),
            "environment": manifest.get("rf", {}).get("environment"),
            "rx_split": manifest.get("phy", {}).get("rx_split"),
            "tx_split": manifest.get("phy", {}).get("tx_split"),
            "modulation": manifest.get("phy", {}).get("modulation"),
            "code_rate": manifest.get("phy", {}).get("code_rate"),
            "n_re": manifest.get("phy", {}).get("n_re"),
        },
        "capture": {
            "manifest_status": capture.get("status"),
            "requested_packets": requested,
            "received_packets": received,
            "raw_packet_files": len(metrics),
            "expected_rx_bytes_per_packet": EXPECTED_BYTES,
            "transport_observation": "Per-packet UDP details remain immutable under result_dir/transport.",
        },
        "rx8_export_contract": {
            "type": "PSS/SSB-gated slot-aligned time-domain export",
            "not_free_running_adc_capture": True,
            "packing": "I0 I1 Q0 Q1 per 64-bit beat, signed int16",
            "complex_samples_per_packet": EXPECTED_BYTES // 4,
            "energy_unit": "digital full scale; not calibrated RF dBm",
        },
        "conclusion": {
            "classification": classification,
            "statement": conclusion,
            "what_a_packet_proves": "RF/ADC/PSS path crossed the PSS-gated RX8 export point.",
            "what_no_packet_does_not_prove": "That analogue ADC input energy was exactly zero.",
            "needed_for_unconditional_adc_energy": "A separate PL/firmware free-running ADC capture path; not modified by this diagnostic.",
        },
        "packets": metrics,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output_dir / "packets.csv").open("w", newline="", encoding="utf-8") as destination:
        fields = list(metrics[0]) if metrics else ["packet_index", "file", "raw_sha256", "bytes"]
        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()
        writer.writerows(metrics)
    write_report(summary, output_dir / "report.md")
    print(f"RX8 visibility analysis: {classification}")
    print(f"Wrote {output_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"RX8 visibility analysis error: {error}", file=sys.stderr)
        raise SystemExit(2)
