"""Executed AXI results: retained timeout, real target responses and C rejection."""
from pathlib import Path
import struct,unittest
from helix_isac.storage import PROJECT,load,checked


class AxiTransactionEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/axi_transaction_001'

    def test_executed_engine_and_native_inputs_have_matching_terminals(self):
        receipt=load(self.root/'AXI_TRANSACTION_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual(len(receipt['commands']),6)
        for command in receipt['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        for pin in receipt['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(self.root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(self.root/'source_archive')).read_bytes())
        reference=load(self.root/'REGISTER_REFERENCE.json')
        self.assertEqual(checked(reference['original']).read_bytes(),checked(reference['archive']).read_bytes())
        self.assertFalse(reference['clock_converter_included'])

    def test_timeout_banks_are_frozen_despite_late_bus_errors(self):
        analysis=load(PROJECT/'results/AXI_TRANSACTION_ANALYSIS_001.json')
        self.assertEqual((analysis['timeout_banks'],analysis['late_completions'],analysis['timeout_redeemed']),(6,8,0))
        rows={row['name']:row for row in analysis['banks']}
        self.assertEqual((rows['AXT_U7_0']['frozen_mask'],rows['AXT_U7_0']['live_mask']),(0,11))
        for index in range(4,10):
            row=rows[f'AXT_U{index}_0'];checked(row['bank']);checked(row['request_and_live'])
            self.assertEqual((row['outcome'],row['captured_response'],row['captured_data']),(1,0,0))
            self.assertEqual(row['hrc_status'],6)
            self.assertFalse(row['native_accepted'])
        self.assertEqual((rows['AXT_U5_0']['late_response'],rows['AXT_U9_0']['late_response']),(2,3))
        self.assertTrue(analysis['exact_last_allowed_edge_complete'])

    def test_actual_guard_vhdl_and_rxr1_responses_are_not_model_registers(self):
        counts=load(self.root/'work/AXT_REAL_COUNTS.json')
        self.assertEqual((counts['engine_banks'],counts['original_vhdl_writes'],counts['original_vhdl_reads']),(10,2,4))
        self.assertEqual((counts['profile_ready'],counts['config_faults'],counts['engine_faults']),(1,0,64))
        def words(tag):return [int(x,16) for x in (self.root/f'work/AXT_REAL_{tag}.hex').read_text().split()]
        self.assertEqual(words(1)[16],0x46434731)
        self.assertEqual(words(8)[16],0x31525852)
        self.assertEqual(words(10)[15:17],[2,0])
        qa=load(self.root/'AXI_TRANSACTION_QA.json')
        self.assertEqual(len(qa['rtl_scenarios']),22)
        self.assertFalse(qa['actual_converter_included'])

    def test_saved_bank_native_acceptance_and_hrc_errors_remain_distinct(self):
        qa=load(self.root/'AXI_TRANSACTION_QA.json')
        wire=struct.Struct('<4sHHQQQIIIIIIII')
        self.assertEqual((qa['actual_frozen_banks'],qa['actual_target_banks']),(32,10))
        self.assertEqual(sum(row['native_decode_status']==0 for row in qa['banks']),19)
        for row in qa['banks']:
            checked(row['bank']);checked(row['request_and_live'])
            reply=wire.unpack(bytes.fromhex(row['hrc_reply_hex']))
            self.assertEqual(row['source_kind'],'SAVED_RTL_COMPLETION_CONSUMPTION_NOT_LIVE_RPC')
            if row['native_decode_status']==0:
                self.assertEqual(reply[9:12],(row['accepted_response'],0,3))
            else:self.assertIn(reply[10],(5,6))
        self.assertEqual(len(qa['native_bank_mutations_rejected']),18)
        self.assertTrue(qa['reset_after_completion_rejected'])
        self.assertFalse(qa['live_fresh_rpc_proven'])
        self.assertFalse(qa['ps_mmio_frontend_integrated'])
        self.assertEqual(qa['new_device_mmio_calls'],0)

    def test_engine_only_mapping_has_no_targets_or_physical_timing_claim(self):
        root=PROJECT/'results/axi_transaction_synth_001'
        receipt=load(root/'AXI_TRANSACTION_RECEIPT.json');qa=load(checked(receipt['oracle']))
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual((qa['clb_luts'],qa['logic_luts'],qa['memory_luts'],qa['registers']),(335,335,0,879))
        self.assertEqual((qa['block_ram_tiles'],qa['dsp'],qa['blackboxes']),(0,0,0))
        self.assertFalse(qa['ps_frontend_or_targets_synthesized'])
        self.assertFalse(qa['place_route_performed'])
        self.assertFalse(qa['physical_reset_or_timing_qualified'])
        for key in ['dcp','utilization','timing','cell_inventory']:checked(qa[key])
