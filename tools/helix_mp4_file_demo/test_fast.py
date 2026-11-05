"""Host-only regression: no board, RF, sudo, UART, JTAG or decoder launches."""
import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fast_cli as cli
import fast_coordinator as co
import fast_observer as observer
import viewer
from test_operator import claims


class FastTests(unittest.TestCase):
    def authority(self):
        return dict(live_execution_authorized=True,approved_observer_budget=dict(cli.ZERO_ILA),
                    ila_arms=0,ila_collects=0,ila_chunk_indices=[],observation_mode='NO_ILA')

    def test_no_ila_policy_rejects_implicit_or_nonzero_capture(self):
        for change in ({'ila_arms':1},{'ila_collects':1},{'ila_chunk_indices':[0]},
                       {'observation_mode':'ORIGINAL'},{'live_execution_authorized':False},
                       {'test_fixture':True},{'approved_observer_budget':{}}):
            a=self.authority();a.update(change)
            with self.assertRaises(ValueError):observer.validate_no_ila(a)

    def test_no_ila_observer_never_launches_hardware_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'UNIT_ONLY.json';p.write_text(json.dumps(self.authority()))
            calls=[]
            with patch.object(observer.subprocess,'Popen',side_effect=AssertionError('NO PROCESS ALLOWED')):
                o=observer.ChunkObserver(Path(tmp),p,{'wire_index':46},lambda a,c:calls.append(c))
                o.start();o.signal('CHUNK_DONE');result=o.finish()
            self.assertEqual(calls,[{'wire_index':46}])
            self.assertEqual(result['status'],'NOT_REQUESTED')
            self.assertEqual(result['ila_arms'],0)
            self.assertEqual(result['ila_collects'],0)

    def test_all_47_attempts_continue_on_timeout_without_retry(self):
        attempted=[]
        def attempt(i):
            attempted.append(i)
            result=dict(eligible_for_live_result=True,offline=False,
                classification='TRANSPORT_FAIL' if i==12 else 'RX72_CAPTURE_CONTRACT_PASS',
                reason='timeout_no_data' if i==12 else None,
                control={k:True for k in ('barrier_ok','cleanup_ok','trigger_tx_ok','trigger_rx_ok')})
            usage=dict(processes=1,tx_reservations=2,triggerTX=2,triggerRX=1)
            return dict(continue_next=co.continuation_ok(result,usage)[0])
        self.assertEqual(len(co.run_sequence(range(47),attempt)),47)
        self.assertEqual(attempted,list(range(47)))
        r,c=claims(47);r['chunks'][12]['classification']='TRANSPORT_FAIL'
        with self.assertRaises(ValueError):viewer.check_claims(r,c)

    def test_control_or_usage_failure_stops(self):
        r=dict(eligible_for_live_result=True,offline=False,classification='RX72_CAPTURE_CONTRACT_PASS',
            control={k:True for k in ('barrier_ok','cleanup_ok','trigger_tx_ok','trigger_rx_ok')})
        u=dict(processes=1,tx_reservations=2,triggerTX=2,triggerRX=1)
        for which in ('cleanup_ok','barrier_ok','trigger_tx_ok','trigger_rx_ok'):
            wrong=copy.deepcopy(r);wrong['control'][which]=False
            self.assertFalse(co.continuation_ok(wrong,u)[0])
        self.assertFalse(co.continuation_ok(r,{**u,'triggerTX':3})[0])
        self.assertEqual(len(co.run_sequence(range(47),lambda i:dict(continue_next=i<7))),8)

    def test_fast_runtime_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in cli.RUNTIME:(root/name).write_text('UNIT_TEST_ONLY\n')
            base=root/'PACKAGE.json';base.write_text('{}')
            p=dict(contract='HELIX_NO_ILA_OPERATOR_PACKAGE_V1',observation_mode='NO_ILA',retry=0,
                base_package=cli.descriptor(base),source_pins=[cli.descriptor(root/n) for n in cli.RUNTIME])
            cli.put(root/'FAST_PACKAGE.json',p);cli.seal(root/'FAST_PACKAGE.json')
            with patch.object(cli,'HERE',root):
                cli.check_runtime(root)
                (root/'fast_coordinator.py').write_text('ALTERED')
                with self.assertRaises(ValueError):cli.check_runtime(root)

    def test_missing_playback_event_never_means_target_met(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'batch').mkdir()
            cli.put(root/'OPERATOR_RUN.json',dict(batch_id='UNIT_ONLY',output_root=str(root/'batch')))
            cli.put(root/'COMMAND_STARTED.json',dict(utc=dt.datetime.now(dt.timezone.utc).isoformat()))
            result=cli.timing(root)
            self.assertEqual(result['status'],'PLAYBACK_NOT_STARTED')
            self.assertIsNone(result['target_met'])

    def test_playback_event_cannot_bypass_actual_batch_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);batch=root/'UNIT_ONLY';batch.mkdir();(root/'playback').mkdir()
            cli.put(root/'OPERATOR_RUN.json',dict(batch_id='UNIT_ONLY',output_root=str(batch)))
            cli.put(root/'COMMAND_STARTED.json',dict(utc='2026-11-05T00:00:00+00:00'))
            (root/'playback/PLAYBACK_EVENTS.jsonl').write_text(json.dumps(dict(event='PLAYBACK_STARTED',
                batch_id='UNIT_ONLY',utc='2026-11-05T00:00:01+00:00',path='/not/received.mp4',sha256='0'*64))+'\n')
            with self.assertRaises(OSError):cli.timing(root)

    def test_timing_requires_matching_verified_media_and_counts_password_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);batch=root/'UNIT_ONLY';batch.mkdir();(root/'playback').mkdir()
            cli.put(root/'OPERATOR_RUN.json',dict(batch_id='UNIT_ONLY',output_root=str(batch)))
            cli.put(root/'COMMAND_STARTED.json',dict(utc='2026-11-05T00:00:00+00:00'))
            (root/'SUDO_READY.txt').write_text('2026-11-05T00:00:10+00:00\n')
            cli.put(batch/'RUN_CONTEXT.json',{})
            cli.put(batch/'BATCH_RESULT.json',dict(status='UNIT_ONLY'))
            event=dict(event='PLAYBACK_STARTED',batch_id='UNIT_ONLY',utc='2026-11-05T00:02:01+00:00',
                       path='/unit/received.mp4',sha256='a'*64)
            (root/'playback/PLAYBACK_EVENTS.jsonl').write_text(json.dumps(event)+'\n')
            with patch.object(viewer,'check_claims') as gate, patch.object(viewer,'verified_media',
                    return_value=dict(path=event['path'],sha256=event['sha256'])) as media:
                result=cli.timing(root)
                gate.assert_called_once();media.assert_called_once()
                self.assertEqual(result['command_to_playback_seconds'],121)
                self.assertEqual(result['sudo_ready_to_playback_seconds'],111)
                self.assertFalse(result['target_met'])
                media.return_value['sha256']='b'*64
                with self.assertRaises(ValueError):cli.timing(root)


if __name__=='__main__':unittest.main()
