"""Full configured FFT/MAC mapped evidence; no physical or RF qualification."""
from pathlib import Path
from collections import Counter
import unittest
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.full_mac_synthesis import verify_mapping


class FullMacSynthesisEvidenceTests(unittest.TestCase):
    synth=PROJECT/'results/configured_mac_synth_001'
    review=PROJECT/'results/configured_mac_cdc_review_002'
    validation=PROJECT/'results/configured_mac_synth_validation_001'

    def test_resource_mapping_is_retained_after_post_dcp_query_failure(self):
        r=load(self.synth/'CONFIGURED_MAC_SYNTH_RECEIPT.json');self.assertEqual(r['status'],'FAILED')
        self.assertTrue(r['original_mac_included']);self.assertEqual(r['top'],'rx72_configured_mac_xgmii_candidate')
        out=checked(r['tool_execution']['stdout']).read_text();self.assertIn('\nmapped endpoint absent or ambiguous: PIN mac/tx_axis_tuser ',out)
        self.assertEqual((self.synth/'BLACKBOXES.txt').read_text().splitlines()[0],'0')
        dcp=next(x for x in r['outputs'] if x['path'].endswith('/configured_mac_synth.dcp'));checked(dcp)
        self.assertEqual(sum(x['path'].endswith('.vhd') for x in r['compile_files']),81)
        self.assertEqual(r['tool_execution']['returncode'],1)

    def test_complete_resources_include_original_mac_and_full_reference_fft(self):
        q=load(self.validation/'FULL_MAC_MAPPING_SUMMARY_001.json')
        self.assertEqual(q['resources'],dict(luts=15799,registers=30753,ramb36=67,ramb18=14,bram_tiles=74,dsp=36))
        self.assertEqual(q['logic_inventory_rows'],53437);self.assertTrue(q['original_mac_mapped']);self.assertTrue(q['original_fft_mapped'])
        r=load(self.review/'FULL_MAC_DCP_REVIEW.json');self.assertEqual(r['status'],'CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED')
        self.assertFalse(r['resynthesized']);self.assertFalse(r['new_ip_generated'])

    def test_371_literal_mapped_connections_include_bidirectional_ethernet(self):
        verify_mapping(self.review)
        rows=[x.split() for x in (self.review/'FULL_MAC_CONNECTIONS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),371)
        widths=Counter(x[0] for x in rows)
        self.assertEqual((widths['TX_DATA'],widths['TERM_DATA'],widths['RX_DATA']),(64,64,64))
        self.assertEqual(next(x[2] for x in rows if x[0]=='TX_USER'),'mac/tx_axis_tuser[0]')
        self.assertEqual(next(x[1] for x in rows if x[0]=='RX_USER'),'mac/rx_axis_tuser[0]')

    def test_every_actual_mac_and_owner_register_clock_is_observed(self):
        rows=[x.split() for x in (self.review/'FULL_MAC_CLOCKS.tsv').read_text().splitlines()[1:]]
        inventory=[x.split() for x in (self.review/'CELL_INVENTORY.tsv').read_text().splitlines()[1:]]
        expected={x[0] for x in inventory if x[1].startswith('FD') and (x[0].startswith('mac/') or x[0].startswith('configured/path/network/boundary/'))}
        self.assertEqual({x[1] for x in rows},expected);self.assertEqual({x[2] for x in rows},{'udp_model'})
        self.assertEqual({x[0] for x in rows},{'MAC','OWNER'})

    def test_retained_state_and_warned_counter_initialization_are_checked_in_mapping(self):
        q=load(self.validation/'FULL_MAC_MAPPING_SUMMARY_001.json')
        self.assertEqual(len(q['retained_init0_events']),11);self.assertEqual(q['warned_output_register_bits'],312)
        self.assertEqual(len(q['declaration_warnings']),14)
        for row in q['retained_init0_events']:self.assertEqual(row['init'],"1'b0")
        for row in q['warned_state_bits']:self.assertEqual(row['init'],"1'b0")

    def test_ten_bundles_have_per_bit_paths_alias_or_constant_driver_evidence(self):
        paths=[x.split() for x in (self.review/'CONFIGURED_BUS_PATHS.tsv').read_text().splitlines()[1:]]
        constants=[x.split() for x in (self.review/'CONFIGURED_BUS_CONSTANTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual((len({(x[0],x[1]) for x in paths}),len(paths),len(constants)),(1949,1963,411))
        self.assertEqual(len(paths)+len(constants),2374)
        for x in paths:self.assertGreater(float(x[3]),0);self.assertIn(x[5],['SAME_INDEX','OPTIMIZED_ALIAS'])
        for x in constants:self.assertIn(x[3],['GND','VCC'])
        rows=[x.split() for x in (self.review/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual((sum(x[0]=='single_bit' for x in rows),sum(x[0]=='bounded_bus' for x in rows)),(26,10))
        self.assertNotIn('\nset_clock_groups',(self.review/'CONFIGURED_APPLIED_CONSTRAINTS.xdc').read_text())

    def test_same_dcp_review_preserves_all_logic_type_and_init_rows(self):
        read=lambda p:sorted(tuple(x.split()) for x in p.read_text().splitlines()[1:])
        self.assertEqual(read(self.synth/'CELL_INVENTORY.tsv'),read(self.review/'CELL_INVENTORY.tsv'))
        r=load(self.review/'FULL_MAC_DCP_REVIEW.json');b=load(checked(r['input_binding']))
        self.assertEqual(b['dcp']['sha256'],b['archive']['sha256']);checked(b['dcp']);checked(b['archive'])
        first=load(PROJECT/'results/configured_mac_cdc_review_001/FULL_MAC_DCP_REVIEW.json')
        self.assertEqual(first['status'],'FAILED');self.assertFalse(first['resynthesized'])
        self.assertIn('mapped endpoints are not connected: udp_clk mac/tx_clk',checked(first['tool_execution']['stdout']).read_text())

    def test_all_executed_tools_have_matching_terminal_and_compiled_source_bindings(self):
        for root,name in [(self.synth,'CONFIGURED_MAC_SYNTH_RECEIPT.json'),(self.review,'FULL_MAC_DCP_REVIEW.json')]:
            r=load(root/name);run=r['tool_execution'];o=load(root/'RUNNER_RECEIPT.json');config=load(checked(o['config']))
            entry=descriptor(root/'source_archive/scripts'/Path(config['entry']['path']).name)
            self.assertEqual((entry['sha256'],entry['size_bytes']),(config['entry']['sha256'],config['entry']['size_bytes']))
            self.assertEqual(load(checked(run['process']))['process_identity'],load(checked(run['terminal']))['process_identity'])
            for pin in r.get('compile_files',[])+r.get('constraint_archives',[]):checked(pin)
            self.assertEqual(o['owned_processes_after'],[])

    def test_user_requested_gen_inspection_has_not_removed_the_license_block(self):
        q=load(self.validation/'P3_GEN_INSPECTION_001.json');self.assertEqual(q['status'],'INSPECTED_LICENSE_BLOCK_NOT_RESOLVED')
        self.assertEqual((len(q['root_probe_metadata']),q['root_gen_dcp_count'],q['project_gen_dcp_count'],q['project_gen_hwh_count']),(9,0,0,0))
        for row in q['root_probe_metadata']:checked(row['file']);self.assertEqual(row['license_features'],['sd_fec@2018.04'])
        for pin in q['project_gen_xci']:checked(pin)
        for key in ['p3_query_retried','license_files_modified','vendor_metadata_modified']:self.assertFalse(q[key])

    def test_reference_phy_clock_boundary_and_physical_qualification_remain_explicit(self):
        c=load(self.validation/'MAC_CLOCK_BOUNDARY_CONTRACT_001.json')
        self.assertEqual((c['repository_observation']['reference_mac_rx_clock'],c['repository_observation']['reference_mac_tx_clock'],c['repository_observation']['reference_mac_logic_clock']),('phy_rx_clk','phy_tx_clk','clk'))
        self.assertEqual(c['actual_clock_relationship'],'UNKNOWN');self.assertEqual(c['native_deadline_ms'],25)
        for r in [load(self.review/'FULL_MAC_DCP_REVIEW.json'),load(self.validation/'FULL_MAC_MAPPING_SUMMARY_001.json')]:
            for key in ['hardware_accessed','physical_clock_binding','full_cdc_qualified','routed_timing_qualified','physical_transport_qualified']:self.assertFalse(r[key])
