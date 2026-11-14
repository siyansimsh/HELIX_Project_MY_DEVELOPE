"""Full parser/FFT/MAC bulk evidence, transaction bytes and model limits."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked

class BulkFullIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stage=PROJECT/'results/ps_bulk_full_validation_001'
        binding=load(stage/'ACCEPTED_CASE_0.json')
        cls.root=Path(checked(binding['receipt'])).parent
        cls.receipt=load(checked(binding['receipt']));cls.qa=load(checked(binding['qa']))
        cls.bulk=load(checked(cls.qa['bulk']))

    def test_existing_full_grid_and_nine_c_transactions_survive_rx_replacement(self):
        q=self.qa;self.assertEqual(q['status'],'PASS_FULL_TOP_BULK_RX_PARSER_FFT_MAC_CONCURRENT_HSU_MODEL')
        counts=load(self.root/'work/COUNTS.json')
        self.assertEqual([counts[k] for k in ['input_beats','fft_words','selected_words']],[15360,12180,12180])
        self.assertEqual(counts['owner_completed'],[8,4,12]);self.assertEqual(counts['validated_hrc'],8)
        self.assertEqual(load(self.root/'work/PS_DMA_COUNTS.json')['rx_delivered'],9)
        self.assertTrue(q['original_legacy_udp_parser_and_full_fft_top_integrated'])
        for key in ['native','dma_c','mixed_c','platform_guard','scheduler']:checked(q[key])

    def test_real_wire_packets_and_concurrent_hsu_buffers_match_canonical_and_multipart(self):
        self.assertEqual([r['bytes'] for r in self.bulk['sessions']],[4032,16400,57344])
        for row in self.bulk['sessions']:
            data=checked(row['expected']).read_bytes();self.assertEqual(checked(row['received']).read_bytes(),data)
            wire=[]
            for pin in row['wire_inputs']:
                raw=checked(pin).read_bytes();self.assertEqual(raw[-4:],zlib.crc32(raw[:-4]).to_bytes(4,'little'))
                length=int.from_bytes(raw[38:40],'big')-8;wire.append(raw[42:42+length])
            self.assertTrue(wire[0].startswith(b'loadSSB '));self.assertEqual(wire[-1],b'readReg 0x00000006\n')
            self.assertEqual(b''.join(wire[1:-1]),data);self.assertEqual([len(v) for v in wire[1:-1]],row['datagrams'])
            self.assertEqual(row['phase'],5);self.assertTrue(row['mode_entered'] and row['mode_left'])
            self.assertTrue(row['loader_pending_kept_bulk'] and row['next_command_held_before_leave'])
        runtime=load(checked(self.bulk['runtime_library']))
        self.assertEqual(runtime['process_identity'],load(self.root/'c_actor/PROCESS.json')['process_identity'])
        checked(runtime['binary']);self.assertTrue(runtime['matching_mappings'])

    def test_dma_frame_identity_mode_and_deferred_ascii_follow_exact_handshakes(self):
        frames={};buf=bytearray();tag=None
        for line in (self.root/'work/BULK_DMA_TRACE.tsv').read_text().splitlines():
            ordinal,data,keep,last,bulk,upload=line.split();identity=(int(ordinal),int(bulk),int(upload))
            if tag is None:tag=identity
            self.assertEqual(identity,tag)
            k=int(keep,16);self.assertGreater(k,0);self.assertEqual(k&(k+1),0)
            buf.extend(int(data,16).to_bytes(8,'little')[:k.bit_count()])
            if int(last):frames[tag[0]]=(bytes(buf),tag[1],tag[2]);buf.clear();tag=None
        self.assertFalse(buf);self.assertEqual(sorted(frames),list(range(10,28)))
        for row in self.bulk['sessions']:
            for index,pin in enumerate(row['dma_packets']):
                n=int(Path(pin['path']).stem.split('_')[-1]);words=checked(pin).read_text().splitlines()
                data=b''.join(int(v.split()[0],16).to_bytes(8,'little')[:int(v.split()[1],16).bit_count()] for v in words)
                observed,bulk,upload=frames[n];self.assertEqual(observed,data)
                expected_bulk=int(0<index<len(row['dma_packets'])-1);self.assertEqual(bulk,expected_bulk)
                if bulk:self.assertEqual(upload,row['upload'])
        self.assertEqual(self.qa['bulk_counts']['ps_dropped'],1)
        self.assertNotIn('WARNING: File descriptor',(self.root/'simulate/stdout').read_text())

    def test_new_top_preserves_udp_stopped_fault_isolation_and_keeps_physical_gates(self):
        binding=load(PROJECT/'results/ps_bulk_full_validation_001/ACCEPTED_CASE_4.json')
        fault=load(checked(binding['qa']));receipt=load(checked(binding['receipt']))
        self.assertEqual(fault['status'],'PASS_NEW_BULK_TOP_UDP_STOP_PFS_SCHEDULER_QUARANTINE_MODEL')
        self.assertTrue(fault['udp_stopped_early_ps_irq_and_dual_dma_stop'])
        self.assertFalse(fault['bulk_upload_in_flight']);self.assertEqual(receipt['new_fft_runs'],0)
        for q in [self.qa,fault]:
            self.assertFalse(q['hardware_accessed']);self.assertEqual(q['rf_operations'],0)
        self.assertFalse(self.qa['reserved_ddr_or_actual_dma_backend_integrated'])
        self.assertFalse(self.qa['ordinary_hms_rx_owner_controls_bulk'])
        self.assertTrue(self.qa['hsu_ack_and_loader_hooks_constructed'])
        self.assertFalse(self.qa['new_top_ooc_cdc_or_pnr_qualified'])
        for n in [1,2,3,4,5]:self.assertEqual(load(PROJECT/f'results/ps_bulk_full_{n:03d}/RECEIPT.json')['status'],'FAILED')
