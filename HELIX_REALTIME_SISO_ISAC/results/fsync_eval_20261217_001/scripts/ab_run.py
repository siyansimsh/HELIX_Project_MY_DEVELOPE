"""fsync C/D on the loopback shim (fsync_eval_20261217_001; copy of fsync_eval_20261216_001/scripts/ab_run.py).

A = current strict code. C = Python fsync selective (P9 lease/renewal/STOP/authorization kept strict, all other
Python sites no-op), native strict. D = C plus the native made selective by LD_PRELOAD keepsync.so (N1, N9, N10
kept strict). Both from outside, see ../tools_record. Kept calls go to runs/<label>/KEEP_SYNC.tsv.

No board, no RF, no sudo, no source change. Each run is one fresh demo_prep_003/demo.py session with the
12/16 demo parameters (--ota --ota-demo, A2 native, 64 windows, --keep 1000, --sense-every 1,
--upload-period 1.0, --jpeg-tbs 1) fed by the existing HTTP file producer (30 fixed JPEGs).
C adds PYTHONPATH=<dir with sitecustomize.py>; D also HELIX_NOFSYNC_SO=keepsync.so
(appended by that sitecustomize to the LD_PRELOAD that capture.py gives the native)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
DEMO = R / 'demo_prep_003/demo.py'
FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
PY = '/home/lab609/.venv/bin/python3'
DISK = 'nvme0n1'
UDP_PORTS = {'10000', '10001', '10002'}
TCP_PORTS = {'8765', '18765'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def busy_ports():
    hits = []
    for proto, ports in (('-uan', UDP_PORTS), ('-tan', TCP_PORTS)):
        rows = subprocess.run(['ss', '-H', proto], capture_output=True, text=True, check=True).stdout.splitlines()
        hits += [r.strip() for r in rows if any(c.rsplit(':', 1)[-1] in ports for c in r.split()[3:5])]
    return hits


def natives():
    rows = subprocess.run(['ps', '-eo', 'user,pid,args'], capture_output=True, text=True, check=True).stdout.splitlines()
    return [r for r in rows[1:] if 'p3_continuous_session' in r]


def diskstat():
    for line in Path('/proc/diskstats').read_text().splitlines():
        f = line.split()
        if f[2] == DISK:
            return time.monotonic_ns(), list(map(int, f[3:]))
    raise RuntimeError('disk not found')


def disk_delta(a, b):
    (t0, x), (t1, y) = a, b
    dt = (t1 - t0) / 1e9
    d = [j - i for i, j in zip(x, y)]
    return dict(seconds=dt, util_pct=100 * d[9] / (dt * 1000), write_mb_s=d[6] * 512 / dt / 1e6,
                write_iops=d[4] / dt, flush_per_s=(d[15] / dt) if len(d) > 15 else None,
                write_await_ms=(d[7] / d[4]) if d[4] else None)


def meminfo():
    rows = dict(l.split(':', 1) for l in Path('/proc/meminfo').read_text().splitlines())
    return {k: int(rows[k].split()[0]) // 1024 for k in ('Dirty', 'Writeback')}


def settle(limit_mib=128, timeout=180):
    began = time.monotonic()
    while True:
        m = meminfo()
        if m['Dirty'] + m['Writeback'] < limit_mib or time.monotonic() - began > timeout:
            return dict(m, waited_s=time.monotonic() - began)
        time.sleep(2)


def run(label, variant, seconds, nofsync_dir, nofsync_so):
    base = OUT / 'runs' / label
    base.mkdir(parents=True, exist_ok=False)
    root = base / 'session'
    pre = dict(label=label, variant=variant, started_unix_ns=time.time_ns(), ports_busy=busy_ports(), natives=natives())
    if pre['ports_busy'] or pre['natives']:
        (base / 'PRE.json').write_text(json.dumps(pre, indent=2))
        raise SystemExit(f'STOP: ports or native busy before {label}: {pre}')
    pre['settle'] = settle()
    a = diskstat(); time.sleep(10); b = diskstat()
    pre['idle_disk_10s'] = disk_delta(a, b)
    pre['loadavg'] = Path('/proc/loadavg').read_text().split()[:3]
    pre['top_cpu'] = subprocess.run(['ps', '-eo', 'user,pid,pcpu,comm', '--sort=-pcpu'], capture_output=True,
                                    text=True).stdout.splitlines()[:8]
    argv = [PY, '-B', str(DEMO), str(root), '--ota', '--ota-demo', '--ota-geometry', 'loopback shim, no RF (fsync eval)',
            '--windows', '64', '--image', 'P3PDUA_A2', '--keep', '1000', '--disk-mib', '4096',
            '--sense-every', '1', '--upload-period', '1.0', '--jpeg-tbs', '1',
            '--seconds', str(seconds), '--extend', '300', '--port', '0']
    for f in FIXTURES:
        argv += ['--producer-jpeg', str(f)]
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
    env.pop('LD_PRELOAD', None)
    env.pop('HELIX_NOFSYNC_SO', None)
    assert variant in ('A_strict', 'C_pyonly', 'D_draft'), variant
    if variant != 'A_strict':
        env['PYTHONPATH'] = str(nofsync_dir) + (':' + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        env['HELIX_FSYNC_KEEP_LOG'] = str(base / 'KEEP_SYNC.tsv')
        pre['selective'] = dict(sitecustomize=str(nofsync_dir / 'sitecustomize.py'), sitecustomize_sha256=sha(nofsync_dir / 'sitecustomize.py'))
    if variant == 'D_draft':
        env['HELIX_NOFSYNC_SO'] = str(nofsync_so)
        pre['selective'].update(preload=str(nofsync_so), preload_sha256=sha(nofsync_so))
    pre['argv'] = argv
    pre['env_overrides'] = {k: env[k] for k in ('OPENBLAS_NUM_THREADS', 'PYTHONPATH', 'HELIX_NOFSYNC_SO', 'HELIX_FSYNC_KEEP_LOG') if k in env}
    (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
    began = time.monotonic_ns()
    with (base / 'demo.log').open('x') as log:
        proc = subprocess.Popen(argv, cwd=str(SUB), env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT)
        try:
            rc = proc.wait(timeout=seconds + 420)
        except subprocess.TimeoutExpired:
            (root / 'STOP_REQUEST.json').write_text('{"reason":"FSYNC_EVAL_TIMEOUT"}')
            rc = proc.wait(timeout=90)
    post = dict(rc=rc, wall_s=(time.monotonic_ns() - began) / 1e9, ended_unix_ns=time.time_ns(),
                meminfo_after=meminfo(), ports_busy_after=busy_ports(), natives_after=natives())
    (base / 'POST.json').write_text(json.dumps(post, indent=2))
    return base


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--order', default='C1:C_pyonly,A1:A_strict,D1:D_draft,A2:A_strict,C2:C_pyonly,D2:D_draft')
    p.add_argument('--seconds', type=int, default=300)
    p.add_argument('--nofsync-dir', type=Path, required=True)
    p.add_argument('--nofsync-so', type=Path, required=True)
    a = p.parse_args()
    for item in a.order.split(','):
        label, variant = item.split(':')
        print(label, variant, 'start', time.strftime('%H:%M:%S'), flush=True)
        base = run(label, variant, a.seconds, a.nofsync_dir.resolve(), a.nofsync_so.resolve())
        out = subprocess.run([PY, '-B', str(HERE / 'measure.py'), str(base)], capture_output=True, text=True)
        print(label, 'measure rc', out.returncode, out.stdout[-1500:], out.stderr[-1500:], flush=True)
