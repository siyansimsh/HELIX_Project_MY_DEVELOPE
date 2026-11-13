"""Same-path full FFT/Ethernet evidence and independently corrupted-frame checks."""
import unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,sha256
from helix_isac.transport.full_path import ethernet_payload
from helix_isac.transport.rxs1 import Status,Binding,RxsError


class EthernetPayloadValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old=load(PROJECT/'results/rxm1_transport_005/CROSS_LANGUAGE.json')['cases'][0]
        cls.frames=[checked(old['frames'][i]).read_bytes() for i in [0,11]]
        cls.payloads=[checked(old['datagrams'][i]).read_bytes() for i in [0,11]]

    def test_long_and_short_frames_extract_the_exact_original_datagrams(self):
        self.assertEqual([len(x) for x in self.frames],[8362,7498])
        self.assertEqual([ethernet_payload(x) for x in self.frames],self.payloads)

    def test_header_checksum_payload_checksum_and_shape_corruption_are_distinct(self):
        for index,reason in [(0,'ETHERNET_SHAPE'),(22,'IPV4_HEADER_OR_CHECKSUM'),(40,'UDP_HEADER_OR_CHECKSUM'),(-1,'UDP_HEADER_OR_CHECKSUM')]:
            with self.subTest(index=index):
                frame=bytearray(self.frames[0]);frame[index]^=1
                with self.assertRaisesRegex(ValueError,reason):ethernet_payload(bytes(frame))
        with self.assertRaisesRegex(ValueError,'ETHERNET_SHAPE'):ethernet_payload(self.frames[0]+b'x')


class FullPathEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/full_rx_path_003'
    faults=PROJECT/'results/full_rx_faults_001'

    def test_same_full_fft_path_selects_23_of_24_source_grids_without_fabricating_loss(self):
        q=load(self.root/'CROSS_LANGUAGE.json');self.assertEqual(q['status'],'PASS')
        self.assertEqual((q['source_grids'],q['selected_grids'],q['ethernet_frames']),(24,23,276))
        self.assertEqual(q['counts']['selected_words'],23*12180);self.assertTrue(q['full_fft_executed']);self.assertTrue(q['ordered_reference_input_identical'])
        excluded=[x for x in q['reference_grids'] if not x['selected']];self.assertEqual([(x['phase'],x['source_grid_index']) for x in excluded],[(0,2)])
        self.assertFalse(q['crc_evaluated']);self.assertEqual(q['new_rf_acquisitions'],0)
        self.assertEqual([x['binding']['epoch'] for x in q['windows']],[1,1,2,3,4,5,6,7])
        self.assertEqual([x['binding']['first_sequence'] for x in q['windows']],[1,3,1,1,1,1,1,1])

    def test_stop_waits_after_cdc_delivery_until_final_ethernet_handshake(self):
        q=load(self.root/'CROSS_LANGUAGE.json');self.assertEqual(q['final_ethernet_stop_witnesses'],8)
        for window in q['windows']:
            w=load(checked(window['stop_blocked']));n=(2+3*window['phase'])*12
            self.assertEqual((w['source_committed'],w['cdc_delivered'],w['egress_accepted']),(n,n,n))
            self.assertEqual(w['egress_completed'],n-1);self.assertEqual(w['bank_valid'],0);self.assertEqual(w['control_status'],16)
            Status.decode(checked(window['stop']).read_bytes()).require_quiescent()

    def test_all_ethernet_headers_and_payloads_match_the_actual_cdc_trace(self):
        q=load(self.root/'CROSS_LANGUAGE.json')
        for frame_pin,wire_pin in zip(q['frames'],q['datagrams']):
            frame=checked(frame_pin).read_bytes();self.assertEqual(ethernet_payload(frame),checked(wire_pin).read_bytes())
            ip=frame[14:34];self.assertEqual(ip[1],0);self.assertEqual(ip[4:6],b'\0\0');self.assertEqual(ip[8],64)
            self.assertEqual(ip[12:20],bytes.fromhex('c0000201c6336402'))
        self.assertFalse(q['mac_fcs_verified']);self.assertFalse(q['arp_or_phy_simulated'])

    def test_actual_localhost_receiver_retains_raw_identity_and_durable_ack(self):
        q=load(self.root/'SOCKET_QA.json');self.assertEqual(q['status'],'PASS');self.assertEqual((len(q['cases']),q['complete_grids']),(8,23))
        source=load(self.root/'CROSS_LANGUAGE.json')
        actual=[x['raw']['sha256'] for c in q['cases'] for x in c['events']]
        self.assertEqual(actual,[x['raw']['sha256'] for x in source['grids']])
        for c in q['cases']:
            checked(c['ack']);self.assertIsNone(c['receiver']['unobserved_tail']);self.assertEqual(c['receiver']['first_error'],None)
            self.assertLessEqual(c['receiver']['peak_pending_payload_bytes'],8*97440)

    def test_profile_abort_and_short_udp_reset_have_fatal_banks_and_no_export(self):
        q=load(self.faults/'FAULT_QA.json');self.assertEqual(q['status'],'PASS')
        for name in ['FAULT_PROFILE','FAULT_UDP_RESET']:
            with self.assertRaisesRegex(RxsError,'RX_STATUS_FAULT'):Status.decode(checked(q['banks'][name]['file']).read_bytes()).healthy()
        for case in q['cases']:
            self.assertEqual(case['wire_packets'],0);self.assertEqual(case['source_committed'],0);self.assertEqual(case['running'],0)
        reset=Status.decode(checked(q['banks']['FAULT_UDP_RESET']['file']).read_bytes());self.assertTrue(reset.faults[3]&0x10000)
        self.assertEqual(q['counter']['accepted'],(1<<64)-1);self.assertEqual(q['counter']['completed'],(1<<64)-1)

    def test_completed_tools_pin_the_original_candidate_and_explicit_later_revisions(self):
        revised={PROJECT/name for name in ['src/helix_isac/transport/rtl/rx72_full_path_candidate.sv','tests/rtl/full_rx_fixture.sv','tests/rtl/isq_register_bfm.sv']}
        for root,name in [(self.root,'FULL_RX_PATH_RECEIPT.json'),(self.faults,'FULL_RX_FAULT_RECEIPT.json')]:
            r=load(root/name);self.assertEqual(r['status'],'PASS');self.assertEqual(r['owned_processes_after'],[])
            for c in r['commands']:
                p=load(checked(c['process']));t=load(checked(c['terminal']));self.assertEqual(p['process_identity'],t['process_identity']);self.assertEqual(t['returncode'],0)
            archive=load(checked(r['sources']));compiled={x['path'] for x in r['compile_inputs']}
            differences=set()
            for row in archive['files']:
                checked(row['archive'])
                if row['archive']['path'] in compiled:
                    self.assertEqual(row['original']['sha256'],row['archive']['sha256'])
                    origin=Path(row['original']['path'])
                    if origin in revised:
                        self.assertNotEqual(sha256(origin),row['original']['sha256']);differences.add(origin)
                    else:self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
            self.assertEqual(differences,revised) # new FCG1 path has its own actual execution receipt
            self.assertFalse(r['physical_transport_qualified']);self.assertFalse(r['full_cdc_qualified']);self.assertFalse(r['routed_timing_qualified'])

    def test_failed_compile_roots_are_preserved_without_functional_oracle(self):
        for i in [1,2]:
            r=load(PROJECT/f'results/full_rx_path_{i:03d}/FULL_RX_PATH_RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');self.assertEqual(len(r['commands']),2);self.assertIsNone(r['oracle'])
            self.assertNotEqual(r['commands'][-1]['returncode'],0)
