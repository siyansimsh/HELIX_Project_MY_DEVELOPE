"""Qualify saved native isolation evidence without promoting it to hardware."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/dma_quarantine_validation_001'

class DmaQuarantineIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        binding=load(STAGE/'ACCEPTED_NATIVE.json');cls.receipt=load(checked(binding['receipt']))
        cls.root=Path(binding['receipt']['path']).parent;cls.inputs=load(checked(binding['input']))
    def test_actual_prefix_and_closed_gates_are_distinct_from_pending_completion(self):
        q=load(self.root/'PREFIX_QUARANTINE_QA.json')
        self.assertEqual(q['owner'],[5,6,4,1,1,2,2,2,1,1])
        self.assertTrue(all(row[3][:3]==[5,6,4] for row in q['io']))
        writes=[(r[1],r[2]) for r in q['io'] if r[0]=='w']
        self.assertEqual(writes,[(0,0x10000),(0x30,0x20000)])
        h=load(self.root/'HALT_QA.json');d=h['diagnostics']
        self.assertEqual((d['phase'],d['isolated'],d['stable_halts'],d['stop_written']),(3,1,2,3))
        self.assertFalse(h['buffer_reclaimed']);self.assertFalse(h['rf_stop_qualified'])
    def test_real_hms_dependency_and_current_core_have_pinned_execution_identity(self):
        r=self.receipt;self.assertEqual(r['native_tests_passed'],19)
        self.assertTrue(r['retained_hms_actor_not_rebuilt']);checked(self.inputs['retained_actor_binary'])
        old=load(checked(self.inputs['retained_actor_receipt']))
        self.assertEqual(self.inputs['retained_actor_binary'],old['binary'])
        for pin in self.inputs['compile_inputs']:checked(pin)
        for name in ['dma_quarantine.c','dma_quarantine.h','dma_quarantine_xaxidma.c','dma_quarantine_xaxidma.h']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        dynamic=next(c for c in r['commands'] if c['name']=='host_dynamic')
        self.assertIn(str(Path(old['binary']['path']).parent),checked(dynamic['stdout']).read_text())
    def test_bsp_objects_are_aarch64_relocatables_with_unresolved_firmware_dependencies(self):
        self.assertEqual(len(self.receipt['new_a53_objects']),2)
        for row in self.receipt['new_a53_objects']:
            data=checked(row['object']).read_bytes()
            self.assertEqual((int.from_bytes(data[16:18],'little'),int.from_bytes(data[18:20],'little')),(1,183))
            for pin in row['dependencies']:checked(pin)
        partial=load(self.root/'A53_PARTIAL.json');checked(partial['object'])
        self.assertEqual({v.split()[-1] for v in partial['undefined']},{'hct_size','hms_stop','memset'})
        self.assertFalse(partial['executed']);self.assertTrue(partial['bsp_headers_only'])
        for field in ['firmware_linked','hardware_dma_quiescence_qualified','actual_csr_mmio_or_dma_executed','physical_25ms_or_rf_stop_qualified','hardware_accessed','p3_dcp_opened']:
            self.assertFalse(self.receipt[field])
    def test_failure_and_each_terminal_are_preserved_at_their_actual_scope(self):
        failed=load(PROJECT/'results/dma_quarantine_native_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertIsNone(failed['native_tests_passed'])
        self.assertEqual(failed['new_a53_objects'],[]);self.assertIn('source_archive/results/mixed_supervisor',failed['failure'])
        prior=load(PROJECT/'results/dma_quarantine_native_002/RECEIPT.json')
        self.assertEqual(prior['native_tests_passed'],17)
        for root in [self.root,PROJECT/'results/dma_quarantine_native_001',PROJECT/'results/dma_quarantine_native_002']:
            r=load(root/'RECEIPT.json');self.assertEqual(r['source_pre_post'],'UNCHANGED')
            self.assertEqual(r['rf_operations'],0);self.assertEqual(r['board_commands'],0)
            for row in r['commands']:
                self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
                checked(row['stdout']);checked(row['stderr']);checked(row['command'])
            outer=load(root/'RUNNER_RECEIPT.json');self.assertEqual(outer['owned_processes_after'],[])

if __name__=='__main__':unittest.main()
