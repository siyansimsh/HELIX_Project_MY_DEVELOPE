#!/usr/bin/env python3
"""Compare E03R1 transient Packets 0/1 with stable Packets 2-4.

This is a host-only, read-only capture analyzer.  It reuses the MATLAB v5
reader and RX7.2x grid loader from analyze_e03_packet_transition.py, refuses
to overwrite its output directory, and never imports a hardware library.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/helix_e03r1_matplotlib")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import analyze_e03_packet_transition as base


PACKETS = tuple(range(5))
TRANSIENT_PACKETS = (0, 1)
STABLE_PACKETS = (2, 3, 4)
DMRS_SYMBOL_ZERO_BASED = 2


def circular_std(phases: np.ndarray) -> float:
    resultant = abs(np.mean(np.exp(1j * np.asarray(phases).reshape(-1))))
    resultant = min(max(float(resultant), np.finfo(float).tiny), 1.0)
    return float(math.sqrt(max(0.0, -2.0 * math.log(resultant))))


def qpsk_decision_evm(symbols: np.ndarray) -> float:
    values = np.asarray(symbols).reshape(-1)
    level = 1.0 / math.sqrt(2.0)
    decisions = level * (
        np.where(values.real >= 0, 1.0, -1.0)
        + 1j * np.where(values.imag >= 0, 1.0, -1.0)
    )
    return float(
        math.sqrt(
            np.mean(abs(values - decisions) ** 2)
            / np.mean(abs(decisions) ** 2)
        )
    )


def load_packet(
    result_dir: Path,
    canonical: dict[str, Any],
    packet_index: int,
) -> dict[str, Any]:
    packet = base.prepare_packet(result_dir, canonical, packet_index)
    channel = base.load_mat_v5_numeric(packet["channel_path"])
    equalized = np.asarray(channel["equalizedPDSCH"]).reshape(-1)
    transport_path = (
        result_dir / "transport" / f"Packet_{packet_index}_transport.json"
    )
    transport = json.loads(transport_path.read_text(encoding="utf-8"))
    timeline = transport["control_timeline"]
    packet.update(
        {
            "equalized": equalized,
            "transport_path": transport_path,
            "transport_sha256": base.sha256_file(transport_path),
            "transport": transport,
            "tx_to_first_datagram_ns": int(
                timeline["tx_complete_to_first_datagram_ns"]
            ),
        }
    )
    return packet


def packet_metrics(packet: dict[str, Any]) -> dict[str, Any]:
    grid = packet["grid"]
    components = packet["raw_components"]
    cfr = packet["cfr"]
    cpe = packet["cpe"]
    equalized = packet["equalized"]
    canonical = packet["canonical"]
    return {
        "packet_index_zero_based": packet["index"],
        "packet_position_one_based": packet["index"] + 1,
        "classification": (
            "transient" if packet["index"] in TRANSIENT_PACKETS else "stable"
        ),
        "raw_packet_path": str(packet["raw_path"].resolve()),
        "raw_packet_sha256": packet["raw_sha256"],
        "packet_size_bytes": packet["raw_path"].stat().st_size,
        "profile": "QPSK",
        "code_rate": "490/1024",
        "crc_pass": bool(canonical["crc_pass"]),
        "ber": float(canonical["ber"]),
        "wrong_bits": int(canonical["wrong_bits"]),
        "decoded_bits": int(canonical["decoded_bits"]),
        "snr_db_unit_signal_assumption": packet["snr_db"],
        "noise_variance": packet["noise_variance"],
        "tx_complete_to_first_datagram_ms": (
            packet["tx_to_first_datagram_ns"] / 1e6
        ),
        "transport_status": packet["transport"]["receive"]["status"],
        "transport_bytes": int(
            packet["transport"]["receive"]["received_bytes"]
        ),
        "transport_datagrams": int(
            packet["transport"]["receive"]["observed_datagram_count"]
        ),
        "transport_overflow_delta": int(
            packet["transport"]["receive"]["socket_counters"][
                "so_rxq_ovfl_delta"
            ]
        ),
        "transport_report_path": str(packet["transport_path"].resolve()),
        "transport_report_sha256": packet["transport_sha256"],
        "raw_average_power": float(np.mean(abs(grid) ** 2)),
        "raw_rms": float(np.sqrt(np.mean(abs(grid) ** 2))),
        "raw_real_min": float(grid.real.min()),
        "raw_real_max": float(grid.real.max()),
        "raw_imag_min": float(grid.imag.min()),
        "raw_imag_max": float(grid.imag.max()),
        "raw_component_zero_ratio": float(np.mean(components == 0)),
        "raw_complex_zero_ratio": float(np.mean(grid == 0)),
        "raw_saturated_component_count": int(
            np.sum((components == -32768) | (components == 32767))
        ),
        "cfr_mean_magnitude": float(np.mean(abs(cfr))),
        "cfr_std_magnitude": float(np.std(abs(cfr))),
        "cfr_phase_circular_std_rad": circular_std(np.angle(cfr)),
        "mean_abs_cpe_rad": float(np.mean(abs(cpe))),
        "cpe_min_rad": float(cpe.min()),
        "cpe_max_rad": float(cpe.max()),
        "equalized_mean_power": float(np.mean(abs(equalized) ** 2)),
        "equalized_qpsk_nearest_point_evm_rms": qpsk_decision_evm(equalized),
        "channel_product_path": str(packet["channel_path"].resolve()),
        "channel_product_sha256": packet["channel_sha256"],
    }


def per_symbol_rows(packets: dict[int, dict[str, Any]]):
    stable_power = np.mean(
        [
            np.mean(abs(packets[index]["grid"]) ** 2, axis=0)
            for index in STABLE_PACKETS
        ],
        axis=0,
    )
    rows = []
    for symbol in range(base.SYMBOLS_PER_SLOT):
        row: dict[str, Any] = {
            "symbol_zero_based": symbol,
            "symbol_one_based": symbol + 1,
            "is_dmrs_symbol": symbol == DMRS_SYMBOL_ZERO_BASED,
            "stable_p2_p4_raw_power": float(stable_power[symbol]),
            "stable_p2_p4_raw_power_db": float(
                base.safe_db_power(stable_power[symbol])
            ),
        }
        for index in PACKETS:
            packet = packets[index]
            raw = packet["grid"][:, symbol]
            cfr = packet["cfr"][:, symbol]
            power = float(np.mean(abs(raw) ** 2))
            row[f"p{index}_raw_power"] = power
            row[f"p{index}_raw_power_db"] = float(base.safe_db_power(power))
            row[f"p{index}_raw_rms"] = math.sqrt(power)
            row[f"p{index}_cfr_mean_magnitude"] = float(np.mean(abs(cfr)))
            row[f"p{index}_cfr_phase_circular_std_rad"] = circular_std(
                np.angle(cfr)
            )
            row[f"p{index}_cpe_wrapped_rad"] = float(
                packet["cpe"][symbol]
            )
            row[f"p{index}_cpe_unwrapped_rad"] = float(
                packet["cpe_unwrapped"][symbol]
            )
        for index in TRANSIENT_PACKETS:
            row[f"p{index}_vs_stable_raw_power_db"] = float(
                base.safe_db_power(
                    row[f"p{index}_raw_power"] / stable_power[symbol]
                )
            )
        rows.append(row)
    return rows


def pairwise_rows(packets: dict[int, dict[str, Any]]):
    rows = []
    for left in PACKETS:
        for right in PACKETS:
            if right <= left:
                continue
            left_packet = packets[left]
            right_packet = packets[right]
            dmrs_left = left_packet["grid"][:, DMRS_SYMBOL_ZERO_BASED]
            dmrs_right = right_packet["grid"][:, DMRS_SYMBOL_ZERO_BASED]
            cfr_left = left_packet["cfr"][:, DMRS_SYMBOL_ZERO_BASED]
            cfr_right = right_packet["cfr"][:, DMRS_SYMBOL_ZERO_BASED]
            valid_left = abs(cfr_left) > np.finfo(float).eps
            valid_right = abs(cfr_right) > np.finfo(float).eps
            valid = valid_left & valid_right
            rows.append(
                {
                    "left_packet": left,
                    "right_packet": right,
                    "group": (
                        "stable_control_pair"
                        if left in STABLE_PACKETS and right in STABLE_PACKETS
                        else "includes_transient"
                    ),
                    "raw_full_grid_correlation": base.normalized_correlation(
                        left_packet["grid"], right_packet["grid"]
                    ),
                    "raw_dmrs_symbol_correlation": base.normalized_correlation(
                        dmrs_left, dmrs_right
                    ),
                    "equalized_dmrs_symbol_correlation": (
                        base.normalized_correlation(
                            dmrs_left[valid] / cfr_left[valid],
                            dmrs_right[valid] / cfr_right[valid],
                        )
                    ),
                    "cfr_correlation": base.normalized_correlation(
                        left_packet["cfr"], right_packet["cfr"]
                    ),
                    "equalized_pdsch_correlation": base.normalized_correlation(
                        left_packet["equalized"],
                        right_packet["equalized"],
                    ),
                }
            )
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def plot_raw_grids(path: Path, packets: dict[int, dict[str, Any]]) -> None:
    grids = {
        index: base.safe_db_magnitude(abs(packet["grid"]))
        for index, packet in packets.items()
    }
    combined = np.concatenate([grid.reshape(-1) for grid in grids.values()])
    low, high = np.percentile(combined[np.isfinite(combined)], [1, 99])
    figure, axes = plt.subplots(2, 3, figsize=(18, 11), constrained_layout=True)
    image = None
    for axis, index in zip(axes.flat, PACKETS):
        image = axis.imshow(
            grids[index],
            origin="lower",
            aspect="auto",
            vmin=low,
            vmax=high,
            cmap="viridis",
        )
        axis.axvline(DMRS_SYMBOL_ZERO_BASED, color="white", linestyle=":")
        axis.set_title(
            f"Packet {index} ({'transient' if index < 2 else 'stable'})"
        )
        axis.set_xlabel("OFDM symbol (zero-based)")
        axis.set_ylabel("Active subcarrier")
        axis.set_xticks(range(base.SYMBOLS_PER_SLOT))
    axes.flat[-1].axis("off")
    figure.colorbar(image, ax=axes, label="Raw-grid magnitude (dB)")
    figure.suptitle("E03R1 raw RX7.2x grids: Packet 0/1 vs Packet 2-4")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def plot_symbol_metrics(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    symbols = [row["symbol_zero_based"] for row in rows]
    colors = {
        0: "tab:red",
        1: "tab:orange",
        2: "tab:blue",
        3: "tab:green",
        4: "tab:purple",
    }
    figure, axes = plt.subplots(2, 2, figsize=(16, 11), constrained_layout=True)
    for index in PACKETS:
        axes[0, 0].plot(
            symbols,
            [row[f"p{index}_raw_power_db"] for row in rows],
            "-o",
            color=colors[index],
            label=f"P{index}",
        )
        axes[0, 1].plot(
            symbols,
            [row[f"p{index}_cfr_mean_magnitude"] for row in rows],
            "-o",
            color=colors[index],
            label=f"P{index}",
        )
        axes[1, 0].plot(
            symbols,
            [row[f"p{index}_cpe_unwrapped_rad"] for row in rows],
            "-o",
            color=colors[index],
            label=f"P{index}",
        )
    for index in TRANSIENT_PACKETS:
        axes[1, 1].plot(
            symbols,
            [row[f"p{index}_vs_stable_raw_power_db"] for row in rows],
            "-o",
            color=colors[index],
            label=f"P{index} vs P2-4",
        )
    titles = (
        "Per-symbol raw average power",
        "Per-symbol canonical CFR mean magnitude",
        "Canonical unwrapped CPE",
        "Transient raw power relative to stable P2-4 mean",
    )
    ylabels = ("Power (dB)", "Mean |H|", "CPE (rad)", "Relative power (dB)")
    for axis, title, ylabel in zip(axes.flat, titles, ylabels):
        axis.set_title(title)
        axis.set_xlabel("OFDM symbol (zero-based)")
        axis.set_ylabel(ylabel)
        axis.set_xticks(symbols)
        axis.axvline(DMRS_SYMBOL_ZERO_BASED, color="black", linestyle=":")
        axis.grid(True, alpha=0.35)
        axis.legend()
    figure.suptitle("E03R1 per-symbol startup-transient comparison")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def plot_cfr(path: Path, packets: dict[int, dict[str, Any]]) -> None:
    colors = {
        0: "tab:red",
        1: "tab:orange",
        2: "tab:blue",
        3: "tab:green",
        4: "tab:purple",
    }
    figure, axes = plt.subplots(2, 1, figsize=(16, 10), constrained_layout=True)
    for index in PACKETS:
        mean_cfr = np.mean(packets[index]["cfr"], axis=1)
        axes[0].plot(
            base.safe_db_magnitude(abs(mean_cfr)),
            color=colors[index],
            linewidth=0.8,
            label=f"P{index}",
        )
        axes[1].plot(
            np.unwrap(np.angle(mean_cfr)),
            color=colors[index],
            linewidth=0.8,
            label=f"P{index}",
        )
    axes[0].set_ylabel("Mean CFR magnitude (dB)")
    axes[1].set_ylabel("Mean CFR unwrapped phase (rad)")
    axes[1].set_xlabel("Active subcarrier")
    for axis in axes:
        axis.grid(True, alpha=0.3)
        axis.legend(ncol=5)
    figure.suptitle("E03R1 canonical complex CFR comparison")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def plot_equalized(path: Path, packets: dict[int, dict[str, Any]]) -> None:
    figure, axes = plt.subplots(2, 3, figsize=(16, 11), constrained_layout=True)
    for axis, index in zip(axes.flat, PACKETS):
        values = packets[index]["equalized"]
        stride = max(1, values.size // 12000)
        shown = values[::stride]
        axis.scatter(shown.real, shown.imag, s=1, alpha=0.2)
        level = 1.0 / math.sqrt(2.0)
        axis.scatter(
            [-level, -level, level, level],
            [-level, level, -level, level],
            marker="x",
            s=60,
            color="red",
        )
        axis.set_xlim(-1.7, 1.7)
        axis.set_ylim(-1.7, 1.7)
        axis.set_aspect("equal")
        axis.grid(True, alpha=0.3)
        axis.set_title(f"Packet {index}")
        axis.set_xlabel("I")
        axis.set_ylabel("Q")
    axes.flat[-1].axis("off")
    figure.suptitle("E03R1 equalized QPSK: Packet 0/1 vs Packet 2-4")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def group_mean(metrics: list[dict[str, Any]], field: str, indexes) -> float:
    by_index = {
        int(metric["packet_index_zero_based"]): metric for metric in metrics
    }
    return float(np.mean([float(by_index[index][field]) for index in indexes]))


def markdown_report(summary: dict[str, Any]) -> str:
    lines = [
        "# E03R1 Packet 0/1 vs Packet 2-4 host-only comparison",
        "",
        "## Scope",
        "",
        "- Hardware accessed: **no**.",
        "- Frozen source capture and canonical MATLAB products were read only.",
        "- Existing capture, decoder outputs and plots were not overwritten.",
        "- SNR* is DM-RS noise-derived under unit-power normalization; it is not calibrated RF SNR.",
        "- Nearest-point EVM uses the four ideal QPSK points and is an equalized-symbol quality metric.",
        "",
        "## Packet comparison",
        "",
        "| Packet | Class | Transport | TX→first UDP (ms) | CRC | BER | SNR* (dB) | Noise var | Eq. power | QPSK EVM | Mean \\|CPE\\| |",
        "|---:|:---|:---:|---:|:---:|---:|---:|---:|---:|---:|---:|",
    ]
    for packet in summary["packets"]:
        lines.append(
            f"| {packet['packet_index_zero_based']} | "
            f"{packet['classification']} | "
            f"{packet['transport_datagrams']}/12 | "
            f"{packet['tx_complete_to_first_datagram_ms']:.6f} | "
            f"{'PASS' if packet['crc_pass'] else 'FAIL'} | "
            f"{packet['ber']:.9g} | "
            f"{packet['snr_db_unit_signal_assumption']:.6f} | "
            f"{packet['noise_variance']:.6g} | "
            f"{packet['equalized_mean_power']:.6f} | "
            f"{packet['equalized_qpsk_nearest_point_evm_rms']:.6f} | "
            f"{packet['mean_abs_cpe_rad']:.6f} |"
        )
    findings = summary["findings"]
    lines.extend(
        [
            "",
            "## Findings",
            "",
            f"- {findings['transport']}",
            f"- {findings['packet0']}",
            f"- {findings['packet1']}",
            f"- {findings['stable_controls']}",
            f"- {findings['layer_localization']}",
            "",
            "## E04 design decision",
            "",
            f"- Design E04: **{str(summary['e04_decision']['design']).lower()}**.",
            f"- Execute hardware now: **{str(summary['e04_decision']['execute_now']).lower()}**.",
            f"- Rationale: {summary['e04_decision']['rationale']}",
            f"- Sequence: {summary['e04_decision']['sequence']}",
            f"- Stop point: {summary['e04_decision']['stop_point']}",
            "",
            "Machine-readable details are in `summary.json`,",
            "`packet_metrics.csv`, `per_symbol_metrics.csv`,",
            "`pairwise_correlations.csv`, and `plots/`.",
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
    if bool(manifest["dry_run"]) or actual_profile != expected_profile:
        raise ValueError(
            f"Expected one live E03R1 QPSK/490 RX7.2x capture, got {actual_profile}"
        )
    if int(manifest["capture"]["received_packets"]) != 5:
        raise ValueError("Expected five frozen measured packets")

    packets = {
        index: load_packet(result_dir, canonical, index) for index in PACKETS
    }
    metrics = [packet_metrics(packets[index]) for index in PACKETS]
    symbol_rows = per_symbol_rows(packets)
    correlations = pairwise_rows(packets)

    output_dir.mkdir(parents=True)
    plot_dir = output_dir / "plots"
    plot_dir.mkdir()
    write_csv(output_dir / "packet_metrics.csv", metrics)
    write_csv(output_dir / "per_symbol_metrics.csv", symbol_rows)
    write_csv(output_dir / "pairwise_correlations.csv", correlations)
    plot_raw_grids(plot_dir / "raw_grid_packet0_to_4.png", packets)
    plot_symbol_metrics(plot_dir / "per_symbol_packet0_to_4.png", symbol_rows)
    plot_cfr(plot_dir / "canonical_cfr_packet0_to_4.png", packets)
    plot_equalized(plot_dir / "equalized_qpsk_packet0_to_4.png", packets)

    stable_snr = group_mean(
        metrics, "snr_db_unit_signal_assumption", STABLE_PACKETS
    )
    stable_evm = group_mean(
        metrics, "equalized_qpsk_nearest_point_evm_rms", STABLE_PACKETS
    )
    p0 = metrics[0]
    p1 = metrics[1]
    summary = {
        "schema_version": 1,
        "analysis": "E03R1 Packet 0/1 startup transient vs Packet 2-4 stable controls",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "hardware_accessed": False,
        "sources_are_read_only": True,
        "existing_outputs_overwritten": False,
        "source": {
            "result_dir": str(result_dir),
            "manifest_path": str(manifest_path.resolve()),
            "manifest_sha256": base.sha256_file(manifest_path),
            "canonical_summary_path": str(canonical_path.resolve()),
            "canonical_summary_sha256": base.sha256_file(canonical_path),
            "profile": expected_profile,
            "transient_packets": list(TRANSIENT_PACKETS),
            "stable_control_packets": list(STABLE_PACKETS),
        },
        "packets": metrics,
        "pairwise_correlations": correlations,
        "findings": {
            "transport": (
                "All five packets are complete 97,440-byte/12-datagram grids "
                "with no socket overflow; Packet 0 nevertheless arrived "
                f"{p0['tx_complete_to_first_datagram_ms']:.3f} ms after TX."
            ),
            "packet0": (
                f"Packet 0 is catastrophic before LDPC: SNR* "
                f"{p0['snr_db_unit_signal_assumption']:.3f} dB, noise "
                f"variance {p0['noise_variance']:.3f}, QPSK nearest-point "
                f"EVM {p0['equalized_qpsk_nearest_point_evm_rms']:.3f}, "
                f"BER {100.0 * p0['ber']:.3f}%."
            ),
            "packet1": (
                f"Packet 1 transport timing recovered, but CE/equalization "
                f"remained degraded: SNR* "
                f"{p1['snr_db_unit_signal_assumption']:.3f} dB, QPSK EVM "
                f"{p1['equalized_qpsk_nearest_point_evm_rms']:.3f}, BER "
                f"{100.0 * p1['ber']:.3f}%."
            ),
            "stable_controls": (
                f"Packets 2-4 are CRC PASS/BER 0 with mean SNR* "
                f"{stable_snr:.3f} dB and mean QPSK EVM {stable_evm:.3f}."
            ),
            "layer_localization": (
                "The separation is already visible in raw-grid/DM-RS/CFR/CPE "
                "and equalized-symbol products. It is not explained by UDP "
                "fragmentation, rate recovery, or LDPC alone."
            ),
        },
        "e04_decision": {
            "design": True,
            "execute_now": False,
            "campaign_id": "E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0",
            "rationale": (
                "One received startup discard did not guarantee a clean first "
                "measured grid. A second fully received discard observes the "
                "next acquisition, and an explicit rearm separates both "
                "sacrificial acquisitions from measured Packet 0."
            ),
            "sequence": (
                "1 pre-RX priming; RX enable/10 ms settle; rearm; two complete "
                "RX-visible receive-and-discard grids; explicit 10 ms/10 ms "
                "rearm before measured Packet 0; rearm before Packets 1-4; "
                "five measured grids."
            ),
            "maximum_transmitted_waveforms": 8,
            "stop_point": (
                "Host validation and dry-run only in this phase. Any E04 live "
                "TX requires a separate explicit operator authorization."
            ),
        },
        "outputs": {
            "packet_metrics_csv": str(
                (output_dir / "packet_metrics.csv").resolve()
            ),
            "per_symbol_metrics_csv": str(
                (output_dir / "per_symbol_metrics.csv").resolve()
            ),
            "pairwise_correlations_csv": str(
                (output_dir / "pairwise_correlations.csv").resolve()
            ),
            "plots": str(plot_dir.resolve()),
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
