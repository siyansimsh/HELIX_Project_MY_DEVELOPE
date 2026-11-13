"""Saved raw bytes with explicitly Host-constructed RXM1 headers; not RF metadata."""
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.rxm1 import Packet


class RxmEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/rxm1_host_002'

    def test_source_audit_pins_all_fourteen_actual_sources_and_comment_anchors(self):
        r=load(PROJECT/'results/rx_metadata_source_001/RX_SOURCE_AUDIT.json')
        self.assertEqual(r['status'],'SOURCE_AUDITED_NOT_DEPLOYMENT_ATTESTATION');self.assertEqual(len(r['sources']),14)
        for row in r['sources']:
            self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
            for anchor in row['anchors']:self.assertTrue(anchor['hits'])
        row=next(x for x in r['sources'] if x['original']['path'].endswith('/packetizer_top.vhd'))
        self.assertTrue(any(h['text'].lstrip().startswith('--') for a in row['anchors'] for h in a['hits']))
        self.assertEqual(r['capabilities']['current_board_source_identity'],'UNKNOWN')

    def test_archived_worker_passes_27_cases_with_matching_terminal_identity(self):
        r=load(self.root/'RXM1_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        process=load(checked(r['process']));terminal=load(checked(r['terminal']))
        self.assertEqual(process['process_identity'],terminal['process_identity']);self.assertTrue(terminal['observed_terminal'])
        self.assertEqual(terminal['returncode'],0);checked(r['python']);checked(r['command']);checked(r['stdout']);checked(r['stderr'])
        unit=load(checked(r['products']['UNIT_TESTS.json']));self.assertEqual(unit['tests_run'],27)
        self.assertEqual(len(unit['successes']),27);self.assertEqual(unit['failures']+unit['errors'],[])

    def test_executed_codec_tests_and_runner_equal_current_source(self):
        rows=load(self.root/'SOURCE_ARCHIVE.json')['files']
        for name in ['transport/rxm1.py','tests/test_rxm1.py','scripts/test-rxm1']:
            row=next(x for x in rows if x['original']['path'].endswith(name))
            self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())

    def test_twelve_host_headers_reconstruct_exact_historical_raw_bytes(self):
        r=load(self.root/'SAVED_RAW_WIRE_MODEL.json')
        self.assertEqual(r['source_kind'],'SAVED_RF_BYTES_WITH_HOST_CONSTRUCTED_RXM1_HEADER')
        self.assertEqual(checked(r['reconstructed']).read_bytes(),checked(r['historical_raw']).read_bytes())
        packets=[Packet.decode(checked(pin).read_bytes()) for pin in r['datagrams']]
        self.assertEqual([p.index for p in packets],list(range(12)))
        self.assertTrue(all(p.context.flags==0 for p in packets));self.assertIsNone(r['context_assertions']['rf_ticks'])
        self.assertEqual(sum(x['size_bytes'] for x in r['datagrams']),98976)
        self.assertEqual((r['new_acquisitions'],r['rf_operations'],r['crc_evaluated']),(0,0,False))

    def test_actual_equal_length_swap_and_duplicate_pass_legacy_shape_but_change_bytes(self):
        r=load(self.root/'LEGACY_AMBIGUITY.json');self.assertEqual(r['status'],'PASS')
        for row in r['variants']:
            self.assertEqual(checked(row['raw']).stat().st_size,97440)
            self.assertNotEqual(row['raw']['sha256'],r['original']['sha256'])
            self.assertTrue(row['assessment']['shape_complete']);self.assertIsNone(row['assessment']['packet_loss'])
            self.assertEqual(row['assessment']['wire_packet_order'],'UNKNOWN')

    def test_long_synthetic_stream_has_bounded_payload_and_no_rf_qualification(self):
        report=load(self.root/'BOUNDED_STREAM.json')
        self.assertEqual((report['complete_grids'],report['datagrams']),(1000,12000))
        self.assertEqual((report['peak_retained_payload_bytes'],report['retained_after']),(389760,0))
        r=load(self.root/'RXM1_RECEIPT.json')
        for name in ['hardware_accessed','rtl_producer_implemented','physical_transport_qualified','rf_time_qualified','phase_coherence_qualified','native_binary_changed']:
            self.assertFalse(r[name])
        self.assertEqual(r['owned_processes_after'],[])
