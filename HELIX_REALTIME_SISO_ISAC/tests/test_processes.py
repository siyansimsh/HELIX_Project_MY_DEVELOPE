from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac import processes
from helix_isac.storage import PROJECT,load,atomic_json


class ProcessTests(unittest.TestCase):
    def record(self,root):
        return dict(pid=123,root=str(root),kind='NATIVE_LOOPBACK',
            process_identity=dict(pid=123,start_ticks=456,boot_id='boot',pid_namespace='ORIGIN_NS'))

    def test_foreign_namespace_cannot_prove_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            record=self.record(Path(directory))
            with patch.object(processes,'namespace_id',return_value='RESTRICTED_NS'), \
                 patch.object(processes,'process_identity',return_value=None):
                self.assertEqual(processes.observed_state(record),'UNKNOWN_FOREIGN_PID_NAMESPACE')

    def test_origin_namespace_missing_process_is_terminal(self):
        with tempfile.TemporaryDirectory() as directory:
            record=self.record(Path(directory))
            with patch.object(processes,'namespace_id',return_value='ORIGIN_NS'), \
                 patch.object(processes,'process_identity',return_value=None):
                self.assertTrue(processes.observed_state(record).startswith('STOPPED'))

    def test_same_process_is_running(self):
        with tempfile.TemporaryDirectory() as directory:
            record=self.record(Path(directory))
            with patch.object(processes,'namespace_id',return_value='ORIGIN_NS'), \
                 patch.object(processes,'process_identity',return_value=record['process_identity']):
                self.assertEqual(processes.observed_state(record),'RUNNING')

    def test_legacy_pid_without_namespace_requires_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            record=self.record(Path(directory));record['process_identity'].pop('pid_namespace')
            self.assertEqual(processes.observed_state(record),'UNKNOWN_LEGACY_NAMESPACE')

    def test_pinned_wait_witness_works_from_different_namespace(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);record=self.record(root);registry=root/'registry.json'
            processes.publish_terminal(record,registry,returncode=0)
            row=load(registry)
            with patch.object(processes,'namespace_id',return_value='RESTRICTED_NS'):
                self.assertEqual(processes.observed_state(row),'STOPPED_WITNESSED')

    def test_corrupt_terminal_witness_does_not_prove_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);record=self.record(root);registry=root/'registry.json'
            row=processes.publish_terminal(record,registry,returncode=0)
            (root/'PROCESS_TERMINAL.json').write_text('{}')
            self.assertEqual(processes.observed_state(row),'UNKNOWN_TERMINAL_IDENTITY')

    def test_stop_wait_sees_new_witness_from_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);record=self.record(root);registry=root/'registry.json'
            atomic_json(registry,record)
            stale=dict(record,registry_path=str(registry))
            processes.publish_terminal(record,registry,returncode=0)
            with patch.object(processes,'namespace_id',return_value='OTHER_NS'):
                self.assertEqual(processes.observed_state(stale),'STOPPED_WITNESSED')

    def test_short_children_need_a_pinned_original_parent_wait_not_missing_pid(self):
        correction=load(PROJECT/'results/legacy_cold_start_validation_001/PARENT_WAIT_CORRECTION_001.json')
        self.assertEqual(len(correction['rows']),2)
        for item in correction['rows']:
            row=load(Path(item['registry']))
            self.assertIsNone(row['process_identity'])
            self.assertEqual(processes.observed_state(row),'STOPPED_MATCHED_PARENT_WAIT_NO_START_IDENTITY')
            row.pop('parent_wait_audit')
            self.assertEqual(processes.observed_state(row),'UNKNOWN_IDENTITY')

    def test_parent_wait_audit_cannot_be_applied_to_another_child_or_terminal(self):
        correction=load(PROJECT/'results/legacy_cold_start_validation_001/PARENT_WAIT_CORRECTION_001.json')
        row=load(Path(correction['rows'][0]['registry']))
        self.assertEqual(processes.observed_state(dict(row,pid=row['pid']+1)),'UNKNOWN_PARENT_WAIT_AUDIT')
        self.assertEqual(processes.observed_state(dict(row,terminal={})), 'UNKNOWN_PARENT_WAIT_AUDIT')

    def test_old_runner_cleanup_is_revalidated_without_upgrading_failed_execution(self):
        root=PROJECT/'results/dma_rx_owner_001'
        receipt=load(root/'RUNNER_RECEIPT.json')
        self.assertEqual(receipt['status'],'INTERRUPTED_OR_UNKNOWN')
        self.assertEqual(receipt['worker_returncode'],1)
        row=load(root/'runner/PROCESS.json');row['terminal']=receipt['terminal']
        self.assertEqual(processes.observed_state(row),'STOPPED_WITNESSED')
        self.assertEqual(load(root/'RECEIPT.json')['status'],'FAILED')
