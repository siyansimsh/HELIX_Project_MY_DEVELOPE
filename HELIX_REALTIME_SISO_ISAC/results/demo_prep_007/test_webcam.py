"""Unit tests for the USB webcam source (webcam.py, demo.py --webcam, viewer7 webcam page, demo-day-joint --webcam).
No RF, no board, no session, no webcam needed (a fake GStreamer process and a local HTTP stub).

Run: TMPDIR=<scratch> /home/lab609/.venv/bin/python3 -B results/demo_prep_007/test_webcam.py"""
import argparse
import hashlib
import http.server
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from PIL import Image

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
R = SUB / 'results'
_spec = importlib.util.spec_from_file_location('demo_prep_007_demo', HERE / 'demo.py')
d7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d7)
import webcam  # noqa: E402  (demo_prep_007, on sys.path through d7)
import viewer7  # noqa: E402

_loader = importlib.machinery.SourceFileLoader('demo_day_joint', str(SUB / 'scripts/demo-day-joint'))
_jspec = importlib.util.spec_from_loader('demo_day_joint', _loader)
ddj = importlib.util.module_from_spec(_jspec)
_loader.exec_module(ddj)
dd = ddj.dd
PROFILE = dict(width=160, height=90, max_bytes=2544, bytes_per_tb=2544, jpeg_tbs=1)


def jpeg(color=(30, 120, 200), size=(320, 240), **kw):
    out = io.BytesIO()
    Image.new('RGB', size, color).save(out, 'JPEG', **kw)
    return out.getvalue()


class Split(unittest.TestCase):
    def test_split_any_chunking(self):
        frames = [jpeg((i * 40, 10, 200 - i * 30)) for i in range(4)]
        stream = b''.join(frames)
        for step in (1, 7, 512, len(stream)):
            got, rest = [], b''
            for i in range(0, len(stream), step):
                out, rest = webcam.split_jpegs(rest + stream[i:i + step])
                got += out
            self.assertEqual(got, frames, step)

    def test_ff_d9_inside_a_table_does_not_end_the_image(self):
        table = [255, 217] + [16] * 62           # DQT bytes ... FF D9 ...
        data = jpeg(qtables=[table, table])
        self.assertIn(b'\xff\xd9', data[:data.index(b'\xff\xda')])
        out, rest = webcam.split_jpegs(data + jpeg())
        self.assertEqual(out[0], data)
        self.assertEqual(len(out), 2)


class Frame(unittest.TestCase):
    def test_cover_crop_like_phone(self):
        # 320x240 -> scale max(160/320, 90/240) = 0.5 -> 160x120, 15 rows cut top and bottom (30 source rows each).
        im = Image.new('RGB', (320, 240), (0, 200, 0))
        im.paste((255, 0, 0), (0, 0, 320, 26))
        im.paste((0, 0, 255), (0, 214, 320, 240))
        out = webcam.cover(im, 160, 90)
        self.assertEqual(out.size, (160, 90))
        for y in (0, 45, 89):
            r, g, b = out.getpixel((80, y))
            self.assertGreater(g, 150, (y, r, g, b))
        # wide source: columns cut instead
        wide = webcam.cover(Image.new('RGB', (640, 240), (9, 9, 9)), 160, 90)
        self.assertEqual(wide.size, (160, 90))

    def test_quality_ladder_and_limit(self):
        import random
        rnd = random.Random(1)
        noise = Image.new('RGB', (320, 180))
        noise.putdata([tuple(rnd.randrange(256) for _ in range(3)) for _ in range(320 * 180)])
        src = io.BytesIO()
        noise.save(src, 'JPEG', quality=95)
        data, q, size = webcam.encode(src.getvalue(), PROFILE)
        self.assertLessEqual(len(data), 2544)
        self.assertIn(q, webcam.QUALITIES)
        self.assertLess(q, 80)
        self.assertEqual(Image.open(io.BytesIO(data)).size, (160, 90))
        self.assertEqual(size, (320, 180))
        flat, q2, _ = webcam.encode(jpeg(), PROFILE)
        self.assertEqual(q2, 80)
        with self.assertRaises(ValueError):
            webcam.encode(src.getvalue(), dict(PROFILE, max_bytes=50))

    def test_pipelines(self):
        test = webcam.pipeline(webcam.TEST_PATTERN)
        real = webcam.pipeline('/dev/video0')
        self.assertIn('videotestsrc', test)
        self.assertIn('device=/dev/video0', real)
        tail = list(webcam.TAIL)
        self.assertEqual(test[-len(tail):], tail)
        self.assertEqual(real[-len(tail):], tail)
        self.assertEqual(webcam.check_device('/dev/definitely-not-a-camera'), 'DEVICE_MISSING')
        self.assertIsNone(webcam.check_device(webcam.TEST_PATTERN))
        self.assertEqual(webcam.check_device(webcam.TEST_PATTERN, '/dev/definitely-absent'), 'DEVICE_MISSING')
        self.assertIsNone(webcam.check_device(webcam.TEST_PATTERN, __file__))


class FakeProc:
    """A GStreamer stand-in: stdout is a pipe the test writes JPEGs into; closing it is the device going away."""
    pids = iter(range(90000, 99999))

    def __init__(self):
        r, self.w = os.pipe()
        self.stdout = os.fdopen(r, 'rb', buffering=0)
        self.stderr = io.BytesIO(b'fake stderr')
        self.pid = next(self.pids)
        self.returncode = None

    def write(self, data):
        os.write(self.w, data)

    def unplug(self):
        os.close(self.w)
        self.returncode = 1

    def poll(self):
        return self.returncode

    def terminate(self):
        if self.returncode is None:
            self.unplug()

    kill = terminate

    def wait(self, timeout=None):
        return self.returncode


class CaptureTest(unittest.TestCase):
    def test_latest_only_loss_and_recovery(self):
        procs = []

        def popen(argv, **kw):
            procs.append(FakeProc())
            return procs[-1]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(webcam, 'RESTART_S', .1):
            ledger = webcam.Ledger(Path(tmp))
            cap = webcam.Capture(webcam.TEST_PATTERN, ledger, popen=popen).start()
            deadline = time.monotonic() + 3
            while not procs and time.monotonic() < deadline:
                time.sleep(.01)
            frames = [jpeg((i * 50, 0, 0)) for i in range(4)]
            procs[0].write(b''.join(frames))
            while cap.frame() is None and time.monotonic() < deadline:
                time.sleep(.01)
            t, seq, data = cap.frame()
            self.assertEqual(data, frames[-1])                    # newest only, the others are dropped
            self.assertIsNone(cap.frame(seq))                     # nothing newer
            procs[0].unplug()                                     # webcam pulled: pipeline EOF
            while len(procs) < 2 and time.monotonic() < deadline + 2:
                time.sleep(.01)
            state = json.loads((Path(tmp) / 'WEBCAM_STATE.json').read_text())
            self.assertIn(state['state'], ('DISCONNECTED', 'CONNECTED'))
            self.assertIsNone(cap.frame(seq))
            procs[1].write(frames[0])                             # back
            while cap.frame(seq) is None and time.monotonic() < deadline + 4:
                time.sleep(.01)
            self.assertEqual(cap.frame(seq)[2], frames[0])
            cap.close()
            ledger.close()
            rows = [json.loads(l) for l in (Path(tmp) / 'WEBCAM.jsonl').read_text().splitlines()]
            states = [(r['state'], r['reason']) for r in rows if r['kind'] == 'STATE']
            self.assertEqual(states, [('CONNECTED', None), ('DISCONNECTED', 'PIPELINE_EXITED'), ('CONNECTED', None)])
            self.assertEqual(cap.disconnects, 1)

    def test_missing_device_is_a_state_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(webcam, 'RESTART_S', .05):
            ledger = webcam.Ledger(Path(tmp))
            cap = webcam.Capture(str(Path(tmp) / 'video9'), ledger, popen=lambda *a, **k: self.fail('started')).start()
            time.sleep(.3)
            cap.close()
            ledger.close()
            state = [json.loads(l) for l in (Path(tmp) / 'WEBCAM.jsonl').read_text().splitlines()]
            self.assertEqual([(r['state'], r['reason']) for r in state if r['kind'] == 'STATE'],
                             [('DISCONNECTED', 'DEVICE_MISSING')])


class Stub(http.server.BaseHTTPRequestHandler):
    seen = []
    refuse = 0

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        Stub.seen.append((dict(self.headers), body, time.monotonic_ns()))
        if Stub.refuse:
            Stub.refuse -= 1
            data = json.dumps({'error': 'COMM_CAPACITY_COMMITTED'}).encode()
            self.send_response(429)
        else:
            data = json.dumps(dict(jpeg_sha256=hashlib.sha256(body).hexdigest(), source_id=self.headers['X-Camera-Source'],
                                   camera_frame_id=int(self.headers['X-Frame-Id']), frame_id=len(Stub.seen),
                                   state='QUEUED')).encode()
            self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class FixedCapture:
    def __init__(self):
        self.seq = 0

    def frame(self, newer_than=0):
        self.seq += 1
        return time.monotonic_ns(), self.seq, jpeg((self.seq % 255, 40, 90))


class SenderTest(unittest.TestCase):
    def test_auth_headers_latest_only_and_refusal(self):
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Stub)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        Stub.seen, Stub.refuse = [], 1
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / 'ingress').mkdir()
                origin = f'http://127.0.0.1:{server.server_port}'
                (root / 'ingress/SERVICE.json').write_text(json.dumps(dict(origin=origin)))
                (root / 'ingress/CREDENTIALS.json').write_text(json.dumps(dict(camera='tok123')))
                (root / 'CAMERA_READY.json').write_text(json.dumps(dict(run_id='R', deadline_ns=time.monotonic_ns() + 2 * 10**9,
                                                                         renewable=False)))
                ledger = webcam.Ledger(root)
                sender = webcam.Sender(root, FixedCapture(), ledger, .3, PROFILE).start()
                time.sleep(1.5)
                (root / 'STOP_REQUEST.json').write_text('{}')
                sender.close()
                ledger.close()
                rows = [json.loads(l) for l in (root / 'WEBCAM.jsonl').read_text().splitlines()]
        finally:
            server.shutdown()
            server.server_close()
        posts = [r for r in rows if r.get('kind') == 'POST']
        self.assertEqual(posts[0]['result'], 'REFUSED')
        self.assertEqual(posts[0]['reason'], 'COMM_CAPACITY_COMMITTED')
        self.assertTrue(all(r['result'] == 'ACCEPTED' for r in posts[1:]))
        self.assertGreaterEqual(len(posts), 4)
        h, body, _ = Stub.seen[1]
        self.assertEqual(h['Authorization'], 'Bearer tok123')
        self.assertEqual(h['Origin'], f'http://127.0.0.1:{server.server_port}')
        self.assertEqual(h['X-Camera-Source'], 'usb-webcam')
        self.assertEqual(float(h['X-Camera-Performance-Ms']) * 1e6, posts[1]['capture_ns'])
        self.assertEqual([int(s[0]['X-Frame-Id']) for s in Stub.seen], list(range(1, len(Stub.seen) + 1)))
        # one POST in flight; accepted POSTs every upload period (0.3 s), the refused one retried after 0.25 s
        accepted = [s[2] for s, r in zip(Stub.seen, posts) if r['result'] == 'ACCEPTED']
        gaps = [(b - a) / 1e9 for a, b in zip(accepted, accepted[1:])]
        self.assertTrue(all(.28 < g < .5 for g in gaps), gaps)
        self.assertLess((Stub.seen[1][2] - Stub.seen[0][2]) / 1e9, .4)
        self.assertEqual(Image.open(io.BytesIO(body)).size, (160, 90))


class Latency(unittest.TestCase):
    def test_receipt_joins_by_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'events').mkdir()
            (root / 'display_loads').mkdir()
            rows, stages = [], []
            for k in range(1, 5):
                sha = f'{k:064x}'
                cap = 10**12 + k * 10**9
                rows.append(dict(kind='POST', result='ACCEPTED', jpeg_sha256=sha, capture_ns=cap, accepted_ns=cap + 10**7,
                                 size_bytes=2000, quality=50))
                ev = dict(number=k, role='JOINT', delivery='FRAME_COMPLETE' if k != 3 else None,
                          frame=dict(path=str(root / 'frames' / f'{k:06d}.jpg'), sha256=sha))
                (root / 'events' / f'{k:04d}.json').write_text(json.dumps(ev))
                stages.append(dict(event=k, published_ns=cap + 6 * 10**8))
                (root / 'display_loads' / f'{k:08d}.json').write_text(json.dumps(dict(onload_host_ns=cap + 7 * 10**8)))
            rows.insert(2, dict(kind='STATE', state='DISCONNECTED', reason='NO_FRAME_2S', monotonic_ns=5))
            rows.insert(3, dict(kind='STATE', state='CONNECTED', reason=None, monotonic_ns=5 + 3 * 10**9))
            (root / 'WEBCAM.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
            (root / 'STAGES.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in stages))
            (root / 'LATEST.json').write_text(json.dumps(dict(number=4)))
            out = webcam.receipt(root, dict(camera_source='USB_WEBCAM', webcam=dict(device='x')))
            self.assertEqual(out['displayed_images'], 3)
            self.assertAlmostEqual(out['capture_to_display_s']['median'], .7)
            self.assertAlmostEqual(out['capture_to_publication_s']['p95'], .6)
            self.assertEqual(out['disconnects'], 1)
            self.assertEqual(out['outages'][0]['seconds'], 3.0)
            live = webcam.LatencyView(root).state()
            self.assertEqual(live['capture_to_display_s'], out['capture_to_display_s'])
            self.assertEqual(live['source_text'], '影像來源：USB webcam（接在 Host）')


class DemoArgs(unittest.TestCase):
    def args(self, *extra):
        return d7.parser().parse_args([str(R / 'claude_webcam_argtest_absent'), '--schedule', 'joint', '--windows', '64',
                                       '--image', 'P3PDUA_A2', *extra])

    def test_exclusive_with_phone_and_files(self):
        for extra in (['--phone-origin', 'https://x:8443'], ['--producer-jpeg', __file__], ['--fixture', __file__]):
            with self.assertRaisesRegex(ValueError, 'replaces the phone'):
                d7.run(self.args('--webcam', 'test-pattern', *extra))
        with self.assertRaisesRegex(ValueError, 'DEVICE_MISSING'):
            d7.run(self.args('--webcam', '/dev/definitely-not-a-camera'))
        tty = mock.Mock(isatty=lambda: True)
        with self.assertRaisesRegex(ValueError, 'shim only'), mock.patch.object(sys, 'stdin', tty):
            d7.run(self.args('--webcam', 'test-pattern', '--boot-dir', '/nonexistent'))
        self.assertFalse((R / 'claude_webcam_argtest_absent').exists())

    def test_default_has_no_webcam(self):
        self.assertIsNone(self.args().webcam)
        src = (HERE / 'demo.py').read_text()
        self.assertIn("while a.webcam is None and not ready_path.is_file():", src)
        self.assertIn("cfg.update(camera_source='USB_WEBCAM'", src)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import viewer as v5
        page = (v5.V3.viewer.v2.V1 / 'web/index.html').read_text().replace('</nav>',
            '<button id="stop" type="button">停止本場</button></nav><p role="status" id="lease"></p>'
            '<p id="polarity-status">RD 極性校正：關閉</p><p id="sense-policy"></p><section id="pairing" hidden>'
            '<img id="pair-qr" alt="手機配對 QR"><span id="pair-pin"></span></section>'
            '<strong id="session-fault" role="alert" hidden></strong><p id="rf-usage"></p>')
        page = v5.V3.ota_page(page)
        cls.base = viewer7.page_edit(v5.page_edit(page, {'dashboard': 'OTA_PANELS', 'joint': {'schedule': 'joint'}}))

    def test_webcam_page(self):
        for schedule in ('joint', 'tdm'):
            p = viewer7.webcam_page(self.base, dict(schedule=schedule, camera_source='USB_WEBCAM'))
            self.assertNotIn('手機', p)
            self.assertNotIn('phone', p.lower().replace('/api/phone-pairing', ''))
            self.assertEqual(p.count('影像來源：USB webcam（接在 Host）'), 1)
            self.assertIn('/webcam.js', p)
            self.assertIn('id="webcam-outage"', p)
            self.assertEqual(('固定網格 SENSE' in p), schedule == 'joint')
        self.assertIn('手機配對 QR', self.base)            # non-webcam page unchanged
        js = (HERE / 'webcam.js').read_text()
        self.assertNotIn('手機', js)
        self.assertIn('擷取到顯示', js)


class DemoDayWebcam(unittest.TestCase):
    def day(self, boot, ota=True, schedules=('joint',)):
        cls = ddj.make_day(list(schedules), 'standard', tuned=True, webcam='/dev/video0', sync_call=lambda p: (0, 0))
        day = object.__new__(cls)
        day.boot, day.errors, day.manual = boot, [], []
        day.gate_profile, day.sequence, day.runs, day.attempted_v3 = 'standard', False, [], False
        day.schedule, day.ota, day.run_number, day.real = schedules[0], ota, 1, False
        day.root, day.manifest, day.origin = boot / 'R', boot / 'RECORDERS.json', 'https://x:8443'
        day.before = None
        day.a = argparse.Namespace(seconds=60, extend=300, sense_every=1, upload_period=1.0, jpeg_tbs=1, port=0,
                                   ota_geometry='g', windows=64, empty_burst_limit=10, inject_empty_burst=[],
                                   image='P3PDUA_A2', keep=1000, disk_mib=dd.DEMO_DISK_MIB)
        return day

    def test_command_has_webcam_not_phone(self):
        with tempfile.TemporaryDirectory() as tmp:
            for ota in (True, False):
                cmd = [str(x) for x in self.day(Path(tmp), ota).v3_command()]
                self.assertEqual(cmd[cmd.index('--webcam') + 1], '/dev/video0')
                self.assertNotIn('--phone-origin', cmd)
                self.assertNotIn('--phone-port', cmd)
                self.assertEqual('--day-recorders' in cmd, not ota)
                self.assertEqual('--ota' in cmd, ota)

    def test_phone_command_unchanged(self):
        cls = ddj.make_day(['joint'], 'standard', tuned=True, sync_call=lambda p: (0, 0))
        with tempfile.TemporaryDirectory() as tmp:
            day = self.day(Path(tmp))
            plain = object.__new__(cls)
            plain.__dict__.update(day.__dict__)
            cmd = [str(x) for x in plain.v3_command()]
            self.assertEqual(cmd[cmd.index('--phone-origin'):cmd.index('--phone-origin') + 4],
                             ['--phone-origin', 'https://x:8443', '--phone-port', '18765'])
            self.assertNotIn('--webcam', cmd)
            self.assertEqual(cmd[cmd.index('--port') - 1], '18765')

    def test_v3_without_serve(self):
        class Done:
            returncode = 0

            def poll(self):
                return 0
        with tempfile.TemporaryDirectory() as tmp:
            day = self.day(Path(tmp))
            day.root.mkdir()
            (day.root / 'TDM_RECEIPT.json').write_text(json.dumps(dict(status='COMPLETE', native={}, end_reason='x')))
            staged = []

            def stage(cmd):
                staged.append(cmd)
                day.active = Done()
            forbid = lambda *a, **k: self.fail('Serve touched')
            with mock.patch.object(day, 'stage', stage), mock.patch.object(day, 'check', lambda: None), \
                    mock.patch.object(day, 'snapshot', forbid), mock.patch.object(day, 'serve_command', forbid), \
                    mock.patch.object(day, 'wait', forbid):
                day.v3()
                day.remove()
            self.assertEqual(len(staged), 1)
            self.assertEqual(day.terminal['status'], 'COMPLETE')

    def test_main_checks(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv
        captured = {}

        def fake_main():
            captured.update(day=dd.Day, argv=list(sys.argv))
            return 0
        try:
            with mock.patch.object(dd, 'main', fake_main), \
                    mock.patch.object(ddj, 'matlab_precheck', lambda *a: dict(passed=True, seconds=0.1)):
                base = ['--mode', 'ota-offline', '--image', 'P3PDUA_A2']
                self.assertEqual(ddj.main(['--schedule', 'joint', *base, '--webcam', 'test-pattern']), 2)  # no --tuned
                self.assertEqual(ddj.main(['--schedule', 'joint', '--mode', 'ota', '--image', 'P3PDUA_A2', '--tuned',
                                           '--webcam', 'test-pattern']), 2)                                   # shim only
                self.assertEqual(ddj.main(['--schedule', 'joint', *base, '--tuned', '--webcam', '/dev/claude-none']), 2)
                self.assertFalse(captured)
                self.assertEqual(ddj.main(['--sequence', 'joint,tdm', *base, '--tuned', '--webcam', 'test-pattern']), 0)
                self.assertEqual(captured['day'].webcam_device, 'test-pattern')
                self.assertNotIn('--webcam', captured['argv'])
                self.assertNotIn('test-pattern', captured['argv'])
                self.assertEqual(ddj.main(['--schedule', 'tdm', *base, '--tuned']), 0)
                self.assertIsNone(captured['day'].webcam_device)
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv = saved

    def test_summary_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn('未產生', ddj.webcam_text(root))
            (root / 'WEBCAM.json').write_text(json.dumps(dict(
                webcam=dict(device='/dev/video0'), disconnects=1,
                capture_to_display_s=dict(n=10, median=.81234, p95=1.2), capture_to_publication_s=dict(n=0))))
            text = ddj.webcam_text(root)
            self.assertIn('USB webcam（/dev/video0）', text)
            self.assertIn('擷取到顯示 中位數 0.812 s／p95 1.200 s（10 張）', text)
            self.assertIn('擷取到發布 N/A', text)
            self.assertNotIn('手機', text)


class StaleStopAll(unittest.TestCase):
    """demo-day-joint stops before the MATLAB check when STOP_ALL.json belongs to another boot (12/28)."""
    def files(self, tmp, theirs):
        marker, boot = Path(tmp) / 'STOP_ALL.json', Path(tmp) / 'boot_id'
        boot.write_text('768ad3fe-81d7-43a0-a33c-c155c42a6b92\n')
        if theirs is not None:
            marker.write_text(json.dumps(dict(requested_host_monotonic_ns=1699970843850551, requested_action='stop',
                                              finalized=True, requester_identity=dict(pid=1, boot_id=theirs))))
        return marker, boot

    def test_marker_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker, boot = self.files(tmp, None)
            self.assertIsNone(ddj.stale_stop_all(marker, boot))                      # no marker
            marker, boot = self.files(tmp, '768ad3fe-81d7-43a0-a33c-c155c42a6b92')
            self.assertIsNone(ddj.stale_stop_all(marker, boot))                      # current boot: unchanged
            marker, boot = self.files(tmp, '03274987-fd5e-43a0-8b18-f71534aa98cd')
            text = ddj.stale_stop_all(marker, boot)
            self.assertIn('03274987-fd5e-43a0-8b18-f71534aa98cd', text)
            self.assertIn('768ad3fe-81d7-43a0-a33c-c155c42a6b92', text)
            self.assertIn(f"mv -n {marker} {marker}.stale_boot_03274987", text)
            self.assertTrue(marker.is_file())                                          # never renamed here
            marker.write_text('{"requested_host_monotonic_ns": 5}')                    # no boot_id recorded
            self.assertIn('沒有記錄 boot_id', ddj.stale_stop_all(marker, boot))

    def test_main_stops_before_matlab_and_rf(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv
        called = []
        try:
            with tempfile.TemporaryDirectory() as tmp:
                for theirs, rc in (('03274987-fd5e-43a0-8b18-f71534aa98cd', 2), ('768ad3fe-81d7-43a0-a33c-c155c42a6b92', 0)):
                    marker, boot = self.files(tmp, theirs)
                    called.clear()
                    with mock.patch.object(ddj, 'STOP_ALL', marker), mock.patch.object(ddj, 'BOOT_ID', boot), \
                            mock.patch.object(dd, 'main', lambda: called.append('dd.main') or 0), \
                            mock.patch.object(ddj, 'matlab_precheck',
                                              lambda *a: called.append('matlab') or dict(passed=True, seconds=.1)):
                        out = io.StringIO()
                        with mock.patch('sys.stdout', out):
                            got = ddj.main(['--schedule', 'joint', '--mode', 'ota', '--image', 'P3PDUA_A2', '--tuned'])
                    self.assertEqual(got, rc)
                    self.assertEqual(called, [] if rc else ['matlab', 'dd.main'])
                    self.assertEqual('mv -n' in out.getvalue(), bool(rc))
                    self.assertTrue(marker.is_file())
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv = saved


class Access(unittest.TestCase):
    """webcam.access_problem() and webcam_probe.py (12/29): reason and sudo fix printed, nothing changed."""

    def test_reasons(self):
        self.assertEqual(webcam.access_problem('video0')[0], 'NOT_A_DEVICE_PATH')
        code, text = webcam.access_problem('/dev/claude_no_such_video')
        self.assertEqual(code, 'DEVICE_MISSING')
        self.assertIn('找不到', text)
        self.assertIsNone(webcam.access_problem('/dev/null'))            # a readable character device
        with mock.patch.object(webcam.os, 'access', return_value=False):
            code, text = webcam.access_problem('/dev/null', user='someone')
        self.assertEqual(code, 'DEVICE_NO_PERMISSION')
        for part in ('sudo setfacl -m u:someone:rw /dev/null', 'sudo usermod -aG ', 'someone', '登入'):
            self.assertIn(part, text)

    def test_probe(self):
        spec = importlib.util.spec_from_file_location('webcam_probe', HERE / 'webcam_probe.py')
        probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probe)
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, mock.patch('sys.stderr', err):
            out = Path(tmp) / 'p'
            self.assertEqual(probe.main(['/dev/claude_no_such_video', '--out', str(out)]), 2)
            self.assertFalse(out.exists())
            self.assertIn('DEVICE_MISSING', err.getvalue())
            frames = [jpeg(size=(320, 240)), jpeg(color=(200, 40, 40), size=(320, 240))]
            with mock.patch.object(probe, 'capture', return_value=(2, frames[-1], .05, [])), \
                    mock.patch('sys.stdout', io.StringIO()):
                self.assertEqual(probe.main(['test-pattern', '--out', str(out)]), 0)
            rec = json.loads((out / 'PROBE.json').read_text())
            with Image.open(out / 'FRAME_160x90.jpg') as im:
                self.assertEqual(im.size, (160, 90))
            self.assertLessEqual(rec['frame']['bytes'], 2544)
            self.assertEqual((out / 'SOURCE.jpg').read_bytes(), frames[-1])
            with mock.patch.object(probe, 'capture', return_value=(0, None, None, ['err'])):
                self.assertEqual(probe.main(['test-pattern', '--out', str(Path(tmp) / 'q')]), 3)


class JointImageWait(unittest.TestCase):
    """--joint-image-wait (12/29): webcam joint waits for the next JPEG before the fallback SENSE."""
    def args(self, *extra, schedule='joint'):
        return d7.parser().parse_args([str(R / 'claude_webcam_argtest_absent'), '--schedule', schedule, '--windows', '64',
                                       '--image', 'P3PDUA_A2', *extra])

    def test_option_rules(self):
        self.assertIsNone(self.args().joint_image_wait)
        self.assertEqual(d7.JOINT_IMAGE_WAIT_S, 1.5)
        for extra, schedule, text in ((['--joint-image-wait', '1'], 'joint', 'only for --webcam'),
                                      (['--webcam', 'test-pattern', '--joint-image-wait', '1'], 'tdm', 'only for --webcam'),
                                      (['--webcam', 'test-pattern', '--joint-image-wait', '6'], 'joint', '0..5'),
                                      (['--webcam', 'test-pattern', '--joint-image-wait', '-1'], 'joint', '0..5'),
                                      (['--webcam', 'test-pattern', '--joint-image-wait', 'nan'], 'joint', '0..5')):
            with self.assertRaisesRegex(ValueError, text):
                d7.run(self.args(*extra, schedule=schedule))
        self.assertFalse((R / 'claude_webcam_argtest_absent').exists())

    def test_source_keeps_other_paths(self):
        src = (HERE / 'demo.py').read_text()
        # The wait exists only when --webcam joint set image_wait_ns; tdm and the phone / file paths keep 0.
        self.assertIn("image_wait_ns=int(a.joint_image_wait*NS) if a.joint_image_wait else 0", src)
        self.assertIn("if a.webcam is not None and a.schedule=='joint':", src)
        tdm = src[src.index("while a.schedule=='tdm'"):src.index('except v23.NativeEnded')]
        self.assertNotIn('image_wait', tdm)
        self.assertNotIn('waiting', tdm)

    def test_demo_day_passes_it_to_joint_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            day = DemoDayWebcam.day(self, Path(tmp), schedules=('joint', 'tdm'))
            self.assertNotIn('--joint-image-wait', [str(x) for x in day.v3_command()])
            day.joint_image_wait = '1.5'
            cmd = [str(x) for x in day.v3_command()]
            self.assertEqual(cmd[cmd.index('--joint-image-wait') + 1], '1.5')
            day.schedule = 'tdm'
            self.assertNotIn('--joint-image-wait', [str(x) for x in day.v3_command()])

    def test_demo_day_checks(self):
        saved = dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv
        captured = {}

        def fake_main():
            captured.update(day=dd.Day, argv=list(sys.argv))
            return 0
        try:
            with mock.patch.object(dd, 'main', fake_main), \
                    mock.patch.object(ddj, 'matlab_precheck', lambda *a: dict(passed=True, seconds=0.1)):
                base = ['--schedule', 'joint', '--mode', 'ota-offline', '--image', 'P3PDUA_A2', '--tuned']
                self.assertEqual(ddj.main([*base, '--joint-image-wait', '1']), 2)                          # no --webcam
                self.assertEqual(ddj.main([*base, '--webcam', 'test-pattern', '--joint-image-wait', '9']), 2)
                self.assertEqual(ddj.main([*base, '--webcam', 'test-pattern', '--joint-image-wait', 'x']), 2)
                self.assertFalse(captured)
                self.assertEqual(ddj.main([*base, '--webcam', 'test-pattern', '--joint-image-wait', '2']), 0)
                self.assertEqual(captured['day'].joint_image_wait, '2')
                self.assertNotIn('--joint-image-wait', captured['argv'])
                self.assertEqual(ddj.main([*base, '--webcam', 'test-pattern']), 0)
                self.assertIsNone(captured['day'].joint_image_wait)
        finally:
            dd.DEMO, dd.disk_budget, dd.Day, dd.GATE, sys.argv = saved


if __name__ == '__main__':
    unittest.main(verbosity=2)
