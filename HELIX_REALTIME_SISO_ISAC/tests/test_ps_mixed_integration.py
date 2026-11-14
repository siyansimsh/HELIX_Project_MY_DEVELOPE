"""Cross-run identities and fresh mixed-supervisor DMA/CSR/MAC evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/mixed_supervisor_validation_001'


class MixedIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=load(STAGE/'ACCEPTED_MIXED.json');cls.r=load(checked(b['receipt']));cls.q=load(checked(b['qa']));cls.root=Path(b['receipt']['path']).parent
        cls.m=load(checked(cls.q['mixed_c']));cls.n=load(checked(cls.q['native']));cls.c=load(checked(cls.q['dma_c']))
    def test_nine_owner_retirements_preserve_control_and_global_sequence_mapping(self):
        self.assertEqual(self.m['owner_prefixes'],[[n,n,n+1,n,n,n] for n in range(1,10)])
        self.assertEqual(self.m['final'][:12],[1,1,1,0,9,0,9,10,9,9,9,0])
        self.assertEqual([r['rx_transfer'] for r in self.c['transfers']],list(range(1,10)))
        self.assertEqual([r['tx_sequence'] for r in self.c['transfers']],list(range(1,10)))
        self.assertEqual([r['control_sequence'] for r in self.c['transfers']],[1,2,3,4,5,0,6,7,8])
        self.assertTrue(self.q['mixed_supervisor_integrated']);self.assertTrue(self.m['single_actor'])
    def test_actual_hwe_and_lwe_readback_precedes_owner_submit_and_ack_follows_retire(self):
        for job in self.n['jobs']:
            rows=self.n['source_rows'][job['first_row']-1:job['last_row']]
            reads=[r for r in rows if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual(len(reads),24)
            self.assertTrue(all(r['mixed_owner_before_access'][:2]==[2,3] and not r['tx_started'] for r in reads))
            ack=[r for r in rows if (r['kind'],r['offset'],r['value'])==(2,32,5)]
            self.assertEqual(len(ack),1);self.assertEqual(ack[0]['mixed_owner_before_access'][0],1)
            self.assertEqual(ack[0]['dispatcher_phase'],1)
        c=load(checked(self.q['legacy_wire_c']));self.assertEqual([r['offset'] for r in c['immutable_commit_reads']],[96,100,104,108,112])
        self.assertTrue(all(r['mixed_owner_before_access'][:2]==[2,3] and not r['tx_started'] for r in c['immutable_commit_reads']))
        ack=[r for r in c['source_rows'] if (r['kind'],r['offset'],r['value'])==(43,32,5)]
        self.assertEqual(ack[0]['mixed_owner_before_access'],[1,3,5,6]);self.assertEqual(c['bank_before_ack']['retired'],0)
        self.assertEqual(c['source_final']['retired'],1);self.assertEqual(self.n['source_final']['retired'],8)
    def test_full_fft_grid_and_all_fcs_share_fresh_mixed_supervisor_execution(self):
        q=self.q;self.assertEqual(q['status'],'PASS_FRESH_MIXED_SUPERVISOR_SINGLE_DMA_FULL_FFT_MAC')
        self.assertEqual(q['owner_completion_prefixes'],[8,4,12]);self.assertEqual(q['wire_fcs_frames'],24)
        raw=checked(q['received_raw']).read_bytes();tap=b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (self.root/'work/TAP.hex').read_text().splitlines())
        self.assertEqual(len(raw),97440);self.assertEqual(raw,tap);self.assertTrue(self.n['overlapping_control_jobs'])
        for v in q['frames']:
            data=checked(v['frame']).read_bytes();self.assertEqual(data[-4:],zlib.crc32(data[:-4]).to_bytes(4,'little'))
        self.assertFalse(self.n['saved_requests_used']);self.assertFalse(self.n['saved_axi_responses_used']);self.assertFalse(self.n['prebuilt_hrt_used'])
        self.assertFalse(q['hardware_dma_quiescence_qualified']);self.assertFalse(q['mixed_fulltop_fault_matrix_qualified'])
    def test_current_core_matches_compiled_native_and_full_model_archives(self):
        b=load(STAGE/'ACCEPTED_NATIVE.json');nr=load(checked(b['receipt']));root=Path(b['receipt']['path']).parent
        self.assertEqual(nr['native_tests_passed'],22);self.assertEqual(nr['source_pre_post'],'UNCHANGED')
        self.assertEqual(nr['binary'],self.m['binary']);checked(nr['binary'])
        for name in ['ps_mixed_supervisor.c','ps_mixed_supervisor.h','mixed_wire_source.c','mixed_wire_source.h','ps_rx_dispatch.c','dma_tx_owner.c','wire_event_source.c','legacy_wire_source.c']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        for row in nr['new_a53_objects']:
            data=checked(row['object']).read_bytes();self.assertEqual(int.from_bytes(data[16:18],'little'),1);self.assertEqual(int.from_bytes(data[18:20],'little'),183)
        self.assertEqual(len(nr['new_a53_objects']),2);self.assertFalse(nr['firmware_linked'])
    def test_saved_component_tapes_and_host_fakes_keep_their_evidence_scope(self):
        b=load(STAGE/'ACCEPTED_NATIVE.json');root=Path(b['receipt']['path']).parent
        q=load(root/'MIXED_WIRE_REPLAY_QA.json');owner=load(root/'MIXED_OWNER_QA.json')
        self.assertEqual(q['rows'],[[n,n if n<6 else 0 if n==6 else n-1,n] for n in range(1,10)])
        self.assertTrue(q['independent_saved_csr_clocks']);self.assertTrue(owner['wire_events_constructed'])
        self.assertEqual(owner['rows'],[[1,1,0],[2,2,1],[3,3,0],[4,0,0],[5,4,0]])
        self.assertTrue(self.m['mac_events_and_csr_are_fresh']);self.assertTrue(self.m['dma_cache_device_hooks_are_fakes'])
        for k in ['hardware_accessed','hardware_dma_quiescence_or_physical_deadline_qualified']:self.assertFalse(self.m[k])
