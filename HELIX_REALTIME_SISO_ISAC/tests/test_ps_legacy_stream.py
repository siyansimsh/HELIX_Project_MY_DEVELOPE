"""Same-run legacy/retained-C/full-FFT evidence; no hardware qualification."""
import struct,unittest,zlib
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.platform_owner import read_axis


class PsLegacyStreamEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        binding=load(PROJECT/'results/ps_legacy_stream_validation_001/ACCEPTED_MODEL.json')
        cls.r=load(checked(binding['receipt']));cls.q=load(checked(binding['qa']))
        cls.root=Path(binding['receipt']['path']).parent;cls.n=load(checked(cls.q['native']))
        cls.legacy=load(cls.root/'LEGACY_INPUT.json');cls.c=load(checked(cls.q['legacy_native']))

    def test_current_legacy_top_and_both_retained_c_libraries_are_executed_inputs(self):
        r,q,root=self.r,self.q,self.root
        self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0]*5)
        for name in ['src/helix_isac/transport/rtl/legacy_stream_engines.sv','src/helix_isac/transport/rtl/ps_legacy_data_mac_island.sv',
                     'src/helix_isac/transport/rtl/ps_data_mac_island.sv','src/helix_isac/transport/ps_legacy_stream.py','tests/ps_legacy_native_checks.py']:
            self.assertEqual((root/'source_archive'/name).read_bytes(),(PROJECT/name).read_bytes())
        checked(self.c['binary']);checked(self.n['native_binary'])
        self.assertNotEqual(self.c['binary']['sha256'],self.n['native_binary']['sha256'])
        self.assertFalse(self.c['saved_ps_reply_used']);self.assertFalse(self.n['prebuilt_hrt_used'])
        self.assertTrue(q['legacy_ps_device_access_is_host_stub']);self.assertTrue(q['sm_axi_is_model_bfm'])

    def test_mac_received_ascii_bytes_reach_original_c_and_its_reply_reaches_wire(self):
        q,c,root=self.q,self.c,self.root
        ps=next(v for v in self.legacy['frames'] if v['kind']=='PS')
        raw=checked(ps['wire']).read_bytes();self.assertEqual(raw[42:-4],bytes.fromhex(c['payload_hex']))
        actual=b''.join(int(v[0],16).to_bytes(8,'little')[:int(v[1],16).bit_count()] for v in
                       (line.split() for line in (root/'work/LEGACY_PS.hex').read_text().splitlines()))
        self.assertEqual(actual,b'readReg 0x00000005\n');self.assertEqual(actual.hex(),c['payload_hex'])
        packets=[checked(v['frame']).read_bytes() for v in q['frames'] if v['owner']==1]
        replies=[raw for raw in packets if raw[12:14]==b'\x08\x00' and raw[34:38]==struct.pack('!HH',10000,42000)]
        self.assertEqual(len(replies),1);self.assertEqual(replies[0][42:46],c['value'].to_bytes(4,'little'))
        self.assertEqual((c['address'],c['value'],c['reads'],c['replies']),(5,0xcafe0005,1,1))
        self.assertEqual(len(replies[0]),64);self.assertEqual(replies[0][46:-4],bytes(14))

    def test_rf_port_hrc_prefix_upload_and_return_keep_owned_packet_boundaries(self):
        q,root=self.q,self.root;upload=next(v for v in self.legacy['frames'] if v['kind']=='UPLOAD')
        raw=checked(upload['wire']).read_bytes();self.assertEqual(raw[36:38],(10001).to_bytes(2,'big'));self.assertEqual(raw[42:46],b'HRC1')
        words=[tuple(int(v,16) for v in line.split()) for line in (root/'work/LEGACY_UPLOAD.hex').read_text().splitlines()]
        self.assertEqual(b''.join(word.to_bytes(8,'little') for word,last in words),raw[42:-4])
        self.assertEqual([i for i,(word,last) in enumerate(words) if last],[15,31])
        returns=[tuple(int(v,16) for v in line.split()) for line in (root/'work/LEGACY_RETURN.hex').read_text().splitlines()]
        self.assertEqual([i for i,(word,last) in enumerate(returns) if last],[6,13,20,27])
        packets=[checked(v['frame']).read_bytes() for v in q['frames'] if v['owner']==1]
        rf=[raw for raw in packets if raw[12:14]==b'\x08\x00' and raw[34:38]==struct.pack('!HH',10001,10001)]
        self.assertEqual([len(raw[42:-4]) for raw in rf],[128,128])
        self.assertEqual(b''.join(raw[42:-4] for raw in rf),b''.join(word.to_bytes(8,'little') for word,last in returns))
        self.assertGreater(q['legacy_counts']['inputs_at_legacy_completion'],0)
        self.assertLess(q['legacy_counts']['inputs_at_legacy_completion'],15360)

    def test_single_mac_has_24_fcs_frames_and_separate_hrt_legacy_rxr_stop_prefixes(self):
        q,n,root=self.q,self.n,self.root
        wire,starts,terms=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines())
        axis=read_axis((root/'work/AXIS.tsv').read_text().splitlines(),owner_column=True)
        self.assertEqual(len(wire),24);self.assertEqual([sum(v['owner']==lane for v in axis) for lane in range(3)],[8,4,12])
        for raw,row in zip(wire,axis):
            body=row['data'].ljust(60,b'\0');self.assertEqual(raw,body+zlib.crc32(body).to_bytes(4,'little'))
        self.assertEqual(n['banks'][-1]['words'][22:24],[12,0]);self.assertEqual(n['source_final']['retired'],8)
        self.assertEqual(q['owner_completion_prefixes'],[8,4,12]);self.assertEqual(q['overlapping_control_jobs'],[6,7])
        self.assertEqual(checked(q['received_raw']).read_bytes(),b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (root/'work/TAP.hex').read_text().splitlines()))
        self.assertEqual(checked(q['received_raw']).stat().st_size,97440)

    def test_early_failures_did_not_execute_fft_and_current_scope_stays_offline(self):
        for suffix in ['001','002','003']:
            r=load(PROJECT/f'results/ps_legacy_stream_{suffix}/RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');self.assertEqual(r['new_fft_runs'],0)
            self.assertFalse(r['c_actor_invoked'])
        for key in ['physical_25ms_or_rf_stop_qualified','rf_time_or_phase_coherence_qualified','new_top_ooc_cdc_or_pnr_qualified',
                    'actual_dma_cache_or_mmio_are_hardware','firmware_or_physical_irq_executed','legacy_reset_fault_matrix_qualified','aggregate_legacy_fault_irq_integrated']:
            self.assertFalse(self.q[key])
        self.assertEqual(self.r['rf_operations'],0);self.assertFalse(self.r['original_p3_opened'])
