"""Evidence checks for the PS aperture and its explicit physical limitations."""
import re
import unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked

STAGE=PROJECT/'results/ps_control_fabric_validation_001'


def evidence(name):
    binding=load(STAGE/name);receipt=load(checked(binding['receipt']));qa=load(checked(binding['qa']))
    return Path(binding['receipt']['path']).parent,receipt,qa


class PsControlEvidenceTests(unittest.TestCase):
    def test_frozen_compiled_sources_and_exact_child_terminal_identities(self):
        # This phase is historical after the reset-cone RTL successor. Bind
        # these receipts to their original audit, never relabel old PASS as
        # qualification of current source bytes.
        source=load(PROJECT/'results/PS_CONTROL_FABRIC_FINAL_AUDIT_001.json')['source_sha256']
        for name in ['ACCEPTED_CURRENT_EXECUTION.json','ACCEPTED_SYNTHESIS.json']:
            root,r,q=evidence(name);self.assertEqual(r['status'],'PASS')
            archive=load(checked(r['source_archive']))
            self.assertEqual(set(source)-set(archive['source_sha256']),{'HELIX_REALTIME_SISO_ISAC/tests/test_ps_control.py'})
            self.assertTrue(all(source[n]==digest for n,digest in archive['source_sha256'].items()))
            for pin in r['pins']+r['compile_inputs']:checked(pin)
            for cmd in r['commands']:
                self.assertEqual(cmd['returncode'],0)
                self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])

    def test_reference_schema_does_not_allocate_or_claim_boot_identity(self):
        root,r,q=evidence('ACCEPTED_CURRENT_EXECUTION.json');schema=load(checked(r['reference_schema']))
        checked(schema['bd']);self.assertEqual((schema['ps_hpm1_data_width'],schema['interconnect_outputs']),(128,25))
        self.assertEqual(schema['design_info']['device'],'xczu48dr-fsvg1517-2-e')
        self.assertIsNone(schema['physical_axm_base']);self.assertIsNone(schema['physical_hwe_base'])
        self.assertFalse(schema['deployed_boot_identity_proven']);self.assertFalse(schema['new_physical_segment_allocated'])

    def test_actual_register_accesses_and_decode_errors_keep_lanes_separate(self):
        root,r,q=evidence('ACCEPTED_CURRENT_EXECUTION.json');c=q['counts']
        self.assertEqual(len(c),16);self.assertTrue(q['actual_axm_hwe_isq_registers'])
        self.assertEqual((c[0]['source_b'],c[0]['source_r']),(21,6))
        self.assertEqual((c[0]['lane0']['aw'],c[0]['lane1']['aw']),(18,3))
        # Reserved and unaligned requests never reach a slave; only the later
        # valid split write and read appear in the independent lane counters.
        self.assertEqual((c[1]['source_b'],c[1]['source_r']),(3,3))
        self.assertEqual((c[1]['lane0']['ar'],c[1]['lane1']['aw'],c[1]['lane1']['effects']),(1,1,1))
        self.assertEqual(c[1]['lane0']['aw'],0);self.assertEqual(c[1]['lane1']['ar'],0)
        for pin in q['count_files']:checked(pin)

    def test_repeated_split_channels_and_backpressure_do_not_duplicate_effects(self):
        root,r,q=evidence('ACCEPTED_CURRENT_EXECUTION.json');c=q['counts'][3]
        self.assertEqual((c['source_b'],c['source_r'],c['faults']),(20,20,0))
        for lane in ['lane0','lane1']:
            self.assertEqual(c[lane],dict(aw=10,w=10,ar=10,b=10,r=10,effects=10))

    def test_stopped_clock_resets_and_late_completions_never_replay(self):
        root,r,q=evidence('ACCEPTED_CURRENT_EXECUTION.json');c=q['counts']
        self.assertEqual([x['faults'] for x in c],[0,0,0,0,1,1,1,2,1,0,2,0,0,1,1,2])
        self.assertEqual(c[6]['lane0'],dict(aw=1,w=0,ar=0,b=0,r=0,effects=0))
        self.assertEqual((c[7]['source_b'],c[7]['lane0']['b'],c[7]['lane0']['effects']),(2,1,1))
        self.assertEqual((c[13]['source_b'],c[13]['lane0']['b'],c[13]['lane0']['effects']),(2,0,1))
        self.assertEqual((c[14]['source_r'],c[14]['lane0']['r']),(1,1))
        self.assertEqual((c[15]['source_r'],c[15]['lane1']['ar'],c[15]['lane1']['r']),(2,1,1))
        self.assertEqual(c[10]['lane0']['ar']+c[10]['lane1']['ar'],0)
        self.assertEqual(c[9]['source_r']+c[9]['source_b'],0)

    def test_ooc_cdc_and_negative_reset_recovery_are_reported_separately(self):
        root,r,q=evidence('ACCEPTED_SYNTHESIS.json')
        self.assertEqual((q['clb_luts'],q['registers'],q['blackboxes']),(137,572,0))
        cdc=checked(q['cdc']).read_text();self.assertRegex(cdc,r'CDC-3\s+Info\s+6')
        self.assertIsNone(re.search(r'^CDC-\d+\s+(Critical|Warning)',cdc,re.M))
        timing=checked(q['timing']).read_text()
        self.assertIn('Timing constraints are not met.',timing)
        self.assertRegex(timing,r'Slack \(VIOLATED\)\s*:\s*-0\.153ns')
        self.assertIn('ctrl_warm_reset_reg/PRE',timing)
        self.assertFalse(q['physical_cdc_reset_or_timing_qualified'])

    def test_original_failures_and_model_only_scope_remain_visible(self):
        for i in [1,2,3]:
            r=load(PROJECT/f'results/ps_control_fabric_{i:03d}/RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');checked(r['source_archive'])
        failed=load(PROJECT/'results/ps_control_fabric_synth_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertIn('CLB LUTs',failed['failure'])
        self.assertEqual(failed['commands'][0]['returncode'],0)
        root,r,q=evidence('ACCEPTED_CURRENT_EXECUTION.json')
        for key in ['full_same_transaction_rx_mac_closure','upstream_128bit_axi4_conversion_included',
                    'actual_dma_mmio_irq_or_firmware_executed','physical_cdc_reset_or_timing_qualified','host_25ms_or_rf_stop_qualified']:
            self.assertFalse(q[key])
        self.assertFalse(r['hardware_accessed']);self.assertFalse(r['p3_dcp_opened']);self.assertEqual(r['rf_operations'],0)
