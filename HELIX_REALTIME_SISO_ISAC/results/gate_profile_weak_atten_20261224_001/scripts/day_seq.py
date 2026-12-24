"""Zero-RF scripts/demo-day-joint runs (ota-offline only), driven in a pty like the 12/17 driver
(deferred_sync_impl_20261217_001/scripts/day_compare.py; its helpers are imported unchanged).

Every '(yes/no)' question and the swap question get yes, except the "準備第 N 場" questions of --sequence, which
take the answers of the scenario's plan in order. Renewals are never answered (each V3 ends at its deadline).
For each V3 session (each R= line) the 30 fixture JPEGs go through the localhost camera producer, and the phone
path is exercised through the local TLS proxy on 127.0.0.1:8443 (the loopback stand-in for Serve 8443):
dashboard /api/phone-pairing gives the PIN, POST /api/pair over HTTPS gives a token, the previous session's token
must be refused (401 pairing required, or 410 once that session ended), /api/camera-ready must answer with the
new token, and one 160x90 JPEG is posted to /api/camera.

Scenarios:
  SEQ3      --sequence joint,tdm,joint, 60 s each, answers yes, yes: three sessions complete
  SEQ_NO    --sequence joint,tdm,joint, 60 s, answer no before session 2: normal end after session 1
  SEQ_FAULT --sequence joint,tdm,joint, 60 s, --shim-fault-run 2, answers yes, yes: session 2 FAULT, session 3 never starts
  WJ / WT   --schedule joint / tdm --gate-profile weak-atten, 60 s
  SJ        --schedule joint (default gate profile standard), 60 s
  SEQ3_r    as SEQ3, with the phone uploading one JPEG per second after pairing (SEQ3: one JPEG per session; the
            paired phone displaces the file producer, so SEQ3 published 2 JPEGs per session)
  WJ2       as WJ with the final driver (WJ_r ran before the 409 retry: its one phone JPEG got 409, 20 fps limit)
  WJ_r      as WJ; WJ's phone check started before Serve 8443 was up (driver fix: wait for the page), kept as is
Usage: day_seq.py LABEL      Output: runs/<LABEL>/{PRE,POST}.json, demo.log, boot -> boot dir, sessions/<n> -> R dirs
"""
import io
import json
import os
from pathlib import Path
import pty
import re
import select
import ssl
import subprocess
import sys
import threading
import time
from http.client import HTTPConnection, HTTPSConnection

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
sys.path.insert(0, str(R / 'deferred_sync_impl_20261217_001/scripts'))
import day_compare as dc  # noqa: E402

ENTRY = SUB / 'scripts/demo-day-joint'
COMMON = ['--mode', 'ota-offline', '--image', 'P3PDUA_A2', '--k1', str(dc.K1), '--upload-period', '1.0',
          '--keep', '1000', '--renewals', '1', '--port', '0', '--ota-geometry', 'loopback shim, no RF (demo-day-joint 12/24)']
SCENARIOS = {
    'SEQ3': dict(args=['--sequence', 'joint,tdm,joint', '--seconds', '60'], plan=['yes', 'yes']),
    'SEQ_NO': dict(args=['--sequence', 'joint,tdm,joint', '--seconds', '60'], plan=['no']),
    'SEQ_FAULT': dict(args=['--sequence', 'joint,tdm,joint', '--seconds', '60', '--shim-fault-run', '2'], plan=['yes', 'yes']),
    'WJ': dict(args=['--schedule', 'joint', '--gate-profile', 'weak-atten', '--seconds', '60'], plan=[]),
    'WT': dict(args=['--schedule', 'tdm', '--gate-profile', 'weak-atten', '--seconds', '60'], plan=[]),
    'SJ': dict(args=['--schedule', 'joint', '--seconds', '60'], plan=[]),
    'SEQ3_r': dict(args=['--sequence', 'joint,tdm,joint', '--seconds', '60'], plan=['yes', 'yes']),
    'WJ2': dict(args=['--schedule', 'joint', '--gate-profile', 'weak-atten', '--seconds', '60'], plan=[]),
    'WJ_r': dict(args=['--schedule', 'joint', '--gate-profile', 'weak-atten', '--seconds', '60'], plan=[]),
}
NEXT = '準備第'
ORIGIN = 'https://localhost:8443'


def jpeg():
    b = io.BytesIO()
    with Image.open(dc.FIXTURES[0]) as f:
        f.convert('RGB').resize((160, 90)).save(b, 'JPEG', quality=40)
    return b.getvalue()


def https(method, path, body=b'', **headers):
    tls = ssl.create_default_context()
    tls.check_hostname = False
    tls.verify_mode = ssl.CERT_NONE  # local self-signed proxy (day_shim); its SPKI is in phone_serve/LOCAL_TLS_SPKI
    conn = HTTPSConnection('127.0.0.1', 8443, timeout=8, context=tls)
    try:
        conn.request(method, path, body, {'Host': 'localhost:8443', 'Origin': ORIGIN, **headers})
        r = conn.getresponse()
        data = r.read()
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, None
    finally:
        conn.close()


def phone_session(root, previous, record):
    """Pair with this session through the 8443 proxy and post one JPEG; check the previous token is refused."""
    end = time.monotonic() + 60
    while not ((root / 'DASHBOARD.json').is_file() and (root / 'PHONE_SERVICE.json').is_file()):
        if time.monotonic() > end:
            record['error'] = 'no dashboard/phone service'
            return None
        time.sleep(.2)
    dash = json.loads((root / 'DASHBOARD.json').read_text())['origin']
    port = int(dash.rsplit(':', 1)[1])
    pin = None
    while time.monotonic() < end and pin is None:
        conn = HTTPConnection('127.0.0.1', port, timeout=5)
        try:
            conn.request('GET', '/api/phone-pairing', headers={'Host': f'127.0.0.1:{port}'})
            data = json.loads(conn.getresponse().read() or b'null')
            pin = data and data.get('pin')
        except (OSError, ValueError):
            pass
        finally:
            conn.close()
        time.sleep(.3)
    page = None
    while time.monotonic() < end + 60:  # Serve 8443 (the local proxy) is added only after the phone backend is up
        try:
            page = https('GET', '/')[0]
            if page == 200:
                break
        except OSError:
            pass
        time.sleep(.3)
    record['page'] = page
    if previous:
        record['previous_token'] = https('GET', '/api/camera-ready', Authorization='Bearer ' + previous)
    status, creds = https('POST', '/api/pair', json.dumps(dict(code=pin)).encode(), **{'Content-Type': 'application/json'})
    record['pair'] = status
    if status != 200:
        return None
    auth = 'Bearer ' + creds['token']
    ready = None
    while time.monotonic() < end:
        ready = https('GET', '/api/camera-ready', Authorization=auth)
        if ready[0] == 200 and ready[1].get('ready') and ready[1].get('can_upload'):
            break
        time.sleep(.5)
    record['camera_ready'] = [ready[0], {k: ready[1].get(k) for k in ('ready', 'can_upload', 'reason')} if ready[1] else None]
    data = jpeg()
    # The localhost file producer shares the 20 fps ingress limit: retry a 409 up to 20 times, 0.3 s apart.
    for attempt in range(1, 21):
        record['camera'] = https('POST', '/api/camera', data, **{
            'Content-Type': 'image/jpeg', 'Authorization': auth, 'X-Camera-Source': creds['source'],
            'X-Frame-Id': str(attempt), 'X-Camera-Unix-Ns': str(time.time_ns()), 'X-Camera-Performance-Ms': '1.0'})
        record['camera_attempts'] = attempt
        if record['camera'][0] != 409:
            break
        time.sleep(.3)
    # Then keep uploading like a phone (one JPEG per second) until this session stops answering.
    statuses, frame = {}, 100
    while True:
        time.sleep(1.0)
        frame += 1
        try:
            st, _ = https('POST', '/api/camera', data, **{
                'Content-Type': 'image/jpeg', 'Authorization': auth, 'X-Camera-Source': creds['source'],
                'X-Frame-Id': str(frame), 'X-Camera-Unix-Ns': str(time.time_ns()), 'X-Camera-Performance-Ms': '1.0'})
        except OSError:
            st = 'OSError'
        statuses[str(st)] = statuses.get(str(st), 0) + 1
        if st in (410, 401, 'OSError') or frame > 2000:
            break
    record['stream'] = statuses
    return creds['token']


def run(label):
    s = SCENARIOS[label]
    base = OUT / 'runs' / label
    base.mkdir(parents=True, exist_ok=False)
    pre = dict(label=label, scenario=s, ports_busy=dc.busy_ports(), port_8443=dc.port_8443(), natives=dc.natives())
    argv = [dc.PY, '-B', str(ENTRY), *s['args'], *COMMON]
    pre['argv'] = argv
    (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
    if pre['ports_busy'] or pre['port_8443'] or pre['natives']:
        raise SystemExit(f'STOP: ports or native busy before {label}')
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
    for k in ('LD_PRELOAD', 'PYTHONPATH'):
        env.pop(k, None)
    master, slave = pty.openpty()
    began = time.monotonic()
    proc = subprocess.Popen(argv, cwd=str(SUB), env=env, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
    os.close(slave)
    log = (base / 'demo.log').open('xb')
    text, handled, timeline, roots, boot, phones = '', 0, [], [], None, []
    plan = list(s['plan'])
    state = dict(token=None)

    def feed(root, n):
        try:
            timeline.append((round(time.monotonic() - began, 3), f'producer {n} sent %d' % dc.send(root, dc.Stream(dc.FIXTURES), True, .06)))
        except Exception as exc:
            timeline.append((round(time.monotonic() - began, 3), f'producer {n} error {exc!r}'))

    def phone(root, n):
        rec = dict(session=n, root=str(root))
        try:
            state['token'] = phone_session(root, state['token'], rec) or state['token']
        except Exception as exc:
            rec['error'] = repr(exc)
        phones.append(rec)
    signalled = False
    while True:
        r = select.select([master], [], [], .1)[0]
        if r:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                chunk = b''
            if not chunk and proc.poll() is not None:
                break
            log.write(chunk)
            log.flush()
            text += chunk.decode(errors='replace')
        elif proc.poll() is not None:
            break
        if boot is None:
            m = re.search(r'^L=(\S+)\r?$', text, re.M)
            boot = Path(m.group(1)) if m else None
        for m in re.finditer(r'^R=(\S+)\r?$', text, re.M):
            p = Path(m.group(1))
            if p not in [x for x, _ in roots]:
                roots.append((p, False))
        for i, (p, started) in enumerate(roots):
            if not started and p.is_dir():
                roots[i] = (p, True)
                n = i + 1
                threading.Thread(target=feed, args=(p, n), daemon=True).start()
                threading.Thread(target=phone, args=(p, n), daemon=True).start()
                timeline.append((round(time.monotonic() - began, 3), f'session {n} started {p.name}'))
        prompts = sorted([m.start() for q in dc.PROMPTS for m in re.finditer(re.escape(q), text)])
        while handled < len(prompts):
            line = text[:prompts[handled]].rsplit('\n', 1)[-1]
            answer = (plan.pop(0) if plan else 'yes') if NEXT in line else 'yes'
            time.sleep(.5)
            os.write(master, (answer + '\n').encode())
            handled += 1
            timeline.append((round(time.monotonic() - began, 3), f'{answer} #{handled}: {line.strip()[-70:]}'))
        if not signalled and time.monotonic() - began > 1500:
            timeline.append((round(time.monotonic() - began, 3), 'driver timeout, SIGINT'))
            proc.send_signal(2)
            signalled = True
    rc = proc.wait(timeout=120)
    log.close()
    os.close(master)
    time.sleep(1)
    post = dict(rc=rc, wall_s=time.monotonic() - began, timeline=timeline, boot=str(boot), roots=[str(p) for p, _ in roots],
                phone=sorted(phones, key=lambda x: x['session']), unused_plan=plan, ports_busy_after=dc.busy_ports(),
                port_8443_after=dc.port_8443(), natives_after=dc.natives())
    (base / 'POST.json').write_text(json.dumps(post, indent=2, ensure_ascii=False))
    if boot:
        (base / 'boot').symlink_to(boot)
        c = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot, capture_output=True, text=True)
        (base / 'SHA256SUMS_CHECK.txt').write_text(f'rc={c.returncode}\n{c.stdout}{c.stderr}')
    (base / 'sessions').mkdir()
    for i, (p, _) in enumerate(roots, 1):
        (base / 'sessions' / str(i)).symlink_to(p)
    print(label, 'rc', rc, 'sessions', len(roots), 'phone', [(x['session'], x.get('pair'), (x.get('camera') or [None])[0],
          (x.get('previous_token') or [None])[0]) for x in post['phone']], flush=True)
    return base


if __name__ == '__main__':
    for label in sys.argv[1:]:
        print(label, 'start', time.strftime('%H:%M:%S'), flush=True)
        run(label)
