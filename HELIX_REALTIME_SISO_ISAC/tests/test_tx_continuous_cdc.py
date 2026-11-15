"""Saved actual-owner/XPM transactions and strict frozen-bank consumer checks."""
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.tx_continuous_bank import Bank,BankError


class ContinuousCdcTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=load(checked(load(PROJECT/'results/tx_continuous_cdc_validation_001/ACCEPTED_UNITS.json')['receipt']))
        cls.q=load(checked(cls.r['qa']));cls.rows={r['label']:r for r in cls.q['banks']}

    def bank(self,label):return Bank(tuple(int(s,16)for s in checked(self.rows[label]['bank']).read_text().splitlines()))
    def args(self,label):
        r=self.rows[label]
        return dict(cookie=r['cookie'],nonce=r['nonce'],epoch=r['epoch'],operation=r['op'],
                    profile=r['profile']if r['op']in [1,2]else None,
                    transport_fault=bool(r['transport_fault']),context_epoch=r['context_epoch']or None)

    def test_current_actual_owner_and_cdc_were_compiled(self):
        self.assertEqual(self.r['status'],'PASS')
        for name in ['helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv']:
            rows=[pin for pin in self.r['compile_inputs']if pin['path'].endswith('/rtl/'+name)]
            self.assertEqual(len(rows),1)
            self.assertEqual(checked(rows[0]).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl'/name).read_bytes())
        binding=load(checked(self.q['input']))
        self.assertEqual(checked(binding['vendor_xpm']).read_bytes(),checked(binding['vendor_copy']).read_bytes())
        for c in self.r['commands']:
            self.assertEqual(c['returncode'],0)
            a=load(checked(c['process']));b=load(checked(c['terminal']))
            self.assertEqual(a['process_identity'],b['process_identity']);self.assertTrue(b['observed_terminal'])

    def test_all_actual_response_identities_have_expected_disposition(self):
        self.assertEqual(len(self.rows),29)
        for label,row in self.rows.items():
            if row['disposition']=='REJECTED':
                with self.assertRaises(BankError):self.bank(label).verify(**self.args(label))
            else:self.assertEqual(self.bank(label).verify(**self.args(label)),row['disposition'])

    def test_arm_end_and_two_core_frames_are_real_rf_domain_state(self):
        self.assertEqual(self.bank('bootstrap').nonce,0)
        self.assertEqual(self.bank('bootstrap').epoch,1)
        self.assertGreater(self.bank('arm').cookie,2**32)
        self.assertEqual(self.bank('arm').nonce,self.rows['arm']['nonce'])
        self.assertEqual(self.bank('normal_final').stages,(2,2,2,2,2,2))
        self.assertTrue(self.bank('normal_final').flags&8)

    def test_bank_is_frozen_across_reset_and_wrong_release(self):
        self.assertEqual(self.bank('normal_final').words,self.bank('held_old_epoch').words)
        self.assertEqual(self.bank('wrong_release_initial').words,self.bank('wrong_release_preserved').words)
        self.assertTrue(self.rows['wrong_release_preserved']['transport_fault'])

    def test_stale_epoch_and_known_new_context_are_rejected(self):
        for label in ['held_old_epoch','stale_epoch','reset_during_arm','ctrl_resume_old_snapshot']:
            with self.subTest(label=label),self.assertRaises(BankError):self.bank(label).verify(**self.args(label))
        self.assertEqual(self.bank('rearm_new_epoch').epoch,2)

    def test_cancel_and_core_fault_keep_partial_identity(self):
        b=self.bank('ordered_cancel');self.assertEqual(b.fault,256)
        self.assertEqual((b.u64(28),b.u64(30),b.u64(32),b.u64(34)),(self.rows['ordered_cancel']['nonce'],1,1,1))
        self.assertTrue(b.flags&64);self.assertFalse(b.flags&32);self.assertEqual(b.stages[-1],0)
        b=self.bank('core_grid_fault');self.assertEqual((b.fault,b.words[23],b.u64(26)),(4,4,1))
        self.assertEqual(self.bank('cancel_after_core_fault').words[23],4)
        self.assertEqual(self.bank('cancel_during_live_output').words[23],256)
        self.assertEqual(self.bank('cancel_during_live_output').stages[-1],0)
        self.assertEqual(self.bank('cancel_during_live_output').verify(**self.args('cancel_during_live_output')),'CANCEL_ACK_WITH_CORE_FAULT')

    def test_partial_lane_and_held_input_preserve_full_high_bits(self):
        self.assertEqual(self.bank('delayed_lane').u64(38),self.rows['delayed_lane']['nonce'])
        self.assertEqual(self.bank('staged_input_immutable').cookie,60)
        self.assertNotEqual(self.bank('staged_input_immutable').u64(38),999)
        self.assertEqual(self.q['response_lanes'],[704,704])

    def test_parser_rejects_header_and_correlation_mutations(self):
        original=self.bank('arm');args=self.args('arm')
        for index,value in [(0,0),(2,32),(3,original.flags|(1<<31)),(8,123),(38,123),(42,123),(37,4)]:
            with self.subTest(index=index),self.assertRaises(BankError):
                words=list(original.words);words[index]=value;Bank(tuple(words)).verify(**args)
        with self.assertRaises(BankError):Bank(original.words[:-1])

    def test_profile_and_oob_lifetime_errors_are_not_applied_commands(self):
        for label in ['wrong_profile','profile_before_apply','cancel_before_arm','channel_reset','busy_preserved']:
            with self.subTest(label=label),self.assertRaises(BankError):self.bank(label).verify(**self.args(label))
        self.assertEqual(self.rows['profile_changed']['disposition'],'FAULT_SNAPSHOT')

    def test_component_does_not_claim_physical_or_sdk_rf_stop(self):
        self.assertTrue(self.q['actual_tcc1_owner']);self.assertTrue(self.q['actual_vendor_xpm'])
        self.assertTrue(self.q['acks_are_not_rf_stop'])
        self.assertFalse(self.q['physical_cdc_or_timing_qualified'])
        self.assertFalse(self.q['full_sdk_continuous_qualified'])
        self.assertFalse(self.q['hardware_accessed']);self.assertEqual(self.r['new_fft_runs'],0)

    def test_control_wrapper_ooc_preserves_clock_and_review_scope(self):
        r=load(checked(load(PROJECT/'results/tx_continuous_cdc_validation_001/ACCEPTED_OOC.json')['receipt']))
        self.assertEqual(r['status'],'PASS')
        q=load(checked(r['qa']));self.assertTrue(q['control_wrapper_mapped'])
        self.assertEqual(q['clock_model_ns'],4.069);self.assertEqual(q['ctrl_clock_model_ns'],10.0)
        self.assertEqual(q['metrics']['blackboxes'],0)
        for name in ['helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv']:
            rows=[pin for pin in r['compile_inputs']if pin['path'].endswith('/rtl/'+name)]
            self.assertEqual(len(rows),1)
            self.assertEqual(checked(rows[0]).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl'/name).read_bytes())
        self.assertFalse(q['whole_wrapper_timing_qualified']);self.assertFalse(q['async_clock_constraints_reviewed'])
        self.assertFalse(q['physical_or_rf_qualified']);self.assertFalse(r['original_p3_opened'])
