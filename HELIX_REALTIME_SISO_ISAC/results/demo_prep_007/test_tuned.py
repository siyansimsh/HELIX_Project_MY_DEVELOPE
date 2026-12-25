"""Unit tests for demo_prep_007 (joint tuned) and scripts/demo-day-joint --tuned. No RF, no board, no session.

Run: TMPDIR=<scratch> /home/lab609/.venv/bin/python3 -B results/demo_prep_007/test_tuned.py
Reads (never writes) the 12/24 sessions and joint_redecode_20261224_001 when they are present."""
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
R = SUB / 'results'
_spec = importlib.util.spec_from_file_location('demo_prep_007_demo', HERE / 'demo.py')
d7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d7)
import joint7  # noqa: E402  (demo_prep_007, on sys.path through d7)

_loader = importlib.machinery.SourceFileLoader('demo_day_joint', str(SUB / 'scripts/demo-day-joint'))
_jspec = importlib.util.spec_from_loader('demo_day_joint', _loader)
ddj = importlib.util.module_from_spec(_jspec)
_loader.exec_module(ddj)
dd = ddj.dd

SELECTION = R / 'joint_redecode_20261224_001/SELECTION.json'
G, N = 97440, 1740


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def synthetic_burst(noise_by_window, seed=7):
    """A packed iq.bin whose DM-RS REs carry the public DM-RS times a flat channel plus per-window noise."""
    sc, sy, ref = joint7.dmrs_reference()
    rng = np.random.default_rng(seed)
    out = bytearray()
    for sigma in noise_by_window:
        y = np.zeros((14, N), complex)
        y[sy, sc] = ref * 900 / 1024
        y += sigma * (rng.standard_normal((14, N)) + 1j * rng.standard_normal((14, N)))
        y *= 1024
        quad = np.empty((14 * N, 4), '<i2')
        flat = y.reshape(-1)
        # Same unpacking as dmrs_snr: (I0, I1, Q0, Q1) per two consecutive samples.
        pairs = flat.reshape(-1, 2)
        quad = np.stack([pairs[:, 0].real, pairs[:, 1].real, pairs[:, 0].imag, pairs[:, 1].imag], 1)
        out += np.clip(np.round(quad), -32768, 32767).astype('<i2').tobytes()
    return bytes(out)


class Selection(unittest.TestCase):
    def test_excludes_w1_and_orders_by_snr(self):
        noise = [0.4, 0.01, 0.8, 0.05, 0.2, 0.1]
        raw = synthetic_burst(noise)
        picks, snr = joint7.select_windows(raw, joint7.dmrs_reference())
        self.assertEqual(len(snr), len(noise))
        self.assertEqual([k for k, _ in picks], [3, 5, 4])          # lowest noise first, w1 (position 1) never
        self.assertTrue(all(k != 1 for k, _ in picks))
        self.assertEqual(joint7.MAX_RETRIES, 3)

    def test_fewer_windows_than_retries(self):
        raw = synthetic_burst([0.1, 0.1])
        picks, _ = joint7.select_windows(raw, joint7.dmrs_reference())
        self.assertEqual([k for k, _ in picks], [0])

    def test_selector_reads_only_the_received_grid(self):
        # The selector's inputs are the packed IQ bytes and the public DM-RS: no TB, JPEG or waveform argument.
        import inspect
        self.assertEqual(list(inspect.signature(joint7.select_windows).parameters), ['raw', 'reference', 'exclude', 'limit'])
        src = inspect.getsource(joint7.select_windows) + inspect.getsource(joint7.dmrs_snr)
        for word in ('expected', 'jpeg', 'waveform', 'tb_sha', 'Grid.index'):
            self.assertNotIn(word, src)

    def test_pinned_dmrs(self):
        self.assertEqual(sha(joint7.DMRS), joint7.DMRS_SHA256)
        self.assertEqual(sha(R / 'joint_redecode_20261224_001/DMRS_PUBLIC.json'), joint7.DMRS_SHA256)

    @unittest.skipUnless(SELECTION.is_file(), 'offline validation not present')
    def test_same_candidates_as_offline_validation(self):
        """The live selector picks the same windows as the offline validation for all 41 12/24 failures."""
        items = json.loads(SELECTION.read_text())['items']
        ref = joint7.dmrs_reference()
        checked = 0
        for item in items:
            folder = R / item['session'] / 'p3_run' / f"Burst_{item['burst']}"
            if not (folder / 'raw/iq.bin').is_file():
                continue
            picks, _ = joint7.select_windows((folder / 'raw/iq.bin').read_bytes(), ref)
            self.assertEqual([k for k, _ in picks], [a['position'] for a in item['attempts'][1:]], item['event'])
            checked += 1
        self.assertEqual(checked, 41)


class Summary(unittest.TestCase):
    def test_crc_split_keeps_w1_and_final_apart(self):
        rows = [dict(crc=True, crc_w1=True, decode_window=1),
                dict(crc=True, crc_w1=False, decode_window=17, redecode=dict(recovered=True, extra_ms=250.0)),
                dict(crc=False, crc_w1=False, decode_window=9, redecode=dict(recovered=False, extra_ms=900.0)),
                dict(crc=None, comm_state='NO_W1')]
        s = d7.crc_split(rows)
        self.assertEqual(s['w1_only'], dict(decoded=3, passed=1, failed=2, max_consecutive_failures=2))
        self.assertEqual(s['with_redecode'], dict(decoded=3, passed=2, failed=1, max_consecutive_failures=1))
        self.assertEqual((s['redecoded'], s['recovered']), (2, 1))
        self.assertEqual(s['decode_window_of_passes'], {'1': 1, '17': 1})

    def test_stop_rule_counts_final_result(self):
        # demo_prep_003 RollingProducts.event reads event['crc']; joint7 sets it to the final verdict.
        import capture
        src = Path(capture.__file__).read_text()
        self.assertIn("failed=event.get('crc') is False", src)
        self.assertEqual(d7.CRC_FAILURE_LIMIT, 5)


BOOT11 = R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954'


class Sensing(unittest.TestCase):
    import sensing7 as s7

    def test_segment_rd_pinned(self):
        self.assertEqual(sha(self.s7.SEGMENT_RD), self.s7.SEGMENT_RD_SHA256)

    @unittest.skipUnless(BOOT11.is_dir(), '12/24 session not present')
    def test_q_identical_to_segment_rd(self):
        spec = importlib.util.spec_from_file_location('segment_rd', self.s7.SEGMENT_RD)
        seg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seg)
        done = 0
        for b in (40, 60, 95, 120, 150):
            folder = BOOT11 / 'p3_run' / f'Burst_{b}'
            job = json.loads((BOOT11 / f'JOB_{b}.json').read_text())
            want, why = seg.burst_q(folder, job['waveform']['path'], job['waveform']['sha256'])
            raw, x, why7 = self.s7.admit(folder, job['waveform']['path'], job['waveform']['sha256'])
            self.assertEqual(why, why7)
            if want is None:
                continue
            m = self.s7.motion(raw, x)
            self.assertEqual((m['q'], m['tap'], m['static']), (want['q'], want['tap'], want['static']))
            self.assertEqual(m['crop'].shape, (64, 2 * self.s7.CROP + 1))
            self.assertTrue(np.all(m['crop'][32] < -200))     # slow-time mean removed: zero-Doppler row is empty
            done += 1
        self.assertGreaterEqual(done, 3)

    def test_noise_floor_is_causal(self):
        f = self.s7.NoiseFloor()
        quiet = np.full(64, 1.0)
        self.assertEqual(f.judge(quiet)['bad_windows'], 0)
        hit = quiet.copy(); hit[5] = 5.0
        r = f.judge(hit)
        self.assertEqual((r['bad_windows'], r['floor']), (1, 1.0))
        self.assertEqual(len(f.history), 1)                  # a flagged burst does not move the floor
        loud = np.full(64, 3.0)
        self.assertEqual(f.judge(loud)['bad_windows'], 0)    # 3x < 4x floor

    def test_fixed_scale_and_wording(self):
        self.assertEqual(self.s7.COLOR_DB, (-80.0, -45.0))
        js = (HERE / 'tuned.js').read_text()
        sense = js[js.index('// Motion strength q_b'):]
        for word in ('偵測到', '有人', '公尺', ' m/s', "'Hz", 'km/h', 'Math.max(...'):
            self.assertNotIn(word, sense)
        self.assertIn('不判定有無人', sense)
        self.assertNotIn('autoscale', sense.lower())

class Layout(unittest.TestCase):
    """12/25 layout (display only): the served page is 003's OTA page, then 005's and 007's page edits."""
    @classmethod
    def setUpClass(cls):
        import viewer7
        cls.v7 = viewer7
        v5 = viewer7.v5
        page = (v5.V3.viewer.v2.V1 / 'web/index.html').read_text().replace('</nav>',
            '<button id="stop" type="button">停止本場</button></nav><p role="status" id="lease"></p>'
            '<p id="polarity-status">RD 極性校正：開啟</p><p id="sense-policy"></p><section id="pairing" hidden>'
            '<img id="pair-qr" alt="手機配對 QR"><span id="pair-pin"></span></section>'
            '<strong id="session-fault" role="alert" hidden></strong><p id="rf-usage"></p>')
        page = v5.V3.ota_page(page)
        cls.page = viewer7.page_edit(v5.page_edit(page, {'dashboard': 'OTA_PANELS', 'joint': {'schedule': 'joint'}}))

    def test_order(self):
        p = self.page
        at = [p.index(x) for x in ('id="tuned-status"', 'id="frame"', 'id="otard"', 'id="tuned-curve"', 'id="wf"',
                                   'id="iq"', '<details id="diag">', 'id="tuned-map"', 'id="tuned-definition"')]
        self.assertEqual(at, sorted(at))
        self.assertNotIn('<details id="diag" open', p)
        for moved in ('id="joint-strip"', 'id="polarity-status"', 'id="sense-policy"', 'id="tuned-strip"'):
            self.assertEqual(p.count(moved), 1)
            self.assertGreater(p.index(moved), p.index('<details id="diag">'))

    def test_ids_unique_and_titles(self):
        import re
        ids = re.findall(r'id="([^"]+)"', self.page)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn('<h2>移動強度（dB）</h2>', self.page)
        self.assertIn('Σ|x|²', self.page[self.page.index('id="tuned-definition"'):])

    def test_canvas_backing_follows_display(self):
        js = (HERE / 'tuned.js').read_text()
        self.assertIn('cv.width = Math.round(w*s)', js)
        self.assertIn("c.font = '14px sans-serif'", js)
        self.assertNotRegex(js, r"font = '(1[0-3]|[0-9])px")

    def test_tdm_counts_comm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'events').mkdir()
            for k, (role, crc) in enumerate((('COMM', True), ('SENSE', None), ('COMM', False)), 1):
                (root / 'events' / f'{k:04d}.json').write_text(json.dumps({'role': role, 'crc': crc}))
            c = self.v7.Counts(root).upto(3)
            self.assertEqual((c['with_redecode']['decoded'], c['with_redecode']['passed']), (2, 1))


class DemoDayTuned(unittest.TestCase):
    def day(self, boot, tuned=True, deferred=False):
        cls = ddj.make_day(['joint'], 'standard', deferred=deferred, tuned=tuned, sync_call=lambda p: (0, 0))
        day = object.__new__(cls)
        day.boot, day.errors, day.manual = boot, [], []
        day.gate_profile, day.sequence, day.runs, day.attempted_v3 = 'standard', False, [], True
        day.schedule, day.ota, day.run_number = 'joint', True, 1
        day.root = boot / 'R'
        day.root.mkdir()
        return day

    def test_v3_command(self):
        seen = []
        with mock.patch.object(dd.Day, 'stage', lambda day, cmd: seen.append(cmd)):
            with tempfile.TemporaryDirectory() as tmp:
                day = self.day(Path(tmp))
                self.assertTrue(day.deferred_sync)
                day.stage(['py', '-B', ddj.DEMO_TUNED, 'root'])
                for other in (ddj.DEMO_JOINT, ddj.DEMO_DEFERRED):
                    with self.assertRaises(ValueError):
                        day.stage(['py', '-B', other, 'root'])
                (Path(tmp) / 'x').mkdir()
                plain = self.day(Path(tmp) / 'x', tuned=False)
                with self.assertRaises(ValueError):
                    plain.stage(['py', '-B', ddj.DEMO_TUNED, 'root'])
        self.assertEqual(seen, [['py', '-B', ddj.DEMO_TUNED, 'root', '--schedule', 'joint']])

    def test_main_wiring_default_unchanged(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv
        captured = {}

        def fake_main():
            captured.update(demo=dd.DEMO, day=dd.Day, argv=list(sys.argv))
            return 0
        try:
            with mock.patch.object(dd, 'main', fake_main), \
                    mock.patch.object(ddj, 'matlab_precheck', lambda *a: dict(passed=True, seconds=0.1)):
                self.assertEqual(ddj.main(['--sequence', 'joint,tdm', '--mode', 'ota-offline', '--image', 'P3PDUA_A2',
                                           '--tuned']), 0)
                self.assertEqual(captured['demo'], ddj.DEMO_TUNED)
                self.assertTrue(captured['day'].tuned_entry and captured['day'].deferred_sync)
                self.assertNotIn('--tuned', captured['argv'])
                self.assertEqual(ddj.main(['--schedule', 'joint', '--mode', 'ota', '--image', 'P3PDUA_A2']), 0)
                self.assertEqual(captured['demo'], ddj.DEMO_JOINT)
                self.assertFalse(captured['day'].tuned_entry or captured['day'].deferred_sync)
                self.assertEqual(ddj.main(['--schedule', 'joint', '--mode', 'ota', '--image', 'P3PDUA_A2',
                                           '--deferred-sync']), 0)
                self.assertEqual(captured['demo'], ddj.DEMO_DEFERRED)
                self.assertFalse(captured['day'].tuned_entry)
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv = saved

    def test_untouched_files(self):
        pins = {R / 'demo_prep_005/demo.py': '95917434fafc9dea93a070c034d79078e03a8a91d39c4209e0a940192743825d',
                R / 'demo_prep_005/joint.py': '367d9fb4d4e25a4a455949ea7fc68e243d6e60094ea008ac0ab14a2d1c0a58a8',
                R / 'demo_prep_005/viewer.py': '235734d65181c3a4f6dc5d18ea168082db86e9cd1107286c5295fdc81ca20584',
                R / 'demo_prep_006/demo.py': 'e08c826d1f2f93350fc0b7227b446446e65694861965ffc2a40817e007e0dd3f',
                R / 'demo_prep_005/native_joint2/p3_continuous_session':
                    'aaa79f1e4bafc23b39b932923ded63a9e42a085e7f39aaeb2bdd49bce062bb36',
                R / 'demo_prep_005/native_joint2/BUILD_RECEIPT.json':
                    'a3710a0e37dabfc593d2fb388bc830951bb2c9b3919bb95f6780dfa08a90d4cb',
                SUB / 'scripts/demo-day': '2871c3da0440bbbdf5f0349e9ced955215116f5b883cba4fde7aa1311ca19af1'}
        for path, want in pins.items():
            self.assertEqual(sha(path), want, path)



class NativeTuned(unittest.TestCase):
    """native_tuned = native_joint2 sources + build_native_tuned.EDITS, nothing else; demo uses it."""
    def setUp(self):
        spec = importlib.util.spec_from_file_location('build_native_tuned', HERE / 'build_native_tuned.py')
        self.b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.b)
        self.receipt = json.loads((HERE / 'native_tuned/BUILD_RECEIPT.json').read_text())

    def test_sources_are_base_plus_edits_only(self):
        base = json.loads((R / 'demo_prep_005/native_joint2/BUILD_RECEIPT.json').read_text())
        self.assertEqual(self.receipt['base']['sha256'], sha(R / 'demo_prep_005/native_joint2/BUILD_RECEIPT.json'))
        names = sorted(Path(p['path']).name for p in base['effective_sources'])
        self.assertEqual(names, sorted(Path(p['path']).name for p in self.receipt['effective_sources']))
        for name in names:
            text = (R / 'demo_prep_005/native_joint2' / name).read_text()
            for old, new in self.b.EDITS.get(name, ()):
                text = self.b.once(text, old, new)
            self.assertEqual(text, (HERE / 'native_tuned' / name).read_text(), name)
        for pin in self.receipt['effective_sources'] + [self.receipt['binary'], self.receipt['patch']]:
            self.assertEqual(sha(pin['path']), pin['sha256'], pin['path'])

    def test_receipt_keeps_joint_release_fields(self):
        base = json.loads((R / 'demo_prep_005/native_joint2/BUILD_RECEIPT.json').read_text())
        for k in ('variant', 'joint', 'continuous_abi', 'physical_modes', 'ota_demo', 'shim', 'image'):
            self.assertEqual(self.receipt[k], base[k], k)
        self.assertEqual(self.receipt['durability']['schema'], joint7.NATIVE_DURABILITY)
        self.assertEqual(self.receipt['durability']['default'], 'STRICT')
        # only the three data files are touched; build commands are native_joint2's with the folder renamed
        self.assertEqual([s['command'] for s in self.receipt['steps']],
                         [[a.replace('demo_prep_005/native_joint2/', 'demo_prep_007/native_tuned/') for a in s['command']]
                          for s in base['steps']])

    def test_deferred_sites_are_data_files_only(self):
        patch = (HERE / 'native_tuned/native_tuned.patch').read_text()
        removed = [l for l in patch.splitlines() if l.startswith('-') and not l.startswith('---')]
        self.assertEqual(len(removed), 3)
        self.assertTrue(all('Grid.index' in l or 'idx' in l or 'WINDOWS.json' in l for l in removed))
        for keep in ('RF_RESERVATIONS', 'BURST', 'USAGE', 'AUTHORIZATION', 'consumed', 'accepted_', 'WINDOW_FAULT',
                     'P3_SESSION_RECEIPT', 'sync_unpublished_capture'):
            self.assertNotIn(keep, '\n'.join(l for l in patch.splitlines() if l.startswith(('+', '-'))
                                             and not l.startswith(('+++', '---', '+    r.put("durability'))), keep)

    def test_demo_uses_tuned_native_session_end_by_default(self):
        action = [x for x in d7.parser()._actions if x.dest == 'native_durability'][0]
        self.assertEqual((action.default, tuple(action.choices)), ('SESSION_END', ('SESSION_END', 'STRICT')))
        src = (HERE / 'demo.py').read_text()
        self.assertIn("R/'demo_prep_007/native_tuned/BUILD_RECEIPT.json'", src)
        self.assertIn("durability=dict(schema='P3_NATIVE_DURABILITY_V1',mode=a.native_durability)", src)

    def test_native_durability_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'p3_run').mkdir()
            (root / 'p3_run/P3_SESSION_RECEIPT.json').write_text(json.dumps(dict(durability=dict(
                mode='SESSION_END', deferred_iq_bin='2', deferred_windows_json='2', deferred_grid_index_json='2',
                deferred_fsync_calls='12'))))
            (root / 'native_sync.tsv').write_text(''.join(f'1\t2\t0\t{root}/{p}\n' for p in
                                                          ('RF_RESERVATIONS.tsv', 'p3_run/Burst_1/BURST.tmp',
                                                           'p3_run/Burst_1', 'p3_run/Burst_2/BURST.tmp')))
            n = joint7.native_durability(root)
            self.assertEqual((n['mode'], n['immediate_fsync_calls']), ('SESSION_END', 4))
            self.assertEqual(n['immediate_by_kind']['/pN_run/Burst_N/BURST.tmp'], 2)
            (root / 'p3_run/P3_SESSION_RECEIPT.json').unlink()
            self.assertEqual(joint7.native_durability(root)['mode'], 'UNKNOWN')


class ParallelProducts(unittest.TestCase):
    """publish_joint: RD (+ sensing) on the worker while the decode runs; one event after both; failures wait."""
    def make(self, rd_s=.2, dec_s=.3, rd_error=None, dec_error=None):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        p = object.__new__(joint7.JointProducts7)
        p.parallel = True
        p.sense_pool = ThreadPoolExecutor(max_workers=1)
        p.annotation = dict(stages={})
        p.motion_pre = None
        p.log = []
        p.timing = mock.Mock(cycle=3, burst=7)
        p.root = Path('/x')
        p.floor = None
        p.number = 0
        main = threading.get_ident()

        def rd_product(*args):
            p.log.append(('rd_start', threading.get_ident() != main, p.timing.burst))
            time.sleep(rd_s)
            if rd_error: raise rd_error
            p.log.append(('rd_end',))
            return dict(rd_state='COMPLETE', rd_delivery='RD_MAP'), True

        def communication(folder, receipt, b, idx, txn, frame, ref, event):
            p.log.append(('dec_start',))
            time.sleep(dec_s)
            if dec_error: raise dec_error
            event.update(crc=True, crc_w1=True, comm_state='CRC_PASS')
            p.log.append(('dec_end',))

        def event(ev, began):
            p.log.append(('event', dict(ev)))
        p.rd_product, p.communication, p.event = rd_product, communication, event
        return p

    def call(self, p):
        b = dict(burst='4', replay_copies='64', status='COMPLETE', capture_end_ns='1')
        txn = dict(tx_waveform={}, frame=dict(frame_id=2), chunk_index=0, total_chunks=1)
        ref = dict(waveform=dict(path='w', sha256='s'), waveform_sha256='s')
        with mock.patch.object(joint7, 'load', return_value=dict(empty_burst=False)), \
                mock.patch.object(joint7.j5, 'joint_reference', return_value=ref), \
                mock.patch.object(joint7, 'motion_compute', return_value=('B', dict(q_db=-50.0), None, 1.0)), \
                mock.patch.object(joint7, 'descriptor', return_value=dict(path='/x/BURST.json')):
            joint7.JointProducts7.publish_joint(p, Path('/x/BURST.json'), txn, b)

    def test_overlap_and_single_event_after_both(self):
        p = self.make()
        t = time.monotonic()
        self.call(p)
        wall = time.monotonic() - t
        self.assertLess(wall, .45)                     # serial would be >= .5 s
        names = [e[0] for e in p.log]
        self.assertEqual(names[-1], 'event')
        self.assertEqual(names.count('event'), 1)
        self.assertLess(names.index('rd_end'), names.index('event'))
        self.assertLess(names.index('dec_end'), names.index('event'))
        self.assertEqual(p.log[0][1:], (True, 7))      # worker thread, caller's burst label
        ev = p.log[-1][1]
        self.assertEqual((ev['rd_state'], ev['comm_state'], ev['state']), ('COMPLETE', 'CRC_PASS', 'COMPLETE'))
        self.assertEqual(p.motion_pre, ('/x/BURST.json', ('B', dict(q_db=-50.0), None, 1.0)))
        st = p.annotation['stages']
        self.assertTrue({'rd_ms', 'decode_ms', 'rd_decode_wall_ms'} <= set(st))

    def test_decode_failure_waits_for_rd(self):
        p = self.make(rd_s=.3, dec_s=.05, dec_error=RuntimeError('decoder'))
        with self.assertRaisesRegex(RuntimeError, 'decoder'):
            self.call(p)
        self.assertIn(('rd_end',), p.log)              # the worker had finished before the error left
        self.assertNotIn('event', [e[0] for e in p.log])

    def test_rd_failure_raised_after_decode(self):
        p = self.make(rd_s=.05, dec_s=.2, rd_error=ValueError('RD reference identity'))
        with self.assertRaisesRegex(ValueError, 'RD reference identity'):
            self.call(p)
        self.assertIn(('dec_end',), p.log)
        self.assertNotIn('event', [e[0] for e in p.log])

    def test_serial_order_when_disabled(self):
        p = self.make(rd_s=.05, dec_s=.05)
        p.parallel = False
        self.call(p)
        names = [e[0] for e in p.log]
        self.assertEqual(names, ['rd_start', 'rd_end', 'dec_start', 'dec_end', 'event'])

    def test_blas_threads_set_before_numpy(self):
        src = (HERE / 'demo.py').read_text()
        self.assertLess(src.index("os.environ['OPENBLAS_NUM_THREADS']='1'"), src.index('import argparse'))
        self.assertLess(src.index("os.environ['OPENBLAS_NUM_THREADS']='1'"), src.index('from base import'))
        self.assertIn("JointProducts.parallel=not a.serial_products", src)

if __name__ == '__main__':
    unittest.main(verbosity=2)
