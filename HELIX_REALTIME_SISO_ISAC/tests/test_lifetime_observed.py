"""Full-lifetime event gate evidence, scoped model timing, and provenance."""
from pathlib import Path
import csv
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.legacy_lifetime_timing import logical_edif

STAGE=PROJECT/'results/lifetime_observed_validation_001'


def execution():
    binding=load(STAGE/'ACCEPTED_EXECUTION.json')
    return binding,Path(checked(binding['receipt'])).parent


class LifetimeObservedEvidenceTests(unittest.TestCase):
    def test_complete_wrapper_and_legacy_rx_payload_have_same_run_evidence(self):
        binding,root=execution();q=load(checked(binding['qa']))
        self.assertEqual(q['status'],'PASS_FULL_LIFETIME_EVENT_GATE_AND_STOPPED_RESET_RETENTION')
        self.assertEqual(q['wire_fcs_frames'],3)
        payload=checked(q['actual_rx_legacy_ps_payload']).read_bytes()
        rows=[r.split() for r in checked(q['cases'][0]['received_legacy_ps']).read_text().splitlines()]
        self.assertEqual(b''.join(int(r[0],16).to_bytes(8,'little') for r in rows),payload)
        self.assertEqual((len(rows),rows[-1][-1]),(8,'1'))
        for name in ['legacy_lifetime_observed_assembly.sv','legacy_lifetime_cdc_assembly.sv','legacy_return_assembly_candidate.sv','hrt_wire_event_csr.sv']:
            current=PROJECT/'src/helix_isac/transport/rtl'/name
            self.assertEqual(current.read_bytes(),(root/'source_archive/src/helix_isac/transport/rtl'/name).read_bytes())
        self.assertFalse(q['actual_full_hre_control_request_path'])
        self.assertFalse(q['physical_clock_reset_io_or_pnr_qualified'])

    def test_fresh_mac_event_precedes_ioc_and_ack_follows_retirement(self):
        binding,root=execution();n=load(checked(binding['native']))
        self.assertTrue(n['runtime_shared_model_clock']);self.assertTrue(n['rx_dma_cache_are_fakes'])
        self.assertFalse(n['current_full_hre_to_c_rx_dma_path_integrated'])
        for i in [0,5]:
            case=n['cases'][i];self.assertTrue(case['event_observed_before_ioc'])
            reads=[r for r in case['source_rows'] if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual(len(reads),24)
            self.assertTrue(all(not r['dma_start_seen'] and not r['tx_cache_prepare_seen'] for r in reads))
            ack=[r for r in case['source_rows'] if (r['kind'],r['offset'],r['value'])==(2,32,5)]
            self.assertEqual(len(ack),1);self.assertEqual(ack[0]['ack_owner_state'],[1,0,0])
            self.assertEqual(case['supervisor']['completed'],1)

    def test_stopped_domain_resets_and_postack_reset_do_not_adopt_another_lifetime(self):
        binding,root=execution();q=load(checked(binding['qa']));n=load(checked(binding['native']))
        for i in [1,2,3]:
            c=q['cases'][i]['counts'];self.assertEqual((c['dma_beats'],c['tap_words'],c['retired'],c['nonce']),(3,3,0,777))
            self.assertTrue(c['fatal']&16);self.assertEqual((c['pulse_seen'],c['lifetime_faults']),(1,1<<(i-1)))
            self.assertEqual(n['cases'][i]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
            self.assertFalse(n['cases'][i]['dma_ioc_substitute_provided'])
        c=q['cases'][5]['counts'];self.assertEqual((c['retired'],c['nonce'],c['lifetime_faults']),(1,777,4))
        self.assertTrue(c['fatal']&16);self.assertEqual(n['cases'][5]['supervisor'],dict(completed=1,failed_pending=0,hct_fault=1,hct_pending=0))
        self.assertEqual(n['cases'][5]['idle_fault_delivery'],'EXPLICIT_HWE_READY_PROBE_THEN_HDS_STOP_NOT_IRQ')

    def test_raw_preoffer_is_not_hidden_by_the_complete_assembly_gate(self):
        binding,root=execution();q=load(checked(binding['qa']));n=load(checked(binding['native']))
        c=q['cases'][4]['counts'];self.assertEqual((c['dma_beats'],c['tap_words'],c['retired']),(0,0,0));self.assertTrue(c['fatal']&8)
        self.assertEqual(n['cases'][4]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertTrue(all(not r['dma_start_seen'] and not r['tx_cache_prepare_seen'] for r in n['cases'][4]['source_rows']))
        self.assertEqual(checked(q['cases'][4]['accepted_hrt']).read_bytes(),b'')

    def test_new_ooc_mapping_is_distinct_from_the_preserved_report_location_failure(self):
        binding=load(STAGE/'ACCEPTED_SYNTHESIS.json');q=load(checked(binding['qa']))
        self.assertEqual((q['clb_luts'],q['registers'],q['block_ram_tiles'],q['dsp'],q['blackboxes']),(14650,16227,26,0,0))
        self.assertEqual(q['event_paths'],200);self.assertTrue(q['all_negative_endpoints_match_prior_after_core_prefix'])
        old=load(checked(q['original_failed_receipt']));self.assertEqual((old['status'],old['tool']['returncode']),('FAILED',0))
        self.assertIn('FileNotFoundError',old['failure'])
        with zipfile.ZipFile(checked(q['dcp'])) as z:self.assertEqual(ET.fromstring(z.read('dcp.xml')).find('Top').get('Name'),'legacy_lifetime_observed_assembly')
        self.assertEqual(q['new_synthesis_runs'],0);self.assertFalse(q['physical_clock_reset_io_or_pnr_qualified'])

    def test_scoped_policy_preserves_logic_and_leaves_all_new_event_paths_timed(self):
        q=load(checked(load(STAGE/'ACCEPTED_TIMING.json')['qa']));root=Path(q['original_failed_receipt']['path']).parent
        self.assertEqual((q['failing_paths_before'],q['failing_paths_after'],q['wns_ns']),(44,0,1.292))
        self.assertEqual((q['bounded_gray_bits'],q['receiving_stage_paths'],q['async_clr_cuts'],q['same_clock_udp_reset_paths_left_timed']),(36,105,4,2))
        self.assertEqual((q['hwe_timed_paths'],q['hwe_paths_cut']),(300,False))
        self.assertEqual((root/'CELL_INVENTORY_BEFORE.tsv').read_bytes(),(root/'CELL_INVENTORY_REVIEWED.tsv').read_bytes())
        self.assertEqual(logical_edif((root/'NETLIST_BEFORE.edf').read_text()),logical_edif((root/'NETLIST_AFTER.edf').read_text()))
        self.assertNotIn('event_source/',(root/'APPLIED_CONSTRAINTS.xdc').read_text())
        for name,count in [('BOUNDED_GRAY_PATHS.tsv',36),('RECEIVING_STAGE_PATHS.tsv',105),('UDP_RESET_PATHS_LEFT_TIMED.tsv',2)]:
            rows=list(csv.DictReader((root/name).open(),delimiter='\t'));self.assertEqual(len(rows),count)
            self.assertTrue(all(float(r['requirement_ns'])>0 and float(r['slack_ns'])>=0 for r in rows))
        event=load(checked(q['postpolicy_event_query']));self.assertEqual((event['failing_paths'],event['permit_fanout_paths']),(0,100))
        self.assertGreater(event['permit_min_slack_ns'],0)
        self.assertEqual(sum(r['count'] for r in q['cdc_summary'] if r['severity']=='Warning'),29)
        self.assertFalse(any(r['count'] for r in q['cdc_summary'] if r['severity']=='Critical'))
        self.assertFalse(q['physical_clock_reset_io_or_pnr_qualified'])

    def test_actual_tool_waits_and_retained_c_bsp_are_bound(self):
        binding,root=execution();r=load(checked(binding['receipt']));self.assertEqual(r['status'],'PASS')
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        retained=load(checked(binding['retained']));checked(retained['binary'])
        self.assertEqual(load(checked(retained['previous_15_cases']))['tests_run'],15)
        for key in ['new_c_builds','new_a53_builds','new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations']:self.assertEqual(r[key],0)
        for key in ['p3_dcp_opened','hardware_accessed']:self.assertFalse(r[key])
        q=load(checked(load(STAGE/'ACCEPTED_TIMING.json')['qa']))
        for tool in [q['original_tool'],load(checked(q['postpolicy_event_query']))['tool']]:
            if 'path' in tool:tool=load(checked(tool))
            self.assertEqual(tool['returncode'],0)
            self.assertEqual(load(checked(tool['process']))['process_identity'],load(checked(tool['terminal']))['process_identity'])
