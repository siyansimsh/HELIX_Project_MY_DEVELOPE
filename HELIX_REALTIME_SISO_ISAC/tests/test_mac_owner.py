"""Pinned same-run RXR1/MAC evidence and separately corrected owner units."""
from pathlib import Path
import unittest
import zlib
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.platform_owner import read_axis


class MacOwnerEvidenceTests(unittest.TestCase):
    main=PROJECT/'results/mac_owner_002'
    units=PROJECT/'results/mac_owner_units_001'
    analysis=PROJECT/'results/mac_owner_analysis_001'

    def test_main_simulation_pass_is_preserved_inside_the_failed_unit_campaign(self):
        r=load(self.main/'PLATFORM_MAC_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIn('simulate_mac_owner_fault_tb',r['failure'])
        self.assertEqual(len(r['simulations']),1);self.assertEqual(len(r['simulations'][0]['scenarios']),3)
        command=next(c for c in r['commands'] if c['name']=='simulate_rxr1_mac_tb')
        out=checked(command['stdout']).read_text();self.assertIn('RESULT PASS rxr1_mac_tb',out)
        self.assertEqual(command['returncode'],0);checked(command['simulation_kernel'])
        a=load(self.analysis/'SAVED_MAC_OWNER_ANALYSIS.json');self.assertEqual(a['status'],'PASS')
        self.assertFalse(a['new_xsim_executed']);self.assertEqual(a['source_outer_status'],'FAILED')
        bindings=load(PROJECT/'results/mac_deadline_validation_001/PRIOR_ANALYZER_BINDING_001.json')['source_bindings']
        for pin in a['inputs']:
            archived=next((row['archive'] for row in bindings if row['recorded']==pin),None)
            if archived:self.assertEqual(checked(archived).stat().st_size,pin['size_bytes']);self.assertEqual(archived['sha256'],pin['sha256'])
            else:checked(pin)

    def test_historical_rtl_and_fixture_match_the_specific_executed_archive(self):
        names=['rxm1_mac_boundary.sv','rxr1_mac_path_candidate.sv','rxm1_eth_egress.sv','rxs1_register_candidate.sv','rxs1_session_candidate.sv']
        for root in [self.main,self.units]:
            r=load(root/'PLATFORM_MAC_RECEIPT.json');outer=load(root/'RUNNER_RECEIPT.json');config=load(checked(outer['config']))
            entry=descriptor(root/'source_archive/scripts/test-platform-mac')
            self.assertEqual((entry['sha256'],entry['size_bytes']),(config['entry']['sha256'],config['entry']['size_bytes']))
            checked(dict(config['manager'],path=str(root/'source_archive/src/helix_isac/runner.py')))
            self.assertEqual(outer['owned_processes_after'],[])
            for row in load(checked(r['source_archive']))['files']:
                if Path(row['original']['path']).name in names:
                    checked(row['archive']);self.assertEqual(row['original']['sha256'],row['archive']['sha256'])
            for pin in r['compile_inputs']:checked(pin)
            for command in r['commands']:
                self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        # Later deadline RTL/fixtures have their own execution roots. This
        # evidence retains the pre-deadline archives rather than asserting
        # that today's same-name sources were used by the historical run.

    def test_corrected_units_pass_without_rerunning_the_completed_main_simulation(self):
        r=load(self.units/'PLATFORM_MAC_RECEIPT.json');self.assertEqual(r['status'],'PASS');self.assertTrue(r['owner_faults_only'])
        self.assertEqual(len(r['simulations']),1);self.assertEqual(r['simulations'][0]['top'],'mac_owner_fault_tb')
        self.assertEqual(set(r['simulations'][0]['scenarios']),{f'mac_owner_unit_{i}' for i in range(14)})
        self.assertFalse(r['rxr1_stop_includes_mac'])
        q=load(checked(r['oracle']));self.assertFalse(q['rxr1_mac_integration_rerun'])

    def test_all_actual_wire_bytes_fcs_and_source_owners_are_bound(self):
        q=load(self.analysis/'MAC_OWNER_QA.json');self.assertEqual(q['status'],'PASS')
        self.assertEqual((q['rx_wire_frames'],q['constructed_legacy_wire_frames'],q['ethernet_fcs_checks']),(24,24,48))
        accepted=read_axis((self.main/'work/OWNER_ACCEPT.hex').read_text().splitlines(),owner_column=True)
        normal=[a for a in accepted if not a['bad']]
        self.assertEqual(len(normal),48)
        for frame,source in zip(q['frames'],normal):
            data=checked(frame['frame']).read_bytes();self.assertEqual(data[:-4],source['data']);self.assertEqual(frame['owner'],source['owner'])
            self.assertEqual(data[-4:],zlib.crc32(data[:-4]).to_bytes(4,'little'))
        self.assertEqual({r['start_lane'] for r in q['frames']},{0,4})

    def test_stop_banks_follow_the_selected_rx_term_and_keep_lifetime_counts(self):
        q=load(self.analysis/'MAC_OWNER_QA.json');rx=[r for r in q['frames'] if r['owner']==1]
        self.assertEqual((q['counts']['early_completed'],q['counts']['early_bank']),(10,0))
        self.assertLess(q['counts']['early_cycle'],rx[11]['term_cycle'])
        for cookie,count in [(3,12),(6,24)]:
            b=q['banks'][str(cookie)];self.assertEqual((b['flags'],b['completed'],b['udp_faults']),(0x131,count,0))
            event=next(e for e in q['bank_events'] if e['cookie']==cookie)
            self.assertGreaterEqual(event['udp_cycle'],rx[count-1]['term_cycle'])
        self.assertEqual(q['counts']['last_rx_term_cycle']-q['counts']['last_rx_axis_cycle'],1067)

    def test_bounded_owner_queue_and_bad_mac_frame_keep_a_known_prefix(self):
        q=load(self.analysis/'MAC_OWNER_QA.json');self.assertEqual((q['owner_queue_peak'],q['owner_queue_capacity']),(3,4))
        c=q['counts'];self.assertEqual((c['rx_completed'],c['legacy_completed'],c['good_frames'],c['bad_frames'],c['overflow_frames']),(24,24,48,1,0))
        self.assertEqual((c['legacy_axis_frames'],q['actual_mac_bad_drops'],c['mac_faults']),(25,1,0x12))
        b=q['banks']['7'];self.assertTrue(b['flags']&64);self.assertFalse(b['flags']&32);self.assertEqual(b['completed'],24);self.assertNotEqual(b['udp_faults'],0)

    def test_independent_axis_reader_rejects_interleaving_and_invalid_keep(self):
        with self.assertRaisesRegex(ValueError,'OWNER_INTERLEAVED'):
            read_axis(['1 1 0000000000000000 ff 0 0','2 0 0000000000000000 ff 1 0'],owner_column=True)
        for keep in ['00','05']:
            with self.assertRaisesRegex(ValueError,'AXI_KEEP'):read_axis([f'0000000000000000 {keep} 1 0'])
        with self.assertRaisesRegex(ValueError,'UNTERMINATED'):read_axis(['0000000000000000 ff 0 0'])

    def test_digital_mac_completion_does_not_grant_fft_rf_or_physical_identity(self):
        q=load(self.analysis/'MAC_OWNER_QA.json')
        self.assertTrue(q['rxr1_stop_includes_mac']);self.assertTrue(q['legacy_frame_contention_tested'])
        self.assertEqual((q['new_rf_acquisitions'],q['cb_tb_crc_evaluations']),(0,0))
        for key in ['new_fft_executed','actual_arp_protocol_tested','physical_p3_boundary_confirmed','hardware_accessed',
                    'physical_transport_qualified','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified']:
            self.assertFalse(q[key])


class P3BoundaryQueryEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/p3_boundary_query_001'
    audit=PROJECT/'results/p3_boundary_validation_001'

    def test_license_block_precedes_boundary_query_and_is_not_a_design_failure(self):
        r=load(self.root/'P3_BOUNDARY_RECEIPT.json');self.assertEqual(r['status'],'FAILED')
        self.assertEqual(r['tool_execution']['returncode'],1)
        self.assertIn('sd_fec@2018.04',checked(r['tool_execution']['stderr']).read_text())
        q=load(self.audit/'P3_QUERY_LIMITATION_001.json');self.assertEqual(q['classification'],'BLOCKED_IP_LICENSE_BEFORE_QUERY')
        self.assertFalse(q['boundary_query_executed']);self.assertFalse(q['tx_inventory_available'])
        self.assertFalse((self.root/'TX_BEFORE.tsv').exists());self.assertEqual(q['phase'],'setup')
        self.assertEqual(load(checked(r['tool_execution']['process']))['process_identity'],load(checked(r['tool_execution']['terminal']))['process_identity'])

    def test_original_p3_dcp_matches_archive_and_metadata_does_not_replace_netlist(self):
        q=load(self.audit/'P3_QUERY_LIMITATION_001.json')
        self.assertEqual(checked(q['dcp']).read_bytes(),checked(q['dcp_copy']).read_bytes())
        h=load(checked(q['hwh_observations']));self.assertFalse(h['linked_netlist_boundary_confirmed']);self.assertFalse(h['metadata_has_p3_tx_patch_identity'])
        self.assertEqual(h['metadata_attributes']['TIMESTAMP'],'Tue Oct 20 06:20:31 2026');checked(h['metadata'])
        r=load(self.root/'P3_BOUNDARY_RECEIPT.json')
        for key in ['resynthesized','new_ip_generated','design_modified','checkpoint_written','hardware_accessed']:self.assertFalse(r[key])
        self.assertEqual(r['current_deployed_boot_identity'],'UNKNOWN')
