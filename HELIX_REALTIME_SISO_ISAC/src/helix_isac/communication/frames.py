"""Canonical frame reassembly with accepted-fragment source attribution."""
from collections import deque
import hashlib
import json
from tools.helix_isac_demo.framing import FrameAssembler


def binding_digest(sources) -> str:
    return hashlib.sha256(json.dumps(list(sources),sort_keys=True,separators=(',',':')).encode()).hexdigest()


class FrameDelivery:
    def __init__(self, *, timeout_ns=20_000_000_000):
        self.assembler = FrameAssembler(timeout_ns=timeout_ns)
        self.sources = {}
        self.gaps = deque(maxlen=256)
        self.last_state = 'WAITING'

    def accept(self, payload: bytes, source: dict, now_ns: int):
        # Reuse the canonical parser; no independent header/offset guesses.
        fragment = self.assembler._parse(payload)
        accepted = self.assembler.fragments_accepted
        stale = self.assembler.fragments_stale + self.assembler.fragments_duplicate
        frame = self.assembler.ingest(payload, now_ns)
        self.last_state = 'PENDING'
        for gap in self.assembler.drain_gaps():
            self.sources.pop(gap.frame_id, None)
            self.gaps.append(dict(frame_id=gap.frame_id, reason=gap.reason,
                                  received_fragments=gap.received_fragments,
                                  expected_fragments=gap.expected_fragments))
            if gap.frame_id == fragment.frame_id:
                self.last_state = 'FRAME_GAP'
        if self.assembler.fragments_accepted > accepted:
            self.sources.setdefault(fragment.frame_id, {})[fragment.index] = dict(source)
        if frame is None:
            if self.assembler.fragments_stale + self.assembler.fragments_duplicate > stale:
                self.last_state = 'DUPLICATE_OR_STALE'
            return None, ()
        self.last_state = 'COMPLETE'
        contributions = self.sources.pop(frame.frame_id, {})
        if sorted(contributions) != list(range(frame.fragment_count)):
            raise ValueError('assembled frame does not have an identity for every fragment')
        return frame, tuple(contributions[i] for i in range(frame.fragment_count))
