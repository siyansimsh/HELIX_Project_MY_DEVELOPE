"""Fault-test outcomes of the final demo_prep_007 loopback runs (runs/f5_*), read only. Usage: fault_summary.py OUT_JSON"""
import glob
import json
import os
from pathlib import Path
import sys

RUNS = Path(__file__).resolve().parents[1] / 'runs'
LABELS = {'f5_INJ': 'w1 corrupt (bursts 3,4,12), window 10 of burst 6 missing, burst 8 empty, burst 10 without w1',
          'f5_CRC5': 'w1 corrupt in bursts 2..6 (5 consecutive w1 failures)',
          'f5_ALLBAD': 'every window of bursts 2..6 corrupt',
          'f5_STOP': 'operator STOP (SIGINT) at 20 s',
          'f5_RENEW': 'renewal yes, then no, then STOP',
          'f5_SYNC': 'session-end syncfs returns EIO'}
rows = []
for label, what in LABELS.items():
    s = RUNS / label / 'session'
    r = json.loads((s / 'TDM_RECEIPT.json').read_text())
    du = json.loads((s / 'DURABILITY.json').read_text())
    nat = json.loads((s / 'p3_run/P3_SESSION_RECEIPT.json').read_text())
    j = json.loads((s / 'JOINT_SUMMARY.json').read_text())
    ev = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(s / 'events/*.json')))]
    rows.append(dict(
        label=label, scenario=what, status=r['status'], end_reason=r['end_reason'],
        exit_code=json.loads((RUNS / label / 'POST.json').read_text())['rc'],
        native=dict(status=nat['status'], end_reason=nat.get('end_reason'), durability=nat.get('durability')),
        syncfs=du['syncfs']['status'], syncfs_errno=du['syncfs']['errno'], crc_split=j.get('crc_split'),
        redecoded=[dict(name=e['name'], crc_w1=e.get('crc_w1'), crc=e.get('crc'), window=e.get('decode_window'),
                        attempts=e.get('decode_attempts')) for e in ev if e.get('redecode')],
        not_passed=[dict(name=e['name'], comm=e.get('comm_state'), rd=e.get('rd_state'), delivery=e.get('delivery'))
                    for e in ev if e.get('role') == 'JOINT' and e.get('comm_state') != 'CRC_PASS'],
        authorizations=sorted(os.path.basename(p) for p in glob.glob(str(s / 'authorizations/*'))),
        stop_request=(s / 'STOP_REQUEST.json').is_file(), end=(s / 'END.json').is_file()))
with open(sys.argv[1], 'x') as f:
    json.dump(dict(schema='JOINT_TUNED_FAULTS_V1', entry='demo_prep_007 (final code)', runs=rows), f, indent=1)
for x in rows:
    print(x['label'], x['status'], x['end_reason'], x['exit_code'], x['syncfs'], len(x['redecoded']), len(x['not_passed']))
