"""Joint tuned (demo_prep_007) loopback sessions run directly on the V3 entry (OFFLINE_SHIM native; no board, no RF,
no sudo). Same fixtures and common settings as joint_v1_impl_20261223_001/scripts/run_loopback.py, except that the
environment is the operator's own (no OPENBLAS_NUM_THREADS added), as scripts/demo-day-joint starts V3.

Usage: run_shim.py ENTRY(005|007) LABEL SCENARIO [SCENARIO ...]
Output: runs/<LABEL>_<SCENARIO>/ (session/, demo.log, PRE.json, POST.json); mode 'x'; ports/native checked first.
"""
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SUB = OUT.parents[1]
R = SUB / 'results'
PY = '/home/lab609/.venv/bin/python3'
ENTRIES = {'005': R / 'demo_prep_005/demo.py', '007': R / 'demo_prep_007/demo.py',
           '007syncfail': HERE / 'syncfail_entry.py',   # fault test: session-end syncfs returns EIO
           '006': R / 'demo_prep_006/demo.py'}          # 12/24 --deferred-sync entry (run with --deferred-sync)
ENTRY_ARGS = {'006': ['--deferred-sync']}
FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
DISK_MIB = 11142
COMMON = ['--ota', '--ota-demo', '--ota-geometry', 'loopback shim, no RF (joint tuned)', '--image', 'P3PDUA_A2',
          '--windows', '64', '--jpeg-tbs', '1', '--sense-every', '1', '--upload-period', '1.0', '--keep', '1000',
          '--disk-mib', str(DISK_MIB), '--port', '0']
SCENARIOS = {
    # w1 corrupt (re-decode recovers from another window), windows >= 1 absent (NO_W1), window 10 absent, empty burst.
    'INJ': dict(schedule='joint', seconds=45, extend=300, producer=.06,
                extra=['--corrupt-w1', '3', '--corrupt-w1', '4', '--corrupt-w1', '12', '--drop-window', '6:10',
                       '--empty-burst', '8', '--drop-from', '10:1']),
    # Five consecutive w1 failures: with re-decode they are recovered, the session does not stop.
    'CRC5': dict(schedule='joint', seconds=45, extend=300, producer=.06,
                 extra=[x for b in range(2, 7) for x in ('--corrupt-w1', str(b))]),
    # Every window of bursts 2..6 is noise (007 shim injection): w1 and all re-decodes fail -> 5 final failures stop.
    'ALLBAD': dict(schedule='joint', seconds=45, extend=300, producer=.06,
                   extra=[x for b in range(2, 7) for x in ('--corrupt-all', str(b))]),
    'RENEW': dict(schedule='joint', seconds=50, extend=30, producer=.06, answers=['yes', 'no'],
                  stop_after='declined_2.json'),
    'J60': dict(schedule='joint', seconds=60, extend=300, producer=.06),
    # Operator STOP (SIGINT, as Ctrl-C in demo-day-joint) 20 s into a 60 s joint session.
    'STOP': dict(schedule='joint', seconds=60, extend=300, producer=.06, stop_at=20),
    # With ENTRY 007syncfail: a 30 s joint session whose session-end syncfs fails.
    'SYNC': dict(schedule='joint', seconds=30, extend=300, producer=.06),
    'T60': dict(schedule='tdm', seconds=60, extend=300, producer=.06),
    # 007 only: tuned native with durability.mode STRICT (every native fsync as native_joint2).
    'J60S': dict(schedule='joint', seconds=60, extend=300, producer=.06, extra=['--native-durability', 'STRICT']),
    'T60S': dict(schedule='tdm', seconds=60, extend=300, producer=.06, extra=['--native-durability', 'STRICT']),
    'J180': dict(schedule='joint', seconds=180, extend=300, producer=1.0),
    'T180': dict(schedule='tdm', seconds=180, extend=300, producer=1.0),
}


def busy():
    udp = subprocess.run(['ss', '-H', '-uan'], capture_output=True, text=True, check=True).stdout.splitlines()
    tcp = subprocess.run(['ss', '-H', '-tan'], capture_output=True, text=True, check=True).stdout.splitlines()
    ports = [r.strip() for r in udp if any(c.rsplit(':', 1)[-1] in ('10000', '10001', '10002') for c in r.split()[3:5])]
    ports += [r.strip() for r in tcp if any(c.rsplit(':', 1)[-1] in ('8765', '18765', '8443') for c in r.split()[3:5])
              and 'LISTEN' in r]
    procs = subprocess.run(['ps', '-eo', 'pid,user,args'], capture_output=True, text=True, check=True).stdout.splitlines()
    return dict(ports=ports, natives=[p.strip() for p in procs if 'p3_continuous_session' in p and 'ps -eo' not in p])


def run(entry, label, name):
    s = SCENARIOS[name]
    base = OUT / 'runs' / f'{label}_{name}'
    base.mkdir(parents=True, exist_ok=False)
    root = base / 'session'
    pre = dict(entry=str(ENTRIES[entry]), label=label, scenario=name, settings=s, busy=busy(), started_unix=time.time(),
               openblas_env=os.environ.get('OPENBLAS_NUM_THREADS'))
    if pre['busy']['ports'] or pre['busy']['natives']:
        (base / 'PRE.json').open('x').write(json.dumps(pre, indent=2, ensure_ascii=False))
        raise SystemExit(f'STOP: ports or native busy before {label}_{name}')
    argv = [PY, '-B', str(ENTRIES[entry]), str(root), '--schedule', s['schedule'], '--seconds', str(s['seconds']),
            '--extend', str(s['extend']), '--producer-period', str(s['producer']), *COMMON, *s.get('extra', []),
            *ENTRY_ARGS.get(entry, [])]
    for f in FIXTURES:
        argv += ['--producer-jpeg', str(f)]
    pre['argv'] = argv
    (base / 'PRE.json').open('x').write(json.dumps(pre, indent=2, ensure_ascii=False))
    env = dict(os.environ)
    for k in ('LD_PRELOAD', 'PYTHONPATH'):
        env.pop(k, None)
    log = (base / 'demo.log').open('xb')
    began = time.monotonic()
    proc = subprocess.Popen(argv, cwd=str(SUB), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    text, answers, timeline, stopped = '', list(s.get('answers', [])), [], False
    total = len(answers)
    while proc.poll() is None and time.monotonic() - began < s['seconds'] + s['extend'] + 400:
        if select.select([proc.stdout], [], [], .1)[0]:
            chunk = os.read(proc.stdout.fileno(), 4096)
            log.write(chunk); log.flush()
            text += chunk.decode(errors='replace')
        while answers and text.count('續期提示') > total - len(answers):
            proc.stdin.write((answers[0] + '\n').encode()); proc.stdin.flush()
            timeline.append((round(time.monotonic() - began, 3), 'answer ' + answers[0]))
            answers.pop(0)
        if s.get('stop_after') and not answers and not stopped and (root / 'authorizations' / s['stop_after']).is_file():
            time.sleep(2)
            proc.send_signal(signal.SIGINT)
            timeline.append((round(time.monotonic() - began, 3), 'SIGINT (STOP)'))
            stopped = True
        if s.get('stop_at') and not stopped and time.monotonic() - began >= s['stop_at']:
            proc.send_signal(signal.SIGINT)
            timeline.append((round(time.monotonic() - began, 3), 'SIGINT (STOP)'))
            stopped = True
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        timeline.append((round(time.monotonic() - began, 3), 'driver timeout, SIGINT'))
    rest = proc.communicate(timeout=180)[0]
    log.write(rest); log.close()
    post = dict(rc=proc.returncode, wall_s=time.monotonic() - began, timeline=timeline, busy_after=busy())
    (base / 'POST.json').open('x').write(json.dumps(post, indent=2, ensure_ascii=False))
    return base


if __name__ == '__main__':
    entry, label = sys.argv[1], sys.argv[2]
    for name in sys.argv[3:]:
        print(label, name, 'start', time.strftime('%H:%M:%S'), flush=True)
        b = run(entry, label, name)
        try:
            r = json.loads((b / 'session/TDM_RECEIPT.json').read_text())
            print(label, name, r['status'], r['end_reason'], r.get('joint'), time.strftime('%H:%M:%S'), flush=True)
        except OSError as exc:
            print(label, name, 'NO RECEIPT', exc, flush=True)
