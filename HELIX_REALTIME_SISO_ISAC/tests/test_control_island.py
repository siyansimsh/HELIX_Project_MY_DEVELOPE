"""Same-execution three-target control, RX payload and independent TX state."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.rxm1 import Packet

STAGE=PROJECT/'results/control_island_validation_001'


def evidence():
    binding=load(STAGE/'ACCEPTED_EXECUTION.json')
    return Path(binding['receipt']['path']).parent,load(checked(binding['receipt'])),load(checked(binding['qa'])),load(checked(binding['reference_contract']))


class ControlIslandEvidenceTests(unittest.TestCase):
    def test_executed_inputs_and_matching_tool_waits_are_pinned(self):
        root,r,q,c=evidence();self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['commands']),4)
        for pin in r['pins']+r['compile_inputs']:checked(pin)
        for command in r['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        archive=load(checked(r['source_archive']))
        for row in archive['files']:checked(row['archive'])

    def test_three_targets_are_present_in_the_same_normal_bank_sequence(self):
        root,r,q,c=evidence();self.assertEqual(q['actual_transactions'],179)
        normal=q['cases'][0];self.assertEqual(normal['transactions'],176)
        self.assertEqual(normal['lanes'],[dict(aw=3,w=3,b=3,ar=1,r=1),dict(aw=30,w=30,b=30,ar=100,r=100),dict(aw=9,w=9,b=9,ar=33,r=33)])
        first=[]
        for tag in range(1,4):
            words=[int(word,16) for word in (root/f'work/BANK_0_{tag}.hex').read_text().splitlines()]
            first.append((words[8],words[16]));self.assertEqual(words[2],0);self.assertEqual(words[15],0)
        self.assertEqual(first,[(1,0x46434731),(2,0x31525852),(3,0x49535152)])

    def test_isq_cookie_and_counter_bank_preserves_its_independent_nonce(self):
        root,r,q,c=evidence();words=[int(word,16) for word in checked(q['seq_bank']).read_text().splitlines()]
        self.assertEqual(words[:4],[0x49535131,0x10020,3,0])
        self.assertEqual(words[4:10],[0x404,0x99aabbcc,1,0,77,0])
        self.assertEqual(words[12:20],[1,0]*4)
        self.assertTrue(q['independent_rx_and_tx_observer_clocks'])
        self.assertFalse(q['physical_time_or_phase_coherence_qualified'])

    def test_receiver_commands_reach_real_rf_and_udp_fences(self):
        root,r,q,c=evidence();banks=[[int(word,16) for word in checked(pin).read_text().splitlines()] for pin in q['receiver_banks']]
        self.assertEqual([words[29] for words in banks],[1,2,3])
        self.assertEqual([words[3] for words in banks],[0x33,0x285,0x131])
        self.assertEqual(banks[2][14:24],[1,0,1,0,12,0,12,0,12,0])
        self.assertTrue(all(words[4:8]==[0x202,0x55667788,1,0] for words in banks))
        self.assertEqual(q['cases'][0]['session_faults'],0)

    def test_all_received_payload_bytes_match_constructed_input(self):
        root,r,q,c=evidence();packets=[];pending=bytearray()
        for line in checked(q['payload_trace']).read_text().splitlines():
            word,last=line.split();pending.extend(int(word,16).to_bytes(8,'little'))
            if int(last):packets.append(Packet.decode(bytes(pending)));pending.clear()
        self.assertFalse(pending);self.assertEqual([packet.index for packet in packets],list(range(12)))
        raw=b''.join(packet.payload for packet in packets)
        expected=b''.join(((0x90000000+i)<<32|0x10000000+i).to_bytes(8,'little') for i in range(12180))
        self.assertEqual(raw,expected);self.assertEqual(raw,checked(q['constructed_grid']).read_bytes());self.assertEqual(len(raw),97440)
        self.assertTrue(all(packet.context.nonce==0x5566778800000202 and packet.context.flags==0 for packet in packets))

    def test_slverr_warm_reset_and_invalid_window_have_distinct_outcomes(self):
        root,r,q,c=evidence();cases=q['cases']
        self.assertEqual([case['engine_faults'] for case in cases],[0,64,0,16])
        self.assertEqual([case['front_faults'] for case in cases],[0,0,16,0])
        self.assertEqual([case['session_faults'] for case in cases],[0,24,24,0])
        self.assertEqual(cases[2]['original_writes'],1);self.assertEqual(cases[1]['lanes'][1]['r'],1)
        self.assertEqual(sum(sum(lane.values()) for lane in cases[3]['lanes']),0)

    def test_reference_schema_names_missing_sidebands_without_allocating_map(self):
        root,r,q,c=evidence();self.assertEqual(c['signal_count'],39)
        self.assertEqual([c['signals'][name]['width'] for name in ['AWADDR','WDATA','AWID','AWUSER','ARUSER']],[40,128,16,16,16])
        self.assertEqual(c['entry_missing_ps_ports'],['AWUSER','ARUSER']);self.assertEqual(c['entry_extra_ports_requiring_constants'],['AWREGION','ARREGION'])
        self.assertEqual(c['interconnect_outputs'],25);self.assertEqual(len(c['existing_segments']),25)
        self.assertIsNone(c['physical_axm_base']);self.assertIsNone(c['physical_hwe_base']);self.assertFalse(c['new_physical_segment_allocated'])
        checked(c['bd']);checked(c['ps_xci']);self.assertFalse(c['formal_soc_mounted'])

    def test_setup_failures_and_scope_are_not_reclassified_as_physical_success(self):
        root,r,q,c=evidence()
        for folder,term in [('control_island_001','axis_async_fifo'),('control_island_002','xpm_cdc_handshake')]:
            failed=load(PROJECT/'results'/folder/'RECEIPT.json');self.assertEqual(failed['status'],'FAILED');self.assertIn(term,failed['failure'])
            self.assertEqual([command['returncode'] for command in failed['commands']],[0,0,1])
        for key in ['new_ip_generation_runs','new_c_builds','new_a53_builds','new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations','rf_operations','board_commands','deployment_operations']:self.assertEqual(r[key],0)
        self.assertFalse(q['original_fft_datapath_included']);self.assertFalse(q['ps_axi128_or_hwe_mac_included'])
        self.assertTrue(q['rx_payload_sink_is_model']);self.assertEqual(q['wire_fcs_frames'],0)
