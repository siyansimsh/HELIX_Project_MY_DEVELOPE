"""Return bytes/owners/completions; saved analysis does not upgrade old status."""
from pathlib import Path
import tempfile,zlib
import unittest
from unittest.mock import patch
from helix_isac.storage import PROJECT,load,checked


class LegacyReturnEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_return_validation_001'
    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')
    def qa(self):return load(checked(self.binding()['accepted_saved_analysis']))
    def native(self):return load(checked(self.binding()['accepted_native']))

    def test_saved_analysis_keeps_both_execution_failures_and_actual_successful_commands(self):
        b=self.binding();first=load(checked(b['first_failure']));second=load(checked(b['post_analysis_failure']))
        self.assertEqual(first['status'],'FAILED');self.assertEqual(second['status'],'FAILED')
        self.assertIn('child_failed',first['failure']);self.assertIn('AssertionError',second['failure'])
        self.assertEqual([c['returncode']for c in second['commands']],[0]*7)
        q=self.qa();self.assertTrue(q['saved_analysis_only']);self.assertEqual(q['execution_receipt'],b['post_analysis_failure'])
        method=load(self.stage/'SAVED_ANALYSIS_METHOD_BINDING.json')
        self.assertEqual(q['analysis_method']['sha256'],method['archive']['sha256']);checked(method['archive'])

    def test_selected_mac_frames_and_owner_order_equal_wire_padding_and_fcs(self):
        q=self.qa();root=Path(q['execution_root'])
        self.assertEqual(q['wire_frames_with_fcs'],68)
        for case in q['cases']:
            frames=[];body=bytearray();owner=None;last_cycle=None
            for line in(root/f'work/RETURN_MAC_{case["case"]}.hex').read_text().splitlines():
                cycle,selected,data,keep,last,user=line.split();selected=int(selected)
                self.assertEqual(int(user,16),0)
                if owner is None:owner=selected
                self.assertEqual(owner,selected)
                raw=int(data,16).to_bytes(8,'little');body.extend(raw[j]for j in range(8)if int(keep,16)&(1<<j))
                if int(last,16):frames.append((owner,bytes(body),int(cycle)));body.clear();owner=None
            self.assertFalse(body);self.assertEqual(len(frames),len(case['frames']))
            for (owner,body,last_cycle),wire in zip(frames,case['frames']):
                data=checked(wire['wire']).read_bytes();padded=body.ljust(60,b'\0')
                self.assertEqual(data,padded+zlib.crc32(padded).to_bytes(4,'little'))
                self.assertEqual(owner,int(wire['kind']!='HRT'))
                self.assertLess(last_cycle,wire['term'][0])

    def test_c_pending_is_retired_only_by_two_matching_digital_term_events(self):
        q=self.native();case=q['cases'][0];tx=[e for e in case['events']if e['kind']==4]
        self.assertEqual([e['completed_sequence']for e in tx],[1,2])
        self.assertEqual(case['final'],dict(faulted=0,pending=0,sequence=2))
        self.assertEqual(case['explicit_tx_completions'],2)
        hrt=[f for f in self.qa()['cases'][0]['frames']if f['kind']=='HRT']
        for event,wire in zip(tx,hrt):
            self.assertEqual(event['before'],dict(faulted=0,pending=1,sequence=event['completed_sequence']))
            self.assertEqual(event['after'],dict(faulted=0,pending=0,sequence=event['completed_sequence']))
            self.assertGreater(event['cycle'],wire['term'][0])
            self.assertEqual(event['mailbox_callbacks_before'],event['mailbox_callbacks_after'])
        self.assertEqual(q['cases'][1]['final'],dict(faulted=1,pending=0,sequence=0))
        self.assertEqual(q['cases'][1]['ps_after_fault'],2)

    def test_each_of_the_six_ps_and_two_hrt_payloads_is_the_same_c_output(self):
        native=self.native()
        for case,wire_case in zip(native['cases'],self.qa()['cases']):
            ps=[e['ascii']['value'].to_bytes(4,'little')for e in case['events']if e['kind']==1]
            hrt=[checked(e['pending_hrt']).read_bytes()[32:]for e in case['events']if e['kind']==2]
            observed={k:[]for k in ['PS','HRT']}
            for frame in wire_case['frames']:
                if frame['kind']in observed:
                    data=checked(frame['wire']).read_bytes();n=int.from_bytes(data[38:40],'big')
                    observed[frame['kind']].append(data[42:42+n-8])
            self.assertEqual(observed,dict(PS=ps,HRT=hrt))

    def test_both_streams_preserve_words_and_real_stall_scope_is_not_overstated(self):
        q=self.qa();duplex=load(checked(q['duplex_qa']));upload=load(checked(duplex['upload_qa']))
        for row in upload['cases']:self.assertEqual((row['counts']['rf_inputs'],row['counts']['rf_outputs'],row['counts']['hidden_captures']),(1553,1553,0))
        for row in duplex['returns']:self.assertEqual(row['counts'],dict(input_words=113,output_words=113,hidden_captures=0))
        self.assertEqual([c['rf_payloads']for c in q['cases']],[29,29])
        self.assertGreater(q['cases'][0]['counts']['hold_cycles'],0);self.assertEqual(q['cases'][1]['counts']['hold_cycles'],0)
        self.assertFalse(q['router_fault_plus_mac_stall_combination_qualified'])

    def test_loaded_c_and_rtl_bytes_match_current_sources_with_wait_witnesses(self):
        r=load(checked(self.binding()['post_analysis_failure']));root=Path(self.qa()['execution_root'])
        checked(r['binary']);checked(r['simulation_kernel'])
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        q=self.qa();self.assertFalse(q['actual_firmware_or_dma_integrated']);self.assertFalse(q['hardware_accessed'])
        self.assertFalse(q['physical_clock_reset_timing_or_25ms_qualified']);self.assertFalse(q['continuous_throughput_qualified'])
        self.assertTrue(q['original_readreg_device_functions_are_host_stubs']);self.assertEqual(q['new_fft_runs'],0)

    def test_six_sm_return_packet_groups_and_requests_are_fresh_bound_stimulus(self):
        q=self.qa();binding=load(checked(q['input']))
        self.assertEqual(len(binding['request_changes']),10)
        self.assertEqual([r['transaction']for r in binding['request_changes']],[1,2,1,2,3,4,5,6,7,8])
        for row in binding['request_changes']:checked(row['before']);checked(row['after'])
        for case in q['cases']:
            rf=[f for f in case['frames']if f['kind']=='RF']
            sizes=[int.from_bytes(checked(f['wire']).read_bytes()[38:40],'big')-8 for f in rf]
            self.assertEqual(sizes,[64]*12+[8]*17)

    def test_stop_during_archive_never_starts_return_mac_or_c(self):
        from helix_isac import runner,cli
        from helix_isac.storage import atomic_bytes,atomic_json,descriptor
        from helix_isac.transport import legacy_rx_validation as validation
        with tempfile.TemporaryDirectory()as directory:
            repo=Path(directory);project=repo/'HELIX_REALTIME_SISO_ISAC';root=project/'results/cancel';root.mkdir(parents=True)
            for name in ['a.py','b.py']:
                p=project/'src'/name;p.parent.mkdir(exist_ok=True);p.write_text(name)
            sources={str(p.relative_to(repo)):descriptor(p)['sha256']for p in sorted((project/'src').glob('*'))}
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='legacy-return-cancel'),dict(process_identity={'pid':1}))
            def copy_then_cancel(path,data):
                atomic_bytes(path,data);atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed archive cancellation'))
            with patch.object(validation,'PROJECT',project),patch.object(runner,'PROJECT',project),patch.object(runner,'REPO',repo), \
                 patch.object(validation,'admit',return_value=owner),patch.object(validation,'source_identity',return_value=sources), \
                 patch.object(runner,'atomic_bytes',side_effect=copy_then_cancel),patch.object(cli,'save_current'), \
                 patch.object(validation.subprocess,'Popen')as popen:
                validation.run(root,entry=project/'scripts/test-legacy-return',started_ns=1,duplex=True,control=True,return_tx=True)
            popen.assert_not_called();r=load(root/'LEGACY_RX_RECEIPT.json')
            self.assertEqual(r['status'],'STOPPED_BY_REQUEST');self.assertEqual(r['commands'],[])
