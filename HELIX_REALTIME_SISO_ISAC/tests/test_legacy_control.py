"""Same-run events and C state, with firmware/return-TX qualification separate."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.shared_control_rx import read_axis,valid_bytes
from helix_isac.transport.legacy_rx import split_axis


class LegacyControlEvidenceTests(unittest.TestCase):
    def binding(self):return load(PROJECT/'results/legacy_control_validation_001/ACCEPTED_EXECUTIONS.json')
    def qa(self):return load(checked(self.binding()['qa']))
    def native(self):return load(checked(self.binding()['native']))

    def test_same_run_accepted_ps_and_hre_words_match_every_c_event_and_ack(self):
        q=self.native();root=Path(self.binding()['accepted']['path']).parent
        for row in q['cases']:
            case=row['case'];events=row['events'];self.assertEqual([e['sequence']for e in events],list(range(1,len(events)+1)))
            for prefix,kind in [('PS',1),('HRE',2)]:
                path=root/f'work/{prefix}_{case}.hex'
                if prefix=='HRE':
                    # This tap has DATA/KEEP/LAST; PS additionally has USER.
                    words=[]
                    for line in path.read_text().splitlines():
                        data,keep,last=[int(v,16)for v in line.split()]
                        words.append(data|(keep<<64)|(last<<72))
                else:words=read_axis(path)
                frames,partial=split_axis(words);self.assertFalse(partial)
                delivered=[e for e in events if e['kind']==kind]
                self.assertEqual([valid_bytes(words)for words in frames],[checked(e['payload']).read_bytes()for e in delivered])
            for e in events:
                values=[int(x,16)for x in checked(e['event']).read_text().split()]
                self.assertEqual(values[:5],[case,e['sequence'],e['kind'],e['cycle'],e['length']])
                self.assertEqual([int(x,16)for x in checked(e['ack']).read_text().split()],[case,e['sequence'],e['kind'],1])
        self.assertEqual(sum(len(c['events'])for c in q['cases']),9)

    def test_router_fault_is_latched_before_two_subsequent_ps_consumers_without_backend_io(self):
        row=self.native()['cases'][1];fault=next(e for e in row['events']if e['kind']==3)
        self.assertEqual(fault['fault_mask'],1)
        self.assertEqual(fault['before'],dict(faulted=0,pending=0,sequence=0))
        self.assertEqual(fault['after'],dict(faulted=1,pending=0,sequence=0))
        self.assertEqual(row['ps_after_fault'],2);self.assertEqual(len(row['mailbox_requests']),26)
        self.assertTrue(row['post_fault_rejected_without_io'])
        for e in row['events']:
            self.assertEqual(e['mailbox_callbacks_before'],e['mailbox_callbacks_after'])

    def test_first_fresh_register_write_has_one_pending_hrt_and_second_request_has_zero_new_io(self):
        row=self.native()['cases'][0];hre=[e for e in row['events']if e['kind']==2]
        self.assertEqual(hre[0]['hct_code'],96);self.assertEqual(hre[0]['mailbox_callbacks_after']-hre[0]['mailbox_callbacks_before'],75)
        self.assertEqual(hre[0]['after'],dict(faulted=0,pending=1,sequence=1))
        checked(hre[0]['pending_hrt']);self.assertLess(hre[1]['hct_code'],0)
        self.assertEqual(hre[1]['mailbox_callbacks_before'],hre[1]['mailbox_callbacks_after'])
        self.assertEqual(hre[1]['after'],dict(faulted=1,pending=1,sequence=1))
        q=self.qa();self.assertEqual(q['explicit_hrt_tx_completions'],0)
        self.assertEqual([(c['accepted'],c['original_writes'])for c in q['mailbox_counts']],[(1,1),(0,0)])
        self.assertFalse(q['actual_hrt_return_network_integrated'])

    def test_duplex_upload_return_and_arp_keep_all_words_during_event_delivery(self):
        q=self.qa();legacy=load(checked(q['legacy_stream_qa']));upload=load(checked(legacy['upload_qa']))
        self.assertEqual([c['counts']['good']for c in upload['cases']],[22,28])
        for row in upload['cases']:
            self.assertEqual((row['counts']['rf_inputs'],row['counts']['rf_outputs'],row['counts']['hidden_captures']),(1553,1553,0))
            self.assertTrue(row['rf_exact']);self.assertTrue(row['arp_fcs_exact'])
        for row in legacy['returns']:self.assertEqual(row['counts'],dict(input_words=113,output_words=113,hidden_captures=0))

    def test_c_and_rtl_inputs_are_current_and_all_seven_commands_have_wait_witnesses(self):
        r=load(checked(self.binding()['accepted']));root=Path(self.binding()['accepted']['path']).parent
        self.assertEqual(r['status'],'PASS');self.assertEqual([c['returncode']for c in r['commands']],[0]*7)
        # Accepted002 predates the direct receipt binary field. Its native QA
        # pins the actual loaded library; preserve that historical receipt.
        checked(self.native()['binary']);checked(r['simulation_kernel'])
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        q=self.qa();self.assertFalse(q['saved_mailbox_or_ps_replay'])
        self.assertEqual(q['actual_router_fault_delivery_bound'],'OFFLINE_MODEL_EVENT_IPC_ONLY')
        self.assertFalse(q['actual_firmware_or_dma_integrated']);self.assertFalse(q['physical_clock_reset_timing_or_25ms_qualified'])
        self.assertFalse(q['hardware_accessed']);self.assertEqual(q['new_fft_runs'],0)

    def test_first_declaration_failure_stays_failed_without_c_or_simulation(self):
        r=load(checked(self.binding()['compile_failure']));self.assertEqual(r['status'],'FAILED')
        self.assertEqual([c['returncode']for c in r['commands']],[0,1])
        self.assertIn("identifier 'cycle' is used before its declaration",r['failure'])
        self.assertFalse(r['actual_c_actor_executed']);self.assertIsNone(r['simulation_kernel'])

    def test_stop_during_archive_never_starts_new_mac_or_c_process(self):
        from helix_isac import runner,cli
        from helix_isac.storage import atomic_bytes,atomic_json,descriptor
        from helix_isac.transport import legacy_rx_validation as validation
        with tempfile.TemporaryDirectory()as directory:
            repo=Path(directory);project=repo/'HELIX_REALTIME_SISO_ISAC';root=project/'results/cancel';root.mkdir(parents=True)
            for name in ['a.py','b.py']:
                p=project/'src'/name;p.parent.mkdir(exist_ok=True);p.write_text(name)
            sources={str(p.relative_to(repo)):descriptor(p)['sha256']for p in sorted((project/'src').glob('*'))}
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='legacy-control-cancel'),dict(process_identity={'pid':1}))
            def copy_then_cancel(path,data):
                atomic_bytes(path,data);atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed archive cancellation'))
            with patch.object(validation,'PROJECT',project),patch.object(runner,'PROJECT',project),patch.object(runner,'REPO',repo), \
                 patch.object(validation,'admit',return_value=owner),patch.object(validation,'source_identity',return_value=sources), \
                 patch.object(runner,'atomic_bytes',side_effect=copy_then_cancel),patch.object(cli,'save_current'), \
                 patch.object(validation.subprocess,'Popen')as popen:
                validation.run(root,entry=project/'scripts/test-legacy-control',started_ns=1,duplex=True,control=True)
            popen.assert_not_called();r=load(root/'LEGACY_RX_RECEIPT.json')
            self.assertEqual(r['status'],'STOPPED_BY_REQUEST');self.assertEqual(r['commands'],[])
            self.assertIsNone(r['binary'])
            self.assertEqual(load(root/'runner/PARTIAL_ARCHIVE.json')['archived_files'],1)
