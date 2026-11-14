"""Fresh same-transaction control closure through RX/HDS/AXM/HWE/MAC."""
import zlib
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
import register_rpc_checks as rpc

STAGE=PROJECT/'results/transaction_observed_validation_001'


def execution():
    binding=load(STAGE/'ACCEPTED_EXECUTION.json');root=Path(checked(binding['receipt'])).parent
    return binding,root,load(checked(binding['qa'])),load(checked(binding['native']))


class TransactionObservedEvidenceTests(unittest.TestCase):
    def test_requests_hre_and_actual_target_completions_share_explicit_identity(self):
        b,root,q,n=execution()
        self.assertEqual((q['fresh_hrc_requests'],q['actual_hre_received'],q['actual_axm_transactions']),(12,11,10))
        self.assertFalse(n['saved_requests_used']);self.assertFalse(n['saved_axi_responses_used'])
        self.assertIsNone(load(root/'NATIVE_INPUT.json')['control_replay'])
        for case in q['cases']:
            targets=[r for r in q['target_completions'] if r['case']==case['case']]
            for job in case['jobs']:
                request=checked(job['request']).read_bytes();fields=rpc.WIRE.unpack(request)
                if job['hre_received']:
                    envelope=checked(job['envelope']).read_bytes()
                    self.assertEqual(envelope[32:],request);self.assertEqual(int.from_bytes(envelope[8:16],'little'),job['job'])
                if job['control_dispatched']:
                    target=next(t for t in targets if t['job']==job['job'])
                    self.assertEqual((target['tag'],target['window'],target['offset']),(job['job'],fields[6],fields[7]))
                    self.assertEqual((job['backend']['tag'],job['backend']['view']),(job['job'],job['job']))
                    self.assertEqual(rpc.WIRE.unpack(checked(job['packed']).read_bytes()[32:])[2:8],fields[2:8])

    def test_eight_healthy_jobs_seal_reference_config_and_retire_exactly_once(self):
        b,root,q,n=execution();c=q['cases'][0]['counts'];case=n['cases'][0]
        self.assertEqual((c['jobs'],c['envelopes'],c['completed'],c['retired'],c['sealed']),(8,8,8,8,1))
        self.assertEqual((c['cp'],c['bins']),(176|(144<<9)|(14<<18),153|(1894<<12)))
        self.assertEqual((c['original_writes'],c['original_reads']),(2,3))
        self.assertEqual(case['supervisor'],dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0))
        for job in case['jobs']:
            rows=case['source_rows'][job['first_row']-1:job['last_row']]
            readback=[r for r in rows if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual(len(readback),24)
            self.assertTrue(all(r['tx_cache_prepare_count']==r['dma_start_count']==job['job']-1 for r in readback))
            acks=[r for r in rows if (r['kind'],r['offset'],r['value'])==(2,32,5)]
            self.assertEqual(len(acks),1);self.assertEqual(acks[0]['ack_owner_state'],[1,job['job']-1,0])
            self.assertTrue(job['event_observed_before_ioc'])

    def test_real_rresp2_has_one_error_reply_and_no_successful_control_credit(self):
        b,root,q,n=execution();job=n['cases'][2]['jobs'][0]
        actual=next(t for t in q['target_completions'] if t['case']==2)
        self.assertEqual((actual['kind'],actual['window'],actual['offset'],actual['response']),('R',2,64,2))
        self.assertEqual((job['hra_axi'],job['hra_status'],job['hra_effects']),(2,0,3))
        self.assertTrue(job['wire_reply']);self.assertFalse(job['successful_control'])
        self.assertEqual(q['cases'][2]['wire_frames'],1)
        self.assertEqual(n['cases'][2]['supervisor'],dict(completed=1,failed_pending=0,hct_fault=1,hct_pending=0))
        self.assertEqual((q['successful_control_transactions'],q['transmitted_error_replies'],q['wire_control_fcs_frames']),(8,1,9))

    def test_wrong_peer_does_not_reach_hre_or_target(self):
        b,root,q,n=execution();case=q['cases'][1];job=case['jobs'][0]
        packet=checked(job['ethernet']).read_bytes()
        self.assertEqual(packet[-4:],zlib.crc32(packet[:-4]).to_bytes(4,'little'))
        self.assertEqual(packet[26:30],bytes([192,0,2,2]))
        self.assertEqual((case['counts']['rejected'],case['counts']['envelopes'],case['counts']['axm_accepted'],case['wire_frames']),(1,0,0,0))
        self.assertEqual(checked(job['actual_hre_words']).read_bytes(),b'')
        self.assertEqual((n['cases'][1]['backend_final']['tag'],n['cases'][1]['supervisor']['failed_pending']),(0,0))

    def test_fake_short_dma_length_rejects_actual_full_hre_before_backend(self):
        b,root,q,n=execution();case=q['cases'][3];job=case['jobs'][0]
        self.assertEqual(len(checked(job['envelope']).read_bytes()),96);self.assertEqual(job['rx_reported_length'],95)
        self.assertFalse(job['control_dispatched']);self.assertEqual(case['counts']['axm_accepted'],0)
        self.assertEqual(n['cases'][3]['backend_final']['tag'],0)
        self.assertEqual(checked(job['accepted_hrt']).read_bytes(),b'')

    def test_completed_target_write_is_not_retried_when_return_payload_is_fenced(self):
        b,root,q,n=execution();case=q['cases'][4];job=case['jobs'][0];c=case['counts']
        self.assertEqual((c['axm_accepted'],c['original_writes'],c['cp']),(1,1,176|(144<<9)|(14<<18)))
        self.assertEqual((c['dma_beats'],c['completed'],c['retired'],case['wire_frames']),(11,0,0,0));self.assertTrue(c['fatal']&64)
        self.assertEqual((job['backend']['completion_seen'],job['hra_effects']),(1,3))
        self.assertFalse(job['dma_ioc_substitute_provided'])
        packed=checked(job['packed']).read_bytes();rows=[r.split() for r in checked(job['accepted_hrt']).read_text().splitlines()]
        self.assertEqual(b''.join(int(r[1],16).to_bytes(8,'little') for r in rows),packed[:88])
        self.assertEqual(n['cases'][4]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))

    def test_compiled_inputs_and_matching_waits_preserve_offline_scope(self):
        b,root,q,n=execution();r=load(checked(b['receipt']));self.assertEqual(r['status'],'PASS')
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        for key in ['new_c_builds','new_a53_builds','new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations']:self.assertEqual(r[key],0)
        self.assertTrue(n['current_c_binary_retained']);self.assertTrue(n['rx_tx_dma_cache_are_fakes'])
        self.assertFalse(n['actual_mmio_irq_or_firmware_integrated']);self.assertFalse(n['physical_25ms_or_rf_stop_qualified'])
        self.assertFalse(r['p3_dcp_opened']);self.assertFalse(r['hardware_accessed'])
        for name in ['legacy_lifetime_observed_assembly.sv','axi_transaction_mailbox.sv','fft_config_guard.sv','rxs1_register_frontend.sv']:
            self.assertEqual((PROJECT/'src/helix_isac/transport/rtl'/name).read_bytes(),(root/'source_archive/src/helix_isac/transport/rtl'/name).read_bytes())
