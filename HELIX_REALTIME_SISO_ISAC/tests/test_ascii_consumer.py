"""Memory-safety and provenance gates for the firmware command boundary."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.storage import PROJECT,load,checked


class AsciiConsumerEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/ascii_consumer_003'

    def qa(self):
        receipt=load(self.root/'ASCII_CONSUMER_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS')
        return load(checked(receipt['oracle']))

    def test_original_known_command_and_three_distinct_overruns_are_observed(self):
        q=self.qa();rows=q['original_negative_actors']
        self.assertEqual([r['case']for r in rows],['known','unknown','overflow','unterminated'])
        self.assertEqual([r['diagnosis']for r in rows],['global-buffer-overflow','global-buffer-overflow','stack-buffer-overflow','heap-buffer-overflow'])
        for row in rows:
            self.assertNotEqual(row['returncode'],0)
            self.assertIn('ERROR: AddressSanitizer: '+row['diagnosis'],checked(row['stderr']).read_text())
        self.assertIn('cmd_parser.c:154',checked(rows[0]['stderr']).read_text())

    def test_current_candidate_compiled_strictly_and_all_children_have_wait_witnesses(self):
        r=load(self.root/'ASCII_CONSUMER_RECEIPT.json');checked(r['binary']);self.qa()
        self.assertEqual(len(r['commands']),8)
        for row in r['commands']:
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        argv=load(checked(r['commands'][1]['command']))['argv']
        self.assertIn('-Werror',argv);self.assertIn('-Wconversion',argv);self.assertIn('-fsanitize=address,undefined',argv)
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(self.root/'source_archive'):
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(self.root/'source_archive')).read_bytes())
        self.assertFalse(self.qa()['leak_detection_qualified'])

    def test_full_grammar_and_length_failures_do_not_reach_handlers(self):
        q=self.qa();self.assertEqual(q['original_command_count'],14)
        self.assertTrue(q['grammar_exact']);self.assertTrue(q['all_command_dispatches_checked'])
        self.assertTrue(q['int_handler_failure_propagated'])
        self.assertTrue(q['wrong_length_or_unknown_or_numeric_rejections_have_no_handler_calls'])
        self.assertTrue(q['rejected_output_and_input_preserved'])
        self.assertGreaterEqual(q['candidate_checks']['checks'],40)
        self.assertEqual(q['candidate_checks']['fuzz_inputs'],10000)

    def test_saved_ps_identity_does_not_become_live_firmware_or_fault_delivery(self):
        q=self.qa();binding=load(checked(q['input']));self.assertEqual(len(binding['payloads']),6)
        for row,observed in zip(binding['payloads'],q['saved_ps_consumers']):
            data=checked(row['payload']).read_bytes();checked(row['axis'])
            self.assertEqual(data,f'readReg 0x0000000{row["index"]}\n'.encode())
            self.assertEqual(len(data),observed['length']);self.assertEqual(observed['address'],row['index'])
            self.assertEqual((observed['read_count'],observed['reply_count']),(1,1))
        self.assertTrue(q['saved_ps_replay_only']);self.assertTrue(q['original_handlers_device_functions_are_stubs'])
        for name in ['actual_firmware_or_dma_integrated','actual_router_fault_delivery_bound','hardware_accessed','physical_transport_or_25ms_qualified']:
            self.assertFalse(q[name])
        self.assertEqual(q['new_rtl_runs'],0);self.assertFalse(q['original_dma_supplies_actual_length'])

    def test_failed_fortify_and_lsan_attempts_stay_failed(self):
        r=load(PROJECT/'results/ascii_consumer_001/ASCII_CONSUMER_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIn('buffer overflow detected',r['failure'])
        r=load(PROJECT/'results/ascii_consumer_002/ASCII_CONSUMER_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIn('LeakSanitizer',r['failure'])

    def test_cancel_during_source_archive_never_starts_sanitizer_or_consumer(self):
        from helix_isac import runner,cli
        from helix_isac.storage import atomic_bytes,atomic_json,descriptor
        from helix_isac.transport import legacy_ascii_validation as validation
        with tempfile.TemporaryDirectory()as directory:
            repo=Path(directory);project=repo/'HELIX_REALTIME_SISO_ISAC';root=project/'results/cancel';root.mkdir(parents=True)
            for name in ['a.py','b.py']:
                p=project/'src'/name;p.parent.mkdir(exist_ok=True);p.write_text(name)
            sources={str(p.relative_to(repo)):descriptor(p)['sha256']for p in sorted((project/'src').glob('*'))}
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='ascii-cancel'),dict(process_identity={'pid':1}))
            def copy_then_cancel(path,data):
                atomic_bytes(path,data);atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed archive cancellation'))
            with patch.object(validation,'PROJECT',project),patch.object(runner,'PROJECT',project),patch.object(runner,'REPO',repo), \
                 patch.object(validation,'admit',return_value=owner),patch.object(validation,'source_identity',return_value=sources), \
                 patch.object(runner,'atomic_bytes',side_effect=copy_then_cancel),patch.object(cli,'save_current'), \
                 patch.object(validation.subprocess,'Popen')as popen:
                validation.run(root,entry=project/'scripts/test-ascii-consumer',started_ns=1)
            popen.assert_not_called();r=load(root/'ASCII_CONSUMER_RECEIPT.json')
            self.assertEqual(r['status'],'STOPPED_BY_REQUEST');self.assertEqual(r['commands'],[])
            self.assertEqual(load(root/'runner/PARTIAL_ARCHIVE.json')['archived_files'],1)
