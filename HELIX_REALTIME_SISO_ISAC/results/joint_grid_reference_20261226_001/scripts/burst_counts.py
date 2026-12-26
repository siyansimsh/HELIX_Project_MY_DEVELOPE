"""Burst kinds, slots per burst and CRC of the 12/24 BOOT11 joint and tdm sessions, recomputed from the session files
(read only): RF_RESERVATIONS.tsv (role, copies = slots of that burst, cumulative grids), p3_run/Burst_N/BURST.json and
WINDOWS.json (what the native received), events/*.json (host decode verdict) and, for an independent check of a CRC pass,
the sent content: JOINT rx_tb_sha == joint.expected_tb_sha256; COMM decoded JPEG sha256 (image_source) == the encoded
frame's jpeg_sha256 (JOB_N.json -> ENCODE_JOB receipt). USAGE / TDM_RECEIPT totals are compared, not used as input.
Usage: burst_counts.py OUT_JSON   (mode 'x')
"""
import collections
import csv
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
SESSIONS = dict(joint=R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954',
                tdm=R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117176866981905')


def load(p):
    return json.loads(Path(p).read_text())


def session(root):
    res = list(csv.DictReader(open(root / 'RF_RESERVATIONS.tsv'), delimiter='\t'))
    grids = 0
    for r in res:                                    # cumulative grids column must add up burst by burst
        grids += int(r['copies'])
        if int(r['grids']) != grids:
            raise SystemExit(f'{root.name}: grids column at burst {r["burst"]}')
    burst_role = {int(r['burst']): r['role'] for r in res}
    ev = {}
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e.get('receipt'):
            ev[int(Path(e['receipt']['path']).parent.name[6:])] = e
    folders = sorted(int(d.name[6:]) for d in (root / 'p3_run').iterdir() if d.name.startswith('Burst_'))
    unreserved = [b for b in folders if b not in burst_role]
    unreserved_files = sum(1 for b in unreserved for f in (root / 'p3_run' / f'Burst_{b}').rglob('*') if f.is_file())
    out = {}
    for role in sorted(set(burst_role.values())):
        rs = [r for r in res if r['role'] == role]
        row = dict(reserved=len(rs), slots_per_burst=sorted({int(r['copies']) for r in rs}),
                   slots_total=sum(int(r['copies']) for r in rs), burst_json=0, native_complete=0,
                   windows_received=collections.Counter(), events=0, event_states=collections.Counter(),
                   crc_pass=0, crc_fail=0, not_decoded=0, crc_pass_content_match=0, no_event=[])
        for r in rs:
            b = int(r['burst'])
            f = root / 'p3_run' / f'Burst_{b}'
            if (f / 'BURST.json').is_file():
                bj = load(f / 'BURST.json')
                if bj['role'] != role:
                    raise SystemExit(f'{root.name}: burst {b} role')
                row['burst_json'] += 1
                row['native_complete'] += bj['status'] == 'COMPLETE'
                w = load(f / 'WINDOWS.json')
                row['windows_received'][int(w['raw_count'])] += 1
            e = ev.get(b)
            if e is None:
                row['no_event'].append(b)
                continue
            if e['role'] != role:
                raise SystemExit(f'{root.name}: event role of burst {b}')
            row['events'] += 1
            row['event_states'][e['state']] += 1
            if role == 'SENSE':
                continue
            if e.get('crc') is True:
                row['crc_pass'] += 1
                if role == 'JOINT':
                    row['crc_pass_content_match'] += e['rx_tb_sha'] == e['joint']['expected_tb_sha256']
                else:
                    job = load(root / f'JOB_{b}.json')
                    sent = load(job['encoded']['path'])['job']['frame']['jpeg_sha256']
                    row['crc_pass_content_match'] += (e.get('image_source') or {}).get('jpeg_sha256') == sent
            elif e.get('crc') is False:
                row['crc_fail'] += 1
            else:
                row['not_decoded'] += 1
                row.setdefault('not_decoded_reasons', []).append(dict(burst=b, comm_state=e.get('comm_state'),
                                                                     delivery=e.get('delivery')))
        row['windows_received'] = {str(k): v for k, v in sorted(row['windows_received'].items())}
        row['event_states'] = dict(row['event_states'])
        out[role] = row
    receipt = load(root / 'TDM_RECEIPT.json')
    return dict(session=root.name, roles=out, grids_total=grids, end_completed_jobs=load(root / 'END.json')['completed_jobs'], usage_total_grids=int(receipt['usage']['used']['total_grids']),
                receipt_joint=receipt.get('joint'), unreserved_empty_folders=dict(bursts=unreserved, files=unreserved_files))


def main(path):
    data = {k: session(v) for k, v in SESSIONS.items()}
    Path(path).open('x').write(json.dumps(data, indent=1, ensure_ascii=False))
    print(json.dumps(data, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
