"""Loopback comparison: scripts/demo-day (as is) vs scripts/demo-day-deferred --deferred-sync, ota-offline, 300 s.

No board, no RF, no sudo, no tailscale (ota-offline: day_shim recorders, archived S4 score, loopback A2
TRACK model, local TLS proxy on 127.0.0.1:8443, OFFLINE_SHIM native). Each run is driven in a pty because
demo-day requires an interactive terminal: the driver answers yes to every (yes/no) question (S4, A2 TRACK) and to the swap
question, never answers the renewal prompt (the session ends at its deadline), and feeds the 30 fixture
JPEGs through the existing localhost camera producer (demo_prep_002b/producer.py send, as demo.py's
--producer-jpeg does in-process). Both runs: same arguments (DEMO_DAY_A2_OTA.md values, --port 0).
Per run: runs/<label>/{PRE.json, POST.json, demo.log, session -> <V3 root>, boot -> <boot dir>}, then
measure.py (fsync_eval_20261217_001: interval, fsync, disk, SHA256SUMS, per-event check) and the demo-day
SHA256SUMS.txt of the boot directory (sha256sum -c).
Usage: day_compare.py --order E1:existing,N1:deferred"""
import argparse
import itertools
import json
import os
from pathlib import Path
import pty
import re
import select
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
PY = '/home/lab609/.venv/bin/python3'
FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
K1 = SUB / 'tests/fixtures/a2_offline_K1.json'
MEASURE = R / 'fsync_eval_20261217_001/scripts/measure.py'
sys.path.insert(0, str(R / 'fsync_eval_20261217_001/scripts'))
from ab_run import busy_ports, natives, settle, diskstat, disk_delta  # noqa: E402
sys.path.insert(0, str(R / 'demo_prep_002b'))
from producer import send  # noqa: E402

ENTRIES = dict(existing=[SUB / 'scripts/demo-day'], deferred=[SUB / 'scripts/demo-day-deferred', '--deferred-sync'])
ARGS = ['--mode', 'ota-offline', '--image', 'P3PDUA_A2', '--k1', str(K1),
        '--ota-geometry', 'loopback shim, no RF (deferred-sync compare)', '--seconds', '300', '--upload-period', '1.0',
        '--keep', '1000', '--renewals', '1', '--port', '0']
# Every '(yes/no)' question (S4 four answers, A2 TRACK) and the swap question get yes, in order.
# The renewal prompt ('請在此終端輸入 yes 或 no') is never answered.
PROMPTS = ('(yes/no)', '換好後輸入 yes')


class Stream:
    def __init__(self, paths): self.paths = paths
    def __iter__(self): return itertools.cycle(self.paths)
    def __getitem__(self, i): return self.paths[i]


def port_8443():
    rows = subprocess.run(['ss', '-H', '-tan'], capture_output=True, text=True, check=True).stdout.splitlines()
    return [r.strip() for r in rows if any(c.rsplit(':', 1)[-1] == '8443' for c in r.split()[3:5])]


def run(label, variant):
    base = OUT / 'runs' / label
    base.mkdir(parents=True, exist_ok=False)
    pre = dict(label=label, variant=variant, ports_busy=busy_ports(), port_8443=port_8443(), natives=natives())
    if pre['ports_busy'] or pre['port_8443'] or pre['natives']:
        (base / 'PRE.json').write_text(json.dumps(pre, indent=2))
        raise SystemExit(f'STOP: ports or native busy before {label}')
    pre['settle'] = settle()
    a = diskstat(); time.sleep(10); b = diskstat()
    pre['idle_disk_10s'] = disk_delta(a, b)
    argv = [PY, '-B', *map(str, ENTRIES[variant]), *ARGS]
    pre['argv'] = argv
    (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
    for k in ('LD_PRELOAD', 'PYTHONPATH'):
        env.pop(k, None)
    master, slave = pty.openpty()
    began = time.monotonic()
    proc = subprocess.Popen(argv, cwd=str(SUB), env=env, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
    os.close(slave)
    log = (base / 'demo.log').open('xb')
    text, answered, timeline, producer, roots = '', 0, [], None, {}
    feed_error = []
    signalled = False
    def feed(root):
        try:
            timeline.append((round(time.monotonic() - began, 3), 'producer sent %d' % send(root, Stream(FIXTURES), True, .06)))
        except Exception as exc:
            feed_error.append(repr(exc))
    while True:
        r = select.select([master], [], [], .1)[0]
        if r:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                chunk = b''
            if not chunk and proc.poll() is not None:
                break
            log.write(chunk); log.flush()
            text += chunk.decode(errors='replace')
        elif proc.poll() is not None:
            break
        for key in ('L', 'R'):
            m = re.search(rf'^{key}=(\S+)\r?$', text, re.M)
            if m and key not in roots:
                roots[key] = Path(m.group(1))
        asked = sum(text.count(q) for q in PROMPTS)
        while answered < asked:
            time.sleep(.5)
            os.write(master, b'yes\n')
            answered += 1
            line = text.rstrip().rsplit('\n', 1)[-1].strip()[-60:]
            timeline.append((round(time.monotonic() - began, 3), f'yes #{answered}: {line}'))
        if producer is None and 'R' in roots and roots['R'].is_dir():
            producer = threading.Thread(target=feed, args=(roots['R'],), daemon=True)
            producer.start()
            timeline.append((round(time.monotonic() - began, 3), 'producer started'))
        if not signalled and time.monotonic() - began > 1200:
            timeline.append((round(time.monotonic() - began, 3), 'driver timeout, SIGINT'))
            proc.send_signal(2)
            signalled = True
    rc = proc.wait(timeout=120)
    log.close(); os.close(master)
    post = dict(rc=rc, wall_s=time.monotonic() - began, timeline=timeline, feed_error=feed_error,
                boot=str(roots.get('L')), root=str(roots.get('R')), ports_busy_after=busy_ports(),
                port_8443_after=port_8443(), natives_after=natives())
    (base / 'POST.json').write_text(json.dumps(post, indent=2, ensure_ascii=False))
    if roots.get('R'):
        (base / 'session').symlink_to(roots['R'])
    if roots.get('L'):
        (base / 'boot').symlink_to(roots['L'])
    return base


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--order', default='E2:existing,N2:deferred')
    a = p.parse_args()
    for item in a.order.split(','):
        label, variant = item.split(':')
        print(label, variant, 'start', time.strftime('%H:%M:%S'), flush=True)
        base = run(label, variant)
        m = subprocess.run([PY, '-B', str(MEASURE), str(base)], capture_output=True, text=True)
        boot = base / 'boot'
        check = subprocess.run(['sha256sum', '-c', 'SHA256SUMS.txt'], cwd=str(boot.resolve()), capture_output=True, text=True) \
            if (boot / 'SHA256SUMS.txt').is_file() else None
        (base / 'DEMO_DAY_SHA256SUMS_CHECK.json').write_text(json.dumps(dict(
            rc=check.returncode if check else None, stdout=check.stdout if check else '', stderr=check.stderr if check else 'missing'),
            indent=1, ensure_ascii=False) + '\n')
        print(label, 'measure rc', m.returncode, m.stdout[-1200:], m.stderr[-800:], 'demo-day sums rc',
              check.returncode if check else None, flush=True)
