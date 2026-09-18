#!/usr/bin/env python3
"""Pure host-only tests for the RX6 C=3 minimal failure models."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from audit_rx6_c3_failure import (  # noqa: E402
    AXIS_BEAT_BYTES,
    CB_BYTES,
    CB_FILLER_BYTES,
    FRAME_BYTES,
    decoder_third_cb_failure,
    held_source_fixed_count_capture,
    make_model_frame,
    minimal_model_summary,
    sections,
    unbackpressured_fixed_count_capture,
)


def main() -> int:
    frame = make_model_frame(1)
    next_frame = make_model_frame(2)
    assert len(frame) == FRAME_BYTES
    assert all(
        section[-CB_FILLER_BYTES:] == b"\x00" * CB_FILLER_BYTES
        for section in sections(frame)
    )

    third_start_cycle = 2 * (CB_BYTES // AXIS_BEAT_BYTES)
    ready = lambda cycle: cycle != third_start_cycle

    lost = unbackpressured_fixed_count_capture([frame, next_frame], ready)
    lost_sections = sections(lost)
    reference_sections = sections(frame)
    assert lost_sections[0] == reference_sections[0]
    assert lost_sections[1] == reference_sections[1]
    assert lost_sections[2] != reference_sections[2]
    assert lost_sections[2][-CB_FILLER_BYTES:] != b"\x00" * CB_FILLER_BYTES

    held = held_source_fixed_count_capture(frame, ready)
    assert held == frame

    decoder_failed = decoder_third_cb_failure(frame)
    decoder_sections = sections(decoder_failed)
    assert decoder_sections[0] == reference_sections[0]
    assert decoder_sections[1] == reference_sections[1]
    assert decoder_sections[2] != reference_sections[2]
    assert decoder_sections[2][-CB_FILLER_BYTES:] == b"\x00" * CB_FILLER_BYTES

    model = minimal_model_summary()
    assert model["contract"]["axis_beat_bytes"] == AXIS_BEAT_BYTES
    assert model["unbackpressured_one_beat_loss_at_third_cb"][
        "section_equal"
    ] == [True, True, False]
    assert not model["unbackpressured_one_beat_loss_at_third_cb"][
        "third_filler_exact_zero"
    ]
    assert model["third_cb_decoder_input_failure"]["section_equal"] == [
        True,
        True,
        False,
    ]
    assert model["third_cb_decoder_input_failure"]["third_filler_exact_zero"]

    print("RX6 C=3 failure fingerprint models: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
