"""Canonical assembly behavior and retained reset-prefix identity evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked


class AssemblyBehaviorEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_assembly_behavior_validation_001'
    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')
    def qa(self):return load(checked(self.binding()['behavior']))
    def wire(self):return load(checked(self.binding()['wire']))
    def native(self):return load(checked(self.binding()['native']))

    def test_failed_ready_race_prefix_is_retained_without_complete_hrt(self):
        b=self.binding();r=load(checked(b['failed_main_execution']));root=Path(b['failed_main_execution']['path']).parent
        self.assertEqual(r['status'],'FAILED');self.assertIn('HRE held word changed',r['failure'])
        self.assertEqual(len((root/'work/HRE_0.hex').read_text().splitlines()),2)
        self.assertFalse(list((root/'events').glob('HRT*')))
        self.assertFalse((root/'LEGACY_RETURN_NATIVE_QA.json').exists())
        self.assertTrue((root/'work/C_EVENT_0_000001.hex').exists())
        self.assertEqual(len(list((root/'work').glob('MB_0_REQUEST_*.hex'))),26)

    def test_actual_canonical_top_is_identical_to_the_mapped_resource_source(self):
        q=self.qa();root=Path(self.binding()['accepted_execution']['path']).parent
        inp=load(checked(q['input']));top=checked(inp['canonical_top'])
        mapped=load(PROJECT/'results/legacy_assembly_validation_001/TOP_DERIVATION.json')
        self.assertEqual(inp['canonical_top']['sha256'],mapped['generated']['sha256'])
        self.assertEqual(top.read_bytes(),checked(mapped['generated']).read_bytes())
        tb=checked(inp['fixture']).read_text()
        self.assertEqual(tb.count('legacy_return_assembly_candidate assembly('),1)
        self.assertNotIn('eth_mac_10g_fifo #(',tb);self.assertNotIn('tx_allow',tb);self.assertNotIn('return_allow',tb)
        self.assertIn('always @(negedge clk)begin e_ready_sample=',tb)
        self.assertIn('assign e_ready=e_ready_sample;',tb)
        self.assertEqual(inp['ready_policy'],'NEGEDGE_REGISTERED_NOT_POSEDGE_COUNTER_COMBINATIONAL')

    def test_two_explicit_cold_release_orders_are_exercised(self):
        cold=self.qa()['cold_release_orders']
        self.assertEqual(cold,[dict(udp=64,rx=24,rf=16),dict(udp=16,rx=24,rf=32)])
        self.assertTrue(self.qa()['canonical_assembly_exercised'])
        self.assertFalse(self.qa()['warm_domain_reset_qualified'])

    def test_new_same_run_two_hrt_completions_and_router_fault_keep_correct_c_state(self):
        n=self.native();q=self.wire()
        self.assertEqual(q['wire_frames_with_fcs'],68)
        self.assertEqual([len(c['mailbox_requests'])for c in n['cases']],[176,26])
        self.assertEqual(n['cases'][0]['final'],dict(faulted=0,pending=0,sequence=2))
        self.assertEqual(n['cases'][1]['final'],dict(faulted=1,pending=0,sequence=0))
        self.assertEqual(n['cases'][1]['ps_after_fault'],2)
        self.assertEqual([e['completed_sequence']for e in n['cases'][0]['events']if e['kind']==4],[1,2])
        self.assertEqual([c['counts']['hold_cycles']for c in q['cases']],[0,0])
        self.assertFalse(q['router_fault_plus_mac_stall_combination_qualified'])

    def test_both_full_directions_remain_exact_after_fixture_gates_are_removed(self):
        q=self.wire();duplex=load(checked(q['duplex_qa']));upload=load(checked(duplex['upload_qa']))
        self.assertEqual([(c['counts']['rf_inputs'],c['counts']['rf_outputs'],c['counts']['hidden_captures'])for c in upload['cases']],[(1553,1553,0)]*2)
        self.assertEqual([r['counts']for r in duplex['returns']],[dict(input_words=113,output_words=113,hidden_captures=0)]*2)
        self.assertEqual([len(c['frames'])for c in q['cases']],[35,33])

    def test_three_completed_reset_probes_are_reused_from_failed001_and_not_reexecuted(self):
        q=self.qa();root=Path(self.binding()['accepted_execution']['path']).parent
        prefix=load(checked(self.binding()['retained_reset_prefix']))
        self.assertFalse(q['reset_probes_executed_in_current_run'])
        self.assertEqual(Path(q['reset_probe_execution_root']).name,'legacy_assembly_behavior_001')
        self.assertFalse(list((root/'work').glob('ASSEMBLY_RESET_?.json')))
        self.assertNotIn('legacy_assembly_reset_agent #(', (root/'legacy_assembly_behavior_tb.sv').read_text())
        self.assertEqual(q['reset_probe_wire_frames'],9);self.assertFalse(prefix['full_outer_pass'])
        for old,new in zip(prefix['reset_probes'],q['reset_probes']):
            for name in ['counts_pin','wire_pin','input_pin','event_pin']:
                self.assertEqual(old[name],new[name]);checked(new[name])
        self.assertFalse(prefix['actual_c_actor_in_reset_probes'])

    def test_rx_and_rf_reset_lifetime_gap_differs_from_udp_retained_fault(self):
        probes=self.qa()['reset_probes'];self.assertEqual([r['counts']['owner_faults']for r in probes],[0,0,1])
        self.assertEqual([r['counts']['source_accepted']for r in probes],[4,4,1])
        self.assertEqual([r['counts']['wire_completed']for r in probes],[4,4,1])
        for row in probes:
            c=row['counts'];self.assertEqual(c['hre_accepted'],0);self.assertEqual(c['input_raw_accepted'],0)
            self.assertEqual(c['accept_during_rf_reset'],0);self.assertLess(c['assert_cycle'],c['release_cycle'])
        events=checked(probes[0]['event_pin']).read_text();self.assertIn('ASSERT_RX_WORD4 4',events)
        self.assertFalse(self.qa()['rx_or_rf_reset_publishes_retained_lifetime_fault'])

    def test_every_retained_reset_wire_has_exact_fcs_and_source_words(self):
        from helix_isac.transport.platform_mac import decode_xgmii
        for probe in self.qa()['reset_probes']:
            wire,starts,terms=decode_xgmii(checked(probe['wire_pin']).read_text().splitlines())
            self.assertEqual(len(wire),probe['wire_frames'])
            for i,frame in enumerate(wire):
                self.assertEqual(frame[-4:],zlib.crc32(frame[:-4]).to_bytes(4,'little'))
                length=int.from_bytes(frame[16:18],'big');self.assertEqual(frame[42:14+length],(0xc01d100000000000+i).to_bytes(8,'little'))
            source=[tuple(int(x,16)for x in line.split())for line in checked(probe['input_pin']).read_text().splitlines()]
            self.assertEqual(source,[(0xc01d100000000000+i,int(i==3))for i in range(len(wire))])

    def test_current_compiled_c_rtl_and_matching_waits_keep_physical_scope_separate(self):
        b=self.binding();r=load(checked(b['accepted_execution']));root=Path(b['accepted_execution']['path']).parent
        self.assertEqual(r['status'],'PASS');self.assertEqual([c['returncode']for c in r['commands']],[0]*7)
        checked(r['binary']);checked(r['simulation_kernel'])
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        q=self.qa()
        for key in ['actual_firmware_or_dma_integrated','full_cdc_or_physical_clock_reset_timing_qualified','continuous_throughput_qualified','actual_firmware_fault_delivery','rf_stop_qualified','p3_dcp_opened','hardware_accessed']:
            self.assertFalse(q[key])
        for key in ['new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations','rf_operations']:self.assertEqual(q[key],0)


if __name__=='__main__':unittest.main()
