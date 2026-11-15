"""Verify saved TCC1 component execution and its current compiled DUT identity."""
import unittest
from helix_isac.storage import PROJECT,load,checked


class ContinuousOwnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=load(checked(load(PROJECT/'results/tx_continuous_validation_001/ACCEPTED_UNITS.json')['receipt']))
        cls.qa=load(checked(cls.r['qa']))

    def test_current_dut_and_fixture_were_compiled_and_tools_terminated(self):
        self.assertEqual(self.r['status'],'PASS')
        self.assertEqual([c['name']for c in self.r['commands']],['rtl_compile','elaborate','simulate'])
        for c in self.r['commands']:
            self.assertEqual(c['returncode'],0)
            a=load(checked(c['process']));b=load(checked(c['terminal']))
            self.assertEqual(a['process_identity'],b['process_identity'])
            self.assertTrue(b['observed_terminal']);self.assertEqual(b['returncode'],0)
        for relative in ['src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv','tests/rtl/tx_continuous_tb.sv']:
            pins=[pin for pin in self.r['compile_inputs']if pin['path'].endswith('/source_archive/'+relative)]
            self.assertEqual(len(pins),1)
            self.assertEqual(checked(pins[0]).read_bytes(),(PROJECT/relative).read_bytes())

    def test_actual_burst_crosses_16_with_retained_completed_prefix(self):
        rows=self.qa['cases'];self.assertEqual(len(rows),35)
        self.assertEqual([(rows[i]['begun'],rows[i]['completed'],rows[i]['finished'])for i in [0,1]],[(2,2,1),(20,20,1)])
        self.assertEqual((rows[3]['begun'],rows[3]['completed']),(3,1))

    def test_faults_prevent_false_completion_and_remain_distinct(self):
        for index,mask in self.qa['negative_fault_masks'].items():
            self.assertEqual(self.qa['cases'][int(index)]['faults']&mask,mask)
        self.assertEqual(self.qa['cases'][12]['completed'],0)
        self.assertEqual(self.qa['cases'][31]['completed'],0)

    def test_component_scope_does_not_claim_full_chain_cdc_or_rf(self):
        self.assertFalse(self.qa['full_ifft_cp_fir_or_mac_in_this_run'])
        self.assertFalse(self.qa['coherent_cdc_qualified'])
        self.assertFalse(self.qa['full_same_sdk_continuous_qualified'])
        self.assertFalse(self.qa['hardware_accessed'])
        self.assertEqual(self.r['new_fft_runs'],0)

    def test_saved_model_default_lengths_use_same_current_owner(self):
        r=load(checked(load(PROJECT/'results/tx_continuous_validation_001/ACCEPTED_SAVED.json')['receipt']))
        self.assertEqual(r['status'],'PASS')
        for pin in r['compile_inputs']:
            if pin['path'].endswith('/source_archive/src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv'):
                self.assertEqual(checked(pin).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv').read_bytes())
                break
        else:self.fail('current owner absent from saved-model compile inputs')
        q=load(checked(r['qa']));row=q['cases'][0]
        self.assertEqual((row['grid_words'],row['cp_words'],row['dac_words']),(24360,30944,247552))
        self.assertEqual(row['completed'],2);self.assertTrue(row['finished'])
        self.assertFalse(q['full_same_sdk_continuous_qualified'])

    def test_saved_model_mutations_keep_original_failed_result(self):
        r=load(checked(load(PROJECT/'results/tx_continuous_validation_001/ACCEPTED_SAVED.json')['receipt']))
        q=load(checked(r['qa']));binding=load(checked(q['input']))
        self.assertEqual(load(checked(binding['parent_failed_receipt']))['status'],'FAILED')
        self.assertEqual(len(q['cases']),7)
        for row,mask in zip(q['cases'][1:],[2,2,8,8,32,16]):
            self.assertEqual(row['faults']&mask,mask)
            self.assertEqual(row['completed'],2 if row['case']==6 else 0)
            self.assertEqual(row['fault_sequence'],2 if row['case']==1 else 0 if row['case']==6 else 1)
        self.assertEqual(q['cases'][1]['committed'],1)
        self.assertEqual(q['cases'][4]['cp_completed'],0)
        self.assertEqual(q['cases'][6]['started'],2)

    def test_ooc_maps_the_same_qualified_rf_core_without_physical_claim(self):
        r=load(checked(load(PROJECT/'results/tx_continuous_validation_001/ACCEPTED_OOC.json')['receipt']))
        self.assertEqual(r['status'],'PASS');self.assertTrue(r['source_pre_post'])
        q=load(checked(r['qa']));self.assertEqual(q['metrics']['blackboxes'],0)
        self.assertEqual(q['clock_model_ns'],4.069)
        pins=[pin for pin in r['compile_inputs']if pin['path'].endswith('/rtl/helix_tx_continuous_owner.sv')]
        self.assertEqual(len(pins),1)
        self.assertEqual(checked(pins[0]).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv').read_bytes())
        self.assertEqual(q['model_synthesis_timing_met'],q['metrics']['wns_ns']>=0)
        self.assertFalse(q['place_route_run']);self.assertFalse(q['physical_or_rf_qualified'])
        self.assertFalse(q['coherent_cdc_qualified']);self.assertFalse(r['original_p3_opened'])

    def test_optimized_owner_preserves_all_31_ports_in_lockstep(self):
        for name in ['ACCEPTED_LOCKSTEP_UNITS.json','ACCEPTED_LOCKSTEP_SAVED.json']:
            binding=load(PROJECT/'results/tx_continuous_timing_001'/name)
            r=load(checked(binding['receipt']));q=load(checked(r['qa']))
            self.assertEqual(r['status'],'PASS');self.assertEqual(q['compared_outputs'],31)
            self.assertGreater(q['compared_edges'],100)
            setup=load(checked(q['lockstep']));self.assertFalse(setup['any_cases_skipped'])
            self.assertEqual(setup['output_count'],31)
            before=checked(setup['reference']).read_text()
            renamed=checked(setup['renamed_reference']).read_text()
            self.assertEqual(renamed.replace('module helix_tx_continuous_owner_before_timing #(',
                                            'module helix_tx_continuous_owner #(',1),before)
            pins=[pin for pin in r['compile_inputs']if pin['path'].endswith('/rtl/helix_tx_continuous_owner.sv')]
            self.assertEqual(len(pins),1)
            self.assertEqual(checked(pins[0]).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv').read_bytes())


if __name__=='__main__':unittest.main()
