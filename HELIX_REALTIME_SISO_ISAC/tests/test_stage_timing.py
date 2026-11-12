"""Bounded measurements and asynchronous completion barriers."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from helix_isac.backend.stage_timing import StageTiming
from helix_isac.backend.runtime_profile import matlab_durations,event_pairs
from helix_isac.communication import encoder_session as encoder
from helix_isac.storage import PROJECT,atomic_json,load
from helix_isac.storage import checked
from helix_isac.communication.trace import verify_runtime_display


class StageTimingTests(unittest.TestCase):
    def test_measurements_are_bounded_and_failures_keep_original_error(self):
        timer=StageTiming(2)
        for i in range(5):timer.call('saved.validation',lambda:True,ordinal=i)
        problem=ValueError('same failure')
        def fail():raise problem
        with self.assertRaises(ValueError) as caught:timer.call('saved.validation',fail)
        self.assertIs(caught.exception,problem);snap=timer.snapshot()
        self.assertEqual((len(snap['retained_spans']),snap['evicted_spans'],snap['totals']['saved.validation']['calls']),(2,4,6))
        self.assertEqual(snap['totals']['saved.validation']['failed'],1)

    def test_missing_dmrs_marks_are_not_zero_duration(self):
        marks=[dict(label='job.begin',monotonic_ns='100'),dict(label='job.end',monotonic_ns='200')]
        result=matlab_durations(marks);self.assertIsNone(result['dmrs_ms']);self.assertEqual(result['job_ms'],.0001)
        with self.assertRaisesRegex(ValueError,'duplicate'):
            matlab_durations(marks+[dict(label='job.end',monotonic_ns='300')])
        with self.assertRaisesRegex(ValueError,'incomplete'):matlab_durations(marks[:1])

    def test_job_timing_rejects_missing_ordinal(self):
        with self.assertRaisesRegex(ValueError,'denominator'):
            event_pairs([dict(event='begin',ordinal=1,host_monotonic_ns=10)],'begin','end')

    def test_nested_durable_write_is_attributed_once_and_failed_fsync_propagates(self):
        import os
        timer=StageTiming()
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'data.json'
            timer.call('outer',lambda:timer.call('inner',lambda:atomic_json(target,dict(value=1))))
            self.assertNotIn('outer',timer.atomic_totals);self.assertEqual(timer.atomic_totals['inner']['calls'],1)
            with patch.object(os,'fsync',side_effect=OSError('expected fsync failure')):
                with self.assertRaisesRegex(OSError,'expected fsync'):
                    timer.call('failed',lambda:atomic_json(target,dict(value=2)))
            self.assertEqual(load(target),dict(value=1));self.assertEqual(timer.atomic_totals['failed']['failed'],1)
            self.assertEqual(list(Path(d).iterdir()),[target])


class EncoderDrainTests(unittest.TestCase):
    def test_end_receipt_does_not_substitute_for_actual_process_exit(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            session=encoder.RuntimeEncoderSession(PROJECT/'results/camera_encode_001/plan/plan.json',Path(d)/'results/encoder')
            session.ready=True;process=Mock();process.poll.return_value=None;session.process=process
            try:
                session.seal();self.assertIsNone(session.collect_finish());process.wait.assert_not_called()
                atomic_json(session.root/'WORKER_EXIT.json',dict(status='COMPLETE',accepted_count=0))
                self.assertIsNone(session.collect_finish());self.assertFalse((session.root/'ENCODE_RECEIPT.json').exists())
                with self.assertRaisesRegex(RuntimeError,'not accepting'):session.publish(Path('/unused'))
                process.returncode=0;process.poll.return_value=0
                path=session.collect_finish();self.assertEqual(load(path)['status'],'COMPLETE_NO_INPUTS');process.wait.assert_not_called()
            finally:
                process.poll.return_value=0;session.close()

    def test_bad_worker_count_is_rejected_while_process_is_still_exiting(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            session=encoder.RuntimeEncoderSession(PROJECT/'results/camera_encode_001/plan/plan.json',Path(d)/'results/encoder')
            session.ready=True;session.process=Mock();session.process.poll.return_value=None
            try:
                session.seal();atomic_json(session.root/'WORKER_EXIT.json',dict(status='COMPLETE',accepted_count=1))
                with self.assertRaisesRegex(ValueError,'consumption'):session.collect_finish()
                self.assertFalse(session.complete)
            finally:
                session.process.poll.return_value=0;session.close()


class DrainEvidenceTests(unittest.TestCase):
    def test_https_last_grid_is_validated_before_encoder_terminal(self):
        root=PROJECT/'results/coordinator_drain_https_001'
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),(6,6,6,6))
        evidence=load(PROJECT/'results/COORDINATOR_DRAIN_ANALYSIS_001.json')
        for pin in evidence['sources']:checked(pin)
        drain=evidence['drain'];self.assertEqual([e['ordinal'] for e in drain['decoder_validations_during_drain']],[5])
        self.assertTrue(all(drain['end_input_published_ns']<e['host_monotonic_ns']<drain['encoder_terminal_observed_ns']
            for e in drain['decoder_submissions_during_drain']+drain['decoder_validations_during_drain']))
        profile=load(PROJECT/'results/COORDINATOR_STAGE_PROFILE_DRAIN_001.json')
        self.assertEqual(profile['production_dmrs_coverage']['measured_jobs'],6)

    def test_multitb_drain_retains_nine_fragments_and_three_actual_onloads(self):
        root=PROJECT/'results/coordinator_drain_multitb_001'
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),(9,9,3,3))
        self.assertTrue(all(len(x['frame_sources'])==3 for x in result['displayed_frames']))

    def test_actual_cli_stop_during_encoder_drain_keeps_successful_grid_and_terminal_identity(self):
        root=PROJECT/'results/coordinator_drain_stop_001';before=load(root/'STOP_OBSERVATION.json')
        self.assertEqual((before['encoder_input_sealed'],before['encoder_complete'],before['encoder_observed_running']),(True,False,True))
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        self.assertEqual(load(root/'RUNTIME_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        decoder=load(root/'decoder/DECODE_RECEIPT.json');self.assertEqual(len(decoder['completed_jobs']),1)
        self.assertTrue(decoder['completed_jobs'][0]['crc_pass'])
        for name in ['encoder','decoder','chrome','success']:
            process=load(root/name/'PROCESS.json');terminal=load(root/name/'PROCESS_TERMINAL.json')
            self.assertEqual(terminal['process_identity'],process['process_identity']);self.assertTrue(terminal['observed_terminal'])
        self.assertEqual(before['encoder_identity'],load(root/'encoder/PROCESS.json')['process_identity'])
