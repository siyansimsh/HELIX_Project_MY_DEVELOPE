"""Authorization writer checks, offline (no board, no RF, no sudo). Output: runs/AUTH/.

W1  demo_prep_005/joint_authorize.py authorize ... --joint (conducted wording, no --day-recorders), every
    question answered yes through a pipe: the questions asked must contain the finite_replay and
    terminal_renewal texts of BOARD_AUTH_DRAFT.md section 2 verbatim, and the record must carry
    joint = {schema P3_JOINT_V1, tbs_per_burst 1, replays 64}.
W2  scripts/p3-session authorize with the same arguments, without --joint (the tdm path): original
    questions, no joint record.
W3  W1 with replays 16; W4  W1 with schema P3_JOINT_V0 (derived copies for the native refusal runs).
W5  joint_authorize refuses a p3-session whose SHA-256 differs from its pin (a scratchpad copy, one byte
    changed); W6 a declined question writes no record.
Inputs only read: the 12/22 A2 card K1 receipt (p3_lab_20261222_P3PDUA_A2_boot2/put_K1.json), scripts/p3-session.
The records are written only to be pinned in OFFLINE_SHIM configs (run_loopback.py A_*); their run ids exist
nowhere else, their deadlines are CLOCK_MONOTONIC + 300 s of this run, and no --ota-boot-gate is given.
Usage: auth_writer.py
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
SUB = R.parent
PY = '/home/lab609/.venv/bin/python3'
AUTH = OUT / 'runs/AUTH'
K1 = R / 'p3_lab_20261222_P3PDUA_A2_boot2/put_K1.json'
DRAFT = OUT.parent / 'joint_v1_impl_20261223_001/BOARD_AUTH_DRAFT.md'
WIRING = 'conducted、總衰減 10 dB、不接天線或放大器'
SCRATCH = Path('/tmp/claude-1000/s/993947541101/scratchpad')
sys.path.insert(0, str(R / 'demo_prep_005'))
import joint_authorize  # noqa: E402


def draft_texts():
    text = DRAFT.read_text()
    # The two indented quotes of section 2 (a later top-level '> ' note is not a question text).
    quoted = [line.strip()[2:] for line in text.splitlines() if line.startswith('  > ')]
    if len(quoted) != 2:
        raise ValueError('draft quotes')
    return [quoted[0].replace('{wiring}', WIRING), quoted[1]]


def write(name, entry, extra, answers):
    out = AUTH / name
    argv = [PY, '-B', str(entry), 'authorize', '--output', str(out), '--run-id', 'TDM3_' + str(time.time_ns()),
            '--session-id', 'OFFLINE_WRITER_TEST_20261223', '--operator', 'lab609', '--card-readback', str(K1),
            '--max-seconds', '300', '--max-grids', '19800', '--demo-bounds', '300', '300', '64',
            '--demo-extension-seconds', '300', *extra]
    p = subprocess.run(argv, input=''.join(a + '\n' for a in answers), capture_output=True, text=True, cwd=str(SUB),
                       timeout=60)
    (AUTH / (Path(name).stem + '.prompts.txt')).write_text(p.stdout + p.stderr)
    return p, out


def main():
    AUTH.mkdir(parents=True, exist_ok=False)
    k1_before = hashlib.sha256(K1.read_bytes()).hexdigest()
    finite, renewal = draft_texts()
    checks = {}
    p1, w1 = write('W1_joint.json', R / 'demo_prep_005/joint_authorize.py', ['--joint'], ['yes'] * 12)
    a1 = json.loads(w1.read_text())
    checks['W1'] = dict(rc=p1.returncode, finite_replay_verbatim=finite in p1.stdout, renewal_verbatim=renewal in p1.stdout,
                        joint=a1.get('joint'), schema=a1['schema'], rf_environment=a1['rf_environment'],
                        questions=p1.stdout.count('(yes/no)'), confirmations=sorted(a1['confirmations']))
    checks['W1']['pass'] = (p1.returncode == 0 and checks['W1']['finite_replay_verbatim'] and checks['W1']['renewal_verbatim']
                            and a1.get('joint') == dict(schema='P3_JOINT_V1', tbs_per_burst=1, replays=64)
                            and a1['schema'] == 'P3_TDM_RF_AUTH_V3' and all(a1['confirmations'].values()))
    p2, w2 = write('W2_tdm.json', SUB / 'scripts/p3-session', [], ['yes'] * 12)
    a2 = json.loads(w2.read_text())
    original = '整場最多 300 個感測 burst（每個 64 grids）、300 個通訊 TB（每個 2 grids）、合計 19800 grids、300 秒，' + WIRING
    checks['W2'] = dict(rc=p2.returncode, joint='joint' in a2, original_text=original in p2.stdout,
                        joint_text=('重播 64 次' in p2.stdout), schema=a2['schema'])
    checks['W2']['pass'] = p2.returncode == 0 and 'joint' not in a2 and original in p2.stdout and '重播' not in p2.stdout
    # Same keys apart from joint, run_id, deadline_ns and the two question texts' records.
    same = sorted(set(a1) ^ set(a2))
    checks['W1_W2_keys_differ_only_in'] = same
    for name, edit in [('W3_joint_replays16.json', dict(replays=16)), ('W4_joint_schema_v0.json', dict(schema='P3_JOINT_V0'))]:
        rec = dict(a1, joint=dict(a1['joint'], **edit))
        (AUTH / name).write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    # W5: pin refusal on a changed copy (scratchpad), the real p3-session untouched.
    copy = SCRATCH / 'p3-session.changed'
    data = (SUB / 'scripts/p3-session').read_bytes()
    copy.write_bytes(data.replace(b'P3 RF', b'P3 rf', 1))
    saved = joint_authorize.SOURCE
    joint_authorize.SOURCE = copy
    try:
        joint_authorize.source()
        refused = False
    except SystemExit as exc:
        refused = 'pinned' in str(exc)
    finally:
        joint_authorize.SOURCE = saved
    copy.unlink()
    checks['W5'] = dict(pass_=refused, real_sha=hashlib.sha256(data).hexdigest())
    checks['W5']['pass'] = refused and checks['W5'].pop('pass_') and checks['W5']['real_sha'] == joint_authorize.PIN
    p6, w6 = write('W6_declined.json', R / 'demo_prep_005/joint_authorize.py', ['--joint'], ['yes', 'no'] + ['yes'] * 10)
    checks['W6'] = dict(rc=p6.returncode, written=w6.exists(), pass_=p6.returncode != 0 and not w6.exists())
    checks['W6']['pass'] = checks['W6'].pop('pass_')
    checks['k1_unchanged'] = hashlib.sha256(K1.read_bytes()).hexdigest() == k1_before
    verdict = all(v.get('pass', True) for v in checks.values() if isinstance(v, dict)) and checks['k1_unchanged']
    out = dict(verdict='PASS' if verdict else 'FAIL', draft=str(DRAFT), k1=str(K1), checks=checks,
               files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(AUTH.glob('W*.json'))})
    (AUTH / 'WRITER_CHECK.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(out['verdict'], json.dumps(checks, ensure_ascii=False)[:1500], flush=True)
    return verdict


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
