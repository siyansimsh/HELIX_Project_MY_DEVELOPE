"""Runtime admission faults and actual browser/MATLAB/native artifacts."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from helix_isac.communication import encoder_session as encoder
from helix_isac.communication.decoder_session import FiniteDecoderSession
from helix_isac.communication.camera import CameraIngress
from helix_isac.communication.worker_overlay import dynamic_decoder_worker
from helix_isac.communication.trace import verify_runtime_display,verify_display_trace
from helix_isac.capture.runtime import validate_session,validate_capture
from helix_isac.storage import PROJECT,atomic_json,checked,descriptor,load


class RuntimeAdmissionTests(unittest.TestCase):
    profile=PROJECT/'results/camera_encode_001/plan/plan.json'
    frame=PROJECT/'results/multitb_camera_001/camera/HOST_SYNTH_MULTI_TB/0000000000000001/FRAME.json'

    def make(self,base,**kw):
        return encoder.RuntimeEncoderSession(self.profile,base/'results/encoder',**kw)

    def test_no_camera_payload_is_staged_before_encoder_ready(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            s=self.make(Path(d))
            self.assertEqual(load(s.root/'SOURCE_IDENTITY.json')['source_frames_prebound'],0)
            with self.assertRaisesRegex(RuntimeError,'not accepting'):s.publish(self.frame)
            self.assertFalse((s.root/'inputs').exists());self.assertFalse(list((s.root/'ipc').iterdir()));s.close()

    def test_oversized_frame_does_not_partially_admit_tbs(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            s=self.make(Path(d),max_tbs=2);s.ready=True  # Admission boundary only, no MATLAB.
            with self.assertRaises(encoder.EncoderBudget):s.publish(self.frame)
            self.assertEqual((s.submitted,s.submitted_tbs),(0,0));self.assertFalse((s.root/'inputs').exists());s.close()

    def test_one_frame_window_preserves_first_admission(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            s=self.make(Path(d));s.ready=True  # Fake readiness for file-admission unit test.
            s.publish(self.frame);pin=descriptor(s.root/'ipc/ADMIT_000.json')
            with self.assertRaises(encoder.EncoderBackpressure):s.publish(self.frame)
            self.assertEqual((s.submitted,s.submitted_tbs),(1,3));self.assertEqual(descriptor(s.root/'ipc/ADMIT_000.json'),pin)
            s.close()

    def test_large_valid_ingress_frame_is_a_whole_budget_rejection_not_worker_failure(self):
        import io
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            root=Path(d);camera=CameraIngress(root/'camera')
            image=Image.fromarray(np.random.default_rng(4900).integers(0,256,(360,640,3),dtype=np.uint8))
            out=io.BytesIO();image.save(out,format='JPEG',quality=95)
            camera.submit(out.getvalue(),source_id='LARGE_CAMERA_FRAME',frame_id=1,camera_unix_ns=1,camera_performance_ms=1)
            path=camera.take_pending();self.assertGreater(len(load(path)['transport_blocks']),64)
            s=self.make(root);s.ready=True  # Admission only; no MATLAB process.
            with self.assertRaises(encoder.EncoderBudget):s.publish(path)
            self.assertEqual((s.submitted,s.submitted_tbs),(0,0));self.assertFalse((s.root/'inputs').exists());s.close()

    def test_global_stop_before_encoder_admission_never_spawns_matlab(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)),patch.object(encoder.subprocess,'Popen') as popen:
            base=Path(d);(base/'state/runtime').mkdir(parents=True);s=self.make(base)
            atomic_json(base/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=time.monotonic_ns()))
            with self.assertRaises(encoder.EncoderStopped):s.start()
            popen.assert_not_called();self.assertEqual(load(s.root/'ENCODE_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')

    def test_worker_failure_survives_later_operator_abort(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            s=self.make(Path(d));s.requested_stop=True
            atomic_json(s.root/'WORKER_EXIT.json',dict(status='STOP_FAILED',error_identifier='HELIX:Encoder:BadJob'))
            s.close();self.assertEqual(load(s.root/'ENCODE_RECEIPT.json')['status'],'FAILED')

    def test_future_admission_epoch_cannot_bypass_a_current_stop(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            with self.assertRaisesRegex(ValueError,'admission epoch'):
                self.make(Path(d),admission_started_ns=time.monotonic_ns()+10**12)

    def test_generated_runtime_protocol_preserves_canonical_dsp_bytes(self):
        canonical=(PROJECT.parent/'matlab/helix_isac_stream_worker.m').read_text();anchor='function decoder = build_decoder'
        with tempfile.TemporaryDirectory() as d:
            target=dynamic_decoder_worker(Path(d)/'overlay');candidate=target.read_text()
            self.assertEqual(candidate.split(anchor,1)[1].split('\nfunction finished=await_runtime',1)[0],canonical.split(anchor,1)[1])

    def test_camera_pending_transfer_has_an_explicit_consumption_denominator(self):
        with tempfile.TemporaryDirectory() as d:
            camera=CameraIngress(Path(d));camera.connect_host_loopback();frame=load(self.frame)
            camera.submit(checked(frame['jpeg']).read_bytes(),source_id='TEST_CAMERA_RUNTIME',frame_id=7,
                camera_unix_ns=1,camera_performance_ms=1)
            path=camera.take_pending();self.assertEqual(load(path)['camera_frame_id'],7)
            self.assertIsNone(camera.take_pending());state=camera.status()
            self.assertEqual((state['accepted'],state['consumed_by_host_encoder'],state['pending'],state['dropped_before_tx']),(1,1,0,0))


class RuntimeArtifactTests(unittest.TestCase):
    def test_six_runtime_frames_are_decoded_but_only_five_have_onload_reports(self):
        root=PROJECT/'results/runtime_camera_001'
        with self.assertRaisesRegex(ValueError,'denominator mismatch'):
            verify_display_trace(root/'decoder/DECODE_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual(result['status'],'PASS_WITH_DISPLAY_SKIPS')
        self.assertEqual((result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),(6,6,6,5))
        self.assertEqual(result['no_onload_report_frame_ids'],[16])

    def test_runtime_multitb_keeps_all_nine_fragments_and_three_actual_onloads(self):
        root=PROJECT/'results/runtime_camera_multitb_001'
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['status'],result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),('PASS',9,9,3,3))
        self.assertTrue(all(len(x['frame_sources'])==3 for x in result['displayed_frames']))
        self.assertTrue(all(x['tb_count']==3 for x in result['camera_ingress']))
        self.assertEqual(load(root/'success/native_run/NATIVE_RECEIPT.json')['runtime_admitted'],9)
        self.assertEqual(load(root/'decoder/DECODE_RECEIPT.json')['admission']['job_capacity'],12)

    def test_runtime_session_cannot_be_relabelled_as_saved_rf(self):
        original=load(PROJECT/'results/runtime_camera_multitb_001/RUNTIME_SESSION.json')
        with tempfile.TemporaryDirectory() as d:
            original['source_kind']='SAVED_RF_REPLAY';p=Path(d)/'SESSION.json';atomic_json(p,original)
            with self.assertRaisesRegex(ValueError,'synthetic runtime'):validate_session(p)

    def test_equal_jpeg_does_not_allow_a_different_runtime_capture_batch(self):
        original=load(PROJECT/'results/runtime_camera_multitb_001/CAPTURE_INPUT.json')
        with tempfile.TemporaryDirectory() as d:
            original['inputs'][0]['capture_id']='NATIVE_LOOPBACK_DIFFERENT_G0';p=Path(d)/'CAPTURE.json';atomic_json(p,original)
            with self.assertRaisesRegex(ValueError,'final source reconciliation'):validate_capture(p)

    def test_camera_identity_in_completed_job_cannot_be_changed(self):
        original=load(PROJECT/'results/runtime_camera_multitb_001/encoder/ENCODE_JOB_000.json')
        with tempfile.TemporaryDirectory() as d:
            original['job']['frame']['frame_id']+=100;p=Path(d)/'JOB.json';atomic_json(p,original)
            with self.assertRaisesRegex(ValueError,'camera/encoder identity'):encoder.validate_encoded_job(p)

    def test_actual_four_actor_stop_preserves_unconsumed_and_unadmitted_denominators(self):
        root=PROJECT/'results/runtime_camera_stop_001'
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        decoder=load(root/'decoder/DECODE_RECEIPT.json')
        self.assertEqual((decoder['status'],decoder['submitted_jobs'],len(decoder['completed_jobs']),
            decoder['unconsumed_jobs'],decoder['unadmitted_job_capacity']),('STOPPED_BY_REQUEST',2,1,1,10))
        for path in ['encoder','decoder','chrome','success']:
            terminal=load(root/path/'PROCESS_TERMINAL.json');process=load(root/path/'PROCESS.json')
            self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['process_identity'],process['process_identity'])

    def test_actual_idle_cli_stop_has_zero_camera_encode_decode_or_measured_tx(self):
        root=PROJECT/'results/runtime_camera_idle_stop_001'
        runtime=load(root/'RUNTIME_RECEIPT.json');native=load(root/'success/native_run/NATIVE_RECEIPT.json')
        self.assertEqual(runtime['status'],'STOPPED_BY_REQUEST')
        self.assertEqual((runtime['encoder_submitted'],runtime['tx_grids_admitted'],runtime['submitted'],runtime['validated']),(0,0,0,0))
        self.assertEqual((native['tx_reservations'],native['completed_grids']),(1,0))  # Priming only.
        self.assertFalse(list((root/'success/native_run').glob('Grid_*.bin')))

    def test_controller_fault_is_preserved_after_native_cleanly_stops_with_peer_alive(self):
        root=PROJECT/'results/runtime_camera_fault_001'
        receipt=load(root/'RUNTIME_RECEIPT.json');native=load(root/'success/native_run/NATIVE_RECEIPT.json')
        self.assertEqual(receipt['status'],'FAILED');self.assertIn('CONTROLLED_CONTROLLER_FAULT',receipt['failure'])
        self.assertEqual((native['status'],native['first_error'],native['cleanup_error']),('STOPPED_BY_REQUEST','',''))
        self.assertIs(load(root/'success/EMULATOR_RECEIPT.json')['rx_enabled_after'],False)
        self.assertFalse(load(root/'dashboard/SERVICE_CLOSE.json')['http_thread_alive'])

    def test_native_runtime_fault_boundaries_never_send_an_unadmitted_measured_grid(self):
        root=PROJECT/'results/runtime_native_boundaries_001';tests=load(root/'RUNTIME_NATIVE_TESTS.json')
        self.assertEqual((tests['status'],len(tests['scenarios'])),('PASS',9))
        for row in tests['scenarios']:
            native=load(checked(row['native_receipt']))
            if row['scenario']!='two_jobs_then_early_end':
                self.assertEqual((native['trigger_tx_calls'],native['trigger_rx_calls']),(1,0))

    def test_actual_matlab_early_end_empty_end_and_legacy_v1_are_normal_exits(self):
        root=PROJECT/'results/runtime_encoder_protocol_001';tests=load(root/'RUNTIME_ENCODER_TESTS.json')
        self.assertEqual((tests['status'],len(tests['scenarios'])),('PASS',3))
        for row in tests['scenarios']:
            terminal=load(checked(row['terminal']));self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
