"""Exact dynamic source admission and proof after owned hot slots are retired."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.communication import rolling_decoder as rolling
from helix_isac.communication import runtime_evidence as evidence
from helix_isac.communication.decoder_core import DecodeSource
from helix_isac.capture.runtime import validate_grid
from helix_isac.capture.replay import read_manifest
from helix_isac.communication.trace import verify_runtime_display
from helix_isac.storage import PROJECT,checked,load


class RollingRuntimeAdmissionTests(unittest.TestCase):
    batch=PROJECT/'results/rolling_runtime_multitb_001'

    def source(self,index=0):
        g=validate_grid(self.batch/'RUNTIME_SESSION.json',index)
        return DecodeSource(g['capture_id'],g['source_kind'],g['raw'],g['expected_tb_post_decode']['sha256'],
            g['expected_jpeg_post_decode'],g['expected_frame_id'],g['expected_p0_chunk_index'])

    def test_runtime_starts_without_prebound_sources_and_rejects_wrong_identity_before_slot_changes(self):
        original=self.source()
        with tempfile.TemporaryDirectory() as d,patch.object(rolling,'PROJECT',Path(d)):
            s=rolling.RollingDecoderSession.from_runtime(self.batch/'RUNTIME_SESSION.json',Path(d)/'results/decoder')
            try:
                self.assertFalse(s.bound_sources);self.assertFalse(s.slot_state);s.ready=True
                variants=[replace(original,capture_id='ANOTHER_CAPTURE'),replace(original,source_kind='SAVED_RF_REPLAY'),
                    replace(original,expected_frame_id=original.expected_frame_id+1),
                    replace(original,expected_chunk_index=original.expected_chunk_index+1),
                    replace(original,expected_tb_sha256='0'*64),self.source(1)]
                for wrong in variants:
                    with self.subTest(wrong=wrong),self.assertRaisesRegex(ValueError,'exact runtime'):s.publish(wrong)
                    self.assertEqual(list((s.root/'jobs').iterdir()),[]);self.assertEqual(s.submitted,0)
            finally:s.close()

    def test_rolling_admission_cannot_extend_native_twelve_tb_budget(self):
        source=self.source()
        with tempfile.TemporaryDirectory() as d,patch.object(rolling,'PROJECT',Path(d)):
            s=rolling.RollingDecoderSession.from_runtime(self.batch/'RUNTIME_SESSION.json',Path(d)/'results/decoder')
            try:
                s.ready=True;s.submitted=12
                with self.assertRaisesRegex(ValueError,'ordinal rejected'):s.publish(source)
                self.assertFalse(s.slot_state);self.assertEqual(list((s.root/'jobs').iterdir()),[])
            finally:s.close()


class RollingRuntimeProofTests(unittest.TestCase):
    batch=PROJECT/'results/rolling_runtime_multitb_001'
    root=batch/'decoder'

    def manifest(self):return load(self.root/'REPLAY_MANIFEST.json')

    def witness(self):return load(self.root/'observations/JOB_000/WITNESS.json')

    def mocked_document(self,path,changed):
        original=evidence.load
        return patch.object(evidence,'load',side_effect=lambda p:deepcopy(changed) if Path(p)==Path(path) else original(p))

    def test_nine_actual_grids_and_three_frames_remain_replayable_after_seven_retirements(self):
        r=load(self.root/'STREAM_RECEIPT.json')
        self.assertEqual((r['status'],r['submitted_jobs'],r['crc_pass'],r['confirmed_consumed'],r['retired_generations']),('PASS',9,9,9,7))
        self.assertEqual((r['slot_count'],r['retained_generations'],r['decoder_initializations']),(2,2,1))
        observations=read_manifest(self.root/'REPLAY_MANIFEST.json')
        self.assertEqual((len(observations),sum(o.crc_pass for o in observations),sum(o.jpeg is not None for o in observations)),(9,9,3))
        index=evidence.validate_index(self.manifest(),self.root)
        self.assertLessEqual(index['proof_bytes'],index['max_proof_bytes'])

    def test_original_slot_path_cannot_substitute_for_archived_generation(self):
        w=self.witness()
        with self.assertRaisesRegex(ValueError,'identity mismatch'):checked(w['originals']['job']['observed'])
        self.assertEqual(checked(w['originals']['job']['copy']).read_bytes(),checked(w['files']['original/job.json']).read_bytes())
        self.assertEqual(load(checked(w['originals']['job']['copy']))['ordinal'],0)
        self.assertEqual(load(checked(w['worker_config']))['slot_count'],2)
        self.assertEqual(load(self.root/'jobs/SLOT_00/JOB.json')['ordinal'],8)

    def test_same_batch_actual_onloads_are_verified_after_retirement(self):
        trace=verify_runtime_display(self.batch/'RUNTIME_RECEIPT.json',self.batch/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((trace['status'],trace['crc_pass'],trace['decoded_frames'],trace['displayed_frame_count']),('PASS',9,3,3))

    def test_different_decode_root_is_rejected_despite_identical_manifest_bytes(self):
        with self.assertRaisesRegex(ValueError,'another batch'):evidence.validate_index(self.manifest(),self.root.parent)

    def test_reordered_entries_cannot_relabel_compact_proof(self):
        m=self.manifest();m['entries'][0],m['entries'][1]=m['entries'][1],m['entries'][0]
        with self.assertRaisesRegex(ValueError,'consumption mismatch'):evidence.validate_index(m,self.root)

    def test_changed_ack_decision_is_rejected_even_with_correct_done_and_commit(self):
        w=self.witness();pin=w['originals']['ack']['copy'];ack=load(checked(pin));ack['decision']='RECORD_CRC_GAP'
        with self.mocked_document(pin['path'],ack),self.assertRaisesRegex(ValueError,'ACK differs'):
            evidence.validate_witness(self.root/'observations/JOB_000/WITNESS.json',self.root)

    def test_wrong_release_generation_is_rejected(self):
        p=self.root/'observations/JOB_000/CONSUMED.json';value=load(p);value['ordinal']=2
        with self.mocked_document(p,value),self.assertRaisesRegex(ValueError,'release transaction mismatch'):
            evidence.validate_index(self.manifest(),self.root)

    def test_credit_must_keep_the_actual_archived_ack_pin(self):
        p=self.batch/'success/CREDIT_0.json';value=load(p);value['decoder_ack']=self.witness()['originals']['ack']['observed']
        with self.mocked_document(p,value),self.assertRaisesRegex(ValueError,'native credit differs'):
            evidence.validate_index(self.manifest(),self.root)

    def test_false_zero_consumption_receipt_cannot_qualify_replay(self):
        p=self.root/'STREAM_RECEIPT.json';value=load(p);value['confirmed_consumed']=0
        with self.mocked_document(p,value),self.assertRaisesRegex(ValueError,'consumption mismatch'):
            evidence.validate_index(self.manifest(),self.root)

    def test_production_https_ui_retains_six_actual_frames_after_four_retirements(self):
        root=PROJECT/'results/rolling_runtime_https_001'
        trace=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((trace['status'],trace['crc_pass'],trace['decoded_frames'],trace['displayed_frame_count']),('PASS',6,6,6))
        self.assertEqual(load(root/'decoder/STREAM_RECEIPT.json')['retired_generations'],4)
        self.assertTrue(load(root/'GETUSERMEDIA_DEVICE.json')['synthetic'])
        self.assertEqual(len(load(root/'HTTPS_ACCESS_TESTS.json')['checks']),11)

    def test_empty_runtime_has_normal_worker_end_and_no_crc_or_replay_claim(self):
        root=PROJECT/'results/rolling_runtime_empty_001'
        self.assertEqual(load(root/'EMPTY_QA_RECEIPT.json')['status'],'PASS')
        d=load(root/'decoder/DECODE_RECEIPT.json');w=load(root/'decoder/WORKER_EXIT.json')
        self.assertEqual((d['status'],d['jobs'],d['crc_evaluated'],w['accepted_count'],w['attempt_count']),('COMPLETE_NO_INPUTS',0,0,0,0))
        self.assertFalse((root/'decoder/REPLAY_MANIFEST.json').exists())

    def test_pending_cli_stop_preserves_one_crc_and_one_unconsumed_job(self):
        root=PROJECT/'results/rolling_runtime_stop_pending_001'
        s=load(root/'STOP_OBSERVATION.json');r=load(root/'decoder/STREAM_RECEIPT.json')
        self.assertTrue(s['native_observed_running']);self.assertTrue(s['encoder_observed_running'])
        self.assertEqual((r['status'],r['submitted_jobs'],r['acknowledged_jobs'],r['unconsumed_jobs']),('STOPPED_BY_REQUEST',2,1,1))
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        self.assertEqual(load(root/'RUNTIME_RECEIPT.json')['cleanup_errors'],[])
        self.assertFalse((root/'decoder/REPLAY_MANIFEST.json').exists())

    def test_explicit_finite_mode_keeps_the_original_runtime_path(self):
        root=PROJECT/'results/rolling_runtime_finite_001'
        self.assertEqual(load(root/'CONFIG.json')['decoder_mode'],'finite')
        self.assertNotIn('rolling_evidence',load(root/'decoder/REPLAY_MANIFEST.json'))
        trace=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((trace['status'],trace['crc_pass'],trace['decoded_frames'],trace['displayed_frame_count']),('PASS',9,3,3))
