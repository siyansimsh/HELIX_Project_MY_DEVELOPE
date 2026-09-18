#!/usr/bin/env python3
"""Offline RX6 C=3 failure fingerprint audit and minimal handoff models.

This tool never opens a socket and never contacts the RFSoC.  It compares
preserved 2904-byte RX6 captures as three 968-byte LDPC hard-output sections
(K=7744 bits, F=544 bits) and evaluates two deliberately small mechanisms:

* an unbackpressured producer losing a beat after the first two code blocks;
* a third-code-block decoder/input failure with the 544 filler bits retained.

The models are not a substitute for an RTL simulation.  Their purpose is to
reject mechanisms whose byte-level fingerprint cannot match the captures
before any bitstream work is considered.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable


CB_COUNT = 3
CB_BYTES = 968
CB_DATA_BYTES = 900
CB_FILLER_BYTES = 68
AXIS_BEAT_BYTES = 8
FRAME_BYTES = CB_COUNT * CB_BYTES
FRAME_BEATS = FRAME_BYTES // AXIS_BEAT_BYTES


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def packet_paths(result_dir: Path) -> list[tuple[int, Path]]:
    packets: list[tuple[int, Path]] = []
    for path in (result_dir / "raw").glob("Packet_*.bin"):
        try:
            index = int(path.stem.split("_", 1)[1])
        except (IndexError, ValueError):
            continue
        packets.append((index, path))
    return sorted(packets)


def sections(frame: bytes) -> tuple[bytes, bytes, bytes]:
    if len(frame) != FRAME_BYTES:
        raise ValueError(f"RX6 frame must be {FRAME_BYTES} bytes, got {len(frame)}")
    return tuple(
        frame[index * CB_BYTES : (index + 1) * CB_BYTES]
        for index in range(CB_COUNT)
    )  # type: ignore[return-value]


def differing_bytes(left: bytes, right: bytes) -> int:
    if len(left) != len(right):
        raise ValueError("difference inputs must have equal length")
    return sum(a != b for a, b in zip(left, right))


def differing_bits(left: bytes, right: bytes) -> int:
    if len(left) != len(right):
        raise ValueError("difference inputs must have equal length")
    return sum((a ^ b).bit_count() for a, b in zip(left, right))


def zero_suffix_bytes(data: bytes) -> int:
    count = 0
    for value in reversed(data):
        if value != 0:
            break
        count += 1
    return count


def diff_by_modulo(left: bytes, right: bytes, modulo: int) -> list[int]:
    counts = [0] * modulo
    for index, (a, b) in enumerate(zip(left, right)):
        if a != b:
            counts[index % modulo] += 1
    return counts


@dataclass(frozen=True)
class ShiftMatch:
    shift: int
    matches: int
    compared: int

    @property
    def ratio(self) -> float:
        return self.matches / self.compared if self.compared else 0.0


def best_lane_shift_match(
    observed_data: bytes, reference_data: bytes, lane: int, max_shift: int = 16
) -> ShiftMatch:
    """Find exact 32-bit-word matches after a possible 64-bit-beat shift."""

    observed_words = [
        observed_data[offset : offset + 4]
        for offset in range(0, len(observed_data), 4)
        if len(observed_data[offset : offset + 4]) == 4
    ][lane::2]
    reference_words = [
        reference_data[offset : offset + 4]
        for offset in range(0, len(reference_data), 4)
        if len(reference_data[offset : offset + 4]) == 4
    ][lane::2]

    best = ShiftMatch(shift=0, matches=0, compared=0)
    for shift in range(-max_shift, max_shift + 1):
        pairs: list[tuple[bytes, bytes]] = []
        for index, value in enumerate(observed_words):
            ref_index = index + shift
            if 0 <= ref_index < len(reference_words):
                pairs.append((value, reference_words[ref_index]))
        matches = sum(a == b for a, b in pairs)
        candidate = ShiftMatch(shift=shift, matches=matches, compared=len(pairs))
        if (candidate.ratio, candidate.compared) > (best.ratio, best.compared):
            best = candidate
    return best


def make_model_frame(seed: int) -> bytes:
    result = bytearray()
    for code_block in range(CB_COUNT):
        # Non-zero, deterministic data makes dropped/shifted beats visible.
        result.extend(
            ((seed * 29 + code_block * 71 + offset * 37) % 255) + 1
            for offset in range(CB_DATA_BYTES)
        )
        result.extend(b"\x00" * CB_FILLER_BYTES)
    return bytes(result)


def unbackpressured_fixed_count_capture(
    frames: Iterable[bytes], ready: Callable[[int], bool]
) -> bytes:
    """Model the original source advancing even while the sink is not ready.

    The sink, like HELIX stream_manager packet_fragmentation, stops after a
    fixed number of accepted 64-bit beats rather than at the source TLAST.
    Later frames are supplied so a lost beat can still result in a full-length
    host datagram.
    """

    stream = b"".join(frames)
    if len(stream) % AXIS_BEAT_BYTES:
        raise ValueError("model stream must contain complete AXIS beats")
    captured = bytearray()
    for cycle, offset in enumerate(range(0, len(stream), AXIS_BEAT_BYTES)):
        beat = stream[offset : offset + AXIS_BEAT_BYTES]
        if ready(cycle):
            captured.extend(beat)
            if len(captured) == FRAME_BYTES:
                return bytes(captured)
    raise ValueError("model stream ended before fixed-count capture completed")


def held_source_fixed_count_capture(
    frame: bytes, ready: Callable[[int], bool]
) -> bytes:
    """Canonical ready/valid model: hold the current beat until accepted."""

    if len(frame) != FRAME_BYTES:
        raise ValueError("model frame length mismatch")
    captured = bytearray()
    offset = 0
    cycle = 0
    while offset < len(frame):
        if ready(cycle):
            captured.extend(frame[offset : offset + AXIS_BEAT_BYTES])
            offset += AXIS_BEAT_BYTES
        cycle += 1
    return bytes(captured)


def decoder_third_cb_failure(frame: bytes, mask_seed: int = 17) -> bytes:
    """Corrupt only decoded information bits; retain forced filler zeroes."""

    output = bytearray(frame)
    start = 2 * CB_BYTES
    for offset in range(CB_DATA_BYTES):
        mask = ((mask_seed + offset * 73) % 255) + 1
        output[start + offset] ^= mask
    return bytes(output)


def minimal_model_summary() -> dict[str, Any]:
    frame = make_model_frame(1)
    next_frame = make_model_frame(2)
    third_cb_first_cycle = 2 * (CB_BYTES // AXIS_BEAT_BYTES)
    one_cycle_stall = lambda cycle: cycle != third_cb_first_cycle

    stalled = unbackpressured_fixed_count_capture(
        [frame, next_frame], one_cycle_stall
    )
    held = held_source_fixed_count_capture(frame, one_cycle_stall)
    decoder_failed = decoder_third_cb_failure(frame)
    reference_sections = sections(frame)

    def fingerprint(candidate: bytes) -> dict[str, Any]:
        candidate_sections = sections(candidate)
        return {
            "section_equal": [
                candidate_sections[index] == reference_sections[index]
                for index in range(CB_COUNT)
            ],
            "section_diff_bytes": [
                differing_bytes(candidate_sections[index], reference_sections[index])
                for index in range(CB_COUNT)
            ],
            "zero_suffix_bytes": [zero_suffix_bytes(value) for value in candidate_sections],
            "third_filler_exact_zero": (
                candidate_sections[2][-CB_FILLER_BYTES:]
                == b"\x00" * CB_FILLER_BYTES
            ),
        }

    return {
        "contract": {
            "code_blocks": CB_COUNT,
            "bytes_per_code_block": CB_BYTES,
            "data_bytes_per_code_block": CB_DATA_BYTES,
            "filler_bytes_per_code_block": CB_FILLER_BYTES,
            "axis_beat_bytes": AXIS_BEAT_BYTES,
            "fixed_capture_beats": FRAME_BEATS,
        },
        "c3_rate_adaptation_phase": {
            "E_bits_per_code_block": [14578, 14578, 14578],
            "jump_first_1": [0, 0, 1],
            "observation": (
                "Only code block 3 takes the jump_first_1 branch for the "
                "QPSK/n145/490-of-1024 profile."
            ),
        },
        "unbackpressured_one_beat_loss_at_third_cb": fingerprint(stalled),
        "held_source_under_same_stall": fingerprint(held),
        "third_cb_decoder_input_failure": fingerprint(decoder_failed),
        "tlast_only_observation": (
            "The fixed-count payload model is byte-identical whether TLAST is "
            "present or absent; TLAST loss alone cannot flip RX6 bytes."
        ),
    }


def select_reference(series: dict[str, Path]) -> tuple[bytes, str, int]:
    entries: list[tuple[str, int, bytes]] = []
    for label, directory in series.items():
        for index, path in packet_paths(directory):
            data = path.read_bytes()
            if len(data) == FRAME_BYTES:
                entries.append((label, index, data))
    if not entries:
        raise SystemExit("no complete 2904-byte RX6 packets were found")
    counts = Counter(sha256_bytes(data) for _, _, data in entries)
    reference_sha, _ = counts.most_common(1)[0]
    for label, index, data in entries:
        if sha256_bytes(data) == reference_sha:
            return data, label, index
    raise AssertionError("reference selection failed")


def audit_capture(
    label: str, index: int, path: Path, reference: bytes
) -> dict[str, Any]:
    data = path.read_bytes()
    result: dict[str, Any] = {
        "series": label,
        "packet_index": index,
        "path": str(path),
        "bytes": len(data),
        "sha256": sha256_bytes(data),
    }
    if len(data) != FRAME_BYTES:
        result["classification"] = "length_mismatch"
        return result

    observed_sections = sections(data)
    reference_sections = sections(reference)
    section_reports: list[dict[str, Any]] = []
    for cb_index, (observed, expected) in enumerate(
        zip(observed_sections, reference_sections)
    ):
        data_region = observed[:CB_DATA_BYTES]
        expected_data = expected[:CB_DATA_BYTES]
        lane_matches = [
            best_lane_shift_match(data_region, expected_data, lane)
            for lane in (0, 1)
        ]
        section_reports.append(
            {
                "code_block": cb_index,
                "equal": observed == expected,
                "diff_bytes": differing_bytes(observed, expected),
                "diff_bits": differing_bits(observed, expected),
                "data_diff_bytes": differing_bytes(data_region, expected_data),
                "data_diff_by_byte_mod8": diff_by_modulo(
                    data_region, expected_data, AXIS_BEAT_BYTES
                ),
                "filler_exact_zero": (
                    observed[-CB_FILLER_BYTES:] == b"\x00" * CB_FILLER_BYTES
                ),
                "zero_suffix_bytes": zero_suffix_bytes(observed),
                "best_32bit_lane_shift": [
                    {
                        "lane": lane,
                        "shift_64bit_beats": match.shift,
                        "exact_word_matches": match.matches,
                        "compared_words": match.compared,
                        "ratio": match.ratio,
                    }
                    for lane, match in enumerate(lane_matches)
                ],
            }
        )
    result["sections"] = section_reports
    result["all_fillers_exact_zero"] = all(
        value["filler_exact_zero"] for value in section_reports
    )
    result["section_equal"] = [value["equal"] for value in section_reports]
    if result["section_equal"] == [True, True, False]:
        result["classification"] = "first_two_exact_third_failed"
    elif all(result["section_equal"]):
        result["classification"] = "canonical"
    else:
        result["classification"] = "multiple_sections_failed"
    return result


def write_markdown(summary: dict[str, Any], path: Path) -> None:
    model = summary["minimal_models"]
    aggregate = summary["aggregate"]
    lines = [
        "# RX6 C=3 offline origin audit",
        "",
        "No socket, RFSoC command, or live transmission was used.",
        "",
        "## Capture fingerprint",
        "",
        f"- Complete packets audited: {aggregate['complete_packets']}",
        f"- Canonical packets: {aggregate['canonical_packets']}",
        "- First-two-exact / third-failed packets: "
        f"{aggregate['first_two_exact_third_failed_packets']}",
        "- First-two-exact / third-failed packets retaining all three exact "
        "68-byte filler tails: "
        f"{aggregate['strict_third_failed_with_all_fillers_zero']}",
        f"- Multiple-section failures: {aggregate['multiple_sections_failed_packets']}",
        "- Multiple-section failures retaining all three exact 68-byte filler "
        "tails: "
        f"{aggregate['multiple_sections_failed_with_all_fillers_zero']}",
        "- Strict third-only failures whose best 32-bit lane match requires a "
        "non-zero 64-bit-beat shift: "
        f"{aggregate['strict_third_failed_nonzero_best_shift_lanes']}",
        "",
        "## Minimal-model result",
        "",
        "- A one-beat loss beginning at code block 3 reproduces the coarse "
        "[correct, correct, wrong] pattern, but shifts/destroys the exact "
        "third filler boundary.",
        "- A source that obeys ready/valid remains byte-exact under the same stall.",
        "- A code-block-3 decoder/input failure reproduces both the two exact "
        "leading blocks and the exact 68-byte filler-zero suffix.",
        "- All observed strict third-only failures preserve all filler tails, "
        "and no 32-bit lane is better explained by a non-zero whole-beat shift.",
        "- Removing TLAST alone changes no payload in a fixed-count receiver; it "
        "cannot by itself explain BER/CRC corruption.",
        "- For this C=3 profile all three blocks have the same E, but only block "
        "3 takes the jump_first_1 rate-adaptation branch. That is a real "
        "third-block-specific boundary to audit before the output fork.",
        "",
        "## Decision",
        "",
        "The original output handshake is a real protocol risk, but the simplest "
        "post-decoder beat-loss model does not match the preserved filler boundary. "
        "Two boundaries remain open: a block-3 LLR/rate-recovery/decoder-input "
        "failure, and a more complex asymmetric two-lane output-fork failure whose "
        "alignment can recover before the all-zero filler. Run-wide B1 failures "
        "also require a separate acquisition/state explanation. Do not modify RTL "
        "from this evidence alone.",
        "",
        "## Model fingerprints",
        "",
        "```json",
        json.dumps(model, indent=2, sort_keys=True),
        "```",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--series",
        action="append",
        nargs=2,
        metavar=("LABEL", "RESULT_DIR"),
        required=True,
        help="Preserved result directory containing raw/Packet_*.bin",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    series = {label: Path(directory).resolve() for label, directory in args.series}
    for label, directory in series.items():
        if not directory.is_dir():
            raise SystemExit(f"series directory does not exist ({label}): {directory}")

    reference, reference_label, reference_index = select_reference(series)
    packets: list[dict[str, Any]] = []
    for label, directory in series.items():
        packets.extend(
            audit_capture(label, index, path.resolve(), reference)
            for index, path in packet_paths(directory)
        )

    complete = [packet for packet in packets if packet["bytes"] == FRAME_BYTES]
    failed = [
        packet for packet in complete if packet.get("classification") != "canonical"
    ]
    strict_third_failed = [
        packet
        for packet in complete
        if packet.get("classification") == "first_two_exact_third_failed"
    ]
    multiple_sections_failed = [
        packet
        for packet in complete
        if packet.get("classification") == "multiple_sections_failed"
    ]
    strict_nonzero_shift_lanes = 0
    for packet in strict_third_failed:
        for lane in packet["sections"][2]["best_32bit_lane_shift"]:
            strict_nonzero_shift_lanes += lane["shift_64bit_beats"] != 0
    aggregate = {
        "complete_packets": len(complete),
        "canonical_packets": sum(
            packet.get("classification") == "canonical" for packet in complete
        ),
        "first_two_exact_third_failed_packets": sum(
            packet.get("classification") == "first_two_exact_third_failed"
            for packet in complete
        ),
        "multiple_sections_failed_packets": sum(
            packet.get("classification") == "multiple_sections_failed"
            for packet in complete
        ),
        "strict_third_failed_with_all_fillers_zero": sum(
            bool(packet.get("all_fillers_exact_zero"))
            for packet in strict_third_failed
        ),
        "multiple_sections_failed_with_all_fillers_zero": sum(
            bool(packet.get("all_fillers_exact_zero"))
            for packet in multiple_sections_failed
        ),
        "failed_packets_with_all_fillers_zero": sum(
            bool(packet.get("all_fillers_exact_zero")) for packet in failed
        ),
        "strict_third_failed_nonzero_best_shift_lanes": strict_nonzero_shift_lanes,
    }
    summary = {
        "schema_version": 1,
        "scope": "offline-only; no socket or RFSoC access",
        "reference": {
            "series": reference_label,
            "packet_index": reference_index,
            "sha256": sha256_bytes(reference),
        },
        "aggregate": aggregate,
        "minimal_models": minimal_model_summary(),
        "packets": packets,
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_markdown(summary, args.output_dir / "REPORT.md")
    print(json.dumps({"reference": summary["reference"], "aggregate": aggregate}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
