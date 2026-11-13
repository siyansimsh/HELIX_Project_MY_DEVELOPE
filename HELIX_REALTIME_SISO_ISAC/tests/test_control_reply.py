"""Executed reply candidate, selected MAC inputs, wire bytes and retained versions."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.control_reply import _reply_payload
from helix_isac.transport.register_rpc import WIRE


class ControlReplyEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/control_reply_003'

    def test_current_candidate_inputs_and_six_matching_command_terminals(self):
        receipt=load(self.root/'CONTROL_REPLY_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual(len(receipt['commands']),6)
        for command in receipt['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        names=[]
        for pin in receipt['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(self.root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(self.root/'source_archive')).read_bytes())
                names.append(path.name)
        self.assertIn('control_reply_mac_candidate.sv',names)
        self.assertEqual(receipt['new_register_backend_calls'],0)

    def test_three_sources_are_whole_frames_and_same_mac_bytes_plus_fcs(self):
        qa=load(self.root/'CONTROL_REPLY_QA.json')
        self.assertEqual((qa['ethernet_fcs_checks'],qa['control_reply_frames'],qa['legacy_arp_frames'],qa['saved_rxm1_packets']),(10,7,2,1))
        self.assertEqual(len(qa['rtl_scenarios']),17)
        audit=load(PROJECT/'results/control_reply_analysis_001/CONTROL_REPLY_WIRE_ANALYSIS.json')
        self.assertTrue(audit['source_tag_never_changes_within_frame'])
        self.assertTrue(audit['wire_equals_selected_mac_input_plus_fcs'])
        self.assertEqual(audit['observations'][0]['source_tags'],[2,0,1,0,1])
        self.assertEqual(audit['new_network_relays'],0)

    def test_localhost_bytes_include_explicit_error_reply_without_new_backend(self):
        qa=load(self.root/'CONTROL_REPLY_QA.json')
        self.assertEqual(len(qa['received_replies']),7)
        for row in qa['received_replies']:
            fields=WIRE.unpack(checked(row['raw']).read_bytes())
            self.assertEqual(fields[:2],(b'HRA1',1))
            self.assertEqual(fields[10],6 if row['mode']==3 else 0)
        self.assertFalse(qa['same_request_live_round_trip_proven'])
        binding=load(self.root/'CONTROL_REPLY_INPUT.json')
        self.assertTrue(binding['derived_glue']['reversible_exactly'])
        self.assertEqual(binding['new_register_backend_calls'],0)
        self.assertEqual(len(binding['native_rejections']),5)

    def test_checksum_corruption_is_rejected_and_compile_failure_stays_failed(self):
        qa=load(self.root/'CONTROL_REPLY_QA.json')
        item=next(row for row in qa['wire_frames'] if row['kind']=='PINNED_RTL_HRE_AND_SAVED_C_HRA')
        data=bytearray(checked(item['wire']).read_bytes()[:-4]);data[-1]^=1
        with self.assertRaisesRegex(ValueError,'checksum'):_reply_payload(bytes(data))
        prior=load(PROJECT/'results/control_reply_002/CONTROL_REPLY_RECEIPT.json')
        self.assertEqual(prior['status'],'FAILED')
        self.assertEqual([row['returncode'] for row in prior['commands']],[0,0,1])
        self.assertIsNone(prior['simulation_kernel'])

    def test_ooc_maps_reusable_boundary_with_mac_external(self):
        receipt=load(PROJECT/'results/control_reply_synth_001/CONTROL_REPLY_RECEIPT.json')
        qa=load(checked(receipt['oracle']))
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual((qa['lut'],qa['registers'],qa['blackboxes']),(2037,2618,0))
        self.assertEqual((qa['cells']['RAMB36E2'],qa['cells']['RAMB18E2']),(4,1))
        self.assertFalse(qa['mac_internal_synthesized'])
        self.assertFalse(qa['physical_timing_qualified'])
        checked(qa['dcp'])
        corrected=load(PROJECT/'results/control_reply_mapping_analysis_001/CONTROL_REPLY_SYNTH_QA.json')
        self.assertEqual((corrected['lut'],corrected['logic_lut'],corrected['memory_lut']),(1874,1792,82))
        self.assertEqual(corrected['lut_primitive_count'],qa['lut'])
        self.assertEqual((corrected['block_ram_tiles'],corrected['dsp']),(4.5,0))
        self.assertEqual(corrected['new_synthesis_runs'],0)
