"""Saved same-run fault/cancel evidence; no repetition of successful XSim."""
from pathlib import Path
import struct,unittest
from helix_isac.storage import PROJECT,checked,load
from helix_isac.transport.register_rpc import WIRE


class ReturnFaultEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_return_fault_validation_001'
    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')
    def qa(self):return load(checked(self.binding()['accepted_analysis']))
    def native(self):return load(checked(self.binding()['native']))

    def test_compile_failure_stays_failed_and_successful_execution_has_seven_waits(self):
        b=self.binding();bad=load(checked(b['compile_failure']));good=load(checked(b['accepted_execution']))
        self.assertEqual(bad['status'],'FAILED');self.assertEqual([c['returncode']for c in bad['commands']],[0,1])
        self.assertIsNone(bad['binary']);self.assertIsNone(bad['simulation_kernel'])
        self.assertEqual(good['status'],'PASS');self.assertEqual([c['returncode']for c in good['commands']],[0]*7)
        checked(good['binary']);checked(good['simulation_kernel'])
        root=Path(b['accepted_execution']['path']).parent
        for c in good['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in good['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        self.assertEqual((root/'legacy_return_fault_checks.py').read_bytes(),(PROJECT/'tests/legacy_return_fault_checks.py').read_bytes())

    def test_same_edge_fault_and_term_never_credit_healthy_hrt(self):
        q=self.qa()['cases'][1];c=self.native()['cases'][1];f=q['fault_counts']
        self.assertEqual(f['injection'],f['first_term']);self.assertEqual(f['first_owner_fault'],2)
        self.assertEqual(f['final_owner_fault'],130);self.assertEqual(f['hrt_enqueued'],1);self.assertEqual(f['hrt_completed'],0)
        self.assertEqual(len([x for x in q['frames']if x['kind']=='HRT']),1)
        self.assertFalse(any(e['kind']==4 for e in c['events']))
        failure=next(e for e in c['events']if e['kind']==5)
        self.assertEqual(failure['before'],dict(faulted=0,pending=1,sequence=1))
        self.assertEqual(failure['after'],dict(faulted=1,pending=0,sequence=1))
        self.assertEqual(failure['failed_completion_code'],-1)
        self.assertEqual(failure['mailbox_callbacks_before'],failure['mailbox_callbacks_after'])

    def test_real_late_raw_term_only_triggers_rejected_callback_probe(self):
        q=self.qa()['cases'][2];c=self.native()['cases'][2];f=q['fault_counts']
        self.assertEqual(f['injection'],f['first_start']);self.assertLess(f['first_fault'],f['first_term'])
        fail=next(e for e in c['events']if e['kind']==5);late=next(e for e in c['events']if e['kind']==7)
        self.assertLess(fail['sequence'],late['sequence']);self.assertLess(fail['cycle'],late['cycle'])
        self.assertEqual(late['cycle'],f['first_term']);self.assertEqual(late['late_success_callback_probe_code'],-1)
        self.assertEqual(late['before'],late['after']);self.assertEqual(c['explicit_tx_completions'],0)
        self.assertEqual(late['mailbox_callbacks_before'],late['mailbox_callbacks_after'])

    def test_cancel_at_two_distinct_stages_drains_once_without_clearing_fault(self):
        for case in [3,4]:
            q=self.qa()['cases'][case];c=self.native()['cases'][case]
            cancel=next(e for e in c['events']if e['kind']==6);complete=next(e for e in c['events']if e['kind']==4)
            wire=next(x for x in q['frames']if x['kind']=='HRT')
            self.assertEqual(cancel['after'],dict(faulted=1,pending=1,sequence=1))
            self.assertLess(cancel['cycle'],wire['term'][0]);self.assertLess(wire['term'][0],complete['cycle'])
            if case==3:self.assertLess(cancel['cycle'],wire['mac_last_cycle'])
            else:self.assertGreater(cancel['cycle'],wire['mac_last_cycle'])
            self.assertEqual(complete['duplicate_completion_code'],-1)
            self.assertEqual(complete['after'],dict(faulted=1,pending=0,sequence=1));self.assertEqual(c['explicit_tx_completions'],1)
            self.assertIn('NOT_APPLICATION_SUCCESS',complete['scope'])
            self.assertEqual(q['return_counts'],dict(input_words=113,output_words=113,hidden_captures=0))
            self.assertEqual(q['fault_counts']['admission_closed'],1)

    def test_rx_queue_fault_and_actual_mac_stall_keep_legacy_replies(self):
        q=self.qa()['cases'][0];c=self.native()['cases'][0]
        self.assertEqual(q['tx_counts']['hold_cycles'],79);self.assertEqual(q['counts']['route_fault'],1)
        self.assertEqual(c['ps_after_fault'],2);self.assertEqual(c['hre_events'],0)
        self.assertEqual([x['kind']for x in q['frames']].count('PS'),3)
        self.assertEqual(q['tx_counts']['rf'],29);self.assertEqual(q['upload_output_words'],1553)
        self.assertEqual(c['final'],dict(faulted=1,pending=0,sequence=0))

    def test_next_request_rejection_is_not_merely_replay_and_causes_no_io(self):
        for c in self.native()['cases']:
            rejection=c['post_fault_next_request_rejection'];wire=checked(rejection['envelope']).read_bytes()
            header=struct.unpack('<4sHHQIHHII',wire[:32]);request=WIRE.unpack(wire[32:])
            seq=1 if c['case']==0 else 2
            self.assertEqual(header,(b'HRE1',1,1,seq,0xc0000201,42000,10000,64,0))
            self.assertEqual(request[0],b'HRC1');self.assertEqual(request[3:6],(103,202,seq))
            self.assertEqual(rejection['mailbox_callbacks_before'],rejection['mailbox_callbacks_after'])
            self.assertTrue(rejection['output_unchanged'])

    def test_partial_prefixes_distinguish_buffered_words_from_never_accepted(self):
        old=load(checked(self.binding()['initial_analysis']));new=self.qa()
        self.assertEqual(old['status'],new['status']);self.assertTrue(new['saved_analysis_only'])
        self.assertEqual(new['execution_receipt'],self.binding()['accepted_execution'])
        for case,partial in [(1,8),(2,56)]:
            self.assertEqual(old['cases'][case]['return_not_started_words'],25)
            row=new['cases'][case]
            self.assertEqual((row['return_input_accepted_words'],row['return_output_words'],row['return_buffered_words'],row['return_not_accepted_words']),(107,88,19,6))
            self.assertEqual(row['upload_output_words'],1536);self.assertEqual(row['upload_not_accepted_words'],17)
            self.assertEqual(row['mac_input_partial_bytes'],partial);self.assertEqual(row['raw_partial_bytes'],96)
            self.assertFalse(row['graceful_axi_cancel_or_rf_stop_qualified'])

    def test_full_evidence_scope_is_digital_not_firmware_rf_or_25ms(self):
        q=self.qa();self.assertEqual(q['wire_frames'],107);self.assertEqual(q['fresh_mailbox_callbacks'],430)
        self.assertEqual(q['new_original_vhdl_writes'],4)
        self.assertEqual([x['mailbox_counts']['original_writes']for x in q['cases']],[0,1,1,1,1])
        for key in ['actual_firmware_or_dma_integrated','physical_clock_reset_timing_or_25ms_qualified','continuous_throughput_qualified','p3_dcp_opened','hardware_accessed']:
            self.assertFalse(q[key])
        for key in ['new_fft_runs','new_cb_tb_crc_evaluations','new_synthesis_runs','rf_operations']:self.assertEqual(q[key],0)
        self.assertTrue(q['mac_failure_feedback_constructed']);self.assertIn('NOT_RF_STOP',q['cancel_scope'])
        binding=load(self.stage/'SAVED_ANALYSIS_METHOD_BINDING.json')
        self.assertEqual(q['analysis_method']['sha256'],binding['archive']['sha256']);checked(binding['archive'])


if __name__=='__main__':unittest.main()
