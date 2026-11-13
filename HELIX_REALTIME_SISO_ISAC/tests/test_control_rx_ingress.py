"""Actual reference RX MAC/parser admission and same-request reply evidence."""
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
from helix_isac.checkpoint import source_identity
from helix_isac.transport.control_rx_reference import REFERENCE_INPUTS


class ControlRxIngressEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/control_rx_ingress_002'

    def test_current_inputs_and_checkpoint_include_original_rx_parsers(self):
        receipt=load(self.root/'CONTROL_RX_RECEIPT.json');self.assertEqual(receipt['status'],'PASS')
        self.assertEqual(len(receipt['commands']),6)
        for row in receipt['commands']:
            self.assertEqual(row['returncode'],0)
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        for pin in receipt['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(self.root/'source_archive'):
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(self.root/'source_archive')).read_bytes())
        sources=source_identity()
        for name,digest in REFERENCE_INPUTS.items():self.assertEqual(sources[name],digest)
        failed=load(PROJECT/'results/control_rx_ingress_001/CONTROL_RX_RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertIsNone(failed['simulation_kernel'])
        self.assertEqual([r['returncode'] for r in failed['commands']],[0,1])

    def test_input_ethernet_header_and_body_are_the_same_request_as_host_reply(self):
        a=load(PROJECT/'results/CONTROL_RX_ANALYSIS_001.json')
        self.assertEqual((a['host_requests'],a['host_replies'],a['observed_udp_headers'],a['actual_fixture_commands']),(21,8,19,683))
        self.assertTrue(a['input_ethernet_to_parsed_header_to_hre_to_bank_to_reply'])
        for row in a['observations']:checked(row['host_request']);checked(row['input_frame'])
        self.assertTrue(a['valid_after_thirteen_bad_frames_is_sequence1'])
        self.assertFalse(a['physical_nic_or_mmio_or_25ms_qualified'])

    def test_good_ethernet_fcs_cannot_hide_bad_udp_checksum(self):
        q=load(self.root/'CONTROL_RX_NATIVE_QA.json')
        row=next(r for r in q['transactions'] if r['kind']=='BAD_UDP_CHECKSUM')
        frame=checked(row['input_frame']).read_bytes()
        self.assertEqual(frame[-4:],zlib.crc32(frame[:-4]).to_bytes(4,'little'))
        self.assertEqual(len(row['parsed_headers']),1)
        self.assertFalse(row['dispatch_called']);self.assertFalse(row['reply_sent'])
        self.assertEqual(row['ps_first'],row['ps_last'])
        zero=next(r for r in q['transactions'] if r['kind']=='ZERO_UDP_CHECKSUM')
        self.assertFalse(zero['dispatch_called'])
        self.assertEqual(checked(zero['input_frame']).read_bytes()[40:42],bytes(2))

    def test_all_thirteen_corruptions_are_rejected_before_hre_and_c(self):
        q=load(self.root/'CONTROL_RX_QA.json');native=load(self.root/'CONTROL_RX_NATIVE_QA.json')
        self.assertEqual((q['rx_fcs_rejected'],q['ip_checksum_rejected'],q['udp_guard_rejected']),(1,1,11))
        bad=[r for r in native['transactions'] if r['kind']!='VALID']
        self.assertEqual(len(bad),13)
        for row in bad:
            self.assertFalse(row['dispatch_called'])
            self.assertEqual(row['host_receive'],'EXPECTED_TIMEOUT_REJECTED_FRAME')
        final=native['transactions'][-1]
        self.assertEqual((final['job'],final['transaction'],final['capture_sequence'],final['backend']['tag']),(14,1,1,1))
        self.assertEqual((q['counts'][1]['accepted'],q['counts'][1]['envelopes']),(1,1))

    def test_two_frame_stall_and_saved_tx_background_have_separate_denominators(self):
        q=load(self.root/'CONTROL_RX_QA.json');native=load(self.root/'CONTROL_RX_NATIVE_QA.json')
        self.assertEqual((q['two_frame_backpressure_unit'],q['tx_fcs_frames'],q['saved_background_frames']),(2,10,2))
        unit=native['backpressure_unit'];self.assertEqual(unit['kind'],'TWO_CONSTRUCTED_FRAMES_NO_C_OR_HOST')
        data=b''.join(int(x,16).to_bytes(8,'little') for x in checked(unit['envelopes']).read_text().split())
        self.assertEqual(len(data),192)
        self.assertEqual((int.from_bytes(data[8:16],'little'),int.from_bytes(data[104:112],'little')),(1,2))
        self.assertNotEqual(data[32:96],data[128:192])
        self.assertEqual(q['counts'][2]['accepted'],0)
        a=load(PROJECT/'results/CONTROL_RX_ANALYSIS_001.json')
        self.assertTrue(a['wire_equals_selected_mac_input_plus_fcs'])

    def test_rx_parser_guard_hre_mapping_keeps_mac_and_physical_platform_external(self):
        root=PROJECT/'results/control_rx_ingress_synth_001';r=load(root/'CONTROL_RX_SYNTH_RECEIPT.json');q=load(checked(r['oracle']))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual((q['clb_luts'],q['logic_luts'],q['memory_luts'],q['registers']),(1510,1470,40,2529))
        self.assertEqual((q['block_ram_tiles'],q['dsp'],q['blackboxes']),(0,0,0))
        self.assertTrue(q['original_mac_external']);self.assertTrue(q['ps_axi_and_c_external'])
        self.assertFalse(q['physical_reset_or_timing_qualified']);self.assertFalse(q['p3_dcp_opened'])
        for key in ['dcp','utilization','timing','cell_inventory']:checked(q[key])
