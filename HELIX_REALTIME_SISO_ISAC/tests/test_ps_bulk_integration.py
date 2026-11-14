"""Bulk capacity, immutable mode and actual mapped-memory evidence."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/ps_bulk_validation_001'
class PsBulkIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=load(STAGE/'ACCEPTED_UNITS.json');cls.root=Path(b['receipt']['path']).parent
        cls.r=load(checked(b['receipt']));cls.q=load(checked(b['qa']))
    def test_actual_rtl_canonical_multipart_and_saved_c_receiver_match(self):
        cases=self.q['cases'];self.assertEqual(len(cases),16)
        self.assertEqual([v['observed']['fatal'] for v in cases],[int(i not in [0,1,2,15]) for i in range(16)])
        self.assertEqual([v['data']['size_bytes'] for v in cases[0]['frames']],[4032,19,96])
        self.assertEqual([v['data']['size_bytes'] for v in cases[1]['frames']],[8192,8192,16,19])
        self.assertEqual(cases[0]['frames'][0]['data']['sha256'],self.q['canonical_binary']['sha256'])
        self.assertEqual(cases[15]['observed']['bytes'],57360);self.assertGreater(cases[15]['observed']['stalled'],0)
        replay=load(checked(self.q['retained_hsu']));checked(replay['binary'])
        self.assertFalse(replay['concurrent_c_rtl_actor']);self.assertTrue(replay['mode_and_ack_and_loader_callbacks_constructed'])
        for v in replay['cases']:self.assertEqual(v['source_sha256'],v['received_sha256']);self.assertTrue(v['ready'])
    def test_ascii_limit_deferred_header_warm_reset_and_two_byte_budgets(self):
        cases=self.q['cases'];self.assertEqual(cases[2]['observed']['rejected'],1)
        self.assertEqual([v['data']['size_bytes'] for v in cases[2]['frames']],[127,19])
        trace=checked(cases[1]['csr']).read_text().splitlines()
        status=[int(v.split()[2],16) for v in trace if v.startswith('R 008 ')]
        self.assertTrue(any(v&16 and v&8 for v in status))
        self.assertEqual((cases[1]['observed']['remaining_in'],cases[1]['observed']['remaining_out']),(0,0))
        reset=cases[12]['observed'];self.assertEqual((reset['lifetime'],reset['bulk'],reset['bound']),(777,1,1));self.assertTrue(reset['local_faults']&1)
        self.assertTrue(all(cases[i]['observed']['path_faults']&128 for i in [9,10,11]))
        self.assertTrue(cases[14]['observed']['path_faults']&64)
    def test_single_read_ram_variant_preserves_all_sixteen_observed_streams_and_maps(self):
        old=PROJECT/'results/ps_bulk_units_004/work'
        for i in range(16):self.assertEqual((old/f'DMA_{i}.hex').read_bytes(),(self.root/f'work/DMA_{i}.hex').read_bytes())
        b=load(STAGE/'ACCEPTED_OOC.json');q=load(checked(b['qa']));r=load(checked(b['receipt']))
        self.assertEqual(r['status'],'MAPPED_REVIEW_REQUIRED');self.assertEqual(q['blackboxes'],0);self.assertGreater(q['bram_tiles'],0)
        self.assertTrue(any(v[0].startswith('admission/') and v[1].startswith('RAMB') for v in q['ram_primitives']))
        self.assertTrue(any(v[0].startswith('rx_fifo/') for v in q['ram_primitives']))
        self.assertEqual(len(q['mode_state_init']),2);self.assertTrue(all(v[2] in ["1'b0",'0'] for v in q['mode_state_init']))
        self.assertFalse(q['physical_clock_reset_io_or_pnr_qualified']);self.assertFalse(q['full_legacy_udp_fft_top_integrated'])
        checked(q['dcp'])
    def test_original_compile_timing_and_resource_assertion_failures_remain_scoped(self):
        for i in [1,2]:
            r=load(PROJECT/f'results/ps_bulk_units_{i:03d}/RECEIPT.json');self.assertEqual(r['status'],'FAILED');self.assertEqual([v['name'] for v in r['commands']],['rtl_compile'])
        r=load(PROJECT/'results/ps_bulk_units_003/RECEIPT.json');self.assertEqual(r['status'],'FAILED');self.assertIn('4032 fits FIFO',r['failure'])
        self.assertEqual(r['commands'][-1]['returncode'],0);self.assertIn('Fatal:',checked(r['commands'][-1]['stdout']).read_text())
        self.assertGreater(self.q['cases'][0]['observed']['publish_wait'],8)
        r=load(PROJECT/'results/ps_bulk_ooc_001/RECEIPT.json');self.assertEqual(r['status'],'FAILED');self.assertEqual(r['commands'][0]['returncode'],0)
        self.assertIn('both large memories',r['failure']);self.assertIn('synth_design completed successfully',checked(r['commands'][0]['stdout']).read_text())
        for name in ['ps_bulk_mode_csr.sv','ps_bulk_frame_fifo.sv','ps_bulk_rx_path.sv','ps_bulk_packet_store.sv']:
            rel='src/helix_isac/transport/rtl/'+name
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        self.assertFalse(self.q['original_legacy_udp_parser_or_full_fft_top_integrated']);self.assertFalse(self.q['reserved_ddr_or_actual_dma_backend_integrated'])
if __name__=='__main__':unittest.main()
