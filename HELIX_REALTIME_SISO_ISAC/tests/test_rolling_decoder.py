"""Dynamic admission, bounded retention and ownership boundaries; no RF."""
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from helix_isac.communication.bounded_log import BoundedLog
from helix_isac.communication import rolling_decoder as module
from helix_isac.communication.decoder_session import DecoderBackpressure,DecoderStopped
from helix_isac.communication.worker_overlay import rolling_decoder_worker
from helix_isac.storage import PROJECT,atomic_bytes,atomic_json,checked,load
from helix_isac.capture.replay import read_manifest


class RollingContractTests(unittest.TestCase):
    manifest=PROJECT/'results/saved_004_manifest.json'

    def test_dynamic_configuration_does_not_prelist_jobs_or_stage_raw_before_ready(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            s=module.RollingDecoderSession(self.manifest,Path(d)/'results/test')
            try:
                config=load(s.root/'WORKER_CONFIG.json')
                self.assertNotIn('expected_jobs',config);self.assertNotIn('max_jobs',config);self.assertNotIn('job_timeout_seconds',config)
                self.assertEqual(list((s.root/'jobs').iterdir()),[])
                with self.assertRaisesRegex(RuntimeError,'not ready'):s.publish()
                self.assertNotEqual(s.spec(0)['acquisition_id'],s.spec(2)['acquisition_id'])
                self.assertEqual(s.slot_root(0),s.slot_root(2))
            finally:s.close()

    def test_full_window_never_reuses_a_pending_slot(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            s=module.RollingDecoderSession(self.manifest,Path(d)/'results/test');s.ready=True  # Admission fixture only.
            try:
                s.publish();s.publish()
                before=(s.slot_root(0)/'SLOT_OWNER.json').read_bytes()
                with self.assertRaises(DecoderBackpressure):s.publish()
                self.assertEqual((s.slot_root(0)/'SLOT_OWNER.json').read_bytes(),before)
                self.assertEqual((s.submitted,s.in_flight,len(s.slot_state)),(2,2,2))
            finally:s.close()

    def test_unknown_slot_file_is_preserved_instead_of_retired(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            s=module.RollingDecoderSession(self.manifest,Path(d)/'results/test');s.ready=True
            try:
                s.publish();state=s.slot_state[0];state['consumed']=True;state['inventory']=s.inventory(0)
                marker=s.slot_root(0)/'KEEP_UNOWNED';atomic_bytes(marker,b'must survive')
                with self.assertRaisesRegex(ValueError,'unowned artifact'):s.retire_slot(0)
                self.assertEqual(marker.read_bytes(),b'must survive');self.assertTrue((s.slot_root(0)/'JOB.json').exists())
            finally:s.close()

    def test_rolling_overlay_keeps_canonical_dsp_body_byte_identical(self):
        canonical=(PROJECT.parent/'matlab/helix_isac_stream_worker.m').read_text();anchor='function decoder = build_decoder'
        with tempfile.TemporaryDirectory() as d:
            candidate=rolling_decoder_worker(Path(d)/'overlay').read_text()
            self.assertEqual(candidate.split(anchor,1)[1].split('\nfunction [finished,spec]=await_rolling',1)[0],canonical.split(anchor,1)[1])
            self.assertNotIn('config.max_jobs',candidate);self.assertNotIn('jobs=config.expected_jobs',candidate)

    def test_recent_summaries_keep_total_after_eviction(self):
        recent=module.RecentList(64)
        for i in range(1000):recent.append(i)
        self.assertEqual((recent.total,len(recent),recent[0],recent[-1]),(1000,64,936,999))

    def test_stop_during_source_preflight_prevents_matlab_start(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            root=Path(d);(root/'state/runtime').mkdir(parents=True);original=module.read_manifest
            def stopped(path):
                value=original(path);atomic_json(root/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=time.monotonic_ns()));return value
            with patch.object(module,'read_manifest',stopped):s=module.RollingDecoderSession(self.manifest,root/'results/test')
            with patch.object(module.subprocess,'Popen') as popen:
                with self.assertRaises(DecoderStopped):s.start()
                popen.assert_not_called()
            self.assertEqual(load(s.root/'STREAM_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')

    def test_ordinal_limit_rejects_before_any_slot_retirement_or_creation(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            s=module.RollingDecoderSession(self.manifest,Path(d)/'results/test');s.ready=True
            try:
                s.submitted=module.SAFE_ORDINAL-1
                with self.assertRaisesRegex(ValueError,'END successor'):s.publish()
                self.assertEqual(list((s.root/'jobs').iterdir()),[])
            finally:s.close()

    def test_pipe_tail_drains_more_than_capacity_without_growing_retained_bytes(self):
        read,write=os.pipe();stream=os.fdopen(read,'rb',buffering=0);log=BoundedLog(stream,4096)
        payload=bytes(range(256))*1024
        try:
            offset=0
            while offset<len(payload):offset+=os.write(write,payload[offset:])
        finally:os.close(write)
        snapshot,tail=log.finish()
        self.assertFalse(snapshot['reader_alive']);self.assertIsNone(snapshot['error'])
        self.assertEqual((snapshot['total_bytes'],snapshot['retained_bytes'],tail),(len(payload),4096,payload[-4096:]))


class RollingEvidenceTests(unittest.TestCase):
    def test_one_process_handles_72_jobs_with_two_slots_and_bounded_summaries(self):
        root=PROJECT/'results/rolling_decoder_72_001';test=load(root/'ROLLING_TEST_RECEIPT.json');r=load(root/'STREAM_RECEIPT.json')
        self.assertEqual((test['status'],r['status'],r['submitted_jobs'],r['acknowledged_jobs'],r['confirmed_consumed'],r['crc_pass']),('PASS','PASS',72,72,72,72))
        self.assertEqual((r['slot_count'],r['peak_in_flight'],r['retired_generations'],r['retained_generations']),(2,2,70,2))
        self.assertEqual((r['decoder_initializations'],r['distinct_historical_acquisitions'],r['frame_assembly']['frames_complete']),(1,1,1))
        self.assertEqual(len(test['observed_jobs']),72);self.assertTrue(all(x['crc_pass'] for x in test['observed_jobs']))
        state=load(root/'STREAM_STATE.json');self.assertEqual((len(state['recent_jobs']),state['evicted_job_summaries']),(64,8))
        self.assertTrue(all(x['slots']<=2 and x['recent_jobs']<=64 and x['events']<=64 and x['entries']<=2 for x in test['resource_samples']))
        self.assertFalse(r['log']['reader_alive']);self.assertEqual(load(root/'WORKER_EXIT.json')['accepted_count'],72)
        with self.assertRaisesRegex(ValueError,'unsupported replay manifest'):read_manifest(root/'STREAM_RECEIPT.json')

    def test_actual_four_slot_window_and_retirement(self):
        root=PROJECT/'results/rolling_four_slots_001';r=load(root/'STREAM_RECEIPT.json')
        self.assertEqual((r['status'],r['slot_count'],r['peak_in_flight'],r['crc_pass'],r['retired_generations']),('PASS',4,4,16,12))
        self.assertEqual(load(root/'WORKER_EXIT.json')['decoder_initializations'],1)

    def test_actual_cli_stops_preserve_zero_and_unconsumed_denominators(self):
        for name,counts in [('rolling_stop_ready_001',(0,0,0)),('rolling_stop_pending_001',(2,1,1))]:
            root=PROJECT/'results'/name;r=load(root/'STREAM_RECEIPT.json')
            self.assertEqual(r['status'],'STOPPED_BY_REQUEST')
            self.assertEqual((r['submitted_jobs'],r['verified_jobs'],r['unconsumed_jobs']),counts)
            self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
            self.assertEqual(load(root/'PROCESS.json')['process_identity'],load(root/'PROCESS_TERMINAL.json')['process_identity'])
            self.assertFalse(r['log']['reader_alive'])

    def test_unowned_file_causes_expected_failure_without_retiring_payloads(self):
        root=PROJECT/'results/rolling_unowned_001';r=load(root/'STREAM_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIn('unowned artifact',r['failure_reason'])
        self.assertEqual((r['submitted_jobs'],r['verified_jobs'],r['retired_generations']),(2,2,0))
        self.assertEqual((root/'jobs/SLOT_00/UNOWNED_KEEP.txt').read_bytes(),b'UNOWNED TEST ARTIFACT MUST SURVIVE\n')
        self.assertTrue((root/'jobs/SLOT_00/COMMIT.json').exists())

    def test_normal_empty_end_has_no_decode_or_frame_claim(self):
        root=PROJECT/'results/rolling_empty_001';r=load(root/'STREAM_RECEIPT.json')
        self.assertEqual((r['status'],r['submitted_jobs'],r['crc_pass'],r['frame_assembly']['frames_complete']),('COMPLETE_NO_INPUTS',0,0,0))
        self.assertEqual(load(root/'WORKER_EXIT.json')['accepted_count'],0)

    def test_counter_audit_is_source_inference_without_gate_relaxation(self):
        r=load(PROJECT/'results/CONTINUOUS_COUNTER_AUDIT_001.json')
        self.assertTrue(r['constructed_interface_examples']['equality'])
        self.assertFalse(r['runtime_status_observed']);self.assertFalse(r['native_guard_changed']);self.assertFalse(r['rtl_changed'])
        for pin in r['source_documents'].values():checked(pin)
