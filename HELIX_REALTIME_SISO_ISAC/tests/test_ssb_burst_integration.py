"""Verify actual Host payloads and process identity across the C/RTL burst boundary."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii

class OriginalHostBurstTests(unittest.TestCase):
    def test_dma_keep_ignores_inactive_unknowns_and_rejects_active_unknowns(self):
        from ssb_burst_checks import decode_dma_rows
        rows=['2067655264616572 ff 0','3030303030307830 ff 0','xxxxec0a20203630 1f 1']
        self.assertEqual(decode_dma_rows(rows),b'readReg 0x00000006  \n')
        for bad in ['xxxxec0a202036xx 1f 1','xxxxec0a20203630 ff 1']:
            with self.assertRaises(ValueError):decode_dma_rows(rows[:2]+[bad])
        for bad in ['xxxxec0a20203630 15 1','xxxxec0a20203630 1f 0']:
            with self.assertRaises(AssertionError):decode_dma_rows(rows[:2]+[bad])
    def test_compiled_client_keeps_original_host_bodies_and_scopes_timeout(self):
        binding=load(PROJECT/'results/ssb_burst_validation_001/ACCEPTED_CLIENT.json');r=load(checked(binding['receipt']));cfg=load(checked(binding['input']))
        self.assertEqual(r['status'],'PASS_ISOLATED_ORIGINAL_HOST_BURST_CLIENT_COMPILE');checked(cfg['binary']);checked(cfg['wrapper'])
        root=Path(binding['input']['path']).parent
        for row in cfg['original_files']:
            original=checked(row['original']);archive=checked(row['archive']);self.assertEqual(original.read_bytes(),archive.read_bytes())
            if original.suffix=='.cpp':self.assertEqual(original.read_bytes(),(root/'host_overlay/lib'/original.name).read_bytes())
        self.assertEqual((cfg['receive_timeout_us'],cfg['original_default_timeout_us']),(30000000,200000))
        self.assertTrue(cfg['only_loopback_ephemeral_ports']);self.assertFalse(cfg['physical_timeout_qualified'])
    def test_unpaced_host_bytes_reach_rtl_before_any_bulk_cpu_arm(self):
        for case,parts in [(0,[4032]),(1,[8192,8192,16])]:
            binding=load(PROJECT/f'results/ssb_burst_validation_001/ACCEPTED_CASE_{case}.json');q=load(checked(binding['qa']));s=load(checked(q['session']));h=load(checked(q['host_burst']))
            self.assertEqual(q['status'],'PASS_ORIGINAL_HOST_BURST_SAME_HSC_FULL_FFT_MAC_MODEL');self.assertEqual(h['datagram_lengths'],parts)
            self.assertEqual(b''.join(checked(p).read_bytes() for p in h['bulk_payloads']),checked(s['received']).read_bytes())
            self.assertEqual(checked(h['command_payload']).read_bytes().split(),[b'loadSSB',str(sum(parts)).encode()])
            self.assertEqual(checked(h['next_command_payload']).read_bytes().split(),[b'readReg',b'0x00000006'])
            rows=s['source_rows'];batch=[i for i,r in enumerate(rows) if r['kind']==62][-1];permits=[i for i,r in enumerate(rows) if r['kind']==68]
            self.assertEqual(len(permits),len(parts)+2);self.assertLess(permits[0],batch)
            self.assertTrue(all(i>batch for i in permits[1:]));self.assertEqual(h['owner_sequences_after_burst'],[10,11,10,10])
            self.assertEqual(h['rx_packets_after_burst'],10);self.assertEqual(s['final_owner_sequences'],[11,12,11+len(parts),11])
            self.assertEqual(q['grid_bytes'],97440);self.assertTrue(q['dma_ioc_cache_and_loader_are_models']);self.assertFalse(q['physical_reserved_ddr_or_firmware'])
    def test_host_replies_are_same_run_mac_bytes_and_registered_child_waited(self):
        for case in [0,1]:
            binding=load(PROJECT/f'results/ssb_burst_validation_001/ACCEPTED_CASE_{case}.json');q=load(checked(binding['qa']));h=load(checked(q['host_burst']));root=Path(binding['receipt']['path']).parent
            frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());self.assertEqual(len(frames),26)
            replies=[checked(p).read_bytes() for p in h['wire_replies']];self.assertEqual(replies,frames[-2:])
            self.assertEqual([v[42:46] for v in replies],[bytes.fromhex('10000000'),bytes.fromhex('0600feca')])
            for raw in replies:self.assertEqual(raw[-4:],zlib.crc32(raw[:-4]).to_bytes(4,'little'))
            process=load(checked(h['client_process']));terminal=load(checked(h['client_terminal']))
            self.assertEqual(process['process_identity'],terminal['process_identity']);self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
            self.assertIn('PASS original Host burst',checked(h['client_stdout']).read_text());self.assertFalse(q['original_200ms_or_physical_25ms_qualified']);self.assertFalse(q['hardware_accessed'])
