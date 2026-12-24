"""Unit tests for demo_prep_006/demo.py and scripts/demo-day-joint --deferred-sync (no RF, no board, no session).

Run: /home/lab609/.venv/bin/python3 -B results/demo_prep_006/test_deferred.py
Ported from demo_prep_004/test_deferred.py (keep rules, SessionEndSync, finish, syncfs before SHA256SUMS, P12),
plus: the unchanged files, the joint V3 command, the write-mode text in SUMMARY and the MATLAB pre-power-on check."""
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
R = SUB / 'results'
_spec = importlib.util.spec_from_file_location('demo_prep_006_demo', HERE / 'demo.py')
d6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d6)
import lease  # noqa: E402  (demo_prep_003, on sys.path through d6 -> demo_prep_005/base.py)
from helix_isac import storage  # noqa: E402

_loader = importlib.machinery.SourceFileLoader('demo_day_joint', str(SUB / 'scripts/demo-day-joint'))
_jspec = importlib.util.spec_from_loader('demo_day_joint', _loader)
ddj = importlib.util.module_from_spec(_jspec)
_loader.exec_module(ddj)
dd = ddj.dd

# Files this change must not modify (compared with git HEAD) and the natives (compared with their hashes).
UNCHANGED = ['scripts/demo-day', 'scripts/demo-day-deferred', 'scripts/p3-session', 'results/demo_prep_003',
             'results/demo_prep_004', 'results/demo_prep_005', 'results/ota_demo_001/native_a2',
             'runbooks/p3_p0/boot_gate.py']
NATIVES = {R / 'demo_prep_005/native_joint2/p3_continuous_session':
           'aaa79f1e4bafc23b39b932923ded63a9e42a085e7f39aaeb2bdd49bce062bb36',
           R / 'ota_demo_001/native_a2/p3_continuous_session':
           '0d2d949920e7fffee6625c68457ac983e61b55d6137e73404d2342f765640944'}


class Unchanged(unittest.TestCase):
    def test_git_unchanged(self):
        out = subprocess.run(['git', 'status', '--porcelain', '--', *UNCHANGED], cwd=SUB, capture_output=True,
                             text=True, check=True).stdout
        tracked = [line for line in out.splitlines() if not line.startswith('??')]
        self.assertEqual(tracked, [])

    def test_natives(self):
        for path, want in NATIVES.items():
            self.assertEqual(storage.descriptor(path)['sha256'], want, path)

    def test_pins_and_mechanism_source(self):
        for path, want in d6.PINNED.items():
            self.assertEqual(storage.descriptor(path)['sha256'], want, path)
        self.assertEqual(d6.SessionEndSync.__module__, 'demo_prep_004_mechanism')
        self.assertEqual(Path(d6.SessionEndSync.wrap.__code__.co_filename), d6.MECHANISM)
        self.assertEqual(Path(lease.__file__).resolve(), R / 'demo_prep_003/lease.py')
        self.assertEqual(Path(d6.v5.__file__).resolve(), R / 'demo_prep_005/demo.py')

    def test_parser_is_005_plus_flag(self):
        base = {x.dest for x in d6.v5.parser()._actions}
        new = {x.dest for x in d6.parser()._actions}
        self.assertEqual(new - base, {'deferred_sync'})


class KeepRules(unittest.TestCase):
    def test_names(self):
        keep = ['/s/LEASE.json', '/s/.LEASE.json.ab12_x', '/s/STOP_REQUEST.json', '/s/END.json', '/s/encoder/.END.json.q',
                '/s/authorizations', '/s/authorizations/.initial.json.x', '/s/authorizations/renew_1.json',
                '/s/authorizations/.declined_2.json.k', '/s/accepted_3.json', '/s/RF_AUTH.json', '/s/RF_AUTH.json.consumed',
                '/s/AUTHORIZATION_CLAIM.json']
        skip = ['/s/events/0001.json', '/s/LATEST.json', '/s', '/s/encoder', '/s/maps/x/original_dB.npy',
                '/s/p3_run/Burst_000001/iq.bin', '/s/RF_RESERVATIONS.tsv', '/s/TDM_RECEIPT.json', '/s/.TDM_RECEIPT.json.x',
                '/s/LEASE.jsonx', '/s/renew_x.json', '/s/JOINT_SUMMARY.json', '/s/decode_proof/0001.zip']
        for p in keep:
            self.assertTrue(d6.keep_path(p), p)
        for p in skip:
            self.assertFalse(d6.keep_path(p), p)


def fsync_path(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class SessionEndSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='deferred6_')
        self.root = Path(self.tmp.name).resolve()
        self.sync = d6.SessionEndSync()
        self.real = os.fsync
        self.sync.install()

    def tearDown(self):
        self.sync.restore()
        self.assertIs(os.fsync, self.real)
        self.tmp.cleanup()

    def kept(self):
        return [(Path(k['path']).relative_to(self.root).as_posix() if k['path'] != str(self.root) else '.', k['rule'])
                for k in self.sync.kept]

    def test_renewal_files_kept_events_skipped(self):
        storage.atomic_json(self.root / 'events/0001.json', dict(n=1))
        storage.atomic_json(self.root / 'authorizations/renew_1.json', dict(n=1))
        storage.atomic_json(self.root / 'LEASE.json', dict(state='ACTIVE'))
        self.assertEqual([r for _, r in self.kept()], ['KEEP', 'KEEP', 'KEEP', 'PARENT_DIR'])
        self.assertEqual(self.sync.skipped, 2)

    def test_stop_request_from_lease(self):
        # CONSECUTIVE_CRC_FAILURES, empty bursts and DISK_LIMIT stop through lease.request_stop: kept.
        lease.request_stop(self.root, 'CONSECUTIVE_CRC_FAILURES')
        self.assertEqual(self.kept(), [('STOP_REQUEST.json', 'KEEP')])
        self.assertEqual(json.loads((self.root / 'STOP_REQUEST.json').read_text())['reason'], 'CONSECUTIVE_CRC_FAILURES')

    def test_any_call_from_lease_py_is_kept(self):
        (self.root / 'plain.bin').write_bytes(b'x')
        code = compile('fsync_path(p)', str(R / 'demo_prep_003/lease.py'), 'exec')
        exec(code, dict(fsync_path=fsync_path, p=self.root / 'plain.bin'))
        self.assertEqual(self.kept(), [('plain.bin', 'KEEP')])

    def test_unreadable_descriptor_stays_strict(self):
        with self.assertRaises(OSError):
            os.fsync(987654)
        self.assertIsNone(self.sync.kept[-1]['path'])


class Finish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='deferred6_finish_')
        self.root = Path(self.tmp.name).resolve()
        storage.atomic_json(self.root / 'TDM_RECEIPT.json', dict(status='STOPPED', end_reason='CONSECUTIVE_CRC_FAILURES'))

    def tearDown(self):
        self.tmp.cleanup()

    def test_pass_records_entry_base_mechanism(self):
        result = d6.finish(self.root, dict(status='STOPPED', end_reason='CONSECUTIVE_CRC_FAILURES'), d6.SessionEndSync(),
                           lambda root: (0, 0), schedule='joint')
        record = json.loads((self.root / 'DURABILITY.json').read_text())
        self.assertEqual((record['mode'], record['syncfs']['status'], record['schedule']), ('SESSION_END', 'PASS', 'joint'))
        self.assertEqual(Path(record['entry']['path']), HERE / 'demo.py')
        self.assertEqual(Path(record['base']['path']), R / 'demo_prep_005/demo.py')
        self.assertEqual(Path(record['mechanism']['path']), R / 'demo_prep_004/demo.py')
        self.assertEqual(result['status'], 'STOPPED')  # a CRC stop stays a STOP, not a FAULT
        self.assertEqual(json.loads((self.root / 'TDM_RECEIPT.json').read_text())['status'], 'STOPPED')

    def test_real_syncfs(self):
        self.assertEqual(d6.syncfs(self.root), (0, 0))

    def test_failed_syncfs_is_fault(self):
        result = d6.finish(self.root, dict(status='STOPPED', end_reason='SECONDS_LIMIT'), d6.SessionEndSync(),
                           lambda root: (-1, 5), schedule='tdm')
        receipt = json.loads((self.root / 'TDM_RECEIPT.json').read_text())
        self.assertEqual((result['status'], receipt['status'], receipt['end_reason']),
                         ('FAULT', 'FAULT', 'SESSION_END_SYNC_FAILED'))


class DemoDayJointDeferred(unittest.TestCase):
    def day(self, deferred, boot, sync_call=None):
        self.syncfs_paths = []
        call = sync_call or (lambda path: (self.syncfs_paths.append(Path(path)), (0, 0))[1])
        cls = ddj.make_day(['joint'], 'weak-atten', deferred=deferred, sync_call=call)
        day = object.__new__(cls)
        day.boot, day.errors, day.manual = boot, [], []
        day.gate_profile, day.sequence, day.runs, day.attempted_v3 = 'weak-atten', False, [], True
        day.schedule, day.ota, day.run_number = 'joint', True, 1
        day.root = boot / 'R'
        day.root.mkdir()
        return day

    def run_summary(self, deferred, durability=True):
        events = []
        with tempfile.TemporaryDirectory(prefix='deferred6_day_') as tmp:
            boot = Path(tmp).resolve()
            day = self.day(deferred, boot)
            if durability and deferred:
                storage.atomic_json(day.root / 'DURABILITY.json',
                                    dict(syncfs=dict(status='PASS', seconds=.25), kept_calls=12, skipped_calls=3456))

            def parent_summary(d, reason):
                events.append(('sha256sums_written', reason, list(self.syncfs_paths)))
                (d.boot / 'SUMMARY.md').write_text(reason)
                (d.boot / 'SHA256SUMS.txt').write_text(f'{storage.descriptor(d.boot / "SUMMARY.md")["sha256"]}  SUMMARY.md\n')
            synced, real = [], os.fsync

            def recording_fsync(fd):
                synced.append(os.readlink(f'/proc/self/fd/{fd}'))
                return real(fd)
            with mock.patch.object(dd.Day, 'summary', parent_summary), mock.patch.object(os, 'fsync', recording_fsync):
                day.summary('COMPLETE')
            sums = (boot / 'SHA256SUMS.txt').read_text()
            check = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot).returncode
            return events, synced, str(boot), day, sums, check

    def test_syncfs_before_sha256sums_then_p12(self):
        events, synced, boot, day, sums, check = self.run_summary(True)
        self.assertEqual(events[0][2], [Path(boot)])  # syncfs happened before demo-day computed SHA256SUMS
        self.assertIn('寫入 延後（SESSION_END，syncfs PASS 0.250 s，保留 fsync 12 次、略過 3456 次）', events[0][1])
        self.assertIn('R/DURABILITY.json', sums)
        self.assertEqual(check, 0)
        self.assertEqual(synced[-2:], [boot + '/SHA256SUMS.txt', boot])
        self.assertEqual(day.errors, [])

    def test_strict_mode_label_no_syncfs(self):
        events, synced, _, day, sums, check = self.run_summary(False)
        self.assertEqual(self.syncfs_paths, [])
        self.assertIn('寫入 嚴格（每次 fsync）', events[0][1])
        self.assertNotIn('DURABILITY', sums)
        self.assertEqual((synced, check, day.errors), ([], 0, []))

    def test_failed_syncfs_is_reported(self):
        with tempfile.TemporaryDirectory(prefix='deferred6_day_') as tmp:
            day = self.day(True, Path(tmp).resolve(), sync_call=lambda path: (-1, 5))
            with mock.patch.object(dd.Day, 'summary', lambda d, r: None):
                day.summary('COMPLETE')
            self.assertTrue(day.errors and day.errors[0].startswith('session-end syncfs'))

    def test_v3_command(self):
        seen = []
        with mock.patch.object(dd.Day, 'stage', lambda day, cmd: seen.append(cmd)):
            with tempfile.TemporaryDirectory() as tmp:
                day = self.day(True, Path(tmp))
                day.stage(['py', '-B', ddj.DEMO_DEFERRED, 'root'])
                with self.assertRaises(ValueError):
                    day.stage(['py', '-B', ddj.DEMO_JOINT, 'root'])
                strict = self.day(False, Path(tmp) / 'x' if (Path(tmp) / 'x').mkdir() is None else None)
                strict.stage(['py', '-B', ddj.DEMO_JOINT, 'root'])
                with self.assertRaises(ValueError):
                    strict.stage(['py', '-B', ddj.DEMO_DEFERRED, 'root'])
        self.assertEqual(seen[0], ['py', '-B', ddj.DEMO_DEFERRED, 'root', '--schedule', 'joint', '--deferred-sync'])
        self.assertEqual(seen[1], ['py', '-B', ddj.DEMO_JOINT, 'root', '--schedule', 'joint'])

    def test_matlab_precheck_failure_stops_before_demo_day(self):
        record = ddj.matlab_precheck('/nonexistent/matlab', timeout=5)
        self.assertFalse(record['passed'])
        called = []
        with mock.patch.object(dd, 'main', lambda: called.append(1) or 0):
            rc = ddj.main(['--sequence', 'joint,tdm', '--mode', 'ota-offline', '--image', 'P3PDUA_A2',
                           '--deferred-sync', '--shim-matlab-bin', '/nonexistent/matlab'])
        self.assertEqual((rc, called), (3, []))
        with mock.patch.object(dd, 'main', lambda: 0):
            self.assertEqual(ddj.main(['--schedule', 'joint', '--mode', 'ota', '--image', 'P3PDUA_A2',
                                       '--shim-matlab-bin', '/bin/true']), 2)

    def test_main_wiring(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv
        captured = {}

        def fake_main():
            captured.update(demo=dd.DEMO, day=dd.Day, argv=list(sys.argv), budget=dd.disk_budget(300, 300, 1, 1000))
            return 0
        try:
            with mock.patch.object(dd, 'main', fake_main), \
                    mock.patch.object(ddj, 'matlab_precheck', lambda *a: dict(passed=True, seconds=0.1)):
                self.assertEqual(ddj.main(['--sequence', 'joint,tdm', '--mode', 'ota', '--image', 'P3PDUA_A2',
                                           '--gate-profile', 'weak-atten', '--deferred-sync']), 0)
                self.assertEqual(captured['demo'], ddj.DEMO_DEFERRED)
                self.assertTrue(captured['day'].deferred_sync)
                self.assertNotIn('--deferred-sync', captured['argv'])
                self.assertEqual(captured['budget'], 2 * ddj.joint_disk_budget(300, 300, 1, 1000))
                self.assertEqual(ddj.main(['--schedule', 'tdm', '--mode', 'ota', '--image', 'P3PDUA_A2']), 0)
                self.assertEqual(captured['demo'], ddj.DEMO_JOINT)
                self.assertFalse(captured['day'].deferred_sync)
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv = saved


if __name__ == '__main__':
    unittest.main(verbosity=2)
