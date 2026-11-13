"""Same-burst legacy consumers, preserving original failures and corruption."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from helix_isac.storage import PROJECT,checked,load
from helix_isac.transport.shared_control_rx import read_axis,valid_bytes


class LegacyRxEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_rx_integration_validation_001'

    def receipt(self):
        pin=load(self.stage/'ACCEPTED_EXECUTIONS.json')['candidate']
        return Path(pin['path']).parent,load(checked(pin))

    def test_current_compiled_inputs_and_all_tool_wait_witnesses(self):
        root,r=self.receipt();self.assertEqual(r['status'],'PASS')
        self.assertEqual([c['returncode']for c in r['commands']],[0,0,0,0])
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())

    def test_original_negative_and_fixture_failures_keep_their_own_statuses(self):
        b=load(self.stage/'ACCEPTED_EXECUTIONS.json')
        for key,expected in [('missing_glbl_failure',[0,0,1]),('ready_race_fixture_failure',[0,0,0,0])]:
            r=load(checked(b[key]));self.assertEqual(r['status'],'FAILED')
            self.assertEqual([c['returncode']for c in r['commands']],expected)
            if key=='ready_race_fixture_failure':self.assertIn('Fatal: RF held word changed',r['failure'])
        r=load(checked(b['original_negative']));self.assertEqual(r['status'],'PASS')
        q=load(checked(r['oracle']));self.assertEqual(q['status'],'OBSERVED_ORIGINAL_HIDDEN_CAPTURE_AND_RF_CORRUPTION')
        c=q['cases'][0]['counts'];self.assertEqual((c['rf_inputs'],c['rf_outputs'],c['hidden_captures']),(1536,1622,86))
        self.assertFalse(q['cases'][0]['rf_exact'])

    def test_three_transfers_have_exact_rf_words_last_and_no_hidden_capture(self):
        root,r=self.receipt();q=load(checked(r['oracle']))
        for row in q['cases']:
            self.assertEqual((row['counts']['rf_inputs'],row['counts']['rf_outputs'],row['counts']['hidden_captures']),(1553,1553,0))
            self.assertTrue(row['rf_exact'])
            lines=checked(row['traces']['RF_OUT']).read_text().splitlines()
            self.assertEqual(sum(int(line.split()[1],16)for line in lines),113)
        self.assertFalse(q['continuous_throughput_qualified']);self.assertFalse(q['physical_reset_or_cdc_or_25ms_qualified'])

    def test_control_queue_fault_does_not_corrupt_other_consumers(self):
        root,r=self.receipt();q=load(checked(r['oracle']));normal,stress=q['cases']
        self.assertEqual((normal['counts']['envelopes'],normal['counts']['fault']),(2,0))
        c=stress['counts'];self.assertEqual((c['fault'],c['route_fault']),(1,1))
        self.assertEqual(c['route_enqueued']+c['route_dropped'],8);self.assertGreater(c['route_dropped'],0)
        for row in q['cases']:
            self.assertEqual((row['counts']['route_legacy'],row['counts']['ps_frames']),(20,3))
            self.assertTrue(row['arp_fcs_exact'])
        self.assertFalse(q['actual_router_fault_delivery_bound']);self.assertFalse(q['actual_c_actor_executed'])

    def test_complete_original_core_and_real_vendor_fifo_inputs_are_pinned(self):
        root,r=self.receipt();binding=load(checked(r['oracle']))
        self.assertTrue(binding['original_full_arp_ip_udp_executed']);self.assertTrue(binding['full_stream_manager_executed'])
        inp=load(checked(binding['input']));self.assertTrue(inp['three_core_instance_bodies_identical'])
        self.assertTrue(inp['fifo_xci_component_parameters_identical']);self.assertTrue(inp['fifo_xci_project_and_runtime_parameters_differ'])
        self.assertFalse(inp['actual_ascii_command_parser_executed'])
        self.assertEqual(inp['clocks_ns'],dict(logic_tx=6.4,rx=6.4,rx_phase=1.1,rf=4.069))

    def test_ps_payloads_and_raw_legacy_bits_match_same_burst(self):
        root,r=self.receipt();q=load(checked(r['oracle']));inp=load(checked(q['input']))
        from helix_isac.transport.legacy_rx import split_axis
        for fixture,row in zip(inp['cases'],q['cases']):
            words=read_axis(checked(row['traces']['PS']));frames,partial=split_axis(words)
            self.assertFalse(partial);self.assertEqual([valid_bytes(f).hex()for f in frames],fixture['ps_payloads'])
        self.assertFalse(q['hardware_accessed']);self.assertEqual(q['rf_operations'],0)

    def test_separate_full_component_oocs_are_not_an_assembled_physical_result(self):
        r=load(checked(load(self.stage/'ACCEPTED_EXECUTIONS.json')['mapping']))
        self.assertEqual(r['status'],'PASS');self.assertEqual([c['returncode']for c in r['commands']],[0,0])
        q=load(checked(r['oracle']));self.assertEqual(len(q['components']),2)
        for row in q['components']:
            self.assertEqual(row['blackboxes'],0)
            for key in ['dcp','utilization','timing','cell_inventory']:checked(row[key])
        self.assertFalse(q['complete_assembly_synthesized']);self.assertFalse(q['place_route_performed'])
        self.assertFalse(q['physical_reset_or_cdc_or_timing_qualified'])

    def test_synthesis_pause_waits_for_monolithic_phase_without_terminate_or_kill(self):
        from helix_isac import runner,cli
        from helix_isac.storage import atomic_json,descriptor
        from helix_isac.transport import legacy_rx_validation as validation,legacy_rx_reference,legacy_rx_synthesis
        with tempfile.TemporaryDirectory()as directory:
            project=Path(directory);root=project/'results/paused';root.mkdir(parents=True)
            (project/'state/runtime').mkdir(parents=True)
            script=root/'fake.tcl';script.write_text('controlled process model; no real tool')
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='pause-test'),dict(process_identity={'pid':1}))
            clock=[0.0]
            class Child:
                pid=12345
                polls=0
                def poll(self):
                    self.polls+=1
                    if self.polls==1:atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed operator pause'))
                    return None if self.polls<5 else 0
                def wait(self):return 0
                def terminate(self):raise AssertionError('must not terminate monolithic synthesis')
                def kill(self):raise AssertionError('must not kill monolithic synthesis')
            def sleep(seconds):clock[0]+=10.0
            with patch.object(validation,'PROJECT',project),patch.object(runner,'PROJECT',project), \
                 patch.object(validation,'admit',return_value=owner),patch.object(validation,'source_identity',return_value={}), \
                 patch.object(legacy_rx_reference,'archive_reference',return_value=[]), \
                 patch.object(legacy_rx_synthesis,'prepare',return_value=([dict(top='controlled',script=descriptor(script))],[])), \
                 patch.object(legacy_rx_synthesis,'analyze')as analyze,patch.object(cli,'save_current'), \
                 patch.object(validation,'process_identity',return_value={'pid':12345,'start_ticks':1}), \
                 patch.object(validation.subprocess,'Popen',return_value=Child())as popen, \
                 patch.object(validation.time,'monotonic',side_effect=lambda:clock[0]),patch.object(validation.time,'sleep',side_effect=sleep):
                validation.run(root,entry=project/'scripts/synth-legacy-rx',started_ns=1,mapping=True)
            self.assertGreaterEqual(clock[0],20);self.assertEqual(popen.call_count,1);analyze.assert_not_called()
            r=load(root/'LEGACY_RX_RECEIPT.json');self.assertEqual(r['status'],'STOPPED_BY_REQUEST')
            self.assertEqual([c['returncode']for c in r['commands']],[0])
            self.assertTrue(load(root/'STOP_REQUEST.json')['cooperative_synthesis'])
