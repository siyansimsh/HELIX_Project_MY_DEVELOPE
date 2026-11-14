"""Fresh PS fault CSR, IRQ-first C stop and retained mixed completion evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/platform_guard_validation_001'


class PlatformGuardIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bindings=[load(STAGE/f'ACCEPTED_CASE_{n}.json') for n in range(10)]
        cls.roots=[Path(b['receipt']['path']).parent for b in cls.bindings]
        cls.q=[load(checked(b['qa'])) for b in cls.bindings]
    def test_udp_stopped_irq_reaches_c_stop_before_any_delayed_bank_read(self):
        g=load(checked(self.q[4]['platform_guard']));initial=g['guard_initial'];final=g['guard_final']
        self.assertEqual((initial['monitor_fault'],initial['stopped'],initial['bank_valid'],initial['stop_io_calls']),(0,1,0,1))
        self.assertEqual((final['monitor_fault'],final['stopped'],final['bank_valid']),(0,1,1))
        self.assertEqual((g['injection']['pf_irq'],g['injection']['snapshot_valid'],g['injection']['udp_stopped']),(1,0,1))
        rows=g['source_rows'];start=next(i for i,r in enumerate(rows) if r['kind']==46);end=next(i for i,r in enumerate(rows) if r['kind']==47)
        reads=rows[start+1:end];self.assertTrue(reads);self.assertTrue(all(r['kind']==44 for r in reads))
        self.assertEqual(reads[0]['offset'],8);self.assertTrue(reads[0]['data']&2)
        self.assertTrue(all(r['mixed_owner_before_access'][1]==4 for r in reads[1:]))
        self.assertEqual(sorted(r['cycle'] for r in reads),[r['cycle'] for r in reads]);self.assertGreater(reads[-1]['cycle'],reads[0]['cycle'])
        self.assertEqual(len(g['bank_reads']),28)
        self.assertTrue(all(r['mixed_owner_before_access'][:2]==[6,4] for r in g['bank_reads']))
    def test_nine_fault_profiles_preserve_prefix_without_crediting_pending_replies(self):
        for case in range(1,10):
            q=self.q[case];g=load(checked(q['platform_guard']));d=g['guard_final'];bank=q['bank']
            self.assertEqual(q['status'],'PASS_PS_FAULT_GUARD_IRQ_FIRST_PENDING_MIXED_REPLY')
            self.assertEqual(g['hms_final'][:12],[5,6,4,8,1,0,1,2,2,2,1,int(case not in [2,3])])
            self.assertEqual((d['monitor_fault'],d['stopped'],d['bank_valid']),(0,1,1));self.assertEqual(bank['completed'],[1,0,0])
            self.assertEqual(d['bank'][12:14],[bank['raw_reset'],bank['causes']]);self.assertNotEqual(bank['causes'],0)
            for lane in range(3):
                self.assertEqual(d['bank'][2*lane]|d['bank'][2*lane+1]<<32,bank['completed'][lane])
                self.assertEqual(d['bank'][6+2*lane]|d['bank'][7+2*lane]<<32,bank['enqueued'][lane])
            self.assertTrue(q['final']['prefix_preserved']);self.assertTrue(q['final']['bank_immutable']);self.assertFalse(q['final']['reset_rearmed'])
            self.assertEqual(q['final']['inputs'],0);self.assertEqual(q['new_fft_grids'],0)
        self.assertEqual(load(checked(self.q[6]['platform_guard']))['injection']['term_visible'],1)
        self.assertTrue(load(checked(self.q[7]['platform_guard']))['guard_final']['local_faults']&1)
        self.assertEqual(self.q[8]['bank']['raw_reset'],0)
        latency=load(self.roots[8]/'work/PFS_IRQ_OBSERVATION.json')
        self.assertEqual(latency,dict(ps_edges_waited=20,pf_irq=1,bound_ps_edges=1024))
    def test_normal_guard_full_fft_and_owners_are_one_fresh_run(self):
        q=self.q[0];root=self.roots[0];m=load(checked(q['mixed_c']));g=load(checked(q['platform_guard']))
        self.assertEqual(q['status'],'PASS_PS_FAULT_GUARD_NORMAL_FRESH_DMA_FFT_MAC')
        self.assertEqual(m['final'][:12],[1,1,1,0,9,0,9,10,9,9,9,0])
        self.assertEqual((g['guard_final']['monitor_fault'],g['guard_final']['stopped'],g['guard_final']['bank_valid']),(0,0,0))
        self.assertEqual(q['owner_completion_prefixes'],[8,4,12]);self.assertEqual(q['wire_fcs_frames'],24)
        raw=checked(q['received_raw']).read_bytes();tap=b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (root/'work/TAP.hex').read_text().splitlines())
        self.assertEqual(len(raw),97440);self.assertEqual(raw,tap)
        for frame in q['frames']:
            data=checked(frame['frame']).read_bytes();self.assertEqual(data[-4:],zlib.crc32(data[:-4]).to_bytes(4,'little'))
        self.assertTrue(q['ps_model_clock_independent_of_udp']);self.assertFalse(q['physical_or_25ms_qualified'])
    def test_current_provider_guard_and_loaded_actor_inputs_match_sealed_archives(self):
        b=load(STAGE/'ACCEPTED_NATIVE.json');nr=load(checked(b['receipt']));ni=load(checked(b['input']));native=Path(b['receipt']['path']).parent
        self.assertEqual(nr['native_tests_passed'],12);self.assertTrue(nr['retained_hms_actor_not_rebuilt'])
        checked(ni['retained_actor_binary']);self.assertEqual(len(nr['new_a53_objects']),1)
        for name in ['platform_fault_guard.c','platform_fault_guard.h']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((native/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
            self.assertEqual((self.roots[0]/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        for name in ['platform_status_csr.sv','ps_platform_status_island.sv']:
            rel='src/helix_isac/transport/rtl/'+name
            self.assertEqual((self.roots[0]/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        obj=checked(nr['new_a53_objects'][0]['object']).read_bytes();self.assertEqual(int.from_bytes(obj[16:18],'little'),1);self.assertEqual(int.from_bytes(obj[18:20],'little'),183)
        for root in self.roots:
            guard=load(root/'GUARD_NATIVE_INPUT.json');self.assertEqual(guard['binary'],nr['binary']);self.assertEqual(guard['retained_actor_binary'],ni['retained_actor_binary'])
            self.assertFalse(guard['saved_csr_or_control_replay_used'])
    def test_units_failed_compile_and_each_terminal_keep_their_actual_scope(self):
        b=load(STAGE/'ACCEPTED_UNITS.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(q['cases']),12);self.assertEqual(q['cases'][0]['local_faults'],0)
        self.assertTrue(all(v['local_faults'] for v in q['cases'][1:]));self.assertTrue(q['inputs_are_unit_models'])
        failed=load(PROJECT/'results/platform_guard_native_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertIsNone(failed['binary']);self.assertFalse(failed['actual_irq_first_stop_c_executed']);self.assertEqual(failed['new_a53_objects'],[])
        failed=load(PROJECT/'results/platform_guard_case08_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertTrue(failed['c_actor_invoked']);self.assertEqual(failed['new_fft_runs'],0)
        self.assertEqual([v['returncode'] for v in failed['commands']],[0,0,0,0,1])
        for b in self.bindings:
            r=load(checked(b['receipt']));self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0]*5)
            self.assertEqual(r['source_count'],817);self.assertFalse(r['hardware_accessed']);self.assertFalse(r['original_p3_opened'])
            for row in r['commands']:
                self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
