from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from helix_isac.backend.pipeline import Pipeline,Event
from helix_isac.capture.replay import read_manifest
from helix_isac.storage import PROJECT,atomic_json,load,descriptor,checked

NATIVE=PROJECT/'results/native_decode_001/REPLAY_MANIFEST.json'


class StreamModeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native=read_manifest(NATIVE)

    def test_synthetic_decoder_stream_never_becomes_rf_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test',mode='SYNTHETIC_UDP_LOOPBACK')
            pipeline.ingest(self.native[0]);pipeline._communication(Event(self.native[0],1))
            state=pipeline.snapshot()
            self.assertEqual(state['video_status'],'SYNTHETIC_UDP_LOOPBACK')
            self.assertEqual(state['metrics']['unique_saved_acquisitions'],0)
            self.assertEqual(state['metrics']['unique_source_captures'],1)
            self.assertIsNone(state['metrics']['live_fps'])
            self.assertEqual(state['frame']['source_kind'],'SYNTHETIC_UDP_LOOPBACK')

    def test_pipeline_rejects_mixed_source_before_counting(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test')
            with self.assertRaisesRegex(ValueError,'source kind mismatch'):pipeline.ingest(self.native[0])
            self.assertEqual(pipeline.input_count,0)

    def test_manifest_cannot_relabel_native_raw_as_saved_rf(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest=load(NATIVE);manifest['mode']='SAVED_RF_REPLAY';manifest['schema']='HELIX_REALTIME_REPLAY_V1'
            manifest['historical_result']=load(PROJECT/'results/saved_004_manifest.json')['historical_result']
            path=Path(directory)/'relabel.json';atomic_json(path,manifest)
            with self.assertRaisesRegex(ValueError,'historical acquisition'):read_manifest(path)

    def test_equal_capture_document_cannot_replace_archive_batch_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);manifest=load(NATIVE)
            copied=root/'copied_input.json';atomic_json(copied,load(checked(manifest['capture_input'])))
            manifest['capture_input']=descriptor(copied)
            path=root/'manifest.json';atomic_json(path,manifest)
            with self.assertRaisesRegex(ValueError,'different capture input batch'):read_manifest(path)

    def test_repeated_decoding_does_not_increase_historical_acquisition_count(self):
        observations=read_manifest(PROJECT/'results/persistent_decode_001/REPLAY_MANIFEST.json')
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test')
            for observation in observations:pipeline.ingest(observation)
            self.assertEqual(pipeline.snapshot()['metrics']['unique_saved_acquisitions'],1)
            self.assertEqual(observations[1].frame_state,'DUPLICATE_OR_STALE')

    def test_legacy_and_config_bound_imports_count_same_capture_once(self):
        newer=read_manifest(PROJECT/'results/native_decode_002/REPLAY_MANIFEST.json')
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test',mode='SYNTHETIC_UDP_LOOPBACK')
            for observation in [*self.native,*newer]:pipeline.ingest(observation)
            self.assertEqual(pipeline.input_count,4)
            self.assertEqual(pipeline.snapshot()['metrics']['unique_source_captures'],2)

    def test_crc_pass_pending_frame_is_not_crc_gap(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test',mode='SYNTHETIC_UDP_LOOPBACK')
            pending=replace(self.native[0],jpeg=None,frame_id=None,frame_sha256=None,frame_state='PENDING')
            pipeline._communication(Event(pending,1))
            self.assertEqual([x['event'] for x in pipeline.events],['PENDING'])
            self.assertIsNone(pipeline.frame_bytes)

    def test_browser_display_requires_fragment_binding_and_finite_time(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test',mode='SYNTHETIC_UDP_LOOPBACK')
            pipeline._communication(Event(self.native[0],1))
            good=dict(pipeline.frame,client_id='BROWSER_TEST',browser_performance_ms=3.5)
            with self.assertRaisesRegex(ValueError,'all received frame fragments'):
                pipeline.browser_display(dict(good,frame_binding_sha256='0'*64))
            with self.assertRaisesRegex(ValueError,'monotonic timestamp'):
                pipeline.browser_display(dict(good,browser_performance_ms=float('nan')))
            pipeline.browser_display(good)
            self.assertEqual(pipeline.display_count,1)
