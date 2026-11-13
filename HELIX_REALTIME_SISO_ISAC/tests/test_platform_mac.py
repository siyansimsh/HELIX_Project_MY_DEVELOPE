"""Pinned source topology and actual digital MAC replay; not joint RX/RF proof."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.platform_mac import decode_xgmii


class PlatformMacEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/platform_mac_001'

    def test_recovery_inventory_covers_all_platform_and_mac_source_pins(self):
        from helix_isac.checkpoint import source_identity
        from helix_isac.transport.platform_reference import REFERENCE_INPUTS
        actual=source_identity()
        for name,digest in REFERENCE_INPUTS.items():self.assertEqual(actual[name],digest)

    def test_source_addresses_are_traced_without_assigning_a_new_physical_window(self):
        q=load(self.root/'PLATFORM_SOURCE_AUDIT.json')
        self.assertEqual(q['status'],'REFERENCE_PLATFORM_TRACED_DEPLOYED_UNKNOWN')
        self.assertEqual(len(q['address_declarations']),31)
        self.assertEqual((q['reference_fft_window']['offset'],q['reference_fft_window']['size']),(0xb0007000,4096))
        self.assertIn('unassigned',q['proposed_cut']['status_window'])
        self.assertFalse(q['reference_tcl_executed']);self.assertFalse(q['project_opened']);self.assertFalse(q['top_modified'])

    def test_platform_clock_reset_and_legacy_gates_keep_exact_source_anchors(self):
        q=load(self.root/'PLATFORM_SOURCE_AUDIT.json')
        self.assertEqual(q['requested_clocks_mhz'],dict(adc=245.76,ps_control=100,aux=125,udp=156.25));self.assertEqual(q['deployed_clock_identity'],'UNKNOWN')
        for fact in q['facts'].values():
            source=checked(fact['archive']);self.assertEqual(source.read_text().splitlines()[fact['line']-1],fact['text'])
        self.assertIn('MTS_Block/dac_clk',q['facts']['legacy_buffer_clock']['text'])
        self.assertIn('clk_wiz_0/clk_out2',q['facts']['adc_clock_wizard']['text'])
        self.assertEqual(q['fft_output_ready_occurrences'],dict(m00_axis_tready=1,m01_axis_tready=1))
        self.assertIn('wr_en',q['facts']['legacy_capture_gate']['text']);self.assertIn('rx_init_s',q['facts']['legacy_rx_init_gate']['text'])

    def test_seven_original_mac_modules_and_current_entry_have_matching_identity(self):
        r=load(self.root/'PLATFORM_MAC_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        binding=load(checked(r['reference_binding']));self.assertEqual(len(binding['mac_compile_order']),7)
        for row in binding['files']:self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        for pin in r['compile_inputs']:checked(pin)
        outer=load(self.root/'RUNNER_RECEIPT.json');config=load(checked(outer['config']))
        entry=descriptor(self.root/'source_archive/scripts/test-platform-mac')
        self.assertEqual((config['entry']['sha256'],config['entry']['size_bytes']),(entry['sha256'],entry['size_bytes']))
        checked(dict(config['manager'],path=str(self.root/'source_archive/src/helix_isac/runner.py')))
        self.assertEqual(outer['owned_processes_after'],[])
        for command in r['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
            if command['simulation_kernel']:checked(command['simulation_kernel'])

    def test_actual_mac_wire_frames_have_exact_archived_bytes_and_fcs(self):
        q=load(self.root/'PLATFORM_MAC_QA.json');self.assertEqual(q['status'],'PASS')
        self.assertEqual((q['normal_wire_frames'],q['ethernet_fcs_checks']),(24,24))
        for frame in q['frames']:
            data=checked(frame['frame']).read_bytes();self.assertEqual(data[:-4],checked(frame['source']).read_bytes());self.assertEqual(data[-4:].hex(),frame['fcs_hex'])
        source=load(self.root/'MAC_INPUT_BINDING.json');self.assertEqual(source['input_beats'],24888)
        self.assertEqual(len(source['frames']),24)

    def test_actual_ingress_identity_precedes_actual_xgmii_tail(self):
        q=load(PROJECT/'results/platform_mac_validation_001/MAC_BOUNDARY_AUDIT_001.json')
        self.assertEqual(q['normal_ingress_to_wire_matches'],24);self.assertEqual(q['accepted_frames'],26)
        self.assertEqual((q['final_normal_ingress_cycle'],q['final_normal_wire_term_cycle'],q['tail_model_cycles']),(52800,53745,945))
        self.assertEqual(q['tail_model_us'],6.048)
        for row in q['normal_frames']:
            self.assertEqual(checked(row['actual_ingress']).read_bytes(),checked(row['wire']).read_bytes()[:-4]);self.assertGreater(row['tail_model_cycles'],0)
        self.assertFalse(q['rxr1_stop_executed_in_this_mac_simulation']);self.assertEqual(q['actual_stop_response_timing'],'NOT_MEASURED')

    def test_bad_and_oversize_frames_are_separate_from_the_good_prefix(self):
        q=load(self.root/'PLATFORM_MAC_QA.json')
        self.assertEqual(q['counts'],dict(axis_frames=26,normal_frames=24,good_frames=24,bad_frames=1,overflow_frames=1,xgmii_frames=24,fifo_capacity_bytes=16384))
        self.assertEqual(q['negative_frames_on_wire'],0);self.assertEqual(q['cb_tb_crc_evaluations'],0)
        a=load(PROJECT/'results/platform_mac_validation_001/MAC_BOUNDARY_AUDIT_001.json')
        self.assertEqual([x['kind'] for x in a['negative_frames']],['INJECTED_BAD_TUSER_REPLAY','CONSTRUCTED_17000_BYTE_OVERSIZE'])
        self.assertFalse(a['maximal_valid_frame_size_measured'])

    def test_decoder_rejects_bad_control_and_missing_termination(self):
        lines=(self.root/'work/MAC_XGMII.hex').read_text().splitlines()
        start=next(i for i,line in enumerate(lines) if any((int(line.split()[2],16)>>lane)&1 and (int(line.split()[1],16)>>(lane*8))&255==251 for lane in range(8)))
        frame_start=lines[start]
        with self.assertRaisesRegex(ValueError,'XGMII_UNTERMINATED'):decode_xgmii([frame_start])
        cycle,word,ctrl=frame_start.split();bad=(int(word,16)&~255)|254
        with self.assertRaisesRegex(ValueError,'XGMII_CONTROL'):decode_xgmii([f'{cycle} {bad:016x} {ctrl}'])

    def test_mac_simulation_does_not_reexecute_the_fft_or_grant_physical_scope(self):
        r=load(self.root/'PLATFORM_MAC_RECEIPT.json');q=load(self.root/'PLATFORM_MAC_QA.json')
        self.assertEqual(len(r['simulations'][0]['scenarios']),4);self.assertFalse(r['full_rx_path_rerun'])
        self.assertEqual(q['new_rf_acquisitions'],0);self.assertEqual(q['cb_tb_crc_evaluations'],0)
        for key in ['physical_transport_qualified','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified','arp_or_control_arbitration_tested','phy_pcs_pma_tested','candidate_final_stop_currently_includes_mac']:self.assertFalse(q[key])
        b=load(checked(r['reference_binding']));self.assertEqual(b['inactive_branches_unqualified'],['width adaptation','32bit XGMII','PTP'])
