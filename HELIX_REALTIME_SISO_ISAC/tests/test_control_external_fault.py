"""Pinned C actor faults; replay proof is distinct from new RTL or firmware."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.storage import PROJECT,load,checked


class ExternalControlFaultEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/control_external_fault_001'

    def qa(self):
        receipt=load(self.root/'EXTERNAL_FAULT_RECEIPT.json')
        return load(checked(receipt['oracle']))

    def test_alternative_glue_compiled_from_current_archive_with_wait_witnesses(self):
        r=load(self.root/'EXTERNAL_FAULT_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual([row['returncode']for row in r['commands']],[0,0])
        for row in r['commands']:
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(self.root/'source_archive'):
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(self.root/'source_archive')).read_bytes())
        checked(r['binary'])
        self.assertFalse(r['hardware_accessed']);self.assertEqual(r['new_rtl_runs'],0)

    def test_idle_and_completed_faults_deny_later_requests_without_io(self):
        q=self.qa();rows={r['scenario']:r for r in q['idle_pending_completed_failed_tx']}
        self.assertEqual(rows['idle']['callbacks'],26)
        self.assertEqual(rows['idle']['final'],dict(faulted=1,pending=0,sequence=0))
        self.assertEqual(rows['completed']['final'],dict(faulted=1,pending=0,sequence=1))
        self.assertTrue(q['no_post_fault_reexecution']);self.assertTrue(q['output_preserved_on_rejection'])

    def test_pending_identity_survives_fault_and_only_exact_completion_retires_it(self):
        rows={r['scenario']:r for r in self.qa()['idle_pending_completed_failed_tx']}
        for name,code in [('pending',0),('failed_tx',-1)]:
            r=rows[name];self.assertEqual(r['after_notification'],dict(faulted=1,pending=1,sequence=1))
            self.assertEqual((r['stale_completion'],r['exact_completion']),(-1,code))
            self.assertEqual(r['final'],dict(faulted=1,pending=0,sequence=1))

    def test_every_saved_backend_callback_can_poison_publication_without_erasing_completed_write(self):
        q=self.qa();rows=q['reentrant_callback_faults']
        self.assertEqual([r['callback_index']for r in rows],list(range(75)))
        self.assertEqual(q['new_c_actor_instances'],79);self.assertEqual(q['replayed_callbacks'],7904)
        for r in rows:
            self.assertEqual(r['final'],dict(faulted=1,pending=0,sequence=0))
            self.assertEqual((r['replayed_backend']['tag'],r['replayed_backend']['completed'],r['replayed_backend']['words']),(1,1,24))
        self.assertTrue(q['cannot_preempt_inflight_backend'])
        self.assertFalse(q['actual_router_fault_delivery_bound']);self.assertFalse(q['interrupt_or_thread_safe'])
        self.assertEqual(q['new_target_writes'],0)

    def test_cancel_during_real_archive_keeps_partial_prefix_and_never_starts_compiler(self):
        from helix_isac import runner,cli
        from helix_isac.storage import atomic_bytes,atomic_json,descriptor
        from helix_isac.transport import control_external_fault_validation as validation
        with tempfile.TemporaryDirectory()as directory:
            repo=Path(directory);project=repo/'HELIX_REALTIME_SISO_ISAC';root=project/'results/cancel'
            root.mkdir(parents=True)
            for name in ['a.py','b.py']:
                p=project/'src'/name;p.parent.mkdir(exist_ok=True);p.write_text(name)
            sources={str(p.relative_to(repo)):descriptor(p)['sha256']for p in sorted((project/'src').glob('*'))}
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='cancel-test'),dict(process_identity={'pid':1}))
            def copy_then_cancel(path,data):
                atomic_bytes(path,data);atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed archive cancellation'))
            with patch.object(validation,'PROJECT',project),patch.object(runner,'PROJECT',project),patch.object(runner,'REPO',repo), \
                 patch.object(validation,'admit',return_value=owner),patch.object(validation,'source_identity',return_value=sources), \
                 patch.object(runner,'atomic_bytes',side_effect=copy_then_cancel),patch.object(cli,'save_current'), \
                 patch.object(validation.subprocess,'Popen')as popen:
                validation.run(root,entry=project/'scripts/test-control-external-fault',started_ns=1)
            popen.assert_not_called()
            receipt=load(root/'EXTERNAL_FAULT_RECEIPT.json')
            self.assertEqual(receipt['status'],'STOPPED_BY_REQUEST');self.assertEqual(receipt['commands'],[])
            self.assertEqual(load(root/'runner/OUTCOME.json')['status'],'STOPPED_BY_REQUEST')
            self.assertEqual(load(root/'runner/PARTIAL_ARCHIVE.json')['archived_files'],1)
            self.assertIsNone(receipt['source_archive']);self.assertFalse((root/'SOURCE_ARCHIVE.json').exists())
