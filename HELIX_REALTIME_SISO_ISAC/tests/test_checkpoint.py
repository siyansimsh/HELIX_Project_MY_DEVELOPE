from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from helix_isac import checkpoint
from helix_isac.storage import load


class CheckpointTests(unittest.TestCase):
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
