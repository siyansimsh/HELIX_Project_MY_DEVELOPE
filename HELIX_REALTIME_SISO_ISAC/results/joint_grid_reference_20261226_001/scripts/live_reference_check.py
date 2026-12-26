"""Which grid did the live 12/24 BOOT11 joint session use as the RD reference? (read only)

For every maps/JOINT_NNNN/POLARITY.json written live by demo_prep_005 joint.py, compare its tx_sha256 (the grid compute()
used as the reference) and joint_reference.waveform.sha256 with: the burst's own transmitted grid (event joint.waveform),
frame101 (TDM_CONFIG waveform) and the previous JOINT burst's grid.
Usage: live_reference_check.py OUT_JSON   (mode 'x')
"""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
JOINT = R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954'


def load(p):
    return json.loads(Path(p).read_text())


def main(path):
    f101 = load(JOINT / 'TDM_CONFIG.json')['waveform']['sha256']
    events = {e['name']: e for e in (load(p) for p in sorted((JOINT / 'events').glob('*.json')))}
    joint = sorted((e for e in events.values() if e['role'] == 'JOINT'), key=lambda e: e['joint']['burst'])
    prev = {e['name']: (joint[i - 1]['joint']['waveform_sha256'] if i else None) for i, e in enumerate(joint)}
    rows = []
    for meta_path in sorted((JOINT / 'maps').glob('JOINT_*/POLARITY.json')):
        name = meta_path.parent.name
        m, e = load(meta_path), events[name]
        own = e['joint']['waveform_sha256']
        ref = m['joint_reference']['waveform']['sha256']
        rows.append(dict(map=name, burst=e['joint']['burst'], tx_equals_own=m['tx_sha256'] == own,
                         joint_reference_equals_own=ref == own, tx_equals_f101=m['tx_sha256'] == f101,
                         tx_equals_previous=m['tx_sha256'] == prev[name], rd_state=e.get('rd_state')))
    other = sorted(p.name for p in (JOINT / 'maps').iterdir() if not p.name.startswith('JOINT_'))
    out = dict(session=JOINT.name, joint_maps=len(rows), tx_equals_own=sum(r['tx_equals_own'] for r in rows),
               joint_reference_equals_own=sum(r['joint_reference_equals_own'] for r in rows),
               tx_equals_f101=sum(r['tx_equals_f101'] for r in rows),
               tx_equals_previous=sum(r['tx_equals_previous'] for r in rows),
               joint_events=len(joint), joint_events_rd_complete=sum(e.get('rd_state') == 'COMPLETE' for e in joint),
               other_maps=other, rows=rows)
    Path(path).open('x').write(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
