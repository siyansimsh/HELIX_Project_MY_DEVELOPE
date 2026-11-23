"""Offline JPEG frame delivery through the existing P0 byte TB contract."""

from __future__ import annotations

from io import BytesIO
import random
import unittest

from PIL import Image

from tools.helix_isac_demo.framing import (
    FrameAssembler,
    FrameFormatError,
    fragment_frame,
    pack_frame_tbs,
    pack_fragment_tb,
    validated_fragment_payload,
)


def jpeg_fixture(seed: int, *, noisy: bool) -> bytes:
    if noisy:
        rng = random.Random(seed)
        image = Image.frombytes("L", (128, 96), rng.randbytes(128 * 96))
    else:
        image = Image.new("RGB", (32, 24), (seed * 27 % 256, 80, 160))
    output = BytesIO()
    image.save(output, "JPEG", quality=82)
    return output.getvalue()


class JPEGFramingTests(unittest.TestCase):
    def test_multi_fragment_frame_is_one_existing_p0_bytes_object(self):
        jpeg = jpeg_fixture(0, noisy=True)
        payloads = fragment_frame(17, 1_800_000_000_000_000_000, jpeg)
        tbs = pack_frame_tbs(17, 1_800_000_000_000_000_000, jpeg)
        self.assertGreaterEqual(len(tbs), 3)
        self.assertEqual(len(payloads), len(tbs))
        assembler = FrameAssembler()
        result = None
        for index, tb in enumerate(tbs):
            from scripts import helix_p0_protocol as p0
            outer = p0.validate_transport_block(tb)
            self.assertEqual((outer.header.chunk_index, outer.header.total_chunks), (index, len(tbs)))
            self.assertEqual(outer.payload, payloads[index])
            result = assembler.ingest(validated_fragment_payload(tb), 100 + index)
        self.assertEqual(result.jpeg, jpeg)

    def test_missing_middle_fragment_times_out_then_next_frame_updates(self):
        first = jpeg_fixture(1, noisy=True)
        second = jpeg_fixture(2, noisy=False)
        first_payloads = fragment_frame(40, 1_800_000_000_000_000_000, first)
        second_payloads = fragment_frame(41, 1_800_000_000_040_000_000, second)
        self.assertGreaterEqual(len(first_payloads), 3)
        self.assertEqual(len(second_payloads), 1)

        assembler = FrameAssembler(timeout_ns=1_000_000)
        arrival = 100_000_000
        for index, payload in enumerate(first_payloads):
            if index == 1:  # deliberate missing middle TB
                continue
            decoded = validated_fragment_payload(pack_fragment_tb(payload))
            self.assertIsNone(assembler.ingest(decoded, arrival + index))
        gaps = assembler.expire(arrival + 1_000_001)
        self.assertEqual([(g.frame_id, g.reason, g.received_fragments) for g in gaps],
                         [(40, "fragment_timeout", len(first_payloads) - 1)])

        received = assembler.ingest(
            validated_fragment_payload(pack_fragment_tb(second_payloads[0])),
            arrival + 1_000_002,
        )
        self.assertIsNotNone(received)
        self.assertEqual(received.frame_id, 41)
        self.assertEqual(received.jpeg, second)
        self.assertEqual(received.capture_time_ns, 1_800_000_000_040_000_000)
        with Image.open(BytesIO(received.jpeg)) as image:
            image.load()
            self.assertEqual(image.size, (32, 24))
        self.assertEqual(assembler.stats()["frames_complete"], 1)
        self.assertEqual(assembler.stats()["frames_dropped"], 1)

    def test_new_complete_frame_supersedes_incomplete_old_frame(self):
        old = fragment_frame(5, 1_800_000_000_000_000_000, jpeg_fixture(3, noisy=True))
        new = fragment_frame(6, 1_800_000_000_040_000_000, jpeg_fixture(4, noisy=False))
        assembler = FrameAssembler()
        self.assertIsNone(assembler.ingest(old[0], 100))
        result = assembler.ingest(new[0], 101)
        self.assertEqual(result.frame_id, 6)
        self.assertEqual([(g.frame_id, g.reason) for g in assembler.drain_gaps()],
                         [(5, "superseded_by_complete_frame")])
        self.assertIsNone(assembler.ingest(old[-1], 102))
        self.assertEqual(assembler.stats()["fragments_stale"], 1)

    def test_out_of_order_and_exact_duplicate(self):
        jpeg = jpeg_fixture(5, noisy=True)
        parts = fragment_frame(9, 1_800_000_000_000_000_000, jpeg)
        assembler = FrameAssembler()
        self.assertIsNone(assembler.ingest(parts[-1], 100))
        self.assertIsNone(assembler.ingest(parts[-1], 101))
        result = None
        for index in range(len(parts) - 1):
            result = assembler.ingest(parts[index], 102 + index)
        self.assertIsNotNone(result)
        self.assertEqual(result.jpeg, jpeg)
        self.assertEqual(assembler.stats()["fragments_duplicate"], 1)

    def test_corruption_rejected_at_outer_or_inner_boundary(self):
        part = fragment_frame(1, 1_800_000_000_000_000_000, jpeg_fixture(6, noisy=False))[0]
        tb = bytearray(pack_fragment_tb(part))
        tb[100] ^= 1
        with self.assertRaises(ValueError):
            validated_fragment_payload(bytes(tb))
        inner = bytearray(part)
        inner[-1] ^= 1
        with self.assertRaises(FrameFormatError):
            FrameAssembler().ingest(bytes(inner), 100)

    def test_conflicting_metadata_drops_only_affected_frame(self):
        a = fragment_frame(8, 1_800_000_000_000_000_000, jpeg_fixture(7, noisy=True))
        b = fragment_frame(8, 1_800_000_000_000_000_000, jpeg_fixture(8, noisy=True))
        next_frame = fragment_frame(9, 1_800_000_000_040_000_000, jpeg_fixture(9, noisy=False))
        assembler = FrameAssembler()
        self.assertIsNone(assembler.ingest(a[0], 100))
        self.assertIsNone(assembler.ingest(b[0], 101))
        self.assertEqual(assembler.drain_gaps()[0].reason, "metadata_conflict")
        self.assertEqual(assembler.ingest(next_frame[0], 102).frame_id, 9)


if __name__ == "__main__":
    unittest.main()
