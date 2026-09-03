#!/usr/bin/env python3
"""Offline model of the known-good RX6 64-bit to two 32-bit output fork.

This is intentionally a sequence-level model.  The original LDPC core advances
its hard-decision output without using downstream TREADY, while the wrapper
publishes the same TVALID on two 32-bit outputs.  A stalled branch therefore
sees a subsequence of its original 32-bit words.  The AXIS combiner can only
pair the two accepted subsequences in order.

No socket, device, production RTL, or BOOT artifact is used here.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CB_BYTES = 968
ACTIVE_BYTES = 900
FILLER_BYTES = 68
FRAME_BYTES = 3 * CB_BYTES
BEATS = FRAME_BYTES // 8
THIRD_BEAT = 2 * (CB_BYTES // 8)
# The active/filler boundary is in the middle of beat 112 of code block 3.
THIRD_ACTIVE_BEATS = (ACTIVE_BYTES + 7) // 8


def model_frame(seed: int) -> bytes:
    frame = bytearray()
    for cb in range(3):
        frame.extend(
            ((seed * 41 + cb * 67 + offset * 29) % 255) + 1
            for offset in range(ACTIVE_BYTES)
        )
        frame.extend(bytes(FILLER_BYTES))
    assert len(frame) == FRAME_BYTES
    return bytes(frame)


def words(frame: bytes, lane: int) -> list[bytes]:
    assert lane in (0, 1)
    return [
        frame[offset + 4 * lane : offset + 4 * (lane + 1)]
        for offset in range(0, len(frame), 8)
    ]


def fork_with_dropped_source_cycles(
    stream: bytes, dropped_lane0: set[int], dropped_lane1: set[int]
) -> bytes:
    """Pair the accepted per-lane subsequences, as the combiner must do.

    A cycle in a drop set means that branch was not ready while the original
    producer nevertheless advanced.  Supplying repeated frames lets the
    fixed-count downstream sink still collect 363 combined beats.
    """

    lane0 = [value for i, value in enumerate(words(stream, 0)) if i not in dropped_lane0]
    lane1 = [value for i, value in enumerate(words(stream, 1)) if i not in dropped_lane1]
    if min(len(lane0), len(lane1)) < BEATS:
        raise ValueError("not enough accepted lane words for a fixed-size capture")
    return b"".join(lane0[i] + lane1[i] for i in range(BEATS))


def target_fingerprint(candidate: bytes, reference: bytes) -> bool:
    return (
        candidate[: 2 * CB_BYTES] == reference[: 2 * CB_BYTES]
        and candidate[2 * CB_BYTES : 2 * CB_BYTES + ACTIVE_BYTES]
        != reference[2 * CB_BYTES : 2 * CB_BYTES + ACTIVE_BYTES]
        and candidate[-FILLER_BYTES:] == bytes(FILLER_BYTES)
    )


def main() -> int:
    reference = model_frame(1)
    # Consecutive packets carry the same waveform in the controlled repeats.
    stream = reference * 3

    # Lockstep flow is exact.  This is also the only functional state reachable
    # when the two identical routes receive the combiner's lockstep TREADY.
    assert fork_with_dropped_source_cycles(stream, set(), set()) == reference

    # A symmetric one-cycle stall deletes a complete 64-bit beat.  An
    # asymmetric stall deletes only one 32-bit lane.  In both cases the fixed
    # 363-beat capture eventually reaches into the next repeated frame, so the
    # final 68-byte filler cannot remain exact.
    first_third = THIRD_BEAT
    symmetric = fork_with_dropped_source_cycles(
        stream, {first_third}, {first_third}
    )
    lane0_only = fork_with_dropped_source_cycles(stream, {first_third}, set())
    lane1_only = fork_with_dropped_source_cycles(stream, set(), {first_third})
    assert not target_fingerprint(symmetric, reference)
    assert not target_fingerprint(lane0_only, reference)
    assert not target_fingerprint(lane1_only, reference)
    assert symmetric[-FILLER_BYTES:] != bytes(FILLER_BYTES)
    assert lane0_only[-FILLER_BYTES:] != bytes(FILLER_BYTES)
    assert lane1_only[-FILLER_BYTES:] != bytes(FILLER_BYTES)

    # Exhaust every pair of one-cycle asymmetric/symmetric drop positions in
    # code-block-3 active data.  This includes drops on different cycles, which
    # temporarily cross-pair the two lanes before both become equally shifted.
    target_hits: list[tuple[int | None, int | None]] = []
    positions = range(THIRD_BEAT, THIRD_BEAT + THIRD_ACTIVE_BEATS)
    choices: list[int | None] = [None, *positions]
    for lane0_drop in choices:
        for lane1_drop in choices:
            if lane0_drop is None and lane1_drop is None:
                continue
            candidate = fork_with_dropped_source_cycles(
                stream,
                set() if lane0_drop is None else {lane0_drop},
                set() if lane1_drop is None else {lane1_drop},
            )
            if target_fingerprint(candidate, reference):
                target_hits.append((lane0_drop, lane1_drop))
    assert target_hits == []

    # Cross-check the real strict third-only captures.  Every best per-lane
    # alignment is shift zero, whereas a fork deletion produces a non-zero
    # post-drop word/beat displacement.  All retain the exact filler suffix.
    summary_path = (
        ROOT
        / "results/host_analysis_20260901/rx6_c3_origin_audit"
        / "historical_140/summary.json"
    )
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    strict = [
        packet
        for packet in summary["packets"]
        if packet.get("classification") == "first_two_exact_third_failed"
    ]
    assert len(strict) == 10
    assert all(packet["sections"][2]["filler_exact_zero"] for packet in strict)
    assert all(
        lane["shift_64bit_beats"] == 0
        for packet in strict
        for lane in packet["sections"][2]["best_32bit_lane_shift"]
    )

    print("known-good RX6 original-fork minimal model: PASS")
    print("searched one-drop lane pairs:", len(choices) ** 2 - 1)
    print("target fingerprint reproductions:", len(target_hits))
    print("historical strict third-only captures checked:", len(strict))
    print("decision: simple symmetric/asymmetric fork loss is contradicted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
