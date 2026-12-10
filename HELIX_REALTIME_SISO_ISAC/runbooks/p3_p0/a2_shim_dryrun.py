"""Zero-RF rehearsal of the single-boot A2 order: demo-day offline with --image P3PDUA_A2, the
archived-S4 boot gate, then a2_track.py (read OFF, set ON) while the V3 questions wait, then V3.

Only localhost: demo-day OFFLINE_SHIM with its P3 emulator, and for a2_track.py the loopback
model of the csr_002 register behavior (test_a2_track.A2Model). The model stands in for the
board's TRACK_CFG; it starts with R0/R1 as the boot-gate S4 leaves them (10392/30945).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
sys.path.insert(0, str(HERE))
from test_a2_track import A2Model

PY = '/home/lab609/.venv/bin/python3'
FIXTURE = SUB / 'tests/fixtures/a2_offline_K1.json'


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def track(model, out, *args):
    p = subprocess.run([PY, '-B', str(HERE / 'a2_track.py'), *args, '--output', str(out), '--host', '127.0.0.2',
                        '--board', '127.0.0.1', '--port', str(model.port), '--timeout', '1'],
                       capture_output=True, text=True)
    return dict(argv=list(args), returncode=p.returncode, stdout=p.stdout.strip(), receipt=str(out),
                verdict=read(out)['verdict'] if out.exists() else None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--seconds', type=int, default=30)
    a = p.parse_args()
    out = a.output.resolve()
    if out.exists():
        raise SystemExit('output exists')
    model = A2Model()
    model.r0, model.r1 = 10392, 30945
    master, slave = pty.openpty()
    proc = subprocess.Popen([SUB / 'scripts/demo-day', '--mode', 'offline', '--image', 'P3PDUA_A2', '--k1', FIXTURE,
                             '--port', '0', '--seconds', str(a.seconds), '--sense-every', '1'],
                            stdin=slave, stdout=slave, stderr=slave, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'))
    os.close(slave)
    text, answers, boot, root, order, tracks = '', 0, None, None, [], {}
    try:
        end = time.monotonic() + a.seconds + 240
        while proc.poll() is None:
            if time.monotonic() > end:
                raise TimeoutError(text[-1500:])
            if select.select([master], [], [], .1)[0]:
                try:
                    text += os.read(master, 65536).decode(errors='replace')
                except OSError:
                    break
            for row in text.splitlines()[:6]:
                if row.startswith('L='):
                    boot = Path(row[2:].strip())
                if row.startswith('R='):
                    root = Path(row[2:].strip())
            while answers < text.count('(yes/no)'):
                if answers == 4 and not tracks:
                    # V3 question 1 is waiting: the gate is finished and native has not started.
                    snapshot = dict(boot_gate=(boot / 'BOOT_GATE/BOOT_GATE.json').is_file(),
                                    serve_ready=(boot / 'SERVE_READY.json').is_file(),
                                    native_log=(root / 'native.log').exists(),
                                    native_config=(root / 'P3_SESSION_CONFIG.json').exists(),
                                    udp_10000=[r for r in subprocess.run(['ss', '-uanp'], capture_output=True,
                                               text=True).stdout.splitlines() if ':10000 ' in r])
                    order.append(dict(step='before_v3_answers', **snapshot))
                    tracks['pre'] = track(model, boot / 'A2_TRACK_pre.json', 'read', '--expect', 'off', '--k', '2')
                    tracks['set'] = track(model, boot / 'A2_TRACK_ON_set.json', 'set', '--mode', 'on', '--k', '2')
                    order.append(dict(step='a2_track', native_log=(root / 'native.log').exists()))
                answers += 1
                os.write(master, b'yes\n')
        rc = proc.wait(timeout=90)
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=85)
        os.close(master)
    tracks['post'] = track(model, boot / 'A2_TRACK_ON_post.json', 'read', '--expect', 'on', '--k', '2')
    model.close()
    judge = boot / 'A2_JUDGE_SHIM.json'
    j = subprocess.run([PY, '-B', str(HERE / 'a2_session_judge.py'), '--session', 'on', str(root), '--gate', 'on',
                        '--min-sense', '1', '--output', str(judge)], capture_output=True, text=True)
    cfg = read(root / 'TDM_CONFIG.json')
    tdm = read(root / 'TDM_RECEIPT.json')
    sums = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot).returncode
    a2_build = SUB / 'results/a2_host_001/tdm/BUILD_RECEIPT.json'
    checks = dict(
        supervisor_exit_0=rc == 0, answers_8=answers == 8,
        boot_named_for_image='_P3PDUA_A2_boot' in boot.name,
        k1_fixture_copied=sha(boot / 'put_K1.json') == sha(FIXTURE),
        gate_before_track=order[0]['boot_gate'] and order[0]['serve_ready'],
        native_not_started_before_answers=not order[0]['native_log'] and not order[0]['native_config']
                                          and not order[1]['native_log'],
        no_udp_10000_listener_before_answers=not order[0]['udp_10000'],
        track_pre_off=tracks['pre']['verdict'] == 'PASS', track_set_on=tracks['set']['verdict'] == 'PASS',
        track_post_on=tracks['post']['verdict'] == 'PASS',
        image_in_config=cfg.get('image') == 'P3PDUA_A2',
        a2_native_selected=cfg['build']['path'] == str(a2_build) and cfg['build']['sha256'] == sha(a2_build),
        session_ended=tdm['end_reason'] == 'SECONDS_LIMIT' and str(tdm['rx_enabled_after']).lower() == 'false',
        judge_reads_session=j.returncode == 0, sha256sums=sums == 0)
    result = dict(schema='A2_SHIM_DRYRUN_V1', status='PASS' if all(checks.values()) else 'FAIL', checks=checks,
                  scope='OFFLINE_SHIM demo-day and a loopback TRACK_CFG model; no board, no RF.',
                  boot=str(boot), root=str(root), order=order, a2_track=tracks, judge=dict(stdout=j.stdout.strip(), receipt=str(judge)),
                  tdm=dict(end_reason=tdm['end_reason'], sense=tdm.get('rd_maps'), degraded=tdm.get('degraded'),
                           usage=tdm.get('usage', {}).get('used')),
                  native_build=cfg['build'], terminal_tail=text[-800:])
    with out.open('x') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(result['status'], json.dumps(checks), flush=True)
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
