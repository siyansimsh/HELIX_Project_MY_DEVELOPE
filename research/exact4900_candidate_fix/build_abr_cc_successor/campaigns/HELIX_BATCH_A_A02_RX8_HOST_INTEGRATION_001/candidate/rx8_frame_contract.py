"""Strict finite-frame length adapter; original RX8 I/Q parser math is unchanged.

wire_lengths must cover the complete bounded attempt (e.g. passive capture
receipt), not only the first 16 datagrams returned by recv_exact_datagrams.
This module has no socket, board, trigger or live launcher entrypoint.
"""
from pathlib import Path
from analyze_rx8_visibility import EXPECTED_BYTES, unpack_iq

MSS = 8192
EXPECTED_COMPLEX_SAMPLES = EXPECTED_BYTES // 4
EXPECTED_WIRE_LENGTHS = [MSS] * (EXPECTED_BYTES // MSS) + [EXPECTED_BYTES % MSS]


def validate_wire_lengths(wire_lengths):
    lengths = list(wire_lengths)
    if lengths != EXPECTED_WIRE_LENGTHS:
        raise ValueError(f"RX8 datagram shape mismatch: {lengths}")
    return lengths


def load_frame(path: Path, wire_lengths):
    validate_wire_lengths(wire_lengths)
    samples = unpack_iq(path)
    if samples.size != EXPECTED_COMPLEX_SAMPLES:
        raise ValueError(f"RX8 sample count mismatch: {samples.size}")
    return samples
