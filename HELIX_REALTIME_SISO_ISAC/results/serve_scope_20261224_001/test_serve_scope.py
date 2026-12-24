"""Unit tests of the 8443-only Serve handling in scripts/demo-day-joint (offline; no tailscale command, no sudo).

Run: /home/lab609/.venv/bin/python3 -I -B -m unittest test_serve_scope  (from this directory)
Each test works in its own temporary directory; nothing under results/ is written."""
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
ENTRY = SUB / 'scripts/demo-day-joint'
UNCHANGED = {SUB / 'scripts/demo-day': '2871c3da0440bbbdf5f0349e9ced955215116f5b883cba4fde7aa1311ca19af1',
             SUB / 'results/v3_phone_https_001/serve_check.py':
                 'a48b40e695c3d00f2e63e1cbc4827a9e320f512476c6798c2c5a36eab62f6f44'}

_loader = importlib.machinery.SourceFileLoader('demo_day_joint_under_test', str(ENTRY))
_spec = importlib.util.spec_from_loader('demo_day_joint_under_test', _loader)
J = importlib.util.module_from_spec(_spec)
_loader.exec_module(J)
HOST, BACKEND = J.SERVE_ORIGINAL['HOST'], J.SERVE_ORIGINAL['BACKEND']
BEFORE = {'TCP': {'443': {'HTTPS': True}}}


def added(state):
    s = json.loads(json.dumps(state))
    s.setdefault('TCP', {})['8443'] = {'HTTPS': True}
    s.setdefault('Web', {})[HOST + ':8443'] = {'Handlers': {'/': {'Proxy': BACKEND}}}
    return s


def other(state, path='/hls/'):
    s = json.loads(json.dumps(state))
    s.setdefault('Web', {}).setdefault(HOST + ':443', {'Handlers': {}})['Handlers'][path] = {'Proxy': 'http://127.0.0.1:9'}
    return s


class Unchanged(unittest.TestCase):
    def test_demo_day_and_serve_check_unchanged(self):
        for path, digest in UNCHANGED.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, path.name)

    def test_no_serve_reset_anywhere(self):
        text = ENTRY.read_text()
        self.assertNotIn("'reset'", text)
        self.assertNotIn('serve reset', text.replace('不用 serve reset', '').replace('never `serve reset`', ''))


class PortState(unittest.TestCase):
    def test_states(self):
        self.assertEqual(J.port_state(BEFORE), 'VACANT')
        self.assertEqual(J.port_state(added(BEFORE)), 'OURS')
        self.assertEqual(J.port_state(other(added(BEFORE))), 'OURS')
        wrong = added(BEFORE)
        wrong['Web'][HOST + ':8443']['Handlers']['/']['Proxy'] = 'http://127.0.0.1:9'
        self.assertEqual(J.port_state(wrong), 'OTHER')
        extra = added(BEFORE)
        extra['Web'][HOST + ':8443']['Handlers']['/x/'] = {'Proxy': BACKEND}
        self.assertEqual(J.port_state(extra), 'OTHER')
        funnel = added(BEFORE)
        funnel['AllowFunnel'] = {HOST + ':8443': True}
        self.assertEqual(J.port_state(funnel), 'OTHER')
        nested = dict(BEFORE, Foreground={'s1': {'TCP': {'8443': {'HTTPS': True}}}})
        self.assertEqual(J.port_state(nested), 'OTHER')

    def test_rest_drops_only_8443(self):
        found, rest = J.split_port(other(added(BEFORE)))
        self.assertEqual(set(found), set(J.OURS))
        self.assertEqual(rest, other(BEFORE))
        self.assertEqual(J.split_port(added(BEFORE))[1], BEFORE)


class ScopedVerify(unittest.TestCase):
    def test_other_changes_pass(self):
        J.scoped_verify(BEFORE, other(added(BEFORE)), 'added')
        J.scoped_verify(BEFORE, other(BEFORE), 'restored')
        J.scoped_verify(BEFORE, {}, 'restored')  # even 443 removed by someone else: only recorded

    def test_original_verify_would_stop(self):
        with self.assertRaises(ValueError):
            J.SERVE_ORIGINAL['verify'](BEFORE, other(added(BEFORE)), 'added')

    def test_8443_still_checked(self):
        with self.assertRaises(ValueError):
            J.scoped_verify(BEFORE, BEFORE, 'added')
        with self.assertRaises(ValueError):
            J.scoped_verify(BEFORE, added(BEFORE), 'restored')
        wrong = added(BEFORE)
        wrong['TCP']['8443'] = {'HTTPS': False}
        with self.assertRaises(ValueError):
            J.scoped_verify(BEFORE, wrong, 'added')
        with self.assertRaises(ValueError):
            J.scoped_verify(added(BEFORE), added(BEFORE), 'added')  # 8443 occupied before: unchanged rule

    def test_other_changes_masked(self):
        changes = J.other_changes(BEFORE, other(added(BEFORE)))
        self.assertEqual([c['change'] for c in changes], ['ADDED'])
        self.assertEqual(changes[0]['path'], ['Web', J.MASK + ':443', 'Handlers', '/hls/', 'Proxy'])
        self.assertNotIn(HOST, json.dumps(changes))
        self.assertNotIn('.'.join(('ts', 'net')), json.dumps(changes))
        self.assertEqual(J.other_changes(BEFORE, added(BEFORE)), [])
        self.assertEqual(J.other_changes(BEFORE, {})[0]['change'], 'REMOVED')


class Cli(unittest.TestCase):
    def run_cli(self, mode, before, current):
        with tempfile.TemporaryDirectory() as d:
            b, c = Path(d) / 'b.json', Path(d) / 'c.json'
            b.write_text(json.dumps(before))
            c.write_text(json.dumps(current))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = J.main(['--serve-port-check', mode, str(b), str(c)])
            return rc, out.getvalue()

    def test_cli(self):
        rc, text = self.run_cli('added', BEFORE, other(added(BEFORE)))
        self.assertEqual(rc, 0)
        self.assertIn('8443 以外變動 1 項', text)
        self.assertNotIn(HOST, text)
        self.assertEqual(self.run_cli('restored', BEFORE, other(BEFORE))[0], 0)
        self.assertEqual(self.run_cli('restored', BEFORE, added(BEFORE))[0], 1)
        self.assertEqual(self.run_cli('added', BEFORE, BEFORE)[0], 1)


class Remove(unittest.TestCase):
    """JointDay.remove / serve_command / snapshot on the offline Serve shim (local-state.json), no __init__."""
    def day(self, d, state, status='ADDED', intent=True):
        cls = J.make_day(['joint'], 'standard')
        day = object.__new__(cls)
        day.real, day.setup, day.before = False, Path(d), BEFORE
        day.serve_status, day.add_intent = status, intent
        day.serve_other, day.serve_other_last, day.manual = [], None, []
        (Path(d) / 'local-state.json').write_text(json.dumps(state))
        return day

    def local(self, d):
        return json.loads((Path(d) / 'local-state.json').read_text())

    def test_ours_plus_other_change(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, other(added(BEFORE)))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                day.remove()
            self.assertEqual(day.serve_status, 'RESTORED')
            self.assertEqual(self.local(d), other(BEFORE))  # only 8443 removed; the other change kept
            self.assertTrue((Path(d) / 'OTHER_CHANGES_pre_remove.json').is_file())
            self.assertTrue((Path(d) / 'OTHER_CHANGES_restored.json').is_file())
            self.assertEqual(out.getvalue().count('Serve 8443 以外有變動'), 1)  # same change set printed once
            self.assertNotIn(HOST, out.getvalue() + (Path(d) / 'OTHER_CHANGES_restored.json').read_text())
            self.assertIn('8443 以外變動 2 個快照', day.serve_note())

    def test_ours_no_other(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, added(BEFORE))
            day.remove()
            self.assertEqual((day.serve_status, self.local(d)), ('RESTORED', BEFORE))
            self.assertEqual(list(Path(d).glob('OTHER_CHANGES_*')), [])
            self.assertEqual(day.serve_note(), '')

    def test_8443_changed_is_conflict_and_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            wrong = added(BEFORE)
            wrong['Web'][HOST + ':8443']['Handlers']['/']['Proxy'] = 'http://127.0.0.1:9'
            day = self.day(d, wrong)
            with self.assertRaises(ValueError):
                day.remove()
            self.assertEqual((day.serve_status, self.local(d)), ('RESTORE_CONFLICT', wrong))

    def test_8443_already_gone(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, other(BEFORE))
            with contextlib.redirect_stdout(io.StringIO()):
                day.remove()
            self.assertEqual((day.serve_status, self.local(d)), ('RESTORED', other(BEFORE)))

    def test_not_added_by_us(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, added(BEFORE), status='NOT_ADDED', intent=False)
            with self.assertRaises(ValueError):
                day.remove()
            self.assertEqual((day.serve_status, self.local(d)), ('RESTORE_CONFLICT', added(BEFORE)))

    def test_occupied_from_start(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, other(added(BEFORE)), status='8443_OCCUPIED', intent=False)
            day.before = added(BEFORE)
            with contextlib.redirect_stdout(io.StringIO()):
                day.remove()
            self.assertEqual((day.serve_status, self.local(d)), ('8443_OCCUPIED', other(added(BEFORE))))

    def test_manual_command_8443_only(self):
        with tempfile.TemporaryDirectory() as d:
            day = self.day(d, added(BEFORE))
            day.serve_status = 'RESTORE_CONFLICT'
            cmd = day.serve_manual()
            self.assertIn('--https=8443', cmd)
            self.assertIn('--serve-port-check added', cmd)
            self.assertIn('--serve-port-check restored', cmd)
            self.assertNotIn('serve_check.py', cmd)
            self.assertTrue(cmd.startswith('8443 不是本場加入的設定'))


if __name__ == '__main__':
    unittest.main()
