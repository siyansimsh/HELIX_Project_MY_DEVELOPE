"""Actual configured-RX mapping and same-DCP coverage; no physical qualification."""
from pathlib import Path
from collections import Counter
import unittest
from helix_isac.storage import PROJECT,load,checked,descriptor


class ConfiguredRxSynthesisEvidenceTests(unittest.TestCase):
    synth=PROJECT/'results/configured_rx_synth_001'
    review=PROJECT/'results/configured_rx_cdc_review_003'
    summary=PROJECT/'results/configured_rx_synth_validation_001/RESOURCE_REVIEW_001.json'

    def test_full_configured_fft_mapping_has_three_ips_and_no_black_boxes(self):
        r=load(self.synth/'CONFIGURED_RX_SYNTH_RECEIPT.json')
        self.assertEqual(r['status'],'RESOURCE_PASS_CDC_REVIEW_REQUIRED');self.assertEqual(r['top'],'rx72_configured_path_candidate')
        self.assertEqual((self.synth/'BLACKBOXES.txt').read_text().splitlines()[0],'0')
        self.assertEqual(sum(x['path'].endswith('.vhd') for x in r['compile_files']),81)
        for name in ['fft_config_guard.sv','fft_config_bridge.sv','rx72_configured_path_candidate.sv','rx72_full_path_candidate.sv','rxm1_eth_egress.sv']:
            self.assertTrue(any(x['path'].endswith('/'+name) for x in r['compile_files']))
        q=load(self.summary);self.assertEqual((q['resources']['total_luts'],q['resources']['registers'],q['resources']['bram_tiles'],q['resources']['dsp']),(13430,29326,65,36))

    def test_three_pinned_ip_inputs_change_only_generation_directory(self):
        r=load(self.synth/'CONFIGURED_RX_SYNTH_RECEIPT.json');self.assertTrue(r['ip_generation_guarded'])
        binding=load(checked(r['ip_inputs']));self.assertEqual(len(binding['files']),3)
        for row in binding['files']:
            old=load(checked(row['pinned_reference']));new=load(checked(row['sanitized_working']));old['ip_inst']['gen_directory']='.';self.assertEqual(old,new)
        for pin in r['generated_ip_files']:self.assertTrue(checked(pin).is_relative_to(self.synth))
        params=dict(line.split() for line in (self.synth/'CONVERTER_PARAMETERS.tsv').read_text().splitlines())
        self.assertEqual(params,dict(PROTOCOL='AXI4LITE',READ_WRITE_MODE='READ_WRITE',ADDR_WIDTH='12',DATA_WIDTH='32',ACLK_ASYNC='1',SYNCHRONIZATION_STAGES='3'))

    def test_output_initialization_warnings_have_actual_zero_init_mapping(self):
        q=load(PROJECT/'results/configured_rx_synth_validation_001/MAPPING_AUDIT_001.json')
        self.assertEqual(len(q['non_net_initialization_warnings']),8);self.assertEqual(q['compiler_critical_warnings'],[])
        self.assertEqual(len(q['startup_outputs']),45);self.assertTrue(all(x[2]=="1'b0" for x in q['startup_outputs']))
        self.assertEqual(len(q['initial_zero_events']),10);self.assertEqual(len(q['data_reset_adapter']),3)
        self.assertTrue(all(x[1:]==['FDCE',"1'b0"] for x in q['data_reset_adapter']))
        for row in q['vendor_hdl_matches_prior_generation']:self.assertEqual(checked(row['sim_generation']).read_bytes(),checked(row['configured_generation']).read_bytes())

    def test_review_reads_the_same_dcp_without_resynthesis_or_logic_change(self):
        r=load(self.review/'CONFIGURED_RX_DCP_REVIEW.json');self.assertEqual(r['status'],'CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED')
        self.assertFalse(r['resynthesized']);self.assertFalse(r['new_ip_generated'])
        b=load(checked(r['input_binding']));self.assertEqual(checked(b['dcp']).read_bytes(),checked(b['archive']).read_bytes())
        q=load(self.summary);self.assertEqual(q['cell_inventory_rows'],48903);self.assertEqual(q['logic_inventory_sha256'],q['review_inventory_sha256'])

    def test_scoped_constraints_use_actual_pruned_widths_and_external_ack_registers(self):
        rows=[x.split() for x in (self.review/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(sum(x[0]=='single_bit' for x in rows),26)
        widths={x[1]:(int(x[2]),int(x[3])) for x in rows if x[0]=='bounded_bus'}
        self.assertEqual(widths,dict(GRAY_RETURN=(12,12),FRAME_POINTER=(12,12),COMMAND_BUNDLE=(200,200),RF_BUNDLE=(622,1024),UDP_BUNDLE=(1002,1024),
            CFG_fwd_aw=(12,15),CFG_fwd_ar=(12,15),CFG_fwd_w=(36,36),CFG_resp_b=(1,2),CFG_resp_r=(33,34)))
        r=load(self.review/'CONFIGURED_RX_DCP_REVIEW.json')
        self.assertFalse(r['blanket_clock_groups_applied']);self.assertEqual(r['model_clock_periods_ns'],dict(rf=4.069010416,udp=6.4,control=10))
        self.assertNotIn('\nset_clock_groups',(self.review/'CONFIGURED_APPLIED_CONSTRAINTS.xdc').read_text())
        constraint=next(x for x in r['constraint_archives'] if x['path'].endswith('/configured_rx_cdc_ooc.tcl'))
        self.assertIn('rxr_bit ${channel}_ACK dest_ack_reg',checked(constraint).read_text())

    def test_every_actual_source_and_destination_is_accounted_without_one_to_one_assumption(self):
        paths=[x.split() for x in (self.review/'CONFIGURED_BUS_PATHS.tsv').read_text().splitlines()[1:]]
        constants=[x.split() for x in (self.review/'CONFIGURED_BUS_CONSTANTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(paths),1956);self.assertEqual(len({(x[0],x[1]) for x in paths}),1942)
        destinations={(x[0],x[2]) for x in paths};fixed={(x[0],x[1]) for x in constants}
        self.assertFalse(destinations&fixed);self.assertEqual(len(destinations|fixed),2374)
        aliases=[x for x in paths if x[5]=='OPTIMIZED_ALIAS'];self.assertEqual(len(aliases),14);self.assertEqual({x[0] for x in aliases},{'RF_BUNDLE'})
        cells={x.split()[0]:x.split()[1] for x in (self.review/'CELL_INVENTORY.tsv').read_text().splitlines()[1:]}
        self.assertEqual(len(constants),418)
        for row in constants:self.assertIn(row[3],['GND','VCC']);self.assertEqual(cells[row[2]],row[3])
        for row in paths:self.assertGreater(float(row[3]),0);self.assertLessEqual(float(row[3]),6.4)

    def test_fifo_and_new_receiving_stages_are_audited_separately(self):
        common=(self.review/'ASYNC_PROPERTIES.tsv').read_text().splitlines()[1:]
        added=(self.review/'CONFIGURED_ASYNC_PROPERTIES.tsv').read_text().splitlines()[1:]
        self.assertEqual((len(common),len(added)),(33,38))
        self.assertEqual(len({x.split()[0] for x in common+added}),71)
        for line in common+added:self.assertIn(line.split()[1].lower(),['true','1'])
        q=load(self.summary);self.assertEqual(q['cdc_after'],{'CDC-3':dict(severity='Info',count=26),'CDC-6':dict(severity='Warning',count=1),'CDC-15':dict(severity='Warning',count=12)})

    def test_two_failed_constraint_methods_preserve_partial_witnesses_and_original_dcp(self):
        for index,count in [(1,224),(2,860)]:
            root=PROJECT/f'results/configured_rx_cdc_review_{index:03d}';r=load(root/'CONFIGURED_RX_DCP_REVIEW.json')
            self.assertEqual(r['status'],'FAILED');self.assertEqual(r['tool_execution']['returncode'],1)
            self.assertFalse((root/'configured_rx_reviewed.dcp').exists())
            self.assertEqual(len((root/'CONFIGURED_BUS_PATHS.tsv').read_text().splitlines())-1,count)
            b=load(checked(r['input_binding']));self.assertEqual(checked(b['dcp']).read_bytes(),checked(b['archive']).read_bytes())

    def test_current_dut_entry_and_review_constraints_match_executed_inputs(self):
        for root,receipt in [(self.synth,'CONFIGURED_RX_SYNTH_RECEIPT.json'),(self.review,'CONFIGURED_RX_DCP_REVIEW.json')]:
            r=load(root/receipt);outer=load(root/'RUNNER_RECEIPT.json');config=load(checked(outer['config']))
            entry=descriptor(root/'source_archive/scripts'/Path(config['entry']['path']).name)
            self.assertEqual((config['entry']['sha256'],config['entry']['size_bytes']),(entry['sha256'],entry['size_bytes']))
            self.assertEqual(outer['owned_processes_after'],[])
            # Later allowlist additions do not change the retained OOC manager.
            manager=descriptor(root/'source_archive/src/helix_isac/runner.py')
            checked(manager);self.assertEqual(config['manager']['sha256'],manager['sha256'])
            self.assertEqual(config['manager']['size_bytes'],manager['size_bytes'])
            run=r['tool_execution'];self.assertEqual(run['returncode'],0)
            self.assertEqual(load(checked(run['process']))['process_identity'],load(checked(run['terminal']))['process_identity'])
            for pin in r.get('compile_files',[]):checked(pin)
            for row in load(root/'SOURCE_ARCHIVE.json')['files']:
                archive=Path(row['archive']['path'])
                if archive in [Path(x['path']) for x in r.get('compile_files',[])]:checked(row['original'])
            for pin in r.get('constraint_sources',[])+r.get('constraint_archives',[]):checked(pin)

    def test_model_timing_does_not_qualify_physical_io_or_rf(self):
        q=load(self.summary)
        self.assertEqual((q['model_timing']['wns_ns'],q['model_timing']['whs_ns']),(0.324,0.033))
        self.assertEqual((q['model_timing']['inputs_without_delay'],q['model_timing']['outputs_without_delay']),(268,381))
        for key in ['physical_clock_binding','full_cdc_qualified','routed_timing_qualified','physical_transport_qualified','rf_time_qualified','phase_coherence_qualified','hardware_accessed']:self.assertFalse(q[key])
        self.assertFalse(q['new_xsim_executed']);self.assertEqual(q['new_crc_evaluations'],0)
