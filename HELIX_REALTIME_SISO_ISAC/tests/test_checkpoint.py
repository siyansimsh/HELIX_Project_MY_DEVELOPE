from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from helix_isac import checkpoint
from helix_isac.storage import load


class CheckpointTests(unittest.TestCase):
    def test_actual_live_worker_refresh_retained_the_restored_metadata(self):
        from helix_isac.storage import PROJECT,checked
        q=load(PROJECT/'results/runner_lifecycle_validation_001/METADATA_RECOVERY_RUNTIME_QA.json');self.assertEqual(q['status'],'PASS')
        during=load(checked(q['during']));before=load(checked(during['checkpoint']));after=load(checked(q['after']))
        self.assertEqual(during['live_identity_observed'],during['live_worker']['process_identity'])
        self.assertEqual((len(before['tests']),len(after['tests'])),(256,256))
        self.assertNotEqual(before['generation'],after['generation'])
        for field in q['preserved_fields']:self.assertEqual(before[field],after[field],field)

    def test_queued_automatic_refresh_keeps_metadata_committed_by_a_newer_writer(self):
        from helix_isac import cli
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'state').mkdir();(root/'docs').mkdir();(root/'docs/PROGRESS.md').write_text('initial\n')
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent),patch.object(checkpoint,'git',return_value='head'), \
                 patch.object(checkpoint,'source_identity',return_value={}),patch.object(cli,'PROJECT',root),patch.object(cli,'tracked_processes',return_value=[]):
                checkpoint.save(status='ACTIVE',objective='old',completed=['old'],tests=[],unresolved=[],next_action='old')
                waiting=threading.Event();allow=threading.Event();errors=[];original=checkpoint.fcntl.flock
                def scheduled_lock(fd,operation):
                    if threading.current_thread().name=='automatic-refresh':
                        waiting.set()
                        if not allow.wait(5):raise TimeoutError('manual writer did not complete')
                    return original(fd,operation)
                def refresh():
                    try:cli.save_current()
                    except BaseException as error:errors.append(error)
                with patch.object(checkpoint.fcntl,'flock',side_effect=scheduled_lock):
                    worker=threading.Thread(target=refresh,name='automatic-refresh');worker.start()
                    self.assertTrue(waiting.wait(5))
                    manual=checkpoint.save(status='PAUSED',objective='new objective',completed=['manual complete'],
                        tests=[dict(name='manual receipt',status='HOST_ONLY',path='fixture.json')],unresolved=['keep this'],next_action='manual next')
                    allow.set();worker.join(5)
                self.assertFalse(worker.is_alive());self.assertEqual(errors,[])
                current=load(root/'state/CHECKPOINT.json')
                for key in ['status','current_objective','completed','tests','unresolved','next_safe_action']:
                    self.assertEqual(current[key],manual[key],key)
                self.assertNotEqual(current['generation'],manual['generation']);self.assertEqual(checkpoint.resume_check()['status'],'CONSISTENT')

    def test_explicit_empty_metadata_is_distinct_from_preserve_latest(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'state').mkdir();(root/'docs').mkdir();(root/'docs/PROGRESS.md').write_text('initial\n')
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent),patch.object(checkpoint,'git',return_value='head'),patch.object(checkpoint,'source_identity',return_value={}):
                checkpoint.save(status='PAUSED',objective='unit',completed=['old'],tests=[],unresolved=['old'],next_action='safe')
                current=checkpoint.save(completed=[],unresolved=[])
                self.assertEqual(current['status'],'PAUSED');self.assertEqual(current['completed'],[]);self.assertEqual(current['unresolved'],[])

    def test_actual_lost_index_generations_and_receipts_remain_available(self):
        from helix_isac.storage import PROJECT,checked
        incident=load(PROJECT/'results/runner_lifecycle_validation_001/LOST_CHECKPOINT_METADATA_001.json')
        before=load(checked(incident['earlier_committed_generation']));after=load(checked(incident['later_stale_snapshot']))
        self.assertEqual((len(before['tests']),len(after['tests'])),(255,252));self.assertEqual(len(incident['lost_index_paths']),3)
        for name in incident['lost_index_paths']:self.assertTrue(Path(name).is_file())

    def test_interruption_between_documents_and_commit_pointer_is_recoverable(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'state').mkdir();(root/'docs').mkdir()
            (root/'docs/PROGRESS.md').write_text('initial\n')
            def git(*args):
                return 'HEAD_SHA' if args[0]=='rev-parse' else ('branch' if args[0]=='branch' else '')
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent),patch.object(checkpoint,'git',git), \
                 patch.object(checkpoint,'source_identity',return_value={}):
                kwargs=dict(status='ACTIVE',objective='first',completed=[],tests=[],unresolved=[],next_action='safe')
                first=checkpoint.save(**kwargs)
                original=checkpoint.atomic_json
                def interrupted(path,value):
                    if path==root/'state/CHECKPOINT.json':
                        raise OSError('simulated interruption before pointer commit')
                    return original(path,value)
                with patch.object(checkpoint,'atomic_json',interrupted):
                    with self.assertRaises(OSError):
                        checkpoint.save(**dict(kwargs,objective='second'))
                self.assertEqual(load(root/'state/CHECKPOINT.json')['generation'],first['generation'])
                self.assertEqual(checkpoint.resume_check()['status'],'REVIEW_REQUIRED')
                result=checkpoint.restore_documents()
                self.assertEqual(result['status'],'CONSISTENT')
                self.assertIn('first',(root/'docs/HANDOFF_CURRENT.md').read_text())

    def test_corrupt_generation_is_not_used_to_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'state').mkdir();(root/'docs').mkdir()
            (root/'docs/PROGRESS.md').write_text('initial\n')
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent),patch.object(checkpoint,'git',return_value='head'), \
                 patch.object(checkpoint,'source_identity',return_value={}):
                state=checkpoint.save(status='ACTIVE',objective='unit',completed=[],tests=[],unresolved=[],next_action='safe')
                Path(state['documents']['handoff']['path']).write_text('corrupt')
                before=(root/'docs/HANDOFF_CURRENT.md').read_bytes()
                with self.assertRaises(ValueError):
                    checkpoint.restore_documents()
                self.assertEqual((root/'docs/HANDOFF_CURRENT.md').read_bytes(),before)
