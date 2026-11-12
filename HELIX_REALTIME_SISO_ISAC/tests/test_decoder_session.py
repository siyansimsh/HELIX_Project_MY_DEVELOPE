"""Controller admission only; real MATLAB execution has separate receipts."""
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from helix_isac.communication import decoder_session as module
from helix_isac.communication.decoder_core import DecodeSource
from helix_isac.capture.native import validate_input
from helix_isac.storage import PROJECT,descriptor,atomic_json,load


class DecoderAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=PROJECT/'results/native_capture_input_002.json'
        cls.capture=validate_input(cls.path)
        cls.sources=[DecodeSource(x['capture_id'],cls.capture['source_kind'],x['raw'],
            x['expected_tb_post_decode']['sha256'],x['expected_jpeg_post_decode'],
            x['expected_frame_id'],x['expected_p0_chunk_index']) for x in cls.capture['inputs']]

    def create(self,root):
        return module.FiniteDecoderSession(self.sources,self.capture['profile'],root/'results/test',
            documents=dict(capture_input=descriptor(self.path)))

    def test_no_raw_or_job_is_staged_before_ready(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(module,'PROJECT',Path(directory)):
            session=self.create(Path(directory))
            with self.assertRaisesRegex(RuntimeError,'not accepting'):session.publish(self.sources[0])
            self.assertFalse((session.root/'jobs').exists())
            self.assertFalse(list((session.root/'ipc').glob('JOB_*.json')))
            session.close()

    def test_out_of_order_source_rejected_before_staging(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(module,'PROJECT',Path(directory)):
            session=self.create(Path(directory));session.ready=True  # Fake worker boundary, no process.
            with self.assertRaisesRegex(ValueError,'bound source or order'):session.publish(self.sources[1])
            self.assertEqual(session.submitted,0);self.assertFalse((session.root/'jobs').exists())
            session.close()

    def test_backpressure_preserves_two_jobs_without_silent_drop(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(module,'PROJECT',Path(directory)):
            session=self.create(Path(directory));session.ready=True  # Admission fixture only.
            for source in self.sources:session.publish(source)
            with self.assertRaises(module.DecoderBackpressure):session.publish(self.sources[0])
            self.assertEqual((session.submitted,session.in_flight),(2,2))
            with self.assertRaisesRegex(ValueError,'unsubmitted or unconsumed'):session.finish()
            session.close();receipt=load(session.root/'DECODE_RECEIPT.json')
            self.assertEqual(receipt['completed_jobs'],[])
            self.assertEqual(receipt['unconsumed_jobs'],2)

    def test_global_stop_between_construction_and_start_prevents_child(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(module,'PROJECT',Path(directory)), \
             patch.object(module.subprocess,'Popen') as popen:
            root=Path(directory);(root/'state/runtime').mkdir(parents=True)
            session=self.create(root)
            atomic_json(root/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=time.monotonic_ns()))
            with self.assertRaises(module.DecoderStopped):session.start()
            popen.assert_not_called()
            receipt=load(session.root/'DECODE_RECEIPT.json')
            self.assertEqual(receipt['status'],'STOPPED_BY_REQUEST')
            self.assertEqual(receipt['submitted_jobs'],0)

    def test_requested_stop_does_not_hide_an_existing_worker_failure(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(module,'PROJECT',Path(directory)):
            session=self.create(Path(directory))
            atomic_json(session.root/'WORKER_EXIT.json',dict(status='STOP_FAILED',
                error_identifier='HELIX:ISAC:DecodeFailed'))
            session.request_stop();session.close()
            receipt=load(session.root/'DECODE_RECEIPT.json')
            self.assertEqual(receipt['status'],'FAILED')
            self.assertIn('DecodeFailed',receipt['failure_reason'])


class DecoderExecutionTests(unittest.TestCase):
    def test_real_matlab_ready_window_and_complete_frames(self):
        root=PROJECT/'results/decoder_session_001'
        receipt=load(root/'decoder/DECODE_RECEIPT.json')
        events=load(root/'decoder/CONTROLLER_EVENTS.json')['events']
        self.assertEqual(events[0]['event'],'READY_OBSERVED')
        self.assertEqual([e['event'] for e in events[:4]],
            ['READY_OBSERVED','JOB_PUBLISHED','JOB_PUBLISHED','JOB_VALIDATED_AND_ACKED'])
        self.assertTrue(all(a['host_monotonic_ns']<=b['host_monotonic_ns'] for a,b in zip(events,events[1:])))
        self.assertEqual(receipt['admission']['peak_in_flight'],2)
        self.assertEqual(receipt['frame_assembly']['frames_complete'],2)
        self.assertEqual([row['frame_state'] for row in receipt['completed_jobs']],['PENDING','PENDING','COMPLETE']*2)

    def test_real_ready_stop_has_no_submitted_or_crc_jobs(self):
        receipt=load(PROJECT/'results/decoder_session_stop_ready_001/decoder/DECODE_RECEIPT.json')
        self.assertEqual(receipt['status'],'STOPPED_BY_REQUEST')
        self.assertEqual((receipt['submitted_jobs'],receipt['unsubmitted_jobs']),(0,6))
        self.assertEqual(receipt['completed_jobs'],[])

    def test_real_pending_stop_preserves_one_accepted_and_one_unconsumed(self):
        root=PROJECT/'results/decoder_session_stop_pending_001/decoder'
        receipt=load(root/'DECODE_RECEIPT.json')
        self.assertEqual(receipt['status'],'STOPPED_BY_REQUEST')
        self.assertEqual((receipt['submitted_jobs'],receipt['unsubmitted_jobs'],receipt['unconsumed_jobs']),(2,4,1))
        self.assertEqual(len(receipt['completed_jobs']),1)
        self.assertTrue(receipt['completed_jobs'][0]['crc_pass'])
        self.assertFalse((root/'ipc/JOB_002.json').exists())
        self.assertFalse((root/'frames').exists())

    def test_actual_cli_operator_stop_is_witnessed(self):
        root=PROJECT/'results/decoder_session_operator_stop_001'
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        self.assertEqual(load(root/'decoder/DECODE_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        self.assertTrue(load(root/'decoder/PROCESS_TERMINAL.json')['observed_terminal'])

    def test_saved_rf_serial_wrapper_keeps_historical_denominator(self):
        receipt=load(PROJECT/'results/persistent_decode_004/DECODE_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual((receipt['jobs'],receipt['distinct_historical_acquisitions']),(2,1))
        self.assertEqual(receipt['frame_assembly']['frames_complete'],1)
        self.assertEqual(receipt['admission']['peak_in_flight'],1)
