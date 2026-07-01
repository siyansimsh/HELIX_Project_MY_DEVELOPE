#!/usr/bin/env python3
"""Post-processing utilities for HELIX experiment-runner outputs.

The script keeps parsing explicit and conservative: C++ captures are raw uint8
byte streams, and this tool only reinterprets them as int16/uint16 when a plot
or metric requests that view.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_path(path_value: str | os.PathLike[str], manifest_path: Path | None = None) -> Path:
    path = Path(path_value)
    if path.is_absolute() or path.exists():
        return path
    if manifest_path is not None:
        candidate = manifest_path.parent / path
        if candidate.exists():
            return candidate
        candidate = manifest_path.parent.parent / path
        if candidate.exists():
            return candidate
    return path


def require_numpy():
    try:
        import numpy as np  # type: ignore
    except ImportError as exc:
        raise SystemExit("This command requires numpy. Install numpy to generate plots or DSP metrics.") from exc
    return np


def require_matplotlib():
    try:
        if "MPLCONFIGDIR" not in os.environ:
            mpl_cache = Path(os.environ.get("TMPDIR", "/tmp")) / "helix_matplotlib"
            mpl_cache.mkdir(parents=True, exist_ok=True)
            os.environ["MPLCONFIGDIR"] = str(mpl_cache)
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # type: ignore
    except ImportError as exc:
        raise SystemExit("This command requires matplotlib. Install matplotlib to generate plots.") from exc
    return plt


def split_from_manifest(manifest: dict[str, Any]) -> str:
    return str(manifest.get("phy", {}).get("rx_split", "UNKNOWN"))


def packet_files_from_manifest(manifest: dict[str, Any], manifest_path: Path) -> list[Path]:
    files = manifest.get("files", {}).get("packets", [])
    return [resolve_path(item, manifest_path) for item in files]


def channel_estimation_files_from_manifest(manifest: dict[str, Any], manifest_path: Path) -> list[Path]:
    files = manifest.get("files", {}).get("channel_estimation", [])
    return [resolve_path(item, manifest_path) for item in files]


def infer_complex_view(split: str) -> str:
    split = split.upper()
    if split in {"SPLIT7_3", "SPLIT7_2"}:
        return "int16_quad_validflag"
    if split in {"SPLIT7_2X", "SPLIT8", "FFT_ACCEL"}:
        return "int16_quad"
    if split == "SPLIT6":
        return "uint16_bits_or_ldpc_payload"
    return "int16_quad"


def load_complex_samples(path: Path, split: str, view: str | None = None):
    np = require_numpy()
    selected_view = view or infer_complex_view(split)

    if selected_view == "uint8":
        data = np.fromfile(path, dtype=np.uint8).astype(np.float32)
        return data.astype(np.complex64)

    if selected_view == "uint16":
        data = np.fromfile(path, dtype="<u2").astype(np.float32)
        return data.astype(np.complex64)

    raw = np.fromfile(path, dtype="<i2")
    usable = (raw.size // 4) * 4
    if usable == 0:
        return np.array([], dtype=np.complex64)
    groups = raw[:usable].reshape((-1, 4))
    i_samples = groups[:, 0:2].reshape(-1).astype(np.float32)
    q_samples = groups[:, 2:4].reshape(-1).astype(np.float32)

    if selected_view == "int16_quad_validflag":
        valid = (q_samples.astype(np.int16) % 2) == 1
        i_samples = i_samples[valid]
        q_samples = q_samples[valid]

    return i_samples + 1j * q_samples


def print_summary(args: argparse.Namespace) -> None:
    manifest = load_json(args.manifest) if args.manifest else {}
    manifest_path = args.manifest if args.manifest else None

    if args.rx_dir:
        packet_files = sorted(Path(args.rx_dir).glob("Packet_*.bin"))
        split = args.split or "UNKNOWN"
    else:
        packet_files = packet_files_from_manifest(manifest, manifest_path)
        split = split_from_manifest(manifest)

    ce_files = channel_estimation_files_from_manifest(manifest, manifest_path) if manifest else []
    print("HELIX post-processing summary")
    if args.manifest:
        print(f"manifest: {args.manifest}")
        print(f"experiment: {manifest.get('experiment_name', 'UNKNOWN')}")
        print(f"mode: {manifest.get('mode', 'UNKNOWN')}")
    print(f"rx_split: {split}")
    print(f"packet_count: {len(packet_files)}")

    total_bytes = 0
    for path in packet_files:
        size = path.stat().st_size if path.exists() else 0
        total_bytes += size
        print(f"  packet: {path} ({size} bytes)")

    print(f"packet_total_bytes: {total_bytes}")
    print(f"complex_view_hint: {infer_complex_view(split)}")

    if ce_files:
        print(f"channel_estimation_file_count: {len(ce_files)}")
        for path in ce_files[:10]:
            size = path.stat().st_size if path.exists() else 0
            print(f"  ce: {path} ({size} bytes)")
        if len(ce_files) > 10:
            print(f"  ... {len(ce_files) - 10} more CE files")


def save_waveform_plot(samples, out_dir: Path) -> None:
    plt = require_matplotlib()
    count = min(samples.size, 4096)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(samples.real[:count], label="I")
    ax.plot(samples.imag[:count], label="Q")
    ax.set_title("Waveform")
    ax.set_xlabel("Sample")
    ax.set_ylabel("Amplitude")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "waveform.png", dpi=150)
    plt.close(fig)


def save_spectrum_plot(samples, out_dir: Path) -> None:
    np = require_numpy()
    plt = require_matplotlib()
    if samples.size == 0:
        return
    nfft = min(8192, 1 << int(math.floor(math.log2(samples.size))))
    spectrum = np.fft.fftshift(np.fft.fft(samples[:nfft], n=nfft))
    mag = 20 * np.log10(np.maximum(np.abs(spectrum), 1e-12))
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(np.linspace(-0.5, 0.5, nfft, endpoint=False), mag)
    ax.set_title("Spectrum")
    ax.set_xlabel("Normalized frequency")
    ax.set_ylabel("Magnitude (dB)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "spectrum.png", dpi=150)
    plt.close(fig)


def save_constellation_plot(samples, out_dir: Path) -> None:
    plt = require_matplotlib()
    if samples.size == 0:
        return
    step = max(1, samples.size // 20000)
    view = samples[::step]
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(view.real, view.imag, s=2, alpha=0.4)
    ax.set_title("Constellation")
    ax.set_xlabel("I")
    ax.set_ylabel("Q")
    ax.grid(True, alpha=0.3)
    ax.axis("equal")
    fig.tight_layout()
    fig.savefig(out_dir / "constellation.png", dpi=150)
    plt.close(fig)


def save_cir_plot(samples, out_dir: Path) -> None:
    np = require_numpy()
    plt = require_matplotlib()
    if samples.size == 0:
        return
    n = min(samples.size, 4096)
    cir = np.fft.ifft(samples[:n])
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(20 * np.log10(np.maximum(np.abs(cir), 1e-12)))
    ax.set_title("CIR Magnitude")
    ax.set_xlabel("Delay bin")
    ax.set_ylabel("Magnitude (dB)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "cir.png", dpi=150)
    plt.close(fig)


def save_range_doppler(packet_paths: Iterable[Path], split: str, out_dir: Path, view: str | None) -> None:
    np = require_numpy()
    plt = require_matplotlib()
    rows = []
    min_len = None
    for path in packet_paths:
        samples = load_complex_samples(path, split, view)
        if samples.size == 0:
            continue
        min_len = samples.size if min_len is None else min(min_len, samples.size)
        rows.append(samples)
    if not rows or min_len is None or len(rows) < 2:
        return
    matrix = np.vstack([row[:min_len] for row in rows])
    rd = np.fft.fftshift(np.fft.fft2(matrix), axes=(0, 1))
    mag = 20 * np.log10(np.maximum(np.abs(rd), 1e-12))
    fig, ax = plt.subplots(figsize=(8, 5))
    image = ax.imshow(mag, aspect="auto", origin="lower", cmap="viridis")
    ax.set_title("Range-Doppler Map")
    ax.set_xlabel("Range bin")
    ax.set_ylabel("Doppler bin")
    fig.colorbar(image, ax=ax, label="Magnitude (dB)")
    fig.tight_layout()
    fig.savefig(out_dir / "range_doppler.png", dpi=150)
    plt.close(fig)


def save_micro_doppler(samples, out_dir: Path, window: int, hop: int) -> None:
    np = require_numpy()
    plt = require_matplotlib()
    if samples.size < window:
        return
    frames = []
    taper = np.hanning(window)
    for start in range(0, samples.size - window + 1, hop):
        frame = samples[start:start + window] * taper
        frames.append(np.fft.fftshift(np.fft.fft(frame)))
    if not frames:
        return
    stft = np.vstack(frames).T
    mag = 20 * np.log10(np.maximum(np.abs(stft), 1e-12))
    fig, ax = plt.subplots(figsize=(9, 5))
    image = ax.imshow(mag, aspect="auto", origin="lower", cmap="magma")
    ax.set_title("Micro-Doppler STFT")
    ax.set_xlabel("Time frame")
    ax.set_ylabel("Doppler bin")
    fig.colorbar(image, ax=ax, label="Magnitude (dB)")
    fig.tight_layout()
    fig.savefig(out_dir / "micro_doppler_stft.png", dpi=150)
    plt.close(fig)


def run_plots(args: argparse.Namespace) -> None:
    manifest = load_json(args.manifest) if args.manifest else {}
    manifest_path = args.manifest if args.manifest else None
    split = args.split or (split_from_manifest(manifest) if manifest else "UNKNOWN")
    if split == "UNKNOWN":
        raise SystemExit("Provide --split when plotting without a manifest.")

    packet_paths = packet_files_from_manifest(manifest, manifest_path) if manifest and manifest_path else []
    if args.packet:
        packet_path = resolve_path(args.packet, manifest_path)
        if not packet_paths:
            packet_paths = [packet_path]
    elif packet_paths:
        packet_path = packet_paths[0]
    else:
        raise SystemExit("No packet files found. Provide --manifest or --packet.")

    out_dir = args.out_dir or ((manifest_path.parent / "plots") if manifest_path else Path("results") / "post_processing_plots")
    out_dir.mkdir(parents=True, exist_ok=True)
    samples = load_complex_samples(packet_path, split, args.view)

    if args.kind in {"all", "waveform"}:
        save_waveform_plot(samples, out_dir)
    if args.kind in {"all", "spectrum"}:
        save_spectrum_plot(samples, out_dir)
    if args.kind in {"all", "constellation"}:
        save_constellation_plot(samples, out_dir)
    if args.kind in {"all", "cir"}:
        save_cir_plot(samples, out_dir)
    if args.kind in {"all", "range-doppler"}:
        save_range_doppler(packet_paths, split, out_dir, args.view)
    if args.kind in {"all", "micro-doppler"}:
        concat = samples
        if len(packet_paths) > 1:
            np = require_numpy()
            concat = np.concatenate([load_complex_samples(path, split, args.view) for path in packet_paths])
        save_micro_doppler(concat, out_dir, args.stft_window, args.stft_hop)

    print(f"wrote plots to {out_dir}")


def run_ber(args: argparse.Namespace) -> None:
    rx = Path(args.rx).read_bytes()
    ref = Path(args.ref).read_bytes()
    n = min(len(rx), len(ref))
    if n == 0:
        raise SystemExit("RX/reference files have no comparable bytes.")
    rx_bits = bytes_to_bits(rx[:n])
    ref_bits = bytes_to_bits(ref[:n])
    bit_errors = sum(a != b for a, b in zip(rx_bits, ref_bits))
    total_bits = len(rx_bits)
    ber = bit_errors / total_bits
    metrics = {
        "rx": args.rx,
        "ref": args.ref,
        "compared_bytes": n,
        "bit_errors": bit_errors,
        "total_bits": total_bits,
        "ber": ber,
        "note": "Generic bitwise BER over raw bytes; use MATLAB decoder for NR transport-block BER.",
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


def bytes_to_bits(data: bytes) -> list[int]:
    bits: list[int] = []
    for value in data:
        for bit in range(8):
            bits.append((value >> bit) & 1)
    return bits


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="HELIX experiment post-processing")
    sub = parser.add_subparsers(dest="command", required=True)

    summary = sub.add_parser("summary", help="Inspect manifest or legacy RX directory")
    summary.add_argument("--manifest", type=Path)
    summary.add_argument("--rx-dir", type=Path)
    summary.add_argument("--split", default=None)
    summary.set_defaults(func=print_summary)

    plots = sub.add_parser("plots", help="Generate waveform/spectrum/constellation/CIR/RD/STFT plots")
    plots.add_argument("--manifest", type=Path)
    plots.add_argument("--packet", type=Path)
    plots.add_argument("--split", default=None)
    plots.add_argument("--view", choices=["uint8", "uint16", "int16_quad", "int16_quad_validflag"], default=None)
    plots.add_argument("--kind", choices=["all", "waveform", "spectrum", "constellation", "cir", "range-doppler", "micro-doppler"], default="all")
    plots.add_argument("--out-dir", type=Path)
    plots.add_argument("--stft-window", type=int, default=256)
    plots.add_argument("--stft-hop", type=int, default=64)
    plots.set_defaults(func=run_plots)

    ber = sub.add_parser("ber", help="Generic bitwise BER over two raw files")
    ber.add_argument("--rx", required=True)
    ber.add_argument("--ref", required=True)
    ber.add_argument("--out")
    ber.set_defaults(func=run_ber)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "summary" and not args.manifest and not args.rx_dir:
        parser.error("summary requires --manifest or --rx-dir")
    if args.command == "plots" and not args.manifest and not args.packet:
        parser.error("plots requires --manifest or --packet")
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
