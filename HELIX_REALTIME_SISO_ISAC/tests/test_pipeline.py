"""Behavioral gates: saved identity, camera/RF separation and bounded flow."""
from __future__ import annotations
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
import numpy as np
from PIL import Image
from helix_isac.backend.pipeline import Pipeline
from helix_isac.capture.replay import import_single, read_entry
from helix_isac.communication.camera import CameraIngress
from helix_isac.storage import REPO, atomic_bytes, atomic_json, descriptor, load
from helix_isac.transport.queues import LatestQueue
from tools.helix_isac_demo.framing import FrameAssembler, validated_fragment_payload
from tools.helix_isac_demo.burst_wire import FiniteTransferCollector

BASELINE = REPO / 'results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json'


def jpeg_bytes():
    data = io.BytesIO()
    Image.new('RGB', (160, 90), '#285668').save(data, format='JPEG')
    return data.getvalue()


def wait_for(predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('deadline expired')
        time.sleep(.01)


class SavedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.manifest = import_single(BASELINE, cls.root / 'manifest.json')
        cls.entry = cls.manifest['entries'][0]
        cls.obs = read_entry(cls.entry)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_saved_rf_chain(self):
        self.assertEqual(self.obs.grid.shape, (1740, 14))
        self.assertEqual(self.obs.frame_sha256, 'c440320f9b610aa20030bb48ca14a9e4590556e34130b940f7268b5f33f3f1e8')
        self.assertEqual(self.obs.raw_sha256, '9a68cc4ff5c632035de25aabfe704262c460070a0e29090fbd4459d2e9100d72')
        self.assertEqual(set(np.diff(self.obs.subcarriers)), {1, 5})

    def test_raw_mutation_rejected(self):
        raw = self.root / 'corrupt.raw'
        data = bytearray(Path(self.entry['raw']['path']).read_bytes())
        data[100] ^= 1
        raw.write_bytes(data)
        entry = dict(self.entry, raw=dict(self.entry['raw'], path=str(raw)))
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            read_entry(entry)

    def test_raw_relabel_rejected_even_with_updated_sha(self):
        raw = self.root / 'corrupt.raw'
        data = bytearray(Path(self.entry['raw']['path']).read_bytes()); data[1] ^= 1
        raw.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'raw/source/packet'):
            read_entry(dict(self.entry, raw=descriptor(raw)))

    def test_cfr_wrong_product_rejected(self):
        entry = dict(self.entry, dmrs=self.entry['jpeg'])
        with self.assertRaisesRegex(ValueError, 'CFR/source'):
            read_entry(entry)

    def test_crc_fail_delivers_no_jpeg_but_keeps_rf_view(self):
        original = load(Path(self.entry['analysis_summary']['path']))
        from copy import deepcopy
        original = deepcopy(original)
        packet = original['packets'][0]
        packet.update(crc_pass=False, nr_tb_crc_pass=False, nr_tb_crc_remainder=1,
                      code_block_crc_errors=[1, 0, 0])
        packet.pop('decoded_tb')
        summary = self.root / 'crc_fail_summary.json'
        atomic_json(summary, original)
        obs = read_entry(dict(self.entry, analysis_summary=descriptor(summary)))
        self.assertFalse(obs.crc_pass)
        self.assertIsNone(obs.jpeg)
        self.assertEqual(len(obs.cfr), 580)

    def test_browser_identity_must_match(self):
        pipeline = Pipeline(self.root, 'test')
        pipeline._communication(type('Event', (), {'observation': self.obs})())
        with self.assertRaises(ValueError):
            pipeline.browser_display(dict(frame_id=101, raw_sha256='0'*64))

    def test_camera_does_not_refresh_rf_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline = Pipeline(Path(directory), 'test', stale_s=.01)
            pipeline.start()
            try:
                pipeline.ingest(self.obs)
                wait_for(lambda: pipeline.frame is not None and pipeline.rf_view is not None)
                before = dict(pipeline.frame)
                time.sleep(.02)
                pipeline.camera.submit(jpeg_bytes(), source_id='CAMERA_TEST', frame_id=1,
                    camera_unix_ns=12345, camera_performance_ms=12.3)
                self.assertEqual(pipeline.snapshot()['video_status'], 'STALE')
                self.assertEqual(pipeline.frame, before)
                self.assertEqual(pipeline.snapshot()['camera']['accepted'], 1)
                pipeline.ingest(self.obs)
                time.sleep(.02)
                self.assertEqual(pipeline.snapshot()['video_status'], 'STALE')
                self.assertEqual(pipeline.frame, before)
                self.assertEqual(pipeline.snapshot()['sensing']['status'], 'UNQUALIFIED')
            finally:
                self.assertEqual(pipeline.stop(), 'STOPPED')
                self.assertEqual(load(Path(directory)/'RECEIPT.json')['status'],'STOPPED')

    def test_no_rx_stays_waiting_with_camera(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline = Pipeline(Path(directory), 'no-rx')
            pipeline.camera.submit(jpeg_bytes(), source_id='CAMERA_TEST', frame_id=1,
                camera_unix_ns=12345, camera_performance_ms=12.3)
            self.assertEqual(pipeline.snapshot()['video_status'], 'WAITING')
            self.assertIsNone(pipeline.frame_bytes)


class CameraTests(unittest.TestCase):
    def test_canonical_multi_tb_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            ingress = CameraIngress(Path(directory))
            # Large enough to exercise segmentation, without depending on RF.
            data = io.BytesIO()
            rng = np.random.default_rng(5)
            Image.fromarray(rng.integers(0, 256, (180, 320, 3), dtype=np.uint8)).save(data, format='JPEG')
            jpeg = data.getvalue()
            ingress.submit(jpeg, source_id='CAMERA_ABC', frame_id=7,
                           camera_unix_ns=123456, camera_performance_ms=321)
            record = ingress.pending[-1]
            self.assertGreater(len(record['transport_blocks']), 1)
            assembler = FrameAssembler()
            result = None
            for row in record['transport_blocks']:
                result = assembler.ingest(validated_fragment_payload(Path(row['path']).read_bytes()), 1)
            self.assertEqual(result.jpeg, jpeg)
            self.assertEqual(result.frame_id, record['frame_id'])
            self.assertEqual(record['camera_frame_id'], 7)
            self.assertFalse(record['rf_transmitted'])

    def test_duplicate_source_frame_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            ingress = CameraIngress(Path(directory))
            args = dict(source_id='CAMERA_ABC', frame_id=1, camera_unix_ns=1234, camera_performance_ms=1)
            ingress.submit(jpeg_bytes(), **args)
            with self.assertRaisesRegex(ValueError, 'replay/reorder'):
                ingress.submit(jpeg_bytes(), **args)

    def test_distinct_cameras_get_distinct_wire_frame_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            ingress=CameraIngress(Path(directory))
            a=ingress.submit(jpeg_bytes(),source_id='CAMERA_AAA',frame_id=1,
                             camera_unix_ns=100,camera_performance_ms=1)
            time.sleep(.06)
            b=ingress.submit(jpeg_bytes(),source_id='CAMERA_BBB',frame_id=1,
                             camera_unix_ns=100,camera_performance_ms=1)
            self.assertNotEqual(a['frame_id'],b['frame_id'])
            self.assertEqual(a['camera_frame_id'],b['camera_frame_id'])

    def test_spool_budget_rejects_new_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            ingress = CameraIngress(Path(directory), max_frames=1)
            ingress.submit(jpeg_bytes(), source_id='CAMERA_ABC', frame_id=1,
                           camera_unix_ns=1234, camera_performance_ms=1)
            with self.assertRaises(OverflowError):
                ingress.submit(jpeg_bytes(), source_id='CAMERA_ABC', frame_id=2,
                               camera_unix_ns=1235, camera_performance_ms=2)

    def test_bad_jpeg_and_path_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            ingress = CameraIngress(Path(directory))
            for data, source in [(b'not jpeg', 'CAMERA_ABC'), (jpeg_bytes(), '../../escape')]:
                with self.assertRaises(ValueError):
                    ingress.submit(data, source_id=source, frame_id=1, camera_unix_ns=1, camera_performance_ms=1)


class TransportTests(unittest.TestCase):
    def test_backpressure_keeps_latest_two(self):
        ring = LatestQueue(2)
        for i in range(1000):
            ring.put(i)
        self.assertEqual(ring.dropped, 998)
        self.assertEqual([ring.get(), ring.get()], [998, 999])

    def test_cross_datagram_grid_boundary(self):
        grids = [bytes([i]) * 97440 for i in (1, 2)]
        stream = b''.join(grids)
        collector = FiniteTransferCollector(2, [hashlib.sha256(x).hexdigest() for x in grids])
        packets = [stream[i:i+8192] for i in range(0, len(stream), 8192)]
        self.assertEqual(len(packets), 24)
        self.assertEqual(len(packets[-1]), 6464)
        for packet in packets:
            collector.feed(packet)
        self.assertEqual(collector.finish(), grids)

    def test_missing_datagram_not_a_crc_failure(self):
        collector = FiniteTransferCollector(2)
        collector.feed(bytes(8192))
        with self.assertRaisesRegex(ValueError, 'incomplete finite transfer'):
            collector.finish()

    def test_same_length_reordered_wire_needs_identity(self):
        # RX wire has no sequence field. Only the explicitly known grid hashes
        # allow this saved-data test to reject equal-length packet reordering.
        data = bytes([1])*8192 + bytes([2])*(97440-8192)
        stream = data*2
        packets = [stream[i:i+8192] for i in range(0, len(stream), 8192)]
        packets[0], packets[1] = packets[1], packets[0]
        collector = FiniteTransferCollector(2, [hashlib.sha256(data).hexdigest()]*2)
        for packet in packets:
            collector.feed(packet)
        with self.assertRaisesRegex(ValueError, 'order/content'):
            collector.finish()


class StorageTests(unittest.TestCase):
    def test_invalid_json_does_not_replace_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'checkpoint.json'
            atomic_json(path, dict(status='VALID'))
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                atomic_json(path, dict(broken=float('nan')))
            self.assertEqual(path.read_bytes(), before)

    def test_atomic_writes_leave_no_temporary_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'checkpoint.json'
            for i in range(20):
                atomic_json(path, dict(generation=i, data='測試'*100))
            self.assertEqual(load(path)['generation'], 19)
            self.assertEqual(list(Path(directory).iterdir()), [path])
