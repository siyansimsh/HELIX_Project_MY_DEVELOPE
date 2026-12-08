"""Camera ingress -> canonical JPEG/P0 TB spool. This does not transmit RF."""
from __future__ import annotations
from collections import deque
import hashlib
import io
import json
import os
from pathlib import Path
import re
import threading
import time
from PIL import Image
from tools.helix_isac_demo.framing import DEFAULT_PAYLOAD_CAPACITY, HEADER_SIZE, pack_frame_tbs
from ..storage import PROJECT,atomic_json, descriptor
from ..durable_payloads import camera_writer


QPSK_JPEG_BYTES_PER_TB = DEFAULT_PAYLOAD_CAPACITY - HEADER_SIZE


def jpeg_capture_profile(jpeg_tbs: int = 1) -> dict:
    """V3 capture settings. Each QPSK TB holds one canonical JPEG fragment."""
    if type(jpeg_tbs) is not int or jpeg_tbs not in (1, 2):
        raise ValueError('jpeg_tbs must be 1 or 2')
    width, height = (160, 90) if jpeg_tbs == 1 else (224, 126)
    return dict(jpeg_tbs=jpeg_tbs, max_bytes=jpeg_tbs * QPSK_JPEG_BYTES_PER_TB,
                bytes_per_tb=QPSK_JPEG_BYTES_PER_TB, width=width, height=height)


class CameraIngress:
    def __init__(self, root: Path, *, max_frames=256, max_bytes=64 * 1024 * 1024):
        self.root, self.max_frames, self.max_bytes = root, max_frames, max_bytes
        self.lock = threading.Lock()
        self.pending = deque(maxlen=2)
        self.replacement_log = None
        self.accepted = self.dropped = self.total_bytes = 0
        self.latest = None
        self.last_ids = {}
        self.last_accept_ns = 0
        self.consumed = 0
        self.consumer = 'NOT_CONNECTED_REQUIRES_BOUNDED_RF_AUTHORIZATION'
        self.host_input_sealed = False
        self.writer = camera_writer(root,PROJECT/'results')

    def enable_latest(self, replacement_log):
        """V3 has one volatile pending slot. Other ingress modes retain eager spooling."""
        with self.lock:
            if self.accepted:
                raise RuntimeError('configure the pending slot before serving')
            self.pending = deque(maxlen=1)
            self.replacement_log = Path(replacement_log)

    def _persist(self, record, jpeg):
        root = self.root / record['source_id'] / f"{record['camera_frame_id']:016d}"
        blocks = pack_frame_tbs(record['frame_id'], record['camera_unix_ns'], jpeg)
        tb_paths = [root / f'TB_{i:04d}.tb' for i in range(len(blocks))]
        self.writer.write([(root/'camera.jpg', jpeg), *zip(tb_paths, blocks)])
        if self.replacement_log is None:
            record['host_received_monotonic_ns'] = time.monotonic_ns()  # original eager-spool boundary
        frame = dict(record, jpeg=descriptor(root/'camera.jpg'),
                     transport_blocks=[descriptor(path) for path in tb_paths])
        if frame['jpeg']['sha256'] != record['jpeg_sha256']:
            raise ValueError('persisted JPEG identity mismatch')
        path = root/'FRAME.json'
        atomic_json(path, frame)
        return path, frame

    def _record_replacement(self, old, replaced_ns):
        row = {k: old[k] for k in ('source_id', 'camera_frame_id', 'frame_id', 'jpeg_sha256',
                                   'host_received_monotonic_ns')}
        row['replaced_ns'] = replaced_ns
        data = (json.dumps(row, separators=(',', ':'))+'\n').encode()
        with self.replacement_log.open('ab', buffering=0) as stream:
            begin = stream.tell()
            try:
                if stream.write(data) != len(data):
                    raise OSError('incomplete replacement receipt')
            except OSError:
                stream.truncate(begin)
                raise

    def finish_latest(self):
        """Seal the lightweight ledger once, and identify any last unclaimed frame."""
        with self.lock:
            if self.replacement_log.is_file():
                with self.replacement_log.open('rb') as stream:
                    os.fsync(stream.fileno())
                directory = os.open(self.replacement_log.parent, os.O_RDONLY | os.O_DIRECTORY)
                try: os.fsync(directory)
                finally: os.close(directory)
            return self.latest if self.pending else None

    def submit(self, jpeg: bytes, *, source_id: str, frame_id: int, camera_unix_ns: int,
               camera_performance_ms: float, received_ns=None) -> dict:
        arrival = time.monotonic_ns() if received_ns is None else received_ns
        if not re.fullmatch(r'[A-Za-z0-9_-]{8,64}', source_id) or \
           type(frame_id) is not int or not 0 <= frame_id < 2**53 or \
           type(camera_unix_ns) is not int or not 0 < camera_unix_ns < 2**64:
            raise ValueError('invalid camera identity/time')
        if not 4 <= len(jpeg) <= 512 * 1024 or not jpeg.startswith(b'\xff\xd8') or not jpeg.endswith(b'\xff\xd9'):
            raise ValueError('JPEG outside ingress bounds')
        import math
        if not math.isfinite(camera_performance_ms) or camera_performance_ms < 0:
            raise ValueError('invalid browser monotonic time')
        with Image.open(io.BytesIO(jpeg)) as image:
            if image.format != 'JPEG' or image.width > 1920 or image.height > 1080:
                raise ValueError('JPEG dimensions exceed 1920x1080')
            image.verify()
        with self.lock:
            if source_id not in self.last_ids and len(self.last_ids) >= 4:
                raise ValueError('camera source limit reached')
            if frame_id <= self.last_ids.get(source_id, -1):
                raise ValueError('camera frame replay/reorder')
            if self.accepted >= self.max_frames or self.total_bytes + len(jpeg) > self.max_bytes:
                raise OverflowError('camera spool budget exhausted; start a fresh bounded session')
            if time.monotonic_ns() - self.last_accept_ns < 50_000_000:
                raise OverflowError('camera ingress limited to 20 fps')
            root = self.root / source_id / f'{frame_id:016d}'
            if root.exists():raise FileExistsError(root)
            # One wire frame namespace per Host session. Browser-local IDs can
            # restart or overlap between cameras and are retained separately.
            wire_frame_id = self.accepted + 1
            record = dict(schema='HELIX_CAMERA_FRAME_V1', source_id=source_id, frame_id=wire_frame_id,
                          camera_frame_id=frame_id,
                          camera_unix_ns=camera_unix_ns, camera_performance_ms=camera_performance_ms,
                          camera_clock='browser Date.now/performance.now; unsynchronized with Host',
                          host_received_monotonic_ns=arrival,
                          jpeg_sha256=hashlib.sha256(jpeg).hexdigest(), size_bytes=len(jpeg),
                          state='PREVIEW_ONLY_HOST_TX_INPUT_SEALED' if self.host_input_sealed else 'QUEUED_HOST_ONLY_RF_NOT_SENT',
                          rf_transmitted=False)
            if self.replacement_log is None:
                _, entry = self._persist(record, jpeg)
            else:
                entry = dict(record, pending_jpeg=jpeg)
            if len(self.pending) == self.pending.maxlen:
                if self.replacement_log is not None:
                    self._record_replacement(self.pending[0], time.monotonic_ns())
                self.dropped += 1
            self.pending.append(entry)
            self.accepted += 1
            self.total_bytes += len(jpeg)
            self.last_ids[source_id] = frame_id
            self.last_accept_ns = time.monotonic_ns()
            self.latest = record.copy()
            return self.latest

    def claim_pending(self):
        with self.lock:
            if not self.pending: return None
            self.consumed += 1
            return self.pending.popleft()

    def persist_claim(self, frame):
        if self.replacement_log is not None:
            jpeg = frame.pop('pending_jpeg')
            path, _ = self._persist(frame, jpeg)
            return path
        return self.root / frame['source_id'] / f"{frame['camera_frame_id']:016d}" / 'FRAME.json'

    def take_pending(self) -> Path | None:
        frame = self.claim_pending()
        return self.persist_claim(frame) if frame else None

    def connect_host_loopback(self):
        with self.lock:self.consumer='HOST_RUNTIME_ENCODER_SYNTHETIC_LOOPBACK_ONLY'

    def connect_p3(self, mode):
        with self.lock:
            self.consumer = 'P3_CAMERA_' + mode

    def seal_host_input(self):
        with self.lock:
            self.host_input_sealed=True
            self.consumer='HOST_RUNTIME_INPUT_SEALED_PREVIEW_UPLOAD_ONLY'

    def status(self) -> dict:
        with self.lock:
            return dict(accepted=self.accepted, dropped_before_tx=self.dropped, pending=len(self.pending),
                        jpeg_bytes=self.total_bytes, latest=self.latest, rf_transmitted=0,
                        limit_frames=self.max_frames, limit_jpeg_bytes=self.max_bytes,
                        consumed_by_host_encoder=self.consumed,tx_adapter=self.consumer,host_input_sealed=self.host_input_sealed)
