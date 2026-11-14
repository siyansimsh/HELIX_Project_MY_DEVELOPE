"""Fresh RTL ACK16 + actual C single-owner routing; physical gates stay open."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii

class SsbSessionIntegrationTests(unittest.TestCase):
    def test_native_c_mode_controller_and_two_a53_objects_are_scoped(self):
        b=load(PROJECT/'results/ssb_session_validation_001/ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));n=load(checked(b['input']))
        self.assertEqual(r['native_tests_passed'],32);self.assertEqual(len(r['new_a53_objects']),2);self.assertFalse(r['physical_reserved_ddr_or_firmware'])
        for row in r['new_a53_objects']:checked(row['source']);checked(row['object']);self.assertEqual(int.from_bytes(checked(row['object']).read_bytes()[16:18],'little'),1)
        checked(n['binary']);self.assertTrue(r['ordinary_and_bulk_same_rx_owner']);self.assertTrue(r['csr_wire_dma_cache_loader_are_constructed'])
        self.assertFalse(r['concurrent_rtl_actor'])
        for name in ['bulk_mode_backend.c','bulk_mode_backend.h','ssb_session_controller.c','ssb_session_controller.h']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((Path(r['source_archive']['path']).parent/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
    def test_canonical_and_multipart_use_real_lwe_ack_same_owner_and_exact_bytes(self):
        for case,size,parts in [(0,4032,[4032]),(1,16400,[8192,8192,16])]:
            b=load(PROJECT/f'results/ssb_session_validation_001/ACCEPTED_CASE_{case}.json');q=load(checked(b['qa']));root=Path(b['receipt']['path']).parent;s=load(checked(q['session']))
            self.assertEqual(q['status'],'PASS_HSC_SINGLE_OWNER_REAL_PBM1_LWE_ACK16_FULL_FFT_MAC_MODEL')
            self.assertTrue(q['actual_fresh_lwe_ack16']);self.assertTrue(q['ordinary_and_bulk_same_rx_owner'])
            self.assertEqual(s['datagram_lengths'],parts);self.assertEqual(s['upload']['received'],size);self.assertEqual(s['upload']['phase'],5)
            self.assertEqual(checked(s['received']).read_bytes(),(root/'SESSION_SOURCE.bin').read_bytes())
            self.assertEqual(s['ack_owner_sequences'],[10,11,10,10]);self.assertEqual(s['final_owner_sequences'],[11,12,11+len(parts),11])
            self.assertEqual((s['controller']['command_ticket'],s['controller']['ack_tx']),(10,10));self.assertTrue(s['next_command_waited_for_ready'])
            frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());self.assertEqual(len(frames),26)
            self.assertEqual(frames[-2][42:46],b'\x10\0\0\0');self.assertEqual(frames[-1][42:46],bytes.fromhex('0600feca'))
            self.assertEqual(q['grid_bytes'],97440);self.assertFalse(q['csr_wire_completion_constructed'])
    def test_each_s2mm_packet_requires_actual_dma_state_and_explicit_ticket_permit(self):
        for case in [0,1]:
            b=load(PROJECT/f'results/ssb_session_validation_001/ACCEPTED_CASE_{case}.json');q=load(checked(b['qa']));s=load(checked(q['session']));root=Path(b['receipt']['path']).parent
            rows=s['model_s2mm_permits'];n=q['session_counts']['packets'];self.assertEqual([v['ticket'] for v in rows],list(range(1,n+1)))
            for row in rows:
                self.assertEqual((row['owner_state'],row['rx_capacity']),(2,8192));self.assertEqual(row['row']['kind'],68)
                for key in ['request','reply','model_observation']:checked(row['row'][key])
            runtime=load(checked(s['runtime_libraries']));self.assertEqual(len(runtime['libraries']),6)
            self.assertEqual(runtime['process_identity'],load(root/'c_actor/PROCESS.json')['process_identity'])
            for item in runtime['libraries']:checked(item['binary']);self.assertTrue(item['mappings'])
            self.assertTrue(q['dma_ioc_cache_and_loader_are_models']);self.assertFalse(q['physical_reserved_ddr_or_firmware']);self.assertFalse(q['new_top_ooc_cdc_or_pnr_qualified'])
            self.assertFalse(q['hardware_accessed']);self.assertEqual(q['rf_operations'],0)
