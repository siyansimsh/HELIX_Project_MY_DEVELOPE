"""Pinned CDC topology and constructed duplex data, separate from physical RF."""
import csv
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked


class LegacyCdcEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_cdc_validation_001'

    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')

    def test_all41_original_endpoints_have_actual_sync_chain_net_witnesses(self):
        q=load(checked(self.binding()['classification']))
        self.assertEqual(q['counts'],dict(COMBINATIONAL_RX_INIT=1,XPM_RESET_SINGLE=4,GRAY_BUS=36))
        self.assertEqual(len(q['observations']),41);self.assertTrue(q['cdc10_fix_required'])
        for row in q['observations']:
            self.assertGreaterEqual(len(row['receiving_stages']),2)
            if row['classification']!='COMBINATIONAL_RX_INIT':self.assertEqual(row['direct_q_to_d'],'1')
        r=load(checked(self.binding()['original_inventory']));self.assertEqual(r['status'],'PASS')
        self.assertFalse(r['p3_dcp_opened']);self.assertEqual(r['new_synthesis_runs'],0)

    def test_both_constructed_duplex_cases_preserve_all_words_and_boundaries(self):
        r=load(checked(self.binding()['duplex']));q=load(checked(r['oracle']));self.assertEqual(r['status'],'PASS')
        self.assertEqual(q['constructed_return_words'],226);self.assertFalse(q['adc_or_decoder_executed'])
        for row in q['returns']:
            self.assertEqual(row['counts'],dict(input_words=113,output_words=113,hidden_captures=0))
            data=[tuple(int(v,16)for v in line.split())for line in checked(row['output']).read_text().splitlines()]
            self.assertEqual([x[0]for x in data],[0xa17e000000000000+i for i in range(113)])
            self.assertEqual(sum(x[1]for x in data),29)
        inp=load(checked(q['input']));self.assertEqual(inp['rf_clock_ns'],[4.069,9.4])

    def test_upload_arp_ps_and_fault_continuation_remain_same_burst_exact(self):
        q=load(checked(load(checked(self.binding()['duplex']))['oracle']));upload=load(checked(q['upload_qa']))
        self.assertEqual([c['counts']['good']for c in upload['cases']],[22,28])
        for row in upload['cases']:
            self.assertEqual((row['counts']['rf_inputs'],row['counts']['rf_outputs'],row['counts']['hidden_captures']),(1553,1553,0))
            self.assertTrue(row['rf_exact']);self.assertTrue(row['arp_fcs_exact'])
        c=upload['cases'][1]['counts'];self.assertEqual((c['route_fault'],c['route_enqueued'],c['route_dropped']),(1,4,4))
        self.assertFalse(q['actual_c_actor_executed'])

    def test_current_duplex_compiled_dut_and_all_tool_waits_are_pinned(self):
        pin=self.binding()['duplex'];root=Path(pin['path']).parent;r=load(checked(pin))
        self.assertEqual([c['returncode']for c in r['commands']],[0,0,0,0])
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(root/'source_archive')).read_bytes())

    def test_new_scoped_review_preserves_netlist_and_keeps_gray_and_receiving_paths_timed(self):
        r=load(checked(self.binding()['reviewed']));self.assertEqual(r['status'],'PASS')
        q=load(checked(r['qa']));result=q['policy_result']
        self.assertTrue(q['netlist_unchanged']);self.assertEqual((result['bounded_gray_paths'],result['receiving_stage_paths']),(36,101))
        self.assertEqual(result['failing_setup_endpoints'],0);self.assertGreaterEqual(result['wns_ns'],0)
        self.assertEqual(len([g for g in result['groups']if g['kind']=='single_bit']),5)
        self.assertEqual(len([g for g in result['groups']if g['kind']=='gray']),8)
        self.assertFalse(result['cdc_waivers_added']);self.assertFalse(result['blanket_clock_groups_added'])
        self.assertFalse(q['physical_cdc_or_reset_or_timing_qualified'])

    def test_clean_registered_crossing_has_init0_and_no_combinational_logic(self):
        r=load(checked(self.binding()['reviewed']));q=load(checked(r['qa']))
        crossing=next(row for row in q['crossings']if row['dest_cell']=='rx_init_pipe_reg[0]')
        self.assertEqual((crossing['source_cell'],crossing['direct_q_to_d'],crossing['dest_init'],crossing['dest_async_reg']),
                         ('rx_init_launch_reg','1',"1'b0",'1'))
        m=load(checked(self.binding()['mapping']));mq=load(checked(m['oracle']))
        self.assertEqual(len(mq['components']),1);self.assertEqual(mq['components'][0]['blackboxes'],0)
        self.assertFalse(mq['place_route_performed'])

    def test_earlier_query_and_duplex_failures_are_retained_without_upgrade(self):
        b=self.binding()
        for key in ['query_root_failure','duplex_declaration_failure','duplex_ready_model_failure']:
            r=load(checked(b[key]));self.assertEqual(r['status'],'FAILED')
        failed=load(checked(b['duplex_declaration_failure']));self.assertEqual([c['returncode']for c in failed['commands']],[0,1])
        failed=load(checked(b['duplex_ready_model_failure']));self.assertIn('Fatal: legacy model bound',failed['failure'])
        self.assertEqual([c['returncode']for c in failed['commands']],[0,0,0,0])
