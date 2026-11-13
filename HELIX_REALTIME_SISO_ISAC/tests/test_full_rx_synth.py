"""Host synthesis/stop evidence; never deployed timing or RF qualification."""
import unittest
from helix_isac.storage import PROJECT,load,checked,descriptor


class FullRxSynthesisEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/full_rx_synth_004'

    def test_current_component_default_scope_retains_six_initial_zero_events(self):
        root=PROJECT/'results/rxr1_synth_004';r=load(root/'RXR1_SYNTH_RECEIPT.json')
        self.assertEqual(r['status'],'RESOURCE_PASS_CDC_REVIEW_REQUIRED');self.assertTrue(r['instance_constraints_applied'])
        cells=[x.split() for x in (root/'CELL_INVENTORY.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len([x for x in cells if x[1:]==['FDPE',"1'b0"]]),6)
        rows=[x.split() for x in (root/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(sum(x[0]=='single_bit' for x in rows),14)
        widths={x[1]:(int(x[2]),int(x[3])) for x in rows if x[0]=='bounded_bus'}
        self.assertEqual(widths['RF_BUNDLE'],(1024,1024));self.assertEqual(widths['UDP_BUNDLE'],(1024,1024))
        config=load(checked(load(root/'RUNNER_RECEIPT.json')['config']))
        entry=descriptor(root/'source_archive/scripts/synth-rxr1-control')
        checked(entry)
        self.assertEqual(config['entry']['sha256'],entry['sha256'])
        self.assertEqual(config['entry']['size_bytes'],entry['size_bytes'])

    def test_source_change_during_preflight_preserves_partial_archive_and_admits_no_tool(self):
        root=PROJECT/'results/full_rx_cdc_review_002';r=load(root/'RUNNER_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertEqual(r['worker_returncode'],1);self.assertIsNone(r['outcome'])
        self.assertFalse((root/'tool').exists());self.assertFalse((root/'FULL_RX_DCP_REVIEW.json').exists())
        partial=load(root/'runner/PARTIAL_ARCHIVE.json');self.assertFalse(partial['complete']);self.assertGreater(partial['archived_files'],0)
        for row in partial['files']:checked(row['archive'])

    def test_same_dcp_review_has_five_timed_groups_and_fifteen_scoped_bits(self):
        root=PROJECT/'results/full_rx_cdc_review_003';r=load(root/'FULL_RX_DCP_REVIEW.json')
        self.assertEqual(r['status'],'CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED');self.assertFalse(r['resynthesized']);self.assertFalse(r['new_ip_generated'])
        binding=load(checked(r['input_binding']));checked(binding['dcp']);checked(binding['archive'])
        self.assertEqual(binding['dcp']['sha256'],binding['archive']['sha256'])
        checked(r['constraint_source']);checked(r['constraint_archive'])
        rows=[x.split() for x in (root/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(sum(x[0]=='single_bit' for x in rows),15);self.assertEqual(sum(x[0]=='bounded_bus' for x in rows),5)
        widths={x[1]:(int(x[2]),int(x[3])) for x in rows if x[0]=='bounded_bus'}
        self.assertEqual(widths['RF_BUNDLE'],(621,1024));self.assertEqual(widths['UDP_BUNDLE'],(1002,1024))
        for row in rows:
            if row[0]=='bounded_bus':self.assertGreater(float(row[5]),0);self.assertLessEqual(float(row[5]),float(row[4])+.002)
        self.assertNotIn('\nset_clock_groups',(root/'FULL_APPLIED_CONSTRAINTS.xdc').read_text())

    def test_review_preserves_actual_mapping_and_retains_physical_unknowns(self):
        q=load(PROJECT/'results/full_rx_synth_validation_001/RESOURCE_REVIEW_002.json')
        self.assertEqual(q['status'],'PASS_MAPPING_AND_SCOPED_REVIEW_PHYSICAL_UNQUALIFIED')
        self.assertEqual(q['logic_inventory_sha256'],q['review_inventory_sha256']);self.assertTrue(q['logic_mapping_unchanged_by_constraint_review'])
        self.assertEqual((q['resources']['total_luts'],q['resources']['registers'],q['resources']['ramb36'],q['resources']['ramb18'],q['resources']['dsp']),(13225,28890,59,12,36))
        self.assertEqual(q['receiving_async_registers'],35);self.assertEqual(len(q['initial_zero_async_event_flops']),8)
        self.assertEqual(q['cdc_after']['CDC-6']['count'],1);self.assertEqual(q['cdc_after']['CDC-15']['count'],12)
        self.assertEqual((q['review_model_timing']['inputs_without_delay'],q['review_model_timing']['outputs_without_delay']),(248,366))
        self.assertFalse(q['physical_clock_binding']);self.assertFalse(q['full_cdc_qualified']);self.assertFalse(q['routed_timing_qualified']);self.assertFalse(q['qualifies_new_rf'])

    def test_single_xpm_library_removes_duplicate_compiler_warnings_without_changing_vendor_bytes(self):
        q=load(PROJECT/'results/full_rx_synth_validation_001/RESOURCE_REVIEW_002.json');self.assertEqual(q['compiler_critical_warnings'],[])
        old=load(PROJECT/'results/full_rx_synth_validation_001/RESOURCE_REVIEW_001.json')
        self.assertEqual(len(old['compiler_critical_warnings']),8);self.assertTrue(all('Synth 8-9873' in x for x in old['compiler_critical_warnings']))
        old_receipt=load(PROJECT/'results/full_rx_synth_003/FULL_RX_SYNTH_RECEIPT.json')
        old_xpm=next(x for x in old_receipt['compile_files'] if x['path'].endswith('/xpm_cdc.sv'))
        new=load(self.root/'FULL_RX_SYNTH_RECEIPT.json')['vendor_xpm']
        self.assertEqual(checked(old_xpm).read_bytes(),checked(new['archive']).read_bytes())

    def test_actual_vivado_stop_after_read_has_no_synthesis_or_dcp_claim(self):
        q=load(PROJECT/'results/full_rx_synth_validation_001/READ_STOP_QA.json');self.assertEqual(q['status'],'PASS')
        before=load(checked(q['before']));self.assertEqual(before['tool']['process_identity'],before['observed_identity'])
        r=load(checked(q['component']));self.assertEqual(r['status'],'STOPPED_BY_REQUEST')
        self.assertEqual(load(checked(q['tool_terminal']))['returncode'],0)
        root=PROJECT/'results/rxr1_synth_read_stop_001'
        self.assertFalse((root/'rxr1_synth.dcp').exists());self.assertEqual((root/'STOPPED_AT_TCL.txt').read_text().strip(),'before_synthesis')
        self.assertEqual(load(checked(q['runner']))['owned_processes_after'],[])

    def test_full_fft_vendor_synthesis_and_ethernet_have_no_black_boxes(self):
        r=load(self.root/'FULL_RX_SYNTH_RECEIPT.json');self.assertEqual(r['status'],'RESOURCE_PASS_CDC_REVIEW_REQUIRED')
        self.assertEqual((self.root/'BLACKBOXES.txt').read_text().splitlines()[0],'0')
        self.assertGreater(int((self.root/'RAM_COUNT.txt').read_text()),0)
        self.assertTrue((self.root/'full_rx_synth.dcp').is_file())
        names=[x['path'] for x in r['compile_files']]
        self.assertEqual(len([n for n in names if n.endswith('.vhd')]),81)
        for suffix in ['rx72_full_path_candidate.sv','rxm1_eth_egress.sv','rxs1_register_candidate.sv','udp_checksum_gen_64.v','eth_axis_tx.v']:
            self.assertTrue(any(n.endswith(suffix) for n in names),suffix)
        self.assertEqual((self.root/'TCL_PHASE.txt').read_text().strip(),'complete')

    def test_fifo_parameters_and_generation_paths_are_guarded(self):
        r=load(self.root/'FULL_RX_SYNTH_RECEIPT.json');self.assertTrue(r['ip_generation_guarded']);self.assertFalse(r['original_reference_modified'])
        rows=[line.split() for line in (self.root/'IP_PARAMETERS.tsv').read_text().splitlines()[1:]]
        self.assertEqual({x[0]:x[1:] for x in rows},{'FIFO_SYM_OFFSET':['32','256','First_Word_Fall_Through'],'FFT_SHIFT_FIFO':['32','2048','First_Word_Fall_Through']})
        pins=load(checked(r['ip_inputs']))
        for row in pins['files']:checked(row['pinned_reference']);checked(row['sanitized_working'])
        for pin in r['generated_ip_files']:self.assertTrue(checked(pin).is_relative_to(self.root))
        checked(r['vendor_xpm']['original']);checked(r['vendor_xpm']['archive'])

    def test_current_execution_sources_and_terminal_identity_are_explicit(self):
        r=load(self.root/'FULL_RX_SYNTH_RECEIPT.json');run=r['tool_execution']
        self.assertEqual(run['returncode'],0);p=load(checked(run['process']));t=load(checked(run['terminal']))
        self.assertEqual(p['process_identity'],t['process_identity']);self.assertEqual(t['returncode'],0)
        for pin in r['compile_files']+r['outputs']:checked(pin)
        outer=load(self.root/'RUNNER_RECEIPT.json');config=load(checked(outer['config']))
        # The manager allowlist evolves. Bind historical execution to its
        # retained archive rather than requiring today's manager bytes.
        archive=descriptor(self.root/'source_archive/src/helix_isac/runner.py')
        checked(archive)
        self.assertEqual(config['manager']['sha256'],archive['sha256'])
        self.assertEqual(config['manager']['size_bytes'],archive['size_bytes'])
        entry=descriptor(self.root/'source_archive/scripts/synth-full-rx-path')
        checked(entry)
        self.assertEqual(config['entry']['sha256'],entry['sha256'])
        self.assertEqual(config['entry']['size_bytes'],entry['size_bytes'])
        self.assertEqual(outer['owned_processes_after'],[])
        for key in ['physical_clock_binding','project_integrated','full_cdc_qualified','routed_timing_qualified','physical_transport_qualified','rf_time_qualified','phase_coherence_qualified']:self.assertFalse(r[key])

    def test_failed_tcl_preparation_roots_are_not_rtl_or_resource_passes(self):
        for i in [1,2]:
            root=PROJECT/f'results/full_rx_synth_{i:03d}';r=load(root/'FULL_RX_SYNTH_RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');self.assertEqual(r['tool_execution']['returncode'],1)
            self.assertFalse((root/'full_rx_synth.dcp').exists());self.assertFalse((root/'RAM_COUNT.txt').exists())

    def test_reference_clock_audit_does_not_assign_deployed_clock_identity(self):
        q=load(PROJECT/'results/full_rx_synth_validation_001/REFERENCE_CLOCK_AUDIT.json')
        self.assertEqual(q['status'],'SOURCE_TRACED_PHYSICAL_BINDING_UNKNOWN')
        self.assertEqual(q['reference_requested_mhz']['ps_control'],100)
        self.assertEqual(q['execution_model_periods_ns']['control'],10.6)
        self.assertFalse(q['control_model_equals_reference_requested']);self.assertEqual(q['actual_clock_binding'],'UNKNOWN')
        for name,row in q['inputs'].items():
            checked(row['archive']);self.assertEqual(row['original']['sha256'],row['archive']['sha256'])
            if name=='HELIX_REALTIME_SISO_ISAC/src/helix_isac/transport/rtl/rx72_full_path_candidate.sv':
                self.assertNotEqual(descriptor(PROJECT/'src/helix_isac/transport/rtl/rx72_full_path_candidate.sv')['sha256'],row['original']['sha256'])
            else:checked(row['original'])
