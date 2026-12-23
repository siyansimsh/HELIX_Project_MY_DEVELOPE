"""Negative checks of the Joint V1 identity rules, loopback only (OFFLINE_SHIM native, no RF).

Each case runs demo_prep_005/demo.py's run() in this process with one deliberate fault in one job (or in
the RD reference), then checks the session's own records: who refused it, with which code, and that the
refused burst was never charged (no RF_RESERVATIONS row) and RX ended disabled.
  N1  JOINT whose grid is frame101 (valid camera receipt pinned)          native TDM_CAMERA_WAVEFORM
  N2  JOINT carrying the previous JOINT's grid with this burst's receipt   native TDM_CAMERA_WAVEFORM
  N3  JOINT whose (re-pinned) receipt lists two TBs                        native JOINT_ONE_TB
  N4  JOINT whose receipt pin has a wrong SHA-256                          native hash check
  N5  JOINT in a session without the joint config block (tdm schedule)    native TDM_JOB_IDENTITY
  N6  SENSE carrying a camera grid (frame101 pin kept for SENSE)           native TDM_SENSING_X
  N7  Host RD reference = the previous burst's grid                        Host 'RD reference identity'
Usage: native_negative.py CASE   (output runs/<CASE>/session, runs/<CASE>/CHECK.json)
"""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
sys.path.insert(0, str(R / 'demo_prep_005'))
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import demo  # noqa: E402
import joint  # noqa: E402
from helix_isac.storage import atomic_json, descriptor, load  # noqa: E402

FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
CASES = {
    'N1': ('joint', 'TDM_CAMERA_WAVEFORM'), 'N2': ('joint', 'TDM_CAMERA_WAVEFORM'), 'N3': ('joint', 'JOINT_ONE_TB'),
    'N4': ('joint', None), 'N5': ('tdm', 'TDM_JOB_IDENTITY'), 'N6': ('tdm', 'TDM_SENSING_X'),
    'N7': ('joint', 'RD reference identity'),
}


def main(case):
    schedule, expect = CASES[case]
    base = OUT / 'runs' / case
    base.mkdir(parents=True, exist_ok=False)
    root = base / 'session'
    seen = dict(JOINT=[], COMM=[], SENSE=[])
    target = {}
    original = joint.JointRadio.submit

    def submit(self, job):
        role = job['role']
        seen.setdefault(role, []).append(job)
        tampered = None
        if case == 'N1' and role == 'JOINT' and len(seen['JOINT']) == 1:
            tampered = dict(job, waveform=load(root / 'TDM_CONFIG.json')['waveform'])
        if case == 'N2' and role == 'JOINT' and len(seen['JOINT']) == 2:
            tampered = dict(job, waveform=seen['JOINT'][0]['waveform'])
        if case in ('N3', 'N4') and role == 'JOINT' and len(seen['JOINT']) == 1:
            enc = Path(job['encoded']['path'])
            if case == 'N3':
                rec = load(enc)
                rec['job']['waveforms'] = [rec['job']['waveforms'][0]] * 2
                fake = enc.with_name('NEGATIVE_N3_TWO_TB_' + enc.name)
                atomic_json(fake, rec)
                tampered = dict(job, encoded=descriptor(fake))
            else:
                tampered = dict(job, encoded=dict(job['encoded'], sha256='0' * 64))
        if case == 'N5' and role == 'COMM' and len(seen['COMM']) == 1:
            tampered = dict(job, role='JOINT')
        if case == 'N6' and role == 'SENSE' and seen['COMM']:
            tampered = dict(job, waveform=seen['COMM'][0]['waveform'])
        if tampered is not None:
            target.update(index=job['index'], role=job['role'], tampered_role=tampered['role'])
            job = tampered
        return original(self, job)

    joint.JointRadio.submit = submit
    if case == 'N7':
        previous = {}
        publish = joint.JointProducts.publish_joint

        def publish_joint(self, receipt, txn, b):
            if previous:
                target.update(index=int(b['burst']), role='JOINT', rd_reference='previous JOINT grid')
                txn = previous['txn']
            else:
                previous['txn'] = txn
            return publish(self, receipt, txn, b)
        joint.JointProducts.publish_joint = publish_joint
    argv = [str(root), '--schedule', schedule, '--seconds', '40', '--ota', '--ota-demo', '--ota-geometry',
            'loopback shim, no RF (joint v1 negative)', '--image', 'P3PDUA_A2', '--windows', '64', '--jpeg-tbs', '1',
            '--keep', '1000', '--disk-mib', '4096', '--port', '0']
    for f in FIXTURES[:3]:
        argv += ['--producer-jpeg', str(f)]
    result = demo.run(demo.parser().parse_args(argv))
    term = root / 'p3_run/P3_SESSION_RECEIPT.json'
    native = load(term) if term.is_file() else {}
    with (root / 'RF_RESERVATIONS.tsv').open() as stream:
        charged = [int(r['burst']) for r in csv.DictReader(stream, delimiter='\t')]
    error = (result.get('first_error') or '') + ' ' + (native.get('first_error') or '')
    checks = dict(
        tampered=bool(target),
        refused=result['status'] == 'FAULT' and (expect is None or expect in error),
        not_charged=bool(target) and target['index'] not in charged if case != 'N7' else True,
        rx_disabled=str(native.get('rx_enabled_after')).lower() == 'false')
    if case == 'N4':
        checks['refused'] = result['status'] == 'FAULT' and 'TDM_CAMERA' not in error and bool(error.strip())
    out = dict(case=case, schedule=schedule, expected=expect, target=target, status=result['status'],
               host_error=result.get('first_error'), native_error=native.get('first_error'),
               native_status=native.get('status'), charged_bursts=charged, checks=checks,
               verdict='PASS' if all(checks.values()) else 'FAIL')
    (base / 'CHECK.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(case, out['verdict'], checks, (native.get('first_error') or result.get('first_error') or '')[:160], flush=True)
    return out['verdict'] == 'PASS'


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1]) else 1)
