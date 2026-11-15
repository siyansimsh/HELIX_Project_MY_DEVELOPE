"""Evidence checks for TX register sealing and the same-run TCC1 component."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.tx_continuous_bank import Bank
from helix_isac.transport.tx_profile_model import TOKEN,WORDS


class TxProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pub=load(PROJECT/'results/tx_profile_validation_001/ACCEPTED_MODEL.json')
        cls.r=load(checked(pub['receipt']));cls.q=load(checked(pub['qa']))
        cls.banks={r['label']:r for r in cls.q['banks']}
    def bank(self,label):return Bank(tuple(int(s,16)for s in checked(self.banks[label]['bank']).read_text().splitlines()))

    def test_actual_original_slaves_and_current_guard_were_compiled(self):
        self.assertEqual(self.r['status'],'PASS');inp=load(checked(self.q['input']))
        self.assertEqual({Path(p['path']).name for p in inp['slaves']},{'OFDM_mod_AXI_LITE.vhd','TxUpsampleIFS_AXI_LITE.vhd'})
        for p in inp['slaves']:checked(p)
        for name in ['tx_profile_guard.sv','tx_profile_bridge.sv','tx_profiled_owner.sv','helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv']:
            pins=[p for p in self.r['compile_inputs']if Path(p['path']).name==name]
            self.assertEqual(len(pins),1);self.assertEqual(checked(pins[0]).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl'/name).read_bytes())
        for c in self.r['commands']:
            self.assertEqual(c['returncode'],0);a=load(checked(c['process']));b=load(checked(c['terminal']))
            self.assertEqual(a['process_identity'],b['process_identity']);self.assertTrue(b['observed_terminal'])

    def test_tx_recipe_is_pinned_and_distinct_from_rx_fcg1(self):
        from helix_isac.transport.fcg1_control import CP,BINS
        inp=load(checked(self.q['input']));audit=load(checked(inp['source_audit']));recipe=load(checked(audit['tx_recipe']))['register_configuration']
        self.assertEqual([v for _,v in WORDS],[r['value']for r in recipe[:4]])
        self.assertNotEqual(WORDS[0][1],CP);self.assertNotEqual(WORDS[1][1],BINS)
        self.assertEqual(TOKEN,(WORDS[1][1]<<32)|WORDS[0][1])
        self.assertFalse(self.q['profile_token_constructed'])

    def test_normal_arm_end_and_completed_frames_use_observed_profile(self):
        self.assertEqual(self.banks['normal_arm']['disposition'],'ARM_APPLIED')
        self.assertEqual(self.banks['normal_end']['disposition'],'END_APPLIED')
        self.assertEqual(self.bank('normal_arm').u64(40),TOKEN)
        self.assertEqual(self.bank('normal_final').stages,(2,2,2,2,2,2))
        self.assertTrue(self.bank('normal_final').flags&8)

    def test_all_cases_have_exact_original_transaction_denominators(self):
        cases=self.q['cases'];self.assertEqual(len(cases),16)
        self.assertEqual([c['faults']for c in cases],[16,4,2,8,1,128,64,32,32,16,0,1,8,1,4,0])
        self.assertEqual([c['writes']for c in cases],[4,0,0,0,0,4,4,4,4,4,4,0,0,0,0,0])
        self.assertEqual([c['reads']for c in cases],[12,0,0,0,0,1,0,12,12,12,4,0,0,0,0,0])
        self.assertEqual(sum(c['writes']for c in cases),28);self.assertEqual(sum(c['reads']for c in cases),53)

    def test_unsealed_or_corrupted_profile_cannot_apply_arm(self):
        for label in ['corrupt_profile_arm','unsealed_arm']:
            with self.subTest(label=label):
                self.assertEqual(self.banks[label]['disposition'],'REJECTED')
                self.assertFalse(self.bank(label).flags&2);self.assertFalse(self.bank(label).flags&256)

    def test_config_fault_reaches_the_same_armed_owner(self):
        for label in ['locked_profile_fault','rf_reset_profile_fault','ctrl_reset_profile_fault','postseal_profile_fault']:
            with self.subTest(label=label):
                self.assertEqual(self.banks[label]['disposition'],'FAULT_SNAPSHOT')
                self.assertTrue(self.bank(label).bridge_fault&4);self.assertEqual(self.bank(label).u64(40),0)
        self.assertEqual(self.bank('locked_profile_fault').stages[-1],2)

    def test_old_p3_arm_and_address_alias_never_reach_original_slave(self):
        for c in self.q['cases']:self.assertEqual(c['ups_arm_word'],0)
        for index in [4,11,12,13]:self.assertEqual(self.q['cases'][index]['writes'],0)
        self.assertEqual(self.banks['clock_resume_arm']['disposition'],'ARM_APPLIED')

    def test_no_full_dsp_or_physical_timing_claim_is_inherited(self):
        self.assertTrue(self.q['actual_original_tx_slaves']);self.assertTrue(self.q['actual_vendor_converter']);self.assertTrue(self.q['actual_tcc1_owner']);self.assertTrue(self.q['actual_composed_top'])
        self.assertFalse(self.q['full_sdk_or_dsp_continuous_qualified']);self.assertFalse(self.q['physical_or_rf_qualified'])
        self.assertEqual(self.r['new_fft_runs'],0);self.assertEqual(self.r['new_synthesis_runs'],0)
        self.assertFalse(self.r['original_p3_opened']);self.assertFalse(self.r['hardware_accessed'])
