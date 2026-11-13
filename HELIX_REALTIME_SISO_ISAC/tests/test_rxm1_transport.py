"""Actual frame CDC, UDP/IP serializers, legacy boundary and compiled SDK."""
import struct
import unittest
from helix_isac.storage import PROJECT,checked,load
from helix_isac.checkpoint import source_identity
from helix_isac.transport.rxm1 import Assembler,Packet
from helix_isac.transport.udp_reference import REFERENCE_INPUTS


def sum16(data):
    data += b'\0' if len(data)%2 else b''
    value = sum(struct.unpack('!'+str(len(data)//2)+'H', data))
    while value>65535:value=(value&65535)+(value>>16)
    return value


class RxmTransportEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/rxm1_transport_005'

    def test_16_scenarios_have_pinned_tools_kernels_and_terminal_identities(self):
        r=load(self.root/'RXM1_TRANSPORT_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual([len(x['scenarios']) for x in r['simulations']],[10,2,4])
        self.assertEqual((len(r['commands']),len(r['compile_inputs']),len(r['simulation_kernels'])),(7,15,3))
        for c in r['commands']:
            proc=load(checked(c['process']));term=load(checked(c['terminal']))
            self.assertEqual(proc['process_identity'],term['process_identity']);self.assertTrue(term['observed_terminal']);self.assertEqual(term['returncode'],0)
            for key in ['command','stdout','stderr']:checked(c[key])
        for tool in r['tools'].values():
            for pin in tool.values():checked(pin)
        for pin in r['compile_inputs']+r['simulation_kernels']+r['trace_exports']+r['saved_inputs']:checked(pin)

    def test_four_clock_cases_preserve_36_actual_source_datagrams_each(self):
        r=load(self.root/'CROSS_LANGUAGE.json');prior=load(PROJECT/'results/rx72_boundary_004/CROSS_LANGUAGE.json')
        expected=[checked(pin).read_bytes() for pin in prior['datagrams'][:36]]
        self.assertEqual((r['ethernet_frames'],r['complete_grids']),(144,12))
        for row in r['cases']:
            self.assertEqual([checked(pin).read_bytes() for pin in row['datagrams']],expected)
            self.assertEqual((row['counts']['committed'],row['counts']['delivered'],row['counts']['input_beats']),(36,36,37116))
            self.assertGreater(row['counts']['source_stalls'],0);self.assertGreater(row['counts']['wire_stalls'],0)
            self.assertEqual(row['new_acquisitions'],0);self.assertFalse(row['crc_evaluated'])

    def test_all_144_ethernet_frames_have_exact_lengths_and_udp_ipv4_checksums(self):
        r=load(self.root/'CROSS_LANGUAGE.json')
        for row in r['cases']:
            for frame_pin,udp_pin in zip(row['frames'],row['datagrams']):
                frame=checked(frame_pin).read_bytes();ip=frame[14:];udp=ip[20:]
                self.assertEqual(frame[:14],bytes.fromhex('0200000000020200000000010800'))
                self.assertEqual(ip[0],0x45);self.assertEqual(int.from_bytes(ip[2:4],'big'),len(ip));self.assertEqual(sum16(ip[:20]),65535)
                self.assertEqual(ip[6:8],b'\x40\0');self.assertEqual(ip[9],17)
                self.assertEqual(udp[:4],bytes.fromhex('27112711'));self.assertEqual(int.from_bytes(udp[4:6],'big'),len(udp))
                self.assertNotEqual(udp[6:8],b'\0\0');self.assertEqual(sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp),65535)
                self.assertEqual(udp[8:],checked(udp_pin).read_bytes());Packet.decode(udp[8:])
                self.assertIn(len(frame),[8362,7498])

    def test_one_host_owner_reorders_three_serialized_grids_without_identity_inference(self):
        r=load(self.root/'CROSS_LANGUAGE.json');prior=load(PROJECT/'results/rx72_boundary_004/CROSS_LANGUAGE.json')
        for row in r['cases']:
            owner=Assembler(0x123456789abcdef0,1,first_sequence=1);events=[]
            for now,pin in enumerate(reversed(row['datagrams'])):
                events+=owner.expire(now);events+=owner.feed(checked(pin).read_bytes(),now)
            self.assertEqual([e.sequence for e in events],[1,2,3])
            self.assertEqual([e.raw for e in events],[checked(g['raw']).read_bytes() for g in prior['grids'][:3]])
            self.assertEqual(owner.retained_bytes,0);self.assertLessEqual(owner.peak_retained_bytes,389760)
        for key in ['physical_socket_run','mac_fcs_verified','arp_or_phy_simulated','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified']:
            self.assertFalse(r[key])

    def test_frame_holding_and_invalid_packet_faults_are_retained(self):
        rows=load(self.root/'CROSS_LANGUAGE.json')['faults']
        self.assertEqual((rows[0]['committed'],rows[0]['delivered'],rows[0]['output_beats']),(1,1,4))
        self.assertEqual([(x['s_faults'],x['m_faults']) for x in rows],[(0,0),(34,32),(50,32),(33,32),(36,32),(32,36),(40,32),(32,40),(32,36),(36,32)])
        for i in [1,2,3,4,5,8,9]:self.assertEqual((rows[i]['committed'],rows[i]['delivered'],rows[i]['output_beats']),(0,0,0))

    def test_stopped_clock_reset_pulses_and_counter_exhaustion_never_autoheal(self):
        rows=load(self.root/'CROSS_LANGUAGE.json')['faults']
        self.assertEqual(rows[8]['m_faults']&4,4);self.assertEqual(rows[8]['s_faults']&32,32)
        self.assertEqual(rows[9]['s_faults']&4,4);self.assertEqual(rows[9]['m_faults']&32,32)
        self.assertEqual(rows[6]['committed'],(1<<64)-1);self.assertEqual(rows[7]['delivered'],(1<<64)-1)
        self.assertEqual((rows[6]['output_beats'],rows[7]['output_beats']),(1,1))

    def test_historical_synthesis_keeps_two_init0_async_preset_events_and_five_ram_blocks(self):
        root=PROJECT/'results/rxm1_transport_synth_001';r=load(root/'TRANSPORT_SYNTH_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(r['returncode'],0)
        # This is the archived pre-registered-level implementation. Its original
        # source path now holds the new candidate; retain the executed source
        # identity via the sealed archive, not today's same-name file.
        for key in ['archive','reference','reference_archive','runner','command','tcl','stdout','stderr']:checked(r[key])
        self.assertEqual((r['source']['sha256'],r['source']['size_bytes']),(r['archive']['sha256'],r['archive']['size_bytes']))
        for pin in r['outputs']:checked(pin)
        self.assertEqual((root/'RAM_COUNT.txt').read_text().strip(),'5')
        rows=[line.split() for line in (root/'ASYNC_EVENT_CELLS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),2);self.assertTrue(all(x[1:3]==['FDPE',"1'b0"] and x[3].endswith('/PRE') for x in rows))
        report=(root/'UTILIZATION.rpt').read_text();self.assertIn('| CLB LUTs*               |  176 |',report);self.assertIn('| CLB Registers           |  286 |',report)
        self.assertFalse(r['routed_timing_qualified']);self.assertFalse(r['full_cdc_qualified'])

    def test_original_fragmenter_and_cached_slice_reject_repacketized_rxm1(self):
        rows=load(self.root/'CROSS_LANGUAGE.json')['legacy_negative']
        self.assertEqual([(r['counts']['output_words'],r['counts']['packets']) for r in rows],[(24768,25),(24767,24)])
        self.assertEqual([r['rxm1_accepted_indices'] for r in rows],[[],[0]])
        self.assertTrue(all(r['rxm1_rejections'] and not r['concatenated_bytes_equal_input'] for r in rows))
        self.assertEqual(rows[0]['packet_lengths'][:2],[8192,8200]);self.assertEqual(rows[1]['packet_lengths'][:2],[8320,8328])

    def test_sources_and_mtu_snapshot_are_explicitly_scoped(self):
        r=load(self.root/'RXM1_TRANSPORT_RECEIPT.json');binding=load(checked(r['reference_binding']))
        self.assertEqual(len(binding['files']),20);self.assertFalse(binding['cached_slice_matches_xci'])
        current=source_identity()
        for name,digest in REFERENCE_INPUTS.items():self.assertEqual(current[name],digest)
        for row in binding['files']:self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        archive=load(checked(r['sources']))
        for name in ['transport/rtl/rxm1_datagram_cdc.sv','tests/rtl/rxm1_transport_tb.sv','tests/rtl/rxm1_cdc_fault_tb.sv','tests/rtl/rxm1_legacy_fragmentation_tb.sv','scripts/test-rxm1-transport']:
            row=next(x for x in archive['files'] if x['original']['path'].endswith(name));self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        audit=load(PROJECT/'results/rxm1_transport_source_001/TRANSPORT_SOURCE_AUDIT.json')
        self.assertEqual((audit['slice_xci_reg_config'],audit['cached_simulation_wrapper_reg_config']),(0,1))
        self.assertEqual((audit['ipv4_total_length_bytes'],audit['ethernet_bytes_without_fcs']),(8348,8362));self.assertFalse(audit['nic_configuration_changed'])
        self.assertEqual(audit['selected_physical_fronthaul_interface'],'UNKNOWN')
        snapshot=load(checked(audit['current_link_snapshot']));self.assertEqual(snapshot['returncode'],0)
        self.assertTrue(all(link['mtu']==1500 for link in snapshot['links'] if link['ifname'].startswith('enp')))

    def test_failed_compile_and_legacy_fixture_attempts_are_preserved(self):
        for name in ['rxm1_transport_001','rxm1_transport_002']:
            r=load(PROJECT/'results'/name/'RXM1_TRANSPORT_RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');self.assertEqual(len(r['commands']),1);self.assertNotEqual(r['commands'][0]['returncode'],0)
        r=load(PROJECT/'results/rxm1_transport_003/RXM1_TRANSPORT_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertEqual(len(r['commands']),5)
        self.assertEqual([len(s['scenarios']) for s in r['simulations']],[8]);self.assertIsNone(r['oracle'])
        self.assertIn('legacy deadline',r['failure'])

    def test_compiled_unmodified_sdk_resegments_and_rejects_cross_grid_short_tail(self):
        root=PROJECT/'results/rxm1_sdk_compat_001';r=load(root/'SDK_COMPAT_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        for pin in r['compile_inputs']+r['compiler_support']+r['saved_inputs']:checked(pin)
        checked(r['binary']);compile_command=load(checked(r['commands'][0]['command']))['argv']
        self.assertIn('-fsanitize=undefined',compile_command)
        self.assertEqual(sorted(x.rsplit('/',1)[-1] for x in compile_command if x.endswith('.cpp')),['rxm1_sdk_compat.cpp','udp_transport.cpp'])
        for c in r['commands']:
            proc=load(checked(c['process']));terminal=load(checked(c['terminal']))
            self.assertEqual(proc['process_identity'],terminal['process_identity']);self.assertEqual(terminal['returncode'],0)
        o=load(checked(r['oracle']));self.assertEqual(o['status'],'PASS_SCOPED_NEGATIVE_COMPATIBILITY')
        self.assertEqual([x['status'] for x in o['cases']],['EXPECTED_RESEGMENTATION','truncated','complete','unexpected_datagram_size'])
        self.assertEqual(o['cases'][0]['observed_lengths'],[8192,128]);self.assertEqual(o['cases'][3]['followup_status'],'desynchronized')
        self.assertEqual(o['cases'][3]['received_bytes'],91520);self.assertFalse(o['continuous_rxm1_supported_by_sdk']);self.assertFalse(o['physical_transport_qualified'])
        prior=load(PROJECT/'results/rx72_boundary_004/CROSS_LANGUAGE.json')
        self.assertEqual(checked(o['received']).read_bytes(),b''.join(checked(pin).read_bytes() for pin in prior['datagrams'][:12]))
