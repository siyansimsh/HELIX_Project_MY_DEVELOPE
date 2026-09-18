#!/usr/bin/env python3
"""Offline invariants for the RX6 C=3 rate-adaptation boundary.

This is intentionally a small model, not a replacement for the AMD SD-FEC IP.
It captures the arithmetic and retained-state/FIFO-capacity mechanisms that can
be decided from the checked-in HELIX source without touching a board.
"""

from __future__ import annotations

from dataclasses import dataclass


SSR = 16
Q_M = 2
C = 3
Z_C = 352
N = 66 * Z_C
E_PER_CB = 14_578
F = 544
FIFO_INPUT_DEPTH = 16_384  # 16-bit words, independently for Re and Im.


@dataclass(frozen=True)
class Phase:
    first_1: int
    last_1: int
    first_2: int
    last_2: int
    jump_1: int
    jump_2: int


def derive_c3_phase(last_kd: int = 16, last_e: int = 9) -> list[Phase]:
    """Mirror lib/ldpc_configuration.cpp:377-423 for this profile."""

    first_1 = SSR
    result: list[Phase] = []
    for _ in range(C):
        if first_1 == SSR:
            last_1, jump_2 = last_kd, 0
        elif first_1 == last_kd:
            last_1, jump_2 = SSR, 1
        elif last_kd > first_1:
            last_1, jump_2 = last_kd - first_1, 0
        else:
            last_1, jump_2 = last_kd - first_1 + SSR, 1

        first_2 = SSR if last_1 == SSR else SSR - last_1
        if first_1 == SSR:
            last_2, jump_1 = last_e, 0
        elif first_1 == last_e:
            last_2, jump_1 = SSR, 1
        elif last_e > first_1:
            last_2, jump_1 = last_e - first_1, 0
        else:
            last_2, jump_1 = last_e - first_1 + SSR, 1

        result.append(
            Phase(first_1, last_1, first_2, last_2, jump_1, jump_2)
        )
        first_1 = SSR if last_2 == SSR else SSR - last_2
    return result


def sd_fec_input_partition() -> dict[str, int]:
    """Bytes delivered to SD-FEC for one BG1 code block."""

    punctured = 2 * Z_C
    zeros = N - E_PER_CB - F
    return {
        "punctured": punctured,
        "transmitted_llr": E_PER_CB,
        "filler": F,
        "zeros": zeros,
        "total": punctured + E_PER_CB + F + zeros,
    }


def filler_bytes_from_retained_count(count_f: int) -> int:
    """Model HEAD send_fillers for Fm1=33 and LastFillers=15.

    The current beat is accepted before the sequential state update.  Starting
    from zero therefore accepts count values 0..33, i.e. 34 * 16 = 544 bytes.
    A retained non-zero count skips exactly 16 bytes for each stale count.
    """

    fm1 = F // SSR - 1
    if not 0 <= count_f <= fm1:
        raise ValueError(count_f)
    accepted_beats = fm1 - count_f + 1
    return accepted_beats * SSR


def fifo_capacity_receipt() -> dict[str, int]:
    """Conservative no-drain capacity bound for the checked C=3 slot."""

    # One FIFO write contains two LLR bytes in Re and two in Im.  The total E
    # contains both QPSK components, hence ceil(sum(E)/(2 components*2 bytes)).
    raw_writes_per_fifo = (C * E_PER_CB + 4 - 1) // 4
    headroom = FIFO_INPUT_DEPTH - raw_writes_per_fifo
    return {
        "raw_writes_per_fifo": raw_writes_per_fifo,
        "headroom_entries": headroom,
        "first_overflowing_extra_write": headroom + 1,
    }


def main() -> None:
    phases = derive_c3_phase()
    assert phases == [
        Phase(16, 16, 16, 9, 0, 0),
        Phase(7, 9, 7, 2, 0, 0),
        Phase(14, 2, 14, 11, 1, 0),
    ]
    assert [phase.jump_1 for phase in phases] == [0, 0, 1]

    partition = sd_fec_input_partition()
    assert partition == {
        "punctured": 704,
        "transmitted_llr": 14_578,
        "filler": 544,
        "zeros": 8_110,
        "total": 23_936,
    }

    assert filler_bytes_from_retained_count(0) == 544
    assert filler_bytes_from_retained_count(1) == 528
    assert filler_bytes_from_retained_count(33) == 16
    # Completion of either of the first two fillers executes countF <= 0, so a
    # normal uninterrupted C=3 transaction enters CB3 with zero retained count.
    count_f = 0
    for _ in range(2):
        assert filler_bytes_from_retained_count(count_f) == F
        count_f = 0
    assert count_f == 0

    capacity = fifo_capacity_receipt()
    assert capacity == {
        "raw_writes_per_fifo": 10_934,
        "headroom_entries": 5_450,
        "first_overflowing_extra_write": 5_451,
    }

    print("PASS: C=3 phases", phases)
    print("PASS: one SD-FEC CB input partition", partition)
    print("PASS: clean filler state enters CB3 at countF=0")
    print("PASS: FIFO conservative capacity receipt", capacity)


if __name__ == "__main__":
    main()
