"""Bounded fault receipts prove owner isolation, not hardware DMA/RF readiness."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked

def evidence(case):
    b=load(PROJECT/f'results/ssb_fault_validation_001/ACCEPTED_CASE_{case}.json');q=load(checked(b['qa']))
    return q,load(checked(q['c'])),load(checked(q['rtl']))

class SsbBulkFaultIntegrationTests(unittest.TestCase):
    def test_partial_archive_stop_has_own_receipt_and_no_compile(self):
        root=PROJECT/'results/ssb_compile_archive_stop_003';r=load(root/'RECEIPT.json');outer=load(root/'RUNNER_RECEIPT.json');partial=load(checked(r['partial_archive']))
        self.assertEqual(r['status'],'STOPPED_BY_REQUEST');self.assertIsNone(r['source_archive']);self.assertEqual(r['commands'],[])
        self.assertFalse(partial['complete']);self.assertGreaterEqual(partial['archived_files'],16);self.assertEqual(r['source_pre_post'],'UNCHANGED')
        self.assertEqual(outer['status'],'STOPPED_BY_REQUEST');self.assertEqual(outer['worker_returncode'],0);self.assertEqual(outer['owned_processes_after'],[])
        process=load(checked(outer['process']));terminal=load(checked(outer['terminal']));self.assertEqual(process['process_identity'],terminal['process_identity'])
        self.assertFalse((root/'original_ssb_burst_client').exists());self.assertFalse(load(root/'STOP_REQUEST.json')['goal_pause_requested'])
    def test_all_seven_cases_close_owners_before_abort_and_retain_reserved_bytes(self):
        for case in range(7):
            q,c,r=evidence(case);self.assertEqual(q['status'],'PASS_BOUNDED_HSC_BULK_FAULT_FULL_TOP_NO_FFT_DATA_MODEL')
            self.assertEqual((c['controller']['phase'],c['controller']['ready'],c['controller']['loader_abort_calls']),(6,0,1));self.assertEqual(c['abort_owner_state'],[5,6,4])
            self.assertEqual(c['events'],['loader_abort']);self.assertTrue(c['loader_never_started']);self.assertEqual(c['upload']['received'],8192 if case==6 else 0)
            self.assertEqual((c['dma']['phase'],c['dma']['isolated'],c['dma']['stop_calls']),(3,1,1));self.assertGreaterEqual(c['dma']['stable_halts'],2)
            self.assertEqual((c['dma']['tx_cr']|c['dma']['rx_cr'])&1,0);self.assertEqual((c['dma']['tx_sr']&c['dma']['rx_sr'])&1,1)
            self.assertEqual((r['inputs'],r['selected'],q['new_fft_runs']),(0,0,0));self.assertFalse(q['actual_vendor_dma_or_cache']);self.assertFalse(q['physical_or_rf_qualified'])
            self.assertEqual((r['lwe_retired'],r['hrt_retired']),(1,1));self.assertEqual(c['controller']['command_ticket'],2);self.assertEqual(c['controller']['ack_tx'],2)
    def test_udp_stopped_uses_ps_irq_before_bulk_mmio_and_then_reads_immutable_bank(self):
        q,c,r=evidence(1);self.assertTrue(c['early_stop_used_only_ps_and_dma_csr']);self.assertEqual(c['initial_guard']['bank_valid'],0)
        self.assertTrue(all(row['kind'] in [44,50,51] for row in c['early_stop_rows']));self.assertEqual((r['irq'],r['bank'],r['udp_run'],r['rf_run']),(1,1,0,0))
        bank=[row for row in c['source_rows'] if row['kind']==44 and 256<=row['offset']<312];self.assertTrue(bank)
        self.assertTrue(all(row['mixed_owner_before_access'][:2]==[6,4] for row in bank))
        for row in c['source_rows']:
            for k in ['request','reply','model_observation']:checked(row[k])
    def test_constructed_user_wrong_length_and_device_error_have_distinct_scope(self):
        q,c,r=evidence(4);self.assertTrue(q['late_user_is_post_mac_constructed']);self.assertEqual(r['user_injected'],2);self.assertEqual(r['packets'],2)
        q,c,r=evidence(5);self.assertFalse(q['late_user_is_post_mac_constructed']);self.assertEqual(c['upload']['received'],0);self.assertTrue(q['pl_fault_bank_and_fence'])
        q,c,r=evidence(6);self.assertTrue(q['dma_error_is_device_callback_model']);self.assertFalse(q['pl_fault_bank_and_fence']);self.assertEqual((r['irq'],r['bank'],r['udp_run'],r['rf_run']),(0,0,1,1))
        root=Path(q['c']['path']).parent;expected=checked(load(root/'SESSION_FULL_INPUT.json')['canonical_binary']).read_bytes()
        self.assertEqual(checked(c['reserved']).read_bytes(),expected[:8192]+b'\xa5'*(len(expected)-8192));self.assertEqual(c['owner_after_fault'][-2:], [4,2])
