"""Independent JPEG frames inside validated HELIX P0 application payloads.

The non-last fragments of one frame fill the 2624-byte P0 payload exactly.
Their concatenation is therefore one valid ``HLXAPPV1`` multi-chunk bytes
object.  A lone fragment can also use a single-chunk P0 object.  Each frame
starts a new P0 object; the inner header carries frame identity, capture time,
total JPEG length and SHA-256.

``capture_time_ns`` is the camera's Unix timestamp.  ``now_ns`` passed to the
assembler is a *local monotonic* arrival timestamp; it is used only for expiry.
Create one assembler per acquisition/session.  Neither timestamp proves RF
transmission or end-to-end latency without a common measured clock.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import struct
import zlib


MAGIC = b"HLXJPG01"
VERSION = 1
HEADER = struct.Struct("!8sBBHQQIIQ32sI")
HEADER_SIZE = HEADER.size  # 80 bytes
DEFAULT_PAYLOAD_CAPACITY = 2624
DEFAULT_MAX_FRAME_BYTES = 4 * 1024 * 1024


class FrameFormatError(ValueError):
    """Malformed inner frame data or incompatible fragment contract."""


@dataclass(frozen=True)
class CompletedFrame:
    frame_id: int
    capture_time_ns: int
    jpeg: bytes
    sha256: str
    fragment_count: int
    completed_at_ns: int


@dataclass(frozen=True)
class FrameGap:
    frame_id: int
    reason: str
    expected_fragments: int
    received_fragments: int
    first_seen_ns: int
    dropped_at_ns: int


@dataclass(frozen=True)
class _Fragment:
    frame_id: int
    capture_time_ns: int
    index: int
    count: int
    jpeg_size: int
    digest: bytes
    part: bytes


@dataclass
class _Pending:
    capture_time_ns: int
    count: int
    jpeg_size: int
    digest: bytes
    first_seen_ns: int
    parts: dict[int, bytes] = field(default_factory=dict)


def _uint(name: str, value: int, bits: int, *, positive: bool = False) -> None:
    if type(value) is not int or value < int(positive) or value >= (1 << bits):
        raise FrameFormatError(f"{name} must be a {'positive ' if positive else ''}uint{bits}")


def _part_capacity(payload_capacity: int) -> int:
    if type(payload_capacity) is not int or payload_capacity <= HEADER_SIZE or payload_capacity > 65535:
        raise FrameFormatError("payload_capacity must exceed the 80-byte header and fit P0 uint16")
    return payload_capacity - HEADER_SIZE


def _jpeg_markers(jpeg: bytes) -> bool:
    return len(jpeg) >= 4 and jpeg.startswith(b"\xff\xd8") and jpeg.endswith(b"\xff\xd9")


def fragment_frame(
    frame_id: int,
    capture_time_ns: int,
    jpeg: bytes,
    payload_capacity: int = DEFAULT_PAYLOAD_CAPACITY,
) -> list[bytes]:
    """Make inner payloads, each small enough for one P0 data TB.

    This checks JPEG boundary markers and the complete frame digest.  The
    receiver can hand a complete frame to an image decoder after reassembly.
    """
    _uint("frame_id", frame_id, 64)
    _uint("capture_time_ns", capture_time_ns, 64, positive=True)
    part_capacity = _part_capacity(payload_capacity)
    if not isinstance(jpeg, bytes) or not _jpeg_markers(jpeg):
        raise FrameFormatError("jpeg must be bytes with JPEG SOI and EOI markers")
    if len(jpeg) > DEFAULT_MAX_FRAME_BYTES:
        raise FrameFormatError("JPEG frame exceeds the 4 MiB safety limit")
    count = (len(jpeg) + part_capacity - 1) // part_capacity
    digest = hashlib.sha256(jpeg).digest()
    payloads = []
    for index in range(count):
        part = jpeg[index * part_capacity : (index + 1) * part_capacity]
        header = HEADER.pack(
            MAGIC, VERSION, 0, HEADER_SIZE, frame_id, capture_time_ns,
            index, count, len(jpeg), digest, zlib.crc32(part) & 0xFFFFFFFF,
        )
        payloads.append(header + part)
    return payloads


def pack_fragment_tb(fragment: bytes, *, tb_size: int = 2688) -> bytes:
    """Wrap one inner payload as an independent P0 single-chunk bytes object."""
    from scripts import helix_p0_protocol as p0

    if not isinstance(fragment, bytes) or not fragment:
        raise FrameFormatError("fragment must be nonempty bytes")
    digest = hashlib.sha256(fragment).digest()
    return p0.pack_data_tb(
        fragment, file_id=digest[:16], chunk_index=0, total_chunks=1,
        original_file_size=len(fragment), tb_size=tb_size,
    )


def pack_frame_tbs(
    frame_id: int, capture_time_ns: int, jpeg: bytes, *, tb_size: int = 2688,
) -> list[bytes]:
    """Wrap all fragments of one JPEG as one ordinary P0 multi-chunk object."""
    from scripts import helix_p0_protocol as p0

    payloads = fragment_frame(frame_id, capture_time_ns, jpeg, p0.payload_capacity_for(tb_size))
    content = b"".join(payloads)
    file_id = hashlib.sha256(content).digest()[:16]
    return [
        p0.pack_data_tb(payload, file_id=file_id, chunk_index=index,
                        total_chunks=len(payloads), original_file_size=len(content), tb_size=tb_size)
        for index, payload in enumerate(payloads)
    ]


def validated_fragment_payload(
    raw_tb: bytes, *, tb_size: int = 2688, expected_file_id: bytes | None = None,
) -> bytes:
    """Return P0 payload after P0 CRC/metadata validation.

    The caller must separately require the Host decoder's CB and TB CRC PASS
    and retain its acquisition identity before using the decoded TB here.
    """
    from scripts import helix_p0_protocol as p0

    block = p0.validate_transport_block(raw_tb, tb_size=tb_size)
    if block.classification != "data":
        raise FrameFormatError("JPEG fragment requires a P0 data TB")
    if expected_file_id is not None and block.header.file_id != expected_file_id:
        raise FrameFormatError("P0 file_id differs from expected frame object")
    if block.header.total_chunks == 1 and block.header.file_id != hashlib.sha256(block.payload).digest()[:16]:
        raise FrameFormatError("P0 fragment file_id differs from payload SHA-256")
    return block.payload


class FrameAssembler:
    """Bounded, out-of-order frame assembly; incomplete frames never block newer ones."""

    def __init__(
        self,
        *,
        payload_capacity: int = DEFAULT_PAYLOAD_CAPACITY,
        timeout_ns: int = 2_000_000_000,
        max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES,
        max_pending_frames: int = 32,
    ) -> None:
        self.part_capacity = _part_capacity(payload_capacity)
        if type(timeout_ns) is not int or timeout_ns <= 0:
            raise ValueError("timeout_ns must be positive")
        if type(max_frame_bytes) is not int or max_frame_bytes < 4 or max_frame_bytes > DEFAULT_MAX_FRAME_BYTES:
            raise ValueError("max_frame_bytes must be 4 bytes to 4 MiB")
        if type(max_pending_frames) is not int or max_pending_frames <= 0:
            raise ValueError("max_pending_frames must be positive")
        self.timeout_ns = timeout_ns
        self.max_frame_bytes = max_frame_bytes
        self.max_pending_frames = max_pending_frames
        self._pending: dict[int, _Pending] = {}
        self._blocked_until: dict[int, int] = {}
        self._gaps: list[FrameGap] = []
        self.last_completed_frame_id = -1
        self.frames_complete = 0
        self.frames_dropped = 0
        self.fragments_accepted = 0
        self.fragments_duplicate = 0
        self.fragments_stale = 0
        self.frame_id_jump_count = 0

    def _parse(self, payload: bytes) -> _Fragment:
        if not isinstance(payload, bytes) or len(payload) < HEADER_SIZE or len(payload) > self.part_capacity + HEADER_SIZE:
            raise FrameFormatError("invalid inner payload length")
        magic, version, flags, header_size, frame_id, capture_time_ns, index, count, jpeg_size, digest, crc = HEADER.unpack_from(payload)
        if magic != MAGIC or version != VERSION or flags != 0 or header_size != HEADER_SIZE:
            raise FrameFormatError("inner JPEG framing magic/version/flags/header mismatch")
        if capture_time_ns == 0 or jpeg_size < 4 or jpeg_size > self.max_frame_bytes:
            raise FrameFormatError("invalid capture time or frame size")
        expected_count = (jpeg_size + self.part_capacity - 1) // self.part_capacity
        if count != expected_count or index >= count:
            raise FrameFormatError("fragment count/index disagrees with JPEG size")
        part = payload[HEADER_SIZE:]
        expected_size = min(self.part_capacity, jpeg_size - index * self.part_capacity)
        if len(part) != expected_size or (zlib.crc32(part) & 0xFFFFFFFF) != crc:
            raise FrameFormatError("fragment length or CRC mismatch")
        return _Fragment(frame_id, capture_time_ns, index, count, jpeg_size, digest, part)

    def _drop(self, frame_id: int, reason: str, now_ns: int) -> FrameGap:
        pending = self._pending.pop(frame_id)
        gap = FrameGap(frame_id, reason, pending.count, len(pending.parts), pending.first_seen_ns, now_ns)
        self._gaps.append(gap)
        self.frames_dropped += 1
        return gap

    def expire(self, now_ns: int) -> list[FrameGap]:
        """Remove incomplete frames whose first fragment arrived before timeout."""
        _uint("now_ns", now_ns, 64)
        gaps = []
        for frame_id, pending in list(self._pending.items()):
            if now_ns - pending.first_seen_ns >= self.timeout_ns:
                gaps.append(self._drop(frame_id, "fragment_timeout", now_ns))
        for frame_id, until in list(self._blocked_until.items()):
            if now_ns >= until:
                del self._blocked_until[frame_id]
        return gaps

    def drain_gaps(self) -> list[FrameGap]:
        """Retrieve gap events, including any generated during ``ingest``."""
        gaps, self._gaps = self._gaps, []
        return gaps

    def ingest(self, tb_payload: bytes, now_ns: int) -> CompletedFrame | None:
        """Consume one *already P0-validated* payload from a CRC-pass decoded TB."""
        _uint("now_ns", now_ns, 64)
        self.expire(now_ns)
        frag = self._parse(tb_payload)
        frame_id = frag.frame_id
        if frame_id <= self.last_completed_frame_id or frame_id in self._blocked_until:
            self.fragments_stale += 1
            return None
        pending = self._pending.get(frame_id)
        if pending is None:
            if len(self._pending) >= self.max_pending_frames:
                oldest = min(self._pending, key=lambda key: self._pending[key].first_seen_ns)
                self._drop(oldest, "pending_capacity", now_ns)
            pending = _Pending(frag.capture_time_ns, frag.count, frag.jpeg_size, frag.digest, now_ns)
            self._pending[frame_id] = pending
        elif (pending.capture_time_ns, pending.count, pending.jpeg_size, pending.digest) != (
            frag.capture_time_ns, frag.count, frag.jpeg_size, frag.digest
        ):
            self._drop(frame_id, "metadata_conflict", now_ns)
            self._blocked_until[frame_id] = now_ns + self.timeout_ns
            return None
        prior = pending.parts.get(frag.index)
        if prior is not None:
            if prior != frag.part:
                self._drop(frame_id, "fragment_conflict", now_ns)
                self._blocked_until[frame_id] = now_ns + self.timeout_ns
            else:
                self.fragments_duplicate += 1
            return None
        pending.parts[frag.index] = frag.part
        self.fragments_accepted += 1
        if len(pending.parts) != pending.count:
            return None
        jpeg = b"".join(pending.parts[index] for index in range(pending.count))
        if len(jpeg) != pending.jpeg_size or hashlib.sha256(jpeg).digest() != pending.digest or not _jpeg_markers(jpeg):
            self._drop(frame_id, "frame_integrity", now_ns)
            self._blocked_until[frame_id] = now_ns + self.timeout_ns
            return None
        for older in [key for key in self._pending if key < frame_id]:
            self._drop(older, "superseded_by_complete_frame", now_ns)
        del self._pending[frame_id]
        if self.last_completed_frame_id >= 0:
            self.frame_id_jump_count += frame_id - self.last_completed_frame_id - 1
        self.last_completed_frame_id = frame_id
        self.frames_complete += 1
        return CompletedFrame(frame_id, pending.capture_time_ns, jpeg, pending.digest.hex(), pending.count, now_ns)

    def stats(self) -> dict[str, int]:
        return {
            "frames_complete": self.frames_complete,
            "frames_dropped": self.frames_dropped,
            "pending_frames": len(self._pending),
            "fragments_accepted": self.fragments_accepted,
            "fragments_duplicate": self.fragments_duplicate,
            "fragments_stale": self.fragments_stale,
            "frame_id_jump_count": self.frame_id_jump_count,
        }
