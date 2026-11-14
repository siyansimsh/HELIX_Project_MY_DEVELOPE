"""Actual full-top IRQ/bank and retained-C stop across independent lifetimes."""
import copy,tempfile,unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
from helix_isac.transport.platform_fault_model import analyze_fault

STAGE=PROJECT/'results/ps_fault_validation_001'


class PlatformFaultEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bindings=[load(STAGE/f'ACCEPTED_CASE_{i}.json') for i in range(7)]
        cls.receipts=[load(checked(b['receipt'])) for b in cls.bindings]
        cls.qa=[load(checked(b['qa'])) for b in cls.bindings]
        cls.roots=[Path(b['receipt']['path']).parent for b in cls.bindings]

    def test_all_full_top_cases_use_the_current_fence_and_matched_terminal_children(self):
        for root,r in zip(self.roots,self.receipts):
            self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0]*5)
            for v in r['commands']:
                self.assertEqual(load(checked(v['process']))['process_identity'],load(checked(v['terminal']))['process_identity'])
            for name in ['src/helix_isac/transport/rtl/platform_fault_fence.sv','src/helix_isac/transport/rtl/ps_fault_data_mac_island.sv',
                         'src/helix_isac/transport/platform_fault_model.py','tests/platform_fault_tail.py']:
                self.assertEqual((root/'source_archive'/name).read_bytes(),(PROJECT/name).read_bytes())
            self.assertEqual(r['rf_operations'],0);self.assertFalse(r['original_p3_opened'])

    def test_new_fenced_top_still_carries_full_fft_legacy_and_actual_c_normal_prefix(self):
        q=self.qa[0];normal=load(checked(q['normal']));n=load(checked(normal['native']))
        self.assertEqual(normal['owner_completion_prefixes'],[8,4,12]);self.assertEqual(normal['wire_fcs_frames'],24)
        self.assertEqual(normal['legacy_wire_kinds'],dict(arp=1,ps=1,sm_return=2))
        self.assertEqual(checked(normal['received_raw']).stat().st_size,97440)
        self.assertEqual(len(n['jobs']),8);self.assertEqual(normal['overlapping_control_jobs'],[6,7])
        self.assertTrue(normal['legacy_arp_sm_engine_integrated']);self.assertEqual(n['banks'][-1]['words'][22:24],[12,0])
        self.assertEqual([r['new_fft_runs'] for r in self.receipts],[1,0,0,0,0,0,0])

    def test_actual_pending_c_hrt_is_failed_once_without_querying_reset_hardware(self):
        for index,(root,q) in enumerate(zip(self.roots,self.qa)):
            c=load(checked(q['fault_native']));prefix=8 if index==0 else 1;pending=c['pending']
            request=checked(pending['request']).read_bytes();hre=checked(pending['envelope']).read_bytes();hrt=checked(pending['packed']).read_bytes()
            actual=b''.join(int(v,16).to_bytes(8,'little') for v in checked(pending['actual_hre_words']).read_text().split())
            self.assertEqual(hre,actual);self.assertEqual(hre[32:],request);self.assertEqual(len(hrt),96)
            self.assertEqual(int.from_bytes(hrt[8:16],'little'),prefix+1)
            rows=[r for r in c['source_rows'] if pending['first_row']<=r['serial']<=pending['last_row']]
            reads=[r for r in rows if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual(len(reads),24);self.assertTrue(all(r['owner_state_before_access']==[2,prefix,1] for r in reads))
            self.assertEqual(c['final_owner_states'],[5,6,4,prefix,1,1,0]);self.assertEqual(c['stop_added_ps_callbacks'],0)
            self.assertEqual((c['source_final']['fault'],c['source_final']['pending'],c['source_final']['retired']),(1,1,prefix))
            self.assertTrue(c['late_success_rejected']);self.assertEqual(c['hds_stop_reason'],'HDS_CANCEL_EXISTING_API')
            self.assertTrue(q['uncompleted_hrt_not_credited']);self.assertFalse(q['physical_irq_gic_or_mmio_qualified'])

    def test_queued_and_visible_term_cases_preserve_the_pre_fault_completion_prefix(self):
        for index in [2,3]:
            bank=self.qa[index]['bank'];self.assertEqual(bank['dma_beats'],12)
            self.assertEqual(bank['enqueued'],[2,0,0]);self.assertEqual(bank['completed'],[1,0,0])
        self.assertEqual(self.qa[3]['bank']['term_visible_before_reset'],1)
        for q in self.qa:
            self.assertTrue(q['final']['bank_immutable']);self.assertTrue(q['final']['prefixes_preserved'])
            self.assertTrue(q['final']['handoffs_fenced']);self.assertFalse(q['final']['reset_rearmed'])

    def test_irq_can_precede_snapshot_and_guard_covers_all_three_source_domains(self):
        bank=self.qa[4]['bank'];self.assertEqual((bank['irq_before_udp_resume'],bank['bank_before_udp_resume']),(1,0))
        binding=load(STAGE/'ACCEPTED_UNITS.json');r=load(checked(binding['receipt']));q=load(checked(binding['qa']))
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(q['cases']),10)
        self.assertEqual([q['cases'][i]['first_causes'] for i in [0,1,2]],[8,512,2048])
        self.assertEqual(q['cases'][9]['first_rf_release_edge'],2)
        self.assertFalse(q['physical_qualified'])
        failed=load(PROJECT/'results/platform_fault_units_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertEqual(failed['new_fft_runs'],0)
        self.assertFalse(any(v['name']=='simulate' for v in failed['commands']))

    def test_analyzer_rejects_a_forged_extra_completion_despite_a_valid_c_stop(self):
        root=self.roots[1];c=load(root/'FAULT_C_QA.json');bank=copy.deepcopy(self.qa[1]['bank'])
        bank['completed'][0]+=1
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder);(target/'work').mkdir()
            for name in ['FAULT_INPUT.json','NATIVE_QA.json']:(target/name).write_bytes((root/name).read_bytes())
            (target/'work/FAULT_FINAL.json').write_bytes((root/'work/FAULT_FINAL.json').read_bytes())
            atomic_json(target/'forged_bank.json',bank);c['hardware_bank']=descriptor(target/'forged_bank.json');atomic_json(target/'FAULT_C_QA.json',c)
            with self.assertRaises(AssertionError):analyze_fault(target)
