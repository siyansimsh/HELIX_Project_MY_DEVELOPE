"""Current compiled C++ candidate, saved RTL banks, errors and real standby stop."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,checked,load
from helix_isac.sequence.abi import Snapshot


class NativeSequenceEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/isq1_cpp_004'

    def result(self):return load(self.root/'TEST_RESULT.json')

    def case(self,name):return next(x for x in self.result()['cases'] if x['name']==name)

    def test_74_ubsan_compiled_cases_and_matching_terminal_identities(self):
        r=load(self.root/'NATIVE_SEQUENCE_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        result=self.result();self.assertEqual(len(result['cases']),74);self.assertTrue(all(x['status']=='PASS' for x in result['cases']))
        self.assertFalse(r['hardware_accessed']);self.assertFalse(r['register_adapter_qualified']);self.assertFalse(r['native_live_binary_changed'])
        checked(r['compiler']);checked(r['binary'])
        for c in r['commands']:
            terminal=load(checked(c['terminal']));process=load(checked(c['process']))
            self.assertEqual(terminal['process_identity'],process['process_identity']);self.assertTrue(terminal['observed_terminal'])
            self.assertEqual(terminal['returncode'],0);checked(c['binary'])
        argv=load(checked(r['commands'][0]['command']))['argv']
        self.assertIn('-fsanitize=undefined',argv);self.assertIn('-Werror',argv)

    def test_all_31_cpp_decoded_banks_equal_independent_python_codec(self):
        r=self.result();rows={x['file']:x for x in r['decoded_vectors']};self.assertEqual(len(rows),31)
        for pin in load(self.root/'RTL_INPUTS.json')['files']:
            source=checked(pin['original']);staged=checked(pin['staged']);self.assertEqual(source.read_bytes(),staged.read_bytes())
            words=[int(x,16) for x in staged.read_text().splitlines()];s=Snapshot.decode(b''.join(x.to_bytes(4,'little') for x in words));row=rows[staged.name]
            self.assertEqual(tuple(int(x,16) for x in row['counters']),s.counters)
            self.assertEqual((int(row['epoch'],16),int(row['cookie'],16),row['faults']),(s.epoch,s.cookie,s.faults))

    def test_20_completed_frames_have_23_real_durable_candidates_and_22_releases(self):
        r=self.result()['saved_bank_validation']
        self.assertEqual(r,dict(committed_monitor_frames=20,candidate_files=23,requests=23,releases=22))
        oracle=load(self.root/'CROSS_LANGUAGE.json');self.assertEqual(oracle['status'],'PASS')
        self.assertEqual(len(oracle['durable_candidates']),23)
        for pin in oracle['durable_candidates']:
            c=load(checked(pin));self.assertFalse(c['accepted']);self.assertEqual(c['attempts'][0]['word_mask'],0xFFFFFFFF)
        final=load(self.root/'candidates/CANDIDATE_022.json')
        self.assertEqual(final['first_error'],'TX_OBSERVATION_FAULT');self.assertFalse(final['attempts'][0]['release_attempted'])

    def test_each_failed_word_retains_exact_prefix_mask_and_never_releases(self):
        for i in range(32):
            case=self.case(f'read_failure_word_{i}');r=case['receipt'];a=r['attempts'][0]
            self.assertEqual(a['word_mask'],(1<<i)-1);self.assertFalse(a['release_attempted']);self.assertFalse(r['accepted'])
            self.assertIsNone(a['ended_us']);self.assertIn(f'INJECTED_WORD_{i}',r['first_error'])

    def test_persistence_failure_leaves_completed_decision_uncommitted(self):
        r=self.case('persistence_failure_does_not_commit_completion')['receipt']
        self.assertFalse(r['accepted']);self.assertFalse(r['durable_candidate_saved']);self.assertIn('PERSIST_EXCEPTION',r['first_error'])
        self.assertTrue(r['attempts'][0]['release_confirmed'])

    def test_first_io_error_survives_secondary_persistence_failure(self):
        r=self.case('first_read_failure_survives_persistence_failure')['receipt']
        self.assertIn('READ_WORD_EXCEPTION:INJECTED_WORD_7',r['first_error']);self.assertEqual(r['secondary_error'],'INJECTED_PERSIST_FAILURE')
        self.assertEqual(r['attempts'][0]['word_mask'],127)

    def test_ambiguous_request_and_release_are_not_falsely_acknowledged(self):
        for name in ['landed','not_landed']:
            r=self.case('request_exception_'+name)['receipt'];self.assertTrue(r['attempts'][0]['request_attempted']);self.assertFalse(r['attempts'][0]['request_returned'])
            r=self.case('release_exception_'+name)['receipt'];self.assertTrue(r['attempts'][0]['release_attempted']);self.assertFalse(r['attempts'][0]['release_returned']);self.assertFalse(r['accepted'])

    def test_deterministic_mid_word_stop_preserves_partial_bank(self):
        r=self.case('stop_mid_words_preserves_mask_without_release')['receipt']
        self.assertEqual(r['first_error'],'STOPPED_BY_REQUEST');self.assertEqual(r['attempts'][0]['word_mask'],0xFFFF)
        self.assertFalse(r['attempts'][0]['release_attempted']);self.assertFalse(r['accepted'])

    def test_caught_callback_reentry_never_leads_to_more_word_reads(self):
        r=self.case('caught_reentry_inside_request_cannot_continue_bank_reads')['receipt']
        self.assertEqual(r['first_error'],'REENTRANT_SESSION_OPERATION');self.assertEqual(r['attempts'][0]['word_mask'],0)
        self.assertFalse(r['attempts'][0]['release_attempted'])
        r=self.case('receive_callback_cannot_reenter_wait')['receipt'];self.assertEqual(r['operation'],'RECEIVE');self.assertEqual(r['attempts'],[])

    def test_real_cli_stop_is_scoped_to_live_cpp_standby(self):
        root=PROJECT/'results/isq1_cpp_stop_003';qa=load(root/'STOP_QA_RECEIPT.json')
        o=load(checked(qa['observation']));t=load(checked(qa['terminal']));r=load(checked(qa['native_receipt']))
        self.assertEqual((qa['status'],r['status']),('PASS','STOPPED_BY_REQUEST'))
        self.assertEqual(o['phase'],'STANDBY_AFTER_MODEL_TESTS_NO_ACTIVE_READER_OPERATION')
        self.assertTrue(t['observed_terminal']);self.assertEqual(t['process_identity'],o['actual_live_identity']);self.assertEqual(t['returncode'],0)
        self.assertEqual(qa['owned_processes_after'],[])

    def test_frozen_clock_status_bound_preserves_exact_callback_denominator(self):
        r=self.case('frozen_clock_status_bound_counts_only_actual_callbacks')['receipt']
        self.assertEqual(r['first_error'],'STATUS_POLL_BOUND');self.assertEqual(r['attempts'][0]['status_reads'],512)
        self.assertEqual(r['attempts'][0]['word_mask'],0);self.assertFalse(r['attempts'][0]['request_attempted'])

    def test_cookie_floor_cases_preserve_baseline_and_reject_exhaustion(self):
        for name in ['explicit_cookie_floor_preserves_fresh_zero_baseline_protocol','exhausted_cookie_floor_stops_before_port_io','reader_rejects_cookie_below_explicit_floor']:
            self.assertEqual(self.case(name)['status'],'PASS')
