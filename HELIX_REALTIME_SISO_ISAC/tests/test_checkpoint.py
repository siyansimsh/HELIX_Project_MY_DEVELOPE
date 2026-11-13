from pathlib import Path
from contextlib import contextmanager
import tempfile
import threading
import unittest
from unittest.mock import patch
from helix_isac import checkpoint
from helix_isac.storage import load


class CheckpointTests(unittest.TestCase):
    @contextmanager
    def isolated_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'state').mkdir();(root/'docs').mkdir()
            (root/'docs/PROGRESS.md').write_text('preserved historical bytes\n')
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent), \
                 patch.object(checkpoint,'git',return_value='head'),patch.object(checkpoint,'source_identity',return_value={}):
                yield root

    def test_compact_status_and_delta_log_keep_full_receipt_history(self):
        with self.isolated_checkpoint() as root:
            history=(root/'docs/PROGRESS.md').read_bytes()
            tests=[dict(name=f'old-test-{i}',status='PASS',path=f'old/{i}.json') for i in range(1000)]
            summary=dict(accepted_gates=['Host boundary verified; RF remains UNKNOWN'],
                         blockers=[f'priority blocker {i}' for i in range(5)])
            first=checkpoint.save(status='ACTIVE',objective='current objective',completed=['historic detail']*300,
                tests=tests,unresolved=['unprioritized issue']*30,next_action='next safe action',summary=summary)
            compact=(root/'docs/CURRENT_STATUS.md').read_text()
            self.assertLess(len(compact.encode()),4096)
            self.assertIn('priority blocker 4',compact)
            self.assertNotIn('old-test-',compact);self.assertNotIn('historic detail',compact)
            self.assertEqual(len(load(root/'state/CHECKPOINT.json')['tests']),1000)
            prefix=(root/'docs/PROGRESS.md').read_bytes()
            self.assertTrue(prefix.startswith(history))
            checkpoint.save()
            unchanged=(root/'docs/PROGRESS.md').read_bytes()
            self.assertTrue(unchanged.startswith(prefix))
            self.assertNotIn(b'old-test-',unchanged[len(prefix):])
            changed=[dict(t) for t in tests];changed[333]['status']='FAIL'
            state=checkpoint.save(tests=changed)
            delta=(root/'docs/PROGRESS.md').read_bytes()[len(unchanged):].decode()
            self.assertIn('old-test-333=FAIL',delta);self.assertNotIn('old-test-332',delta)
            self.assertEqual(state['status_summary'],first['status_summary'])

    def test_compact_document_tamper_recovery_and_corrupt_archive_rejection(self):
        with self.isolated_checkpoint() as root:
            state=checkpoint.save(status='ACTIVE',objective='known version',completed=[],tests=[],unresolved=[],next_action='safe')
            current=root/'docs/CURRENT_STATUS.md';expected=current.read_bytes();current.write_text('stale')
            self.assertIn('working_document:current_status',checkpoint.resume_check()['mismatches'])
            self.assertEqual(checkpoint.restore_documents()['status'],'CONSISTENT')
            self.assertEqual(current.read_bytes(),expected)
            Path(state['documents']['current_status']['path']).write_text('corrupt generation')
            before={p:p.read_bytes() for p in (root/'docs').glob('*.md')}
            with self.assertRaises(ValueError):checkpoint.restore_documents()
            self.assertEqual({p:p.read_bytes() for p in before},before)

    def test_legacy_two_document_checkpoint_migrates_without_losing_history(self):
        from helix_isac.storage import atomic_json
        with self.isolated_checkpoint() as root:
            state=checkpoint.save(status='ACTIVE',objective='legacy',completed=[],tests=[],unresolved=[],next_action='safe')
            state['documents'].pop('current_status')
            atomic_json(root/'state/CHECKPOINT.json',state)
            self.assertIn('unbound_current_status_document',checkpoint.resume_check()['mismatches'])
            (root/'docs/CURRENT_STATUS.md').unlink()
            self.assertEqual(checkpoint.resume_check()['status'],'CONSISTENT')
            history=(root/'docs/PROGRESS.md').read_bytes()
            migrated=checkpoint.save()
            self.assertIn('current_status',migrated['documents'])
            self.assertTrue((root/'docs/PROGRESS.md').read_bytes().startswith(history))
            self.assertEqual(checkpoint.resume_check()['status'],'CONSISTENT')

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
                        tests=[dict(name='manual receipt',status='HOST_ONLY',path='fixture.json')],unresolved=['keep this'],next_action='manual next',
                        summary=dict(accepted_gates=['manual gate'],blockers=['manual blocker']))
                    allow.set();worker.join(5)
                self.assertFalse(worker.is_alive());self.assertEqual(errors,[])
                current=load(root/'state/CHECKPOINT.json')
                for key in ['status','current_objective','completed','tests','unresolved','next_safe_action','status_summary']:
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
                self.assertIn('first',(root/'docs/CURRENT_STATUS.md').read_text())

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
