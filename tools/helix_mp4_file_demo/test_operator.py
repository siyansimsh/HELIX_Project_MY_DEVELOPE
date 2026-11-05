"""Finite-file gates only: no RF, network, board or decoder subprocesses."""
import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import viewer
import parent
import coordinator
import manager_observer as observer


def claims(n):
    c=dict(batch_id='UNIT_ONLY',chunks=[])
    r=dict(batch_id='UNIT_ONLY',status='FULL_FILE_SHA_PASS_ONCE',error=None,
        attempted_chunks=n,not_started=[],chunks=[],decode=dict(chunks=[]))
    for i in range(n):
        identity=f'{i:064x}'
        c['chunks'].append(dict(wire_index=i,attempt_id=f'UNIT_C{i}',reference=dict(sha256=identity)))
        r['chunks'].append(dict(wire_index=i,attempt_id=f'UNIT_C{i}',classification='RX72_CAPTURE_CONTRACT_PASS',
            transport=dict(complete=True,bytes=97440,datagrams=12,pcap_equals_raw=True)))
        r['decode']['chunks'].append(dict(wire_index=i,status='PASS',tb_crc_pass=True,cb_crc_errors=[0,0,0],
            target_identity_pass=True,decoded_tb_sha256=identity,expected_tb_sha256=identity))
    return r,c


class FiniteFileTests(unittest.TestCase):
    def test_sizes_and_all_content_required(self):
        for n in (1,3,63,256):
            r,c=claims(n);viewer.check_claims(r,c)
            r['decode']['chunks'][-1]['tb_crc_pass']=False
            with self.assertRaises(ValueError):viewer.check_claims(r,c)

    def test_missing_duplicate_reordered_foreign(self):
        for change in ('missing','duplicate','reorder','foreign'):
            r,c=claims(63)
            if change=='missing':r['decode']['chunks'].pop()
            if change=='duplicate':r['decode']['chunks'][-1]=copy.deepcopy(r['decode']['chunks'][0])
            if change=='reorder':c['chunks'].reverse()
            if change=='foreign':r['chunks'][-1]['attempt_id']='OTHER_C62'
            with self.assertRaises(ValueError):viewer.check_claims(r,c)

    def test_timeout_not_hidden_by_full_pass_label(self):
        r,c=claims(63);r['chunks'][0]['classification']='TRANSPORT_FAIL'
        with self.assertRaises(ValueError):viewer.check_claims(r,c)

    def test_finite_budget(self):
        self.assertEqual(parent.budget_for(63)['triggerTX'],126)
        for n in (0,257,-1,3.5):
            with self.assertRaises(ValueError):parent.budget_for(n)

    def test_empty_or_oversize_cannot_play(self):
        for n in (0,257):
            with self.assertRaises(ValueError):viewer.check_claims(*claims(n))

    def test_63_chunk_progress_is_receipt_driven(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            chunks=[dict(wire_index=i,attempt_id=f'UNIT_C{i}',capture_root=str(root/f'C{i}')) for i in range(63)]
            (root/'RUN_CONTEXT.json').write_text(json.dumps(dict(chunks=chunks)))
            for i,c in enumerate(chunks):
                d=Path(c['capture_root']);d.mkdir()
                (d/'RUN_RESULT.json').write_text(json.dumps(dict(run_id=c['attempt_id'],
                    classification='RX72_CAPTURE_CONTRACT_PASS',transport=dict(bytes=97440,datagrams=12))))
                state=viewer.snapshot(root)
                self.assertEqual(state['received'],i+1);self.assertEqual(state['total'],63)
                self.assertFalse(state['complete']);self.assertNotIn('media',state)

    def test_timeout_continues_but_control_failure_stops(self):
        usage=dict(processes=1,tx_reservations=2,triggerTX=2,triggerRX=1,observation_errors=[])
        result=dict(eligible_for_live_result=True,offline=False,classification='TRANSPORT_FAIL',reason='timeout_no_data',
            control={k:True for k in ('barrier_ok','cleanup_ok','trigger_tx_ok','trigger_rx_ok')})
        self.assertTrue(coordinator.continuation_ok(result,usage)[0])
        result['control']['cleanup_ok']=False
        self.assertFalse(coordinator.continuation_ok(result,usage)[0])
        self.assertEqual(len(coordinator.run_sequence(range(63),lambda i:dict(continue_next=i<5))),6)

    def test_observer_rejects_fixture_and_excess_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'UNIT_ONLY.json'
            for fixture in ('mock_only','offline_fixture','test_fixture'):
                p.write_text(json.dumps({fixture:True}))
                with self.assertRaises(RuntimeError):observer.validate_capture_authority(p,dict(wire_index=0))
            for n in (0,257):
                p.write_text(json.dumps(dict(budget=dict(acquisition_processes=n))))
                with self.assertRaises(RuntimeError):observer.validate_capture_authority(p,dict(wire_index=0))


if __name__=='__main__':unittest.main()
