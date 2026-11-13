"""Current deadline RTL, exported timeout banks and same-DCP scoped review."""
import ast
from collections import Counter
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked,descriptor


class MacDeadlineEvidenceTests(unittest.TestCase):
    main=PROJECT/'results/mac_deadline_001'
    banks=PROJECT/'results/mac_deadline_banks_002'
    synth=PROJECT/'results/mac_owner_synth_001'
    review=PROJECT/'results/mac_owner_cdc_review_002'
    validation=PROJECT/'results/mac_deadline_validation_001'

    def test_current_dut_matches_actual_main_mapping_and_timeout_compile_inputs(self):
        for root,name,key in [(self.main,'PLATFORM_MAC_RECEIPT.json','compile_inputs'),(self.banks,'PLATFORM_MAC_RECEIPT.json','compile_inputs'),(self.synth,'MAC_OWNER_SYNTH_RECEIPT.json','compile_files')]:
            r=load(root/name)
            for pin in r[key]:
                p=checked(pin)
                if p.is_relative_to(root/'source_archive'):
                    self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
            outer=load(root/'RUNNER_RECEIPT.json');self.assertEqual(outer['status'],'PASS');self.assertEqual(outer['owned_processes_after'],[])
            config=load(checked(outer['config']));archived=root/'source_archive/scripts'/Path(config['entry']['path']).name
            self.assertEqual(descriptor(archived)['sha256'],config['entry']['sha256'])
            checked(dict(config['manager'],path=str(root/'source_archive/src/helix_isac/runner.py')))

    def test_deadline_version_rechecks_mac_bytes_and_final_stop_on_two_windows(self):
        r=load(self.main/'PLATFORM_MAC_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual([(s['top'],len(s['scenarios'])) for s in r['simulations']],[('rxr1_mac_tb',3),('mac_owner_fault_tb',25)])
        q=load(checked(r['oracle']));self.assertEqual((q['rx_wire_frames'],q['constructed_legacy_wire_frames'],q['ethernet_fcs_checks']),(24,24,48))
        prior=load(PROJECT/'results/mac_owner_analysis_001/MAC_OWNER_QA.json')
        self.assertEqual([x['frame']['sha256'] for x in q['frames']],[x['frame']['sha256'] for x in prior['frames']])
        self.assertEqual((q['banks']['3']['completed'],q['banks']['6']['completed']),(12,24))
        self.assertEqual((q['counts']['early_completed'],q['counts']['early_bank']),(10,0))
        for row in q['frames']:checked(row['frame'])

    def test_exported_units_cover_the_new_deadlines_and_retained_old_faults(self):
        q=load(self.main/'MAC_OWNER_UNITS_QA.json');self.assertEqual((q['status'],q['unit_cases'],q['deadline_cases']),('PASS',25,11))
        r=load(self.main/'PLATFORM_MAC_RECEIPT.json')
        self.assertEqual(set(r['simulations'][1]['scenarios']),{f'mac_owner_unit_{i}' for i in range(25)})
        for row in q['observations']:self.assertEqual(load(checked(row['file'])),row['observed'])

    def test_stall_valid_hole_and_continuous_beats_do_not_renew_frame_budget(self):
        rows=load(self.main/'MAC_OWNER_UNITS_QA.json')['observations']
        for index,beats in [(14,0),(15,1),(16,16)]:
            q=rows[index]['observed'];self.assertEqual((q['faults'],q['frame_limit'],q['frame_age'],q['accepted_beats'],q['accepted_frames']),(256,16,15,beats,0))
            self.assertEqual((q['fatal'],q['rx_completed']),(1,0))

    def test_start_data_and_new_enqueues_do_not_renew_head_term_budget(self):
        rows=load(self.main/'MAC_OWNER_UNITS_QA.json')['observations']
        for index,pending in [(17,1),(18,1),(24,2)]:
            q=rows[index]['observed'];self.assertEqual((q['faults'],q['wire_limit'],q['wire_age'],q['pending'],q['rx_completed']),(512,16,15,pending,0))

    def test_final_allowed_last_and_term_succeed_but_late_events_do_not(self):
        rows=load(self.main/'MAC_OWNER_UNITS_QA.json')['observations']
        f=rows[19]['observed'];self.assertEqual((f['faults'],f['accepted_beats'],f['accepted_frames'],f['rx_completed']),(0,16,1,1))
        w=rows[20]['observed'];self.assertEqual(w['last_term_cycle']-w['first_enqueue_cycle'],16);self.assertEqual(w['rx_completed'],1)
        self.assertEqual(rows[21]['observed']['accepted_frames'],0);self.assertEqual(rows[22]['observed']['rx_completed'],0)
        self.assertEqual(rows[23]['observed']['wire_age'],0xffffffff);self.assertEqual(rows[23]['observed']['faults'],512)

    def test_actual_default_parameters_are_clock_edges_and_leave_host_gate_unqualified(self):
        q=load(self.main/'work/OWNER_DEADLINES.json');self.assertEqual(q,dict(frame_limit=1048576,wire_limit=1048576))
        summary=load(self.validation/'MAC_DEADLINE_SUMMARY_001.json')
        self.assertFalse(summary['physical_clock_stop_detected']);self.assertFalse(summary['full_queue_25ms_qualified'])

    def test_timeout_faults_reach_real_symbolic_axi_stop_banks_with_zero_rx(self):
        r=load(self.banks/'PLATFORM_MAC_RECEIPT.json');self.assertEqual(r['status'],'PASS');self.assertTrue(r['owner_deadline_banks_only'])
        q=load(checked(r['oracle']));self.assertEqual((q['rxr1_stop_timeout_fault_banks'],q['selected_rx_grids']),(2,0))
        for index,row in enumerate(q['cases']):
            c=load(checked(row['counts_file']));self.assertEqual(c['mac_faults'],256 if index==0 else 512)
            self.assertEqual((c['final_fault_level'],c['rf_fault_sync'],c['rx_completed'],c['legacy_completed']),(1,1,0,0))
            b=row['banks'][2];checked(b['file']);self.assertEqual(b['cookie'],3);self.assertTrue(b['flags']&64);self.assertFalse(b['flags']&32)
            self.assertEqual(b['udp_faults']&(0x01000000 if index==0 else 0x02000000),0x01000000 if index==0 else 0x02000000)
        self.assertFalse(q['original_mac_instantiated']);self.assertEqual(q['ethernet_fcs_checks'],0)

    def test_mapping_has_no_black_boxes_and_reports_actual_resources(self):
        r=load(self.synth/'MAC_OWNER_SYNTH_RECEIPT.json');self.assertEqual(r['status'],'RESOURCE_PASS_CDC_REVIEW_REQUIRED')
        self.assertFalse(r['mac_internal_synthesized']);self.assertFalse(r['fft_synthesized']);self.assertFalse(r['new_ip_generated'])
        self.assertEqual((self.synth/'BLACKBOXES.txt').read_text().strip(),'0')
        q=load(self.validation/'MAC_DEADLINE_MAPPING_001.json')
        self.assertEqual((q['resources']['total_luts'],q['resources']['registers'],q['resources']['bram_tiles'],q['resources']['dsp']),(5152,12273,52,0))

    def test_initialization_warnings_are_retained_with_mapped_register_proof(self):
        q=load(self.validation/'MAC_DEADLINE_MAPPING_001.json');self.assertEqual(len(q['non_net_initialization_warnings']),6)
        for name in ['legacy_enqueued','rx_enqueued','legacy_completed','rx_completed']:
            self.assertEqual(len(q['output_and_age_state'][name]),64)
        for name in ['frame_age','wire_age']:self.assertEqual(len(q['output_and_age_state'][name]),32)
        for rows in q['output_and_age_state'].values():self.assertTrue(all(r[1:]==['FDRE',"1'b0"] for r in rows))
        self.assertEqual((len(q['initial_zero_fdpe']),len(q['vendor_initial_one_fdpe'])),(9,2))

    def test_same_dcp_review_preserves_logic_and_has_complete_per_bit_timing(self):
        r=load(self.review/'MAC_OWNER_DCP_REVIEW.json');self.assertEqual(r['status'],'CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED')
        self.assertFalse(r['resynthesized']);self.assertFalse(r['blanket_clock_groups_applied'])
        b=load(checked(r['input_binding']));self.assertEqual(checked(b['dcp']).read_bytes(),checked(b['archive']).read_bytes())
        old=sorted(tuple(x.split()) for x in (self.synth/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
        new=sorted(tuple(x.split()) for x in (self.review/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
        self.assertEqual(old,new);self.assertEqual(len(old),19028)
        paths=[x.split() for x in (self.review/'MAC_BUS_PATHS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(Counter(r[0] for r in paths),dict(GRAY_RETURN=12,FRAME_POINTER=12,COMMAND_BUNDLE=200,RF_BUNDLE=1024,UDP_BUNDLE=1024))
        self.assertEqual(len({(r[0],r[1]) for r in paths}),2272);self.assertEqual(len({(r[0],r[2]) for r in paths}),2272)
        for row in paths:self.assertLessEqual(float(row[3]),6.402 if row[0]=='UDP_BUNDLE' else 4.0711)

    def test_first_stage_cuts_and_receiver_properties_are_scoped(self):
        rows=[x.split() for x in (self.review/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(sum(r[0]=='single_bit' for r in rows),15);self.assertEqual(sum(r[0]=='bounded_bus' for r in rows),5)
        fifo=(self.review/'ASYNC_PROPERTIES.tsv').read_text().splitlines()[1:];extra=(self.review/'MAC_ASYNC_PROPERTIES.tsv').read_text().splitlines()[1:]
        self.assertEqual((len(fifo),len(extra)),(33,2));self.assertTrue(all(r.split()[1].lower() in ['1','true'] for r in fifo+extra))
        self.assertNotIn('\nset_clock_groups',(self.review/'MAC_APPLIED_CONSTRAINTS.xdc').read_text())

    def test_failed_review_and_fixture_compile_keep_partial_evidence(self):
        root=PROJECT/'results/mac_owner_cdc_review_001';r=load(root/'MAC_OWNER_DCP_REVIEW.json')
        self.assertEqual((r['status'],r['tool_execution']['returncode']),('FAILED',1))
        self.assertEqual(len((root/'MAC_BUS_PATHS.tsv').read_text().splitlines())-1,1248);self.assertFalse((root/'mac_owner_reviewed.dcp').exists())
        r=load(PROJECT/'results/mac_deadline_banks_001/PLATFORM_MAC_RECEIPT.json');self.assertEqual(r['status'],'FAILED')
        self.assertEqual(len(r['commands']),1);self.assertEqual(r['commands'][0]['name'],'compile');self.assertFalse(r['simulations'])

    def test_model_timing_and_warnings_do_not_grant_physical_or_full_cdc_qualification(self):
        q=load(self.validation/'MAC_DEADLINE_SUMMARY_001.json')
        self.assertEqual(q['cdc_after'],{'CDC-3':dict(severity='Info',count=15),'CDC-6':dict(severity='Warning',count=1),'CDC-15':dict(severity='Warning',count=2260)})
        self.assertEqual(q['model_timing'],dict(wns_ns=0.694,whs_ns=0.047,inputs_without_delay=328,outputs_without_delay=397))
        for name in ['hardware_accessed','full_cdc_qualified','routed_timing_qualified','physical_transport_qualified','rf_time_qualified','phase_coherence_qualified','complete_goal_achieved']:
            self.assertFalse(q[name])
        self.assertEqual(q['goal_status'],'ACTIVE');self.assertEqual(q['cb_tb_crc_evaluations'],0)

    def test_resource_function_matches_its_executed_archive_despite_later_review_mode(self):
        source=PROJECT/'src/helix_isac/transport/mac_owner_synthesis.py'
        archived=self.synth/'source_archive/src/helix_isac/transport/mac_owner_synthesis.py'
        def function(path):return next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='synthesize')
        self.assertEqual(ast.dump(function(source),include_attributes=False),ast.dump(function(archived),include_attributes=False))
