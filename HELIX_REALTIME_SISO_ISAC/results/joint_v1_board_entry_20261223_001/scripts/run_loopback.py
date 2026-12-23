"""Joint V1 loopback sessions (results/demo_prep_005/demo.py on native_joint2, OFFLINE_SHIM, no board, no RF, no sudo).
Copied from joint_v1_impl_20261223_001/scripts/run_loopback.py; added scenarios SMOKE, A*, Q*.

Scenarios (label -> settings); every run: --ota --ota-demo --image P3PDUA_A2 --windows 64 --jpeg-tbs 1, the 30
fixture JPEGs of demo_prep_002/mixed30_final through the localhost file producer, --port 0, --keep 1000,
the same --disk-mib for both schedules.
  T1,T2,T3 / J1,J2,J3  A/B, tdm / joint, 300 s, producer period 1.0 s (the phone's --upload-period on 12/21), no renewal
  INJ            joint 60 s: corrupt w1 of bursts 3,4,12; window 10 of burst 6 without IQ; empty burst 8;
                 burst 10 with windows >= 1 without IQ (receive ordinal 1 absent)
  CRC5           joint 60 s: corrupt w1 of bursts 2..6 (5 consecutive CRC failures stop the session)
  RENEW          joint 70 s, extend 30: renewal yes, then no, then SIGINT (STOP)
  SMOKE          joint 20 s
  A_OK           joint 30 s, --shim-authorization AUTH/W1_joint.json (matching joint record): runs
  A_JT / A_TJ    joint config + tdm record (W2) / tdm config + joint record (W1): JOINT_AUTH_MISMATCH
  A_R16 / A_V0   joint config + joint record with replays 16 / schema P3_JOINT_V0: JOINT_AUTH_MISMATCH
  Q_SENSE        tdm 40 s, no camera: SENSE-only bursts use the SENSE quota before the deadline
  Q_COMM         tdm 40 s, --sense-every 1000: COMM-only cycles (observed: 30 of 40 COMM TBs, quota not reached)
  Q_COMM2        tdm 40 s, --sense-every 1000 --jpeg-tbs 2, the 30 two-TB fixtures of runs/Q_COMM2_fixtures
                 (make_fixtures2.py): two TBs per JPEG, COMM quota used before the deadline. The first attempt with
                 the 1-TB fixtures (29 of 40 TBs) is kept in runs/Q_COMM2_1tb/. Observed: 37 of 40, not reached.
  Q_COMM3        tdm 40 s, --sense-every 1000, through comm_quota_shim.py with the initial COMM quota 12
                 (test only; demo.py unchanged). Observed: native refuses before the board,
                 P3C_STOP_BEFORE_BOARD: V3_TIME_AND_ROLE_BOUNDS (V3 requires COMM = SENSE = seconds)
  Q_JOINT        joint 40 s, producer period 5 s: fallback SENSE bursts use the SENSE quota, then JOINT is refused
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
    'T3': dict(schedule='tdm', seconds=300, extend=300, producer=1.0),
    'J3': dict(schedule='joint', seconds=300, extend=300, producer=1.0),
    'SMOKE': dict(schedule='joint', seconds=20, extend=300, producer=.06),
    'A_OK': dict(schedule='joint', seconds=30, extend=300, producer=.06, auth='W1_joint.json'),
    'A_JT': dict(schedule='joint', seconds=30, extend=300, producer=.06, auth='W2_tdm.json'),
    'A_TJ': dict(schedule='tdm', seconds=30, extend=300, producer=.06, auth='W1_joint.json'),
    'A_R16': dict(schedule='joint', seconds=30, extend=300, producer=.06, auth='W3_joint_replays16.json'),
    'A_V0': dict(schedule='joint', seconds=30, extend=300, producer=.06, auth='W4_joint_schema_v0.json'),
    'Q_SENSE': dict(schedule='tdm', seconds=40, extend=300, producer=.06, no_camera=True),
    'Q_COMM': dict(schedule='tdm', seconds=40, extend=300, producer=.06, extra=['--sense-every', '1000']),
    'Q_JOINT': dict(schedule='joint', seconds=40, extend=300, producer=5.0),
    'Q_COMM3': dict(schedule='tdm', seconds=40, extend=300, producer=.06, extra=['--sense-every', '1000'],
                    entry=str(HERE / 'comm_quota_shim.py'), env=dict(HELIX_TEST_COMM_TBS='12')),
    'Q_COMM2': dict(schedule='tdm', seconds=40, extend=300, producer=.06, extra=['--sense-every', '1000', '--jpeg-tbs', '2'],
                    fixtures=[str(f) for f in sorted((OUT / 'runs/Q_COMM2_fixtures').glob('*.jpg'))]),
}
AUTH = OUT / 'runs/AUTH'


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
    argv = [PY, '-B', s.get('entry', str(ENTRY)), str(root), '--schedule', s['schedule'], '--seconds', str(s['seconds']),
            '--extend', str(s['extend']), '--producer-period', str(s['producer']), *COMMON, *s.get('extra', [])]
    if s.get('auth'):
        argv += ['--shim-authorization', str(AUTH / s['auth'])]
    for f in ([] if s.get('no_camera') else s.get('fixtures', FIXTURES)):
        argv += ['--producer-jpeg', str(f)]
    pre['argv'] = argv
    (base / 'PRE.json').write_text(json.dumps(pre, indent=2, ensure_ascii=False))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', **s.get('env', {}))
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
