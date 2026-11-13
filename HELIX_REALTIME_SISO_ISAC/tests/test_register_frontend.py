"""Saved isolated RTL and compiled register adapter evidence, never a board test."""
import unittest
from pathlib import Path
from helix_isac.storage import PROJECT, checked, load, sha256
from helix_isac.sequence.abi import Snapshot


class RegisterFrontendEvidenceTests(unittest.TestCase):
    rtl=PROJECT/'results/isq_register_rtl_002'
    cpp=PROJECT/'results/isq_register_cpp_004'

    def words(self,name):
        return [int(x,16) for x in (self.rtl/'work'/name).read_text().splitlines()]

    def test_14_rtl_scenarios_and_51_compiled_cases_have_terminal_witnesses(self):
        rtl=load(self.rtl/'REGISTER_RTL_RECEIPT.json');cpp=load(self.cpp/'REGISTER_CPP_RECEIPT.json')
        self.assertEqual((rtl['status'],cpp['status']),('PASS','PASS'))
        self.assertEqual(len(rtl['simulations'][0]['scenarios']),14)
        cases=load(checked(cpp['result']))['cases'];self.assertEqual(len(cases),51)
        self.assertTrue(all(x['status']=='PASS' for x in cases))
        for receipt in [rtl,cpp]:
            self.assertEqual(receipt['owned_processes_after'],[]);self.assertFalse(receipt['hardware_accessed'])
            self.assertFalse(receipt['physical_register_map_assigned'])
            for c in receipt['commands']:
                process=load(checked(c['process']));terminal=load(checked(c['terminal']))
                self.assertEqual(terminal['process_identity'],process['process_identity'])
                self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
        checked(cpp['compiler']);checked(cpp['binary'])
        self.assertIn('-fsanitize=undefined',load(checked(cpp['commands'][0]['command']))['argv'])

    def test_current_adapter_and_rtl_match_with_explicit_later_bfm_revision(self):
        for root,receipt,key,suffixes in [
            (self.rtl,'REGISTER_RTL_RECEIPT.json','sources',('.sv',)),
            (self.cpp,'REGISTER_CPP_RECEIPT.json','source_archive',('isq1.hpp','isq1_registers.hpp','isq_register_test.cpp'))]:
            archive=load(checked(load(root/receipt)[key]))
            selected=[x for x in archive['files'] if x['original']['path'].endswith(suffixes)]
            self.assertTrue(selected)
            for row in selected:
                checked(row['archive']);self.assertEqual(row['original']['sha256'],row['archive']['sha256'])
                if Path(row['original']['path'])==PROJECT/'tests/rtl/isq_register_bfm.sv':
                    # The new parameter permits vendor channel buffering. The
                    # old ISQ1 execution remains pinned to its original BFM.
                    self.assertNotEqual(sha256(PROJECT/'tests/rtl/isq_register_bfm.sv'),row['original']['sha256'])
                else:self.assertEqual(sha256(checked(row['original'])),row['archive']['sha256'])

    def test_frozen_context_carries_retained_cookie_and_acknowledged_instance(self):
        w=self.words('register_context_after_reset.hex');self.assertEqual(len(w),16)
        self.assertEqual(w[:4],[0x49535149,0x00010010,0x49,0])
        u64=lambda i:w[i]|(w[i+1]<<32)
        self.assertEqual((u64(4),u64(6),u64(8),u64(10)),(3,0x100000001,0x123456789abcdef0,1))
        self.assertEqual(w[12:],[7,32,0,0])
        held=self.words('register_held_context.hex');self.assertEqual(held[2]&2,2)

    def test_scalar_and_transport_batch_reader_preserve_actual_rtl_words(self):
        r=load(self.cpp/'TEST_RESULT.json');self.assertEqual(r['rtl_context'],self.words('register_context_after_reset.hex'))
        expected=[self.words(name) for name in ['register_new_epoch.hex','register_armed.hex','register_frame.hex']]
        self.assertEqual(r['rtl_banks'],expected)
        decoded=[Snapshot.decode(b''.join(x.to_bytes(4,'little') for x in w)) for w in expected]
        self.assertEqual([x.cookie for x in decoded],[0x100000002,0x100000003,0x100000004])
        self.assertEqual([x.epoch for x in decoded],[2,2,2])
        self.assertEqual([x.counters for x in decoded],[(0,0,0,0),(0,0,0,0),(1,1,1,1)])
        old=Snapshot.decode(b''.join(x.to_bytes(4,'little') for x in self.words('register_baseline.hex')))
        self.assertEqual((old.epoch,old.cookie,old.instance_nonce),(1,0x100000001,decoded[0].instance_nonce))

    def test_each_context_failure_and_command_stage_failure_is_covered(self):
        names={x['name'] for x in load(self.cpp/'TEST_RESULT.json')['cases']}
        self.assertTrue({f'context_read_failure_{i}' for i in range(16)}<=names)
        for stage in ['snapshot','release']:
            self.assertTrue({f'{stage}_staging_failure_{i}' for i in range(1,4)}<=names)
        self.assertTrue({f'next_request_stage_failure_clears_prior_trace_{i}' for i in range(1,4)}<=names)
        self.assertTrue({'dirty_staging_cannot_be_adopted','orphan_context_cannot_be_adopted',
            'foreign_snapshot_cannot_be_adopted','context_generation_replay_preserves_frozen_page',
            'batch_wrong_size_preserves_partial_response_mask','batch_reply_association_mismatch',
            'batch_slverr_preserves_backend_mask','reentry_poison_survives_caught_callback'}<=names)

    def test_late_full_bank_fault_priority_and_missing_ack_bounds_are_covered(self):
        names={x['name'] for x in load(self.cpp/'TEST_RESULT.json')['cases']}
        for mode in ['scalar','batch']:
            self.assertIn(mode+'_full_fault_precedes_late_reply',names)
            self.assertIn(mode+'_healthy_late_reply_is_rejected',names)
        for command in ['info','bind']:
            for case in ['missing_ack_frozen_clock_is_bounded','missing_ack_uses_one_deadline']:
                self.assertIn(command+'_'+case,names)

    def test_failed_initial_compile_is_preserved_with_its_actual_returncode(self):
        r=load(PROJECT/'results/isq_register_cpp_001/REGISTER_CPP_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIsNone(r['binary']);self.assertIsNone(r['result'])
        self.assertEqual(len(r['commands']),1);c=r['commands'][0]
        self.assertEqual(load(checked(c['terminal']))['returncode'],1)
        self.assertIn('-Werror=misleading-indentation',checked(c['stderr']).read_text())

    def test_no_physical_transport_or_cdc_timing_qualification_is_claimed(self):
        rtl=load(self.rtl/'REGISTER_RTL_RECEIPT.json');cpp=load(self.cpp/'REGISTER_CPP_RECEIPT.json')
        self.assertFalse(rtl['full_cdc_qualified']);self.assertFalse(rtl['routed_timing_qualified'])
        self.assertFalse(cpp['actual_transport_qualified']);self.assertFalse(cpp['native_live_binary_changed'])
        self.assertEqual((rtl['rf_operations'],cpp['rf_operations']),(0,0))
