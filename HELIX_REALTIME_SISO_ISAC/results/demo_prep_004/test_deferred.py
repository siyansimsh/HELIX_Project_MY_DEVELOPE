"""Unit tests for demo_prep_004/demo.py and scripts/demo-day-deferred (no RF, no board, no session).

Run: /home/lab609/.venv/bin/python3 -B results/demo_prep_004/test_deferred.py
1. LockedDependencies: the old names, signatures, source anchors and file hashes the new entries rely on.
2. KeepRules / SessionEndSync: which fsync calls stay real, with the kept-call record (KEEP_SYNC style).
3. Finish: session-end syncfs, DURABILITY.json, FAULT on a failed syncfs.
4. DemoDayDeferred: disk budget, V3 command, syncfs before SHA256SUMS, P12 fsync after it."""
import hashlib
import importlib.machinery
import importlib.util
import inspect
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
R = SUB / 'results'
_spec = importlib.util.spec_from_file_location('demo_prep_004_demo', HERE / 'demo.py')
d4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d4)
v3 = d4.v3
import lease  # noqa: E402  (demo_prep_003, on sys.path through d4)
from helix_isac import storage  # noqa: E402

_loader = importlib.machinery.SourceFileLoader('demo_day_deferred', str(SUB / 'scripts/demo-day-deferred'))
_dspec = importlib.util.spec_from_loader('demo_day_deferred', _loader)
ddd = importlib.util.module_from_spec(_dspec)
_loader.exec_module(ddd)
dd = ddd.dd

# The 12/23 demo files. A change to any of them must be reviewed against the new entries first.
PINNED = {
    SUB / 'scripts/demo-day': '2871c3da0440bbbdf5f0349e9ced955215116f5b883cba4fde7aa1311ca19af1',
    R / 'demo_prep_003/demo.py': '8323b8b934d0841bcbf0ec00508f8fa4564a74f33f0a47561f73bb92d94f4122',
    R / 'demo_prep_003/lease.py': 'b71c266ac65a5a63c712285089a6478e2fb2c7a5f5a51d8103c69949c9499f6d',
    R / 'demo_prep_002b/telemetry.py': 'c0091b75b4a017f630b1ad8afec1f70a3c80ceda09ffdabab221232879cbde42',
    SUB / 'src/helix_isac/storage.py': '80dfd3d5e4f6d837ab38696225da27b7acaadb8681b4fc4f2dd98e5cb87dea77',
    R / 'ota_demo_001/native_a2/p3_continuous_session': '0d2d949920e7fffee6625c68457ac983e61b55d6137e73404d2342f765640944',
}


def params(fn):
    return list(inspect.signature(fn).parameters)


class LockedDependencies(unittest.TestCase):
    def test_file_hashes(self):
        for path, digest in PINNED.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, path)

    def test_demo_prep_003(self):
        self.assertEqual(params(v3.run), ['a'])
        self.assertEqual(params(v3.parser), [])
        dests = {a.dest for a in v3.parser()._actions}
        self.assertTrue({'output', 'seconds', 'extend', 'ota', 'ota_demo', 'producer_jpeg', 'keep', 'disk_mib'} <= dests)
        self.assertNotIn('deferred_sync', dests)
        self.assertEqual(Path(v3.__file__).resolve(), R / 'demo_prep_003/demo.py')
        src = inspect.getsource(v3.run)
        # Telemetry is created inside run(), after main() installs the wrapper.
        self.assertIn("timing=stack.enter_context(v23.Telemetry(root))", src)
        self.assertIn("atomic_json(root/'TDM_RECEIPT.json',result)", src)

    def test_lease_and_stop(self):
        self.assertTrue(lease.__file__.endswith(d4.LEASE_SOURCE))
        self.assertEqual(params(lease.request_stop), ['root', 'reason'])
        self.assertEqual(params(lease.Lease.publish), ['self'])
        src = inspect.getsource(lease)
        for anchor in ("path=root/'STOP_REQUEST.json'", "atomic_json(self.root/'LEASE.json'",
                       "self.folder/f'declined_{self.number+1}.json'", "self.folder/f'renew_{self.number+1}.json'",
                       "self.folder/f'accepted_{self.number+1}.json'"):
            self.assertIn(anchor, src)
        self.assertIs(v3.request_stop, lease.request_stop)

    def test_telemetry_captures_fsync_at_init(self):
        cls = v3.v23.Telemetry
        init = next(c.__init__ for c in cls.__mro__ if '__init__' in c.__dict__ and 'self.fsync=os.fsync' in inspect.getsource(c.__init__))
        self.assertIsNotNone(init)
        self.assertIn('os.fsync=self.measured_sync', inspect.getsource(cls.__enter__))

    def test_atomic_temporary_name(self):
        self.assertIn("tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)", inspect.getsource(storage.atomic_bytes))

    def test_rf_limits_unchanged(self):
        self.assertEqual(v3.v23.limits(300, 300, 64, 66 * 300, 300),
                         dict(sensing_bursts=300, communication_tbs=300, sensing_copies=64, communication_copies=2,
                              total_grids=19800, seconds=300))

    def test_demo_day(self):
        self.assertEqual(dd.DEMO, dd.RESULTS / 'demo_prep_003/demo.py')
        self.assertEqual(params(dd.disk_budget), ['seconds', 'extend', 'renewals', 'keep'])
        self.assertEqual((dd.RATE_MIB_S, dd.GROUP_MIB, dd.COMM_FRAMES_S, dd.MARGIN, dd.DEMO_DISK_MIB), (5.0, 1.8, 0.4, 1.25, 2048))
        self.assertEqual(params(dd.Day.stage), ['self', 'cmd'])
        self.assertEqual(params(dd.Day.summary), ['self', 'reason'])
        self.assertEqual(params(dd.Day.__init__), ['self', 'args', 'stack'])
        self.assertEqual(params(dd.main), [])
        self.assertIn("cmd=[PY,'-B',DEMO,self.root,", inspect.getsource(dd.Day.v3))
        self.assertIn('self.stage(cmd)', inspect.getsource(dd.Day.v3))
        self.assertIn("sums=self.boot/'SHA256SUMS.txt'", inspect.getsource(dd.Day.summary))
        main = inspect.getsource(dd.main)
        self.assertIn('a.disk_mib=disk_budget(a.seconds,a.extend,a.renewals,a.keep)', main)
        self.assertIn('day=Day(a,stack)', main)
        run = inspect.getsource(dd.Day.run)
        self.assertLess(run.index('self.cleanup()'), run.index('self.summary(reason)'))


class KeepRules(unittest.TestCase):
    def test_names(self):
        keep = ['/s/LEASE.json', '/s/.LEASE.json.ab12_x', '/s/STOP_REQUEST.json', '/s/END.json', '/s/encoder/.END.json.q',
                '/s/authorizations', '/s/authorizations/.initial.json.x', '/s/authorizations/renew_1.json',
                '/s/authorizations/.declined_2.json.k', '/s/accepted_3.json', '/s/RF_AUTH.json', '/s/RF_AUTH.json.consumed',
                '/s/AUTHORIZATION_CLAIM.json']
        skip = ['/s/events/0001.json', '/s/LATEST.json', '/s', '/s/encoder', '/s/maps/x/original_dB.npy',
                '/s/p3_run/Burst_000001/iq.bin', '/s/RF_RESERVATIONS.tsv', '/s/TDM_RECEIPT.json', '/s/.TDM_RECEIPT.json.x',
                '/s/LEASE.jsonx', '/s/renew_x.json']
        for p in keep:
            self.assertTrue(d4.keep_path(p), p)
        for p in skip:
            self.assertFalse(d4.keep_path(p), p)


def fsync_path(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class SessionEndSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='deferred_')
        self.root = Path(self.tmp.name).resolve()
        self.sync = d4.SessionEndSync()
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
        storage.atomic_json(self.root / 'events/0001.json', dict(n=1))   # file + dir: skipped
        storage.atomic_json(self.root / 'authorizations/renew_1.json', dict(n=1))
        storage.atomic_json(self.root / 'authorizations/declined_2.json', dict(n=2))
        storage.atomic_json(self.root / 'LEASE.json', dict(state='ACTIVE'))
        names = self.kept()
        self.assertEqual([r for _, r in names], ['KEEP', 'KEEP', 'KEEP', 'KEEP', 'KEEP', 'PARENT_DIR'])
        self.assertTrue(names[0][0].startswith('authorizations/.renew_1.json.'))
        self.assertEqual(names[1][0], 'authorizations')
        self.assertTrue(names[2][0].startswith('authorizations/.declined_2.json.'))
        self.assertEqual(names[3][0], 'authorizations')
        self.assertTrue(names[4][0].startswith('.LEASE.json.'))
        self.assertEqual(names[5][0], '.')
        self.assertEqual(self.sync.skipped, 2)

    def test_stop_request_from_lease(self):
        lease.request_stop(self.root, 'UNIT_TEST')
        self.assertEqual(self.kept(), [('STOP_REQUEST.json', 'KEEP')])
        self.assertEqual(json.loads((self.root / 'STOP_REQUEST.json').read_text())['reason'], 'UNIT_TEST')

    def test_any_call_from_lease_py_is_kept(self):
        (self.root / 'plain.bin').write_bytes(b'x')
        code = compile('fsync_path(p)', str(R / 'demo_prep_003/lease.py'), 'exec')
        exec(code, dict(fsync_path=fsync_path, p=self.root / 'plain.bin'))
        self.assertEqual(self.kept(), [('plain.bin', 'KEEP')])

    def test_parent_rule_only_for_next_call_after_a_file(self):
        (self.root / 'authorizations').mkdir()
        fsync_path(self.root / 'authorizations')      # kept directory: does not arm the rule
        fsync_path(self.root)                          # skipped
        (self.root / 'STOP_REQUEST.json').write_text('{}')
        fsync_path(self.root / 'STOP_REQUEST.json')    # kept file: arms the rule
        (self.root / 'x.bin').write_bytes(b'x')
        fsync_path(self.root / 'x.bin')                # skipped, disarms
        fsync_path(self.root)                          # skipped
        self.assertEqual(self.kept(), [('authorizations', 'KEEP'), ('STOP_REQUEST.json', 'KEEP')])
        self.assertEqual(self.sync.skipped, 3)

    def test_telemetry_created_after_install_uses_wrapper(self):
        class Probe:
            def __init__(self):
                self.fsync = os.fsync
        self.assertEqual(Probe().fsync.__name__, 'deferred_fsync')

    def test_unreadable_descriptor_stays_strict(self):
        with self.assertRaises(OSError):
            os.fsync(987654)
        self.assertEqual(self.sync.kept[-1]['path'], None)
        self.assertIsNotNone(self.sync.kept[-1]['errno'])


class Finish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='deferred_finish_')
        self.root = Path(self.tmp.name).resolve()
        storage.atomic_json(self.root / 'TDM_RECEIPT.json', dict(status='STOPPED', end_reason='SECONDS_LIMIT'))

    def tearDown(self):
        self.tmp.cleanup()

    def test_pass(self):
        sync = d4.SessionEndSync()
        result = d4.finish(self.root, dict(status='STOPPED', end_reason='SECONDS_LIMIT'), sync, lambda root: (0, 0))
        record = json.loads((self.root / 'DURABILITY.json').read_text())
        self.assertEqual((record['mode'], record['syncfs']['status'], record['syncfs']['rc']), ('SESSION_END', 'PASS', 0))
        self.assertEqual(result['status'], 'STOPPED')
        self.assertEqual(json.loads((self.root / 'TDM_RECEIPT.json').read_text())['status'], 'STOPPED')

    def test_real_syncfs(self):
        self.assertEqual(d4.syncfs(self.root), (0, 0))

    def test_failed_syncfs_is_fault(self):
        sync = d4.SessionEndSync()
        result = d4.finish(self.root, dict(status='STOPPED', end_reason='SECONDS_LIMIT'), sync, lambda root: (-1, 5))
        receipt = json.loads((self.root / 'TDM_RECEIPT.json').read_text())
        self.assertEqual((result['status'], receipt['status'], receipt['end_reason']), ('FAULT', 'FAULT', 'SESSION_END_SYNC_FAILED'))
        self.assertEqual(json.loads((self.root / 'DURABILITY.json').read_text())['syncfs']['status'], 'FAILED')


class DemoDayDeferred(unittest.TestCase):
    def test_disk_budget(self):
        self.assertEqual(dd.disk_budget(300, 300, 1, 1000), 4354)      # unchanged strict model (DEMO_DAY_A2_OTA.md)
        self.assertEqual(dd.disk_budget(300, 300, 0, 8), 2048)
        self.assertEqual(ddd.deferred_disk_budget(300, 300, 1, 1000, 1.0), 10789)
        self.assertEqual(ddd.deferred_disk_budget(300, 300, 0, 8, 1.0), 4770)
        self.assertEqual(ddd.deferred_disk_budget(300, 300, 0, 8, 2.5), dd.disk_budget(300, 300, 0, 8))

    def day(self, deferred, boot):
        self.syncfs_paths = []
        cls = ddd.make_day(deferred, sync_call=lambda path: (self.syncfs_paths.append(Path(path)), (0, 0))[1])
        day = object.__new__(cls)
        day.boot, day.errors, day.manual, day.events = boot, [], [], self.events
        return day

    def run_summary(self, deferred):
        self.events = []
        with tempfile.TemporaryDirectory(prefix='deferred_day_') as tmp:
            boot = Path(tmp)
            def parent_summary(day, reason):
                self.events.append(('sha256sums_written', reason))
                (day.boot / 'SHA256SUMS.txt').write_text('x  y\n')
            synced = []
            real = os.fsync
            def recording_fsync(fd):
                synced.append(os.readlink(f'/proc/self/fd/{fd}'))
                return real(fd)
            with mock.patch.object(dd.Day, 'summary', parent_summary), mock.patch.object(os, 'fsync', recording_fsync):
                day = self.day(deferred, boot)
                day.summary('COMPLETE')
            return self.events, synced, str(boot.resolve()), day

    def test_syncfs_before_sha256sums_then_p12(self):
        events, synced, boot, day = self.run_summary(True)
        self.assertEqual([e[0] for e in events], ['syncfs', 'summary', 'sha256sums_written', 'p12_fsync'])
        self.assertEqual(events[2][1], 'COMPLETE · 延後寫入 SESSION_END')
        self.assertEqual(self.syncfs_paths, [Path(boot)])
        self.assertEqual(events[0], ('syncfs', 0))
        self.assertEqual(synced, [boot + '/SHA256SUMS.txt', boot])
        self.assertEqual(day.errors, [])

    def test_strict_mode_has_p12_without_syncfs(self):
        events, synced, boot, _ = self.run_summary(False)
        self.assertEqual([e[0] for e in events], ['summary', 'sha256sums_written', 'p12_fsync'])
        self.assertEqual(self.syncfs_paths, [])
        self.assertEqual(synced, [boot + '/SHA256SUMS.txt', boot])

    def test_failed_syncfs_is_reported(self):
        self.events = []
        with tempfile.TemporaryDirectory(prefix='deferred_day_') as tmp:
            cls = ddd.make_day(True, sync_call=lambda path: (-1, 5))
            day = object.__new__(cls)
            day.boot, day.errors, day.manual, day.events = Path(tmp), [], [], self.events
            with mock.patch.object(dd.Day, 'summary', lambda d, r: None):
                day.summary('COMPLETE')
            self.assertTrue(day.errors and day.errors[0].startswith('session-end syncfs'))

    def test_v3_command(self):
        seen = []
        with mock.patch.object(dd.Day, 'stage', lambda day, cmd: seen.append(cmd)):
            day = object.__new__(ddd.make_day(True))
            day.stage(['py', '-B', ddd.DEMO_DEFERRED, 'root', '--seconds', '300'])
            day.stage(['py', ddd.dd.GATE, 'run'])
            with self.assertRaises(ValueError):
                day.stage(['py', '-B', dd.DEMO, 'root'])
            strict = object.__new__(ddd.make_day(False))
            strict.stage(['py', '-B', dd.DEMO, 'root'])
        self.assertEqual(seen[0][-1], '--deferred-sync')
        self.assertNotIn('--deferred-sync', seen[1])
        self.assertNotIn('--deferred-sync', seen[2])
        self.assertEqual(ddd.DEMO_STRICT, R / 'demo_prep_003/demo.py')

    def test_v3_command_after_main_switched_demo(self):
        # As in main(): dd.DEMO already points at demo_prep_004 when Day.v3 builds its command
        # (12/17 loopback N2 failed here: the guard compared with dd.DEMO).
        seen, saved = [], dd.DEMO
        try:
            dd.DEMO = ddd.DEMO_DEFERRED
            with mock.patch.object(dd.Day, 'stage', lambda day, cmd: seen.append(cmd)):
                day = object.__new__(ddd.make_day(True))
                day.stage(['py', '-B', dd.DEMO, 'root'])
                with self.assertRaises(ValueError):
                    day.stage(['py', '-B', ddd.DEMO_STRICT, 'root'])
        finally:
            dd.DEMO = saved
        self.assertEqual(seen, [['py', '-B', ddd.DEMO_DEFERRED, 'root', '--deferred-sync']])

    def test_main_wiring(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, sys.argv
        captured = {}
        def fake_main():
            captured.update(demo=dd.DEMO, budget=dd.disk_budget(300, 300, 1, 1000), day=dd.Day, argv=list(sys.argv))
            return 0
        try:
            with mock.patch.object(dd, 'main', fake_main):
                self.assertEqual(ddd.main(['--mode', 'ota-offline', '--deferred-sync', '--upload-period', '1.0']), 0)
                self.assertEqual(captured['demo'], ddd.DEMO_DEFERRED)
                self.assertEqual(captured['budget'], 10789)
                self.assertTrue(captured['day'].deferred_sync)
                self.assertNotIn('--deferred-sync', captured['argv'])
                dd.DEMO, dd.disk_budget, dd.Day = saved[:3]
                self.assertEqual(ddd.main(['--mode', 'ota-offline']), 0)
                self.assertEqual((captured['demo'], captured['budget']), (saved[0], 4354))
                self.assertFalse(captured['day'].deferred_sync)
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, sys.argv = saved


if __name__ == '__main__':
    unittest.main(verbosity=2)
