from pathlib import Path
from dataclasses import replace
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.capture.stream_plan import create_plan,validate_plan,validate_grid,reconcile
from helix_isac.capture.native import capture_grid
from helix_isac.capture.replay import read_manifest
from helix_isac.communication.trace import verify_display_trace
from helix_isac.communication.decoder_core import DecodeSource,validate_sources
from helix_isac.communication import decoder_session as decoder
from helix_isac.communication.encoded import encoded_transactions
from helix_isac.storage import PROJECT,atomic_bytes,atomic_json,checked,descriptor,load

PROFILE=PROJECT/'results/camera_encode_001/plan/plan.json'
ENCODER=PROJECT/'results/multitb_encode_001/ENCODE_RECEIPT.json'
BINARY=PROJECT/'results/stream_native_build_001/isac_native_loopback'


def fixture(root,binary=BINARY,peer='127.0.0.1'):
    profile=load(PROFILE);transactions=encoded_transactions(ENCODER)
    atomic_json(root/'CONFIG.json',dict(mode='SYNTHETIC_UDP_LOOPBACK_ONLY',peer_ip=peer,
        max_seconds=60,data_port=20001,control_port=20002,metadata_port=20003,
        priming=descriptor(checked(profile['resolved']['artifacts']['canonical_waveform.bin'],PROFILE.parent)),
        ssb=descriptor(checked(profile['resolved']['artifacts']['ssb.txt'],PROFILE.parent)),
        measured=[x['tx_waveform'] for x in transactions],credits=dict(window=2,timeout_ms=15000)))
    path=root/'PLAN.json'
    return path,create_plan(root/'CONFIG.json',PROFILE,ENCODER,binary,path)


class StreamPlanTests(unittest.TestCase):
    def test_preflight_accepts_future_raw_without_creating_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path,plan=fixture(root)
            self.assertEqual(validate_plan(path),plan)
            sources=[DecodeSource(x['capture_id'],plan['source_kind'],x['raw'],x['expected_tb_post_decode']['sha256'],
                x['expected_jpeg_post_decode'],x['expected_frame_id'],x['expected_p0_chunk_index']) for x in plan['inputs']]
            with patch.object(decoder,'PROJECT',root):
                session=decoder.FiniteDecoderSession(sources,plan['profile'],root/'results/test',documents=dict(stream_plan=descriptor(path)))
                self.assertEqual(len(session.sources),6)
                self.assertTrue(all(not Path(s.raw['path']).exists() for s in sources))
                session.close()
            self.assertFalse((root/'native_run').exists())

    def test_expected_model_does_not_substitute_for_missing_received_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path,_=fixture(root)
            with self.assertRaises(FileNotFoundError):validate_grid(path,0)
            self.assertFalse((root/'native_run').exists())

    def test_physical_endpoint_rejected_before_input_prediction(self):
        with tempfile.TemporaryDirectory() as directory,self.assertRaisesRegex(ValueError,'literal synthetic loopback'):
            fixture(Path(directory),peer='192.0.2.1')

    def test_old_binary_without_credit_contract_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory,self.assertRaisesRegex(ValueError,'CREDIT_WINDOW_V1'):
            fixture(Path(directory),binary=PROJECT/'results/native_build_005/isac_native_loopback')

    def test_expected_raw_hash_cannot_be_relabelled(self):
        with tempfile.TemporaryDirectory() as directory:
            path,plan=fixture(Path(directory));plan['inputs'][0]['raw']['sha256']='0'*64;atomic_json(path,plan)
            with self.assertRaisesRegex(ValueError,'pinned static bindings'):validate_plan(path)

    def test_final_capture_from_other_session_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path,_=fixture(Path(directory))
            with self.assertRaisesRegex(ValueError,'different stream batch'):
                reconcile(path,PROJECT/'results/multitb_capture_input_001.json')

    def test_future_grid_plan_cannot_be_used_as_saved_rf_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path,plan=fixture(Path(directory));item=plan['inputs'][0]
            source=DecodeSource(item['capture_id'],'SAVED_RF_REPLAY',item['raw'],None,None,None)
            with self.assertRaisesRegex(ValueError,'requires synthetic UDP source kind'):
                validate_sources([source],plan['profile'],dict(stream_plan=descriptor(path)))


class StreamOverlapEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/stream_overlap_001'

    def test_final_native_capture_and_streamed_decode_reconcile(self):
        capture=reconcile(self.root/'STREAM_PLAN.json',self.root/'CAPTURE_INPUT.json')
        observations=read_manifest(self.root/'decoder/REPLAY_MANIFEST.json')
        self.assertEqual(len(capture['inputs']),6)
        self.assertTrue(all(x.crc_pass and x.source_kind=='SYNTHETIC_UDP_LOOPBACK' for x in observations))
        self.assertEqual([x.frame_state for x in observations],['PENDING','PENDING','COMPLETE']*2)
        native=load(self.root/'success/native_run/NATIVE_RECEIPT.json')
        self.assertEqual((native['credit_window'],native['credits_accepted'],native['tx_reservations']),(2,4,7))
        self.assertEqual(load(self.root/'decoder/WORKER_EXIT.json')['accepted_count'],6)

    def test_first_frame_causes_credit_before_later_native_capture(self):
        proof=load(self.root/'FIRST_FRAME_BEFORE_FINAL_CAPTURE.json')
        self.assertTrue(proof['native_observed_running'])
        self.assertEqual(proof['native_identity'],load(self.root/'success/PROCESS.json')['process_identity'])
        self.assertIn(5,proof['unpublished_grid_ordinals'])
        credit=load(self.root/'success/CREDIT_2.json')
        self.assertEqual(checked(credit['decoder_ack']),self.root/'decoder/ipc/ACK_002.json')
        self.assertEqual(credit['decode_job_id'],load(self.root/'decoder/DECODE_RECEIPT.json')['completed_jobs'][2]['decode_job_id'])
        paths=sorted((self.root/'success/native_run').glob('EVENT_*.json'),key=lambda p:int(p.stem.split('_')[1]))
        events=[load(p) for p in paths]
        accepted=next(i for i,e in enumerate(events) if e['event']=='CREDIT_ACCEPTED' and e['ordinal']==2)
        later=next(i for i,e in enumerate(events) if e['event']=='TX_RESERVATION' and e['role']=='MEASURED_4')
        self.assertLess(accepted,later)  # Protocol order, not cross-clock timestamp matching.

    def test_operator_stop_ends_both_actors_without_later_grids(self):
        root=PROJECT/'results/stream_overlap_stop_001'
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        self.assertEqual(load(root/'OVERLAP_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        self.assertEqual(load(root/'decoder/DECODE_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        native=load(root/'success/native_run/NATIVE_RECEIPT.json')
        self.assertEqual(native['status'],'STOPPED_BY_REQUEST')
        self.assertFalse((root/'success/native_run/Grid_4.json').exists())
        self.assertFalse((root/'success/CREDIT_2.json').exists())
        self.assertFalse((root/'decoder/frames/frame_2.jpg').exists())
        for branch in ['decoder','success']:
            self.assertTrue(load(root/branch/'PROCESS_TERMINAL.json')['observed_terminal'])
        self.assertFalse(load(root/'success/EMULATOR_RECEIPT.json')['rx_enabled_after'])

    def test_actual_chrome_receipt_binds_this_finished_stream_batch(self):
        result=verify_display_trace(self.root/'decoder/DECODE_RECEIPT.json',
            PROJECT/'results/stream_overlap_browser_001/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['frames']),(6,6,2))
        self.assertEqual([len(f['frame_sources']) for f in result['displayed_frames']],[3,3])

    def test_complete_model_bytes_do_not_override_transport_or_p3_failure(self):
        transactions=encoded_transactions(ENCODER)
        with tempfile.TemporaryDirectory() as directory:
            run=Path(directory);(run/'native_run').mkdir()
            grid=load(self.root/'success/native_run/Grid_0.json')
            raw=run/'native_run/Grid_0.bin';atomic_bytes(raw,checked(grid['raw']).read_bytes())
            grid['raw']=descriptor(raw)
            for field,value in [('p3_output_complete',False),('transport_status','timeout_partial')]:
                bad=dict(grid);bad[field]=value;atomic_json(run/'native_run/Grid_0.json',bad)
                with self.subTest(field=field),self.assertRaisesRegex(ValueError,'transport/completion/clock'):
                    capture_grid(descriptor(self.root/'success/CONFIG.json'),run,0,transactions[0])

    def test_stream_cannot_finish_without_final_native_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path,plan=fixture(root)
            sources=[DecodeSource(x['capture_id'],plan['source_kind'],x['raw'],x['expected_tb_post_decode']['sha256'],
                x['expected_jpeg_post_decode'],x['expected_frame_id'],x['expected_p0_chunk_index']) for x in plan['inputs']]
            with patch.object(decoder,'PROJECT',root):
                session=decoder.FiniteDecoderSession(sources,plan['profile'],root/'results/test',documents=dict(stream_plan=descriptor(path)))
                session.ready=True;session.submitted=6  # Completion guard fixture, no MATLAB process.
                with self.assertRaisesRegex(ValueError,'reconciled final native capture'):session.finish()
                session.close()
