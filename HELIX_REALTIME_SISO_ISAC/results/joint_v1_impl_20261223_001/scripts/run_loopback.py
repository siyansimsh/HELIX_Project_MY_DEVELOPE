"""Joint V1 loopback sessions (results/demo_prep_005/demo.py, OFFLINE_SHIM native, no board, no RF, no sudo).

Scenarios (label -> settings); every run: --ota --ota-demo --image P3PDUA_A2 --windows 64 --jpeg-tbs 1, the 30
fixture JPEGs of demo_prep_002/mixed30_final through the localhost file producer, --port 0, --keep 1000,
the same --disk-mib for both schedules.
  T1,T2 / J1,J2  A/B, tdm / joint, 300 s, producer period 1.0 s (the phone's --upload-period on 12/21), no renewal
  INJ            joint 60 s: corrupt w1 of bursts 3,4,12; window 10 of burst 6 without IQ; empty burst 8;
                 burst 10 with windows >= 1 without IQ (receive ordinal 1 absent)
  CRC5           joint 60 s: corrupt w1 of bursts 2..6 (5 consecutive CRC failures stop the session)
  RENEW          joint 70 s, extend 30: renewal yes, then no, then SIGINT (STOP)
Usage: run_loopback.py LABEL [LABEL ...]   Output: runs/<LABEL>/ (session/, demo.log, PRE.json, POST.json, CHECK.json)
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
ENTRY = R / 'demo_prep_005/demo.py'
FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
DISK_MIB = 11142     # scripts/demo-day-joint joint_disk_budget(300, 300, 1, 1000), same for both schedules
COMMON = ['--ota', '--ota-demo', '--ota-geometry', 'loopback shim, no RF (joint v1)', '--image', 'P3PDUA_A2',
          '--windows', '64', '--jpeg-tbs', '1', '--sense-every', '1', '--upload-period', '1.0', '--keep', '1000',
          '--disk-mib', str(DISK_MIB), '--port', '0']
INJ = ['--corrupt-w1', '3', '--corrupt-w1', '4', '--corrupt-w1', '12', '--drop-window', '6:10', '--empty-burst', '8',
       '--drop-from', '10:1']
SCENARIOS = {
    'T1': dict(schedule='tdm', seconds=300, extend=300, producer=1.0),
    'J1': dict(schedule='joint', seconds=300, extend=300, producer=1.0),
    'T2': dict(schedule='tdm', seconds=300, extend=300, producer=1.0),
    'J2': dict(schedule='joint', seconds=300, extend=300, producer=1.0),
    'INJ': dict(schedule='joint', seconds=60, extend=300, producer=.06, extra=INJ),
    'CRC5': dict(schedule='joint', seconds=60, extend=300, producer=.06,
                 extra=[x for b in range(2, 7) for x in ('--corrupt-w1', str(b))]),
    'RENEW': dict(schedule='joint', seconds=70, extend=30, producer=.06, answers=['yes', 'no'], stop_after='declined_2.json'),
}


def busy():
    udp = subprocess.run(['ss', '-H', '-uan'], capture_output=True, text=True, check=True).stdout.splitlines()
    tcp = subprocess.run(['ss', '-H', '-tan'], capture_output=True, text=True, check=True).stdout.splitlines()
    ports = [r.strip() for r in udp if any(c.rsplit(':', 1)[-1] in ('10000', '10001', '10002') for c in r.split()[3:5])]
    ports += [r.strip() for r in tcp if any(c.rsplit(':', 1)[-1] in ('8765', '18765', '8443') for c in r.split()[3:5])
              and 'LISTEN' in r]
    procs = subprocess.run(['ps', '-eo', 'pid,user,args'], capture_output=True, text=True, check=True).stdout.splitlines()
    native = [p.strip() for p in procs if 'p3_continuous_session' in p]
    return dict(ports=ports, natives=native)


def run(label):
    s = SCENARIOS[label]
    base = OUT / 'runs' / label
    base.mkdir(parents=True, exist_ok=False)
    root = base / 'session'
    pre = dict(label=label, scenario=s, busy=busy(), started_unix=time.time())
    if pre['busy']['ports'] or pre['busy']['natives']:
        (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
        raise SystemExit(f'STOP: ports or native busy before {label}')
    argv = [PY, '-B', str(ENTRY), str(root), '--schedule', s['schedule'], '--seconds', str(s['seconds']),
            '--extend', str(s['extend']), '--producer-period', str(s['producer']), *COMMON, *s.get('extra', [])]
    for f in FIXTURES:
        argv += ['--producer-jpeg', str(f)]
    pre['argv'] = argv
    (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1')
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
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        timeline.append((round(time.monotonic() - began, 3), 'driver timeout, SIGINT'))
    rest = proc.communicate(timeout=180)[0]
    log.write(rest); log.close()
    post = dict(rc=proc.returncode, wall_s=time.monotonic() - began, timeline=timeline, busy_after=busy())
    (base / 'POST.json').write_text(json.dumps(post, indent=2, ensure_ascii=False))
    return base


if __name__ == '__main__':
    for label in sys.argv[1:]:
        print(label, 'start', time.strftime('%H:%M:%S'), flush=True)
        b = run(label)
        r = json.loads((b / 'session/TDM_RECEIPT.json').read_text())
        print(label, r['status'], r['end_reason'], r.get('joint'), time.strftime('%H:%M:%S'), flush=True)
