"""Score the offline re-decodes (read-only on the sessions). The expected TB SHA is read only here, after decoding.

Per live w1 failure: the w1 control (must fail again offline), then candidates r1, r2, r3 in selection order; the
re-decode stops at the first CRC pass ("含重解"). A pass counts as recovered only if the decoded TB SHA-256 equals the
event's expected_tb_sha256 (a CRC pass with another TB would be a false pass; counted separately).
Time per attempt = MATLAB wall time of one helix_host_backend call (includes its public_phy load and build_decoder)
and, for reference, the live persistent-worker decode time of this burst's w1 (job.begin -> job.end in the live
decode proof's PERSISTENT_EVENTS.json, i.e. without the per-call setup).
Writes OUT_DIR/REDECODE.json and OUT_DIR/attempts.tsv (mode 'x').
Usage: evaluate.py SELECTION.json WORK_DIR OUT_DIR
"""
import csv
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

load = lambda p: json.loads(Path(p).read_text())
STOP_AFTER = 5  # demo_prep_005 CRC_FAILURE_LIMIT, unchanged; only evaluated here


def live_decode_ms(event):
    with zipfile.ZipFile(event['decoder_proof']['path']) as z:
        ev = json.loads(z.read('analysis/split7_2x/PERSISTENT_EVENTS.json'))['events']
    t = {e['label']: int(e['monotonic_ns']) for e in ev}
    return (t['job.end'] - t['job.begin']) / 1e6 if 'job.begin' in t and 'job.end' in t else None


def max_run(flags):
    run = best = 0
    for f in flags:
        run = run + 1 if f else 0
        best = max(best, run)
    return best


def main(selection, work, out):
    sel, work, out = load(selection), Path(work), Path(out)
    results = Path(selection).resolve().parents[1]
    times = {r['name']: r for r in load(work / 'TIMES.json')['rows']}
    rows, per = [], []
    for item in sel['items']:
        root = results / item['session']
        event = load(root / 'events' / f"{int(item['event'].split('_')[1]):04d}.json")
        expected = event['joint']['expected_tb_sha256']
        live_ms = live_decode_ms(event)
        res = dict(session=item['session'], event=item['event'], burst=item['burst'], windows=item['windows'],
                   select_ms=item['select_ms'], live_w1_decode_ms=live_ms, tries=[])
        for a in item['attempts']:
            name = Path(a['path']).stem
            s = load(work / name / 'backend_summary.json')['packets'][0]
            tb = (s.get('decoded_tb') or {}).get('sha256')
            r = dict(tag=a['tag'], position=a['position'], dmrs_snr_db=a['dmrs_snr_db'], crc_pass=bool(s.get('crc_pass')),
                     tb_sha_ok=bool(s.get('crc_pass')) and tb == expected, status=s.get('status'),
                     evm_pct=s.get('evm_rms_percent'), call_s=round(times[name]['seconds'], 3))
            rows.append(dict(session=item['session'][-19:], burst=item['burst'], **r))
            res['tries'].append(r)
        w1 = res['tries'][0]
        assert w1['tag'] == 'w1'
        cands = res['tries'][1:]
        used, recovered, false_pass = [], False, False
        for c in cands:
            used.append(c)
            if c['crc_pass']:
                recovered, false_pass = c['tb_sha_ok'], not c['tb_sha_ok']
                break
        res.update(w1_offline_crc=w1['crc_pass'], recovered=recovered, false_pass=false_pass,
                   attempts_used=len(used), recovered_by=used[-1]['tag'] if recovered else None,
                   extra_offline_s=round(sum(c['call_s'] for c in used), 3),
                   extra_live_estimate_ms=round(item['select_ms'] + len(used) * live_ms, 1) if live_ms else None,
                   any_candidate_pass=sum(c['crc_pass'] for c in cands))
        per.append(res)
    # Session-level CRC streams: only w1 (live) and with re-decode, kept apart.
    sessions = {}
    for name in dict.fromkeys(i['session'] for i in sel['items']):
        root = results / name
        evs = [load(p) for p in sorted((root / 'events').glob('*.json'))]
        evs = [e for e in evs if e.get('role') == 'JOINT' and e.get('crc') in (True, False)]
        a = load(root / 'authorizations/initial.json')
        t0 = int(a['deadline_ns']) - int(a['seconds']) * 10**9
        fixed = {(r['event']) for r in per if r['session'] == name and r['recovered']}
        tt = [(load(Path(e['receipt']['path']))['start_ns']) for e in evs]
        t = [(int(x) - t0) / 1e9 for x in tt]
        w1_fail = [e['crc'] is False for e in evs]
        re_fail = [e['crc'] is False and e['name'] not in fixed for e in evs]
        last = max(t) - 60
        sessions[name] = dict(
            crc_n=len(evs),
            only_w1=dict(fail=sum(w1_fail), max_consecutive=max_run(w1_fail), would_stop=max_run(w1_fail) >= STOP_AFTER),
            with_redecode=dict(fail=sum(re_fail), max_consecutive=max_run(re_fail), would_stop=max_run(re_fail) >= STOP_AFTER),
            last_60s=dict(from_s=round(last, 2), crc_n=sum(x >= last for x in t),
                          only_w1_fail=sum(f for f, x in zip(w1_fail, t) if x >= last),
                          with_redecode_fail=sum(f for f, x in zip(re_fail, t) if x >= last)),
            note='only bursts the live session actually sent are counted (BOOT09 joint stopped at its 5th consecutive w1 failure; what would have followed is unknown)')
    n = len(per)
    summary = dict(failures=n, w1_offline_failed_again=sum(not r['w1_offline_crc'] for r in per),
                   recovered=sum(r['recovered'] for r in per), false_pass=sum(r['false_pass'] for r in per),
                   recovered_by={k: sum(r['recovered_by'] == k for r in per) for k in ('r1', 'r2', 'r3')},
                   candidates_tried=sum(len(r['tries']) - 1 for r in per),
                   candidates_passing=sum(r['any_candidate_pass'] for r in per),
                   candidate_pass_tb_ok=sum(t['tb_sha_ok'] for r in per for t in r['tries'][1:]),
                   offline_call_s=dict(median=float(np.median([t['call_s'] for r in per for t in r['tries']])),
                                       max=float(max(t['call_s'] for r in per for t in r['tries']))),
                   live_w1_decode_ms=dict(median=float(np.median([r['live_w1_decode_ms'] for r in per if r['live_w1_decode_ms']])),
                                          max=float(max(r['live_w1_decode_ms'] for r in per if r['live_w1_decode_ms']))),
                   select_ms=dict(median=float(np.median([r['select_ms'] for r in per])), max=float(max(r['select_ms'] for r in per))),
                   extra_live_estimate_ms=dict(median=float(np.median([r['extra_live_estimate_ms'] for r in per])),
                                               max=float(max(r['extra_live_estimate_ms'] for r in per))))
    out.mkdir(parents=True, exist_ok=True)
    (out / 'REDECODE.json').open('x').write(json.dumps(dict(schema='HELIX_JOINT_REDECODE_V1', rule=__doc__, summary=summary,
                                                           sessions=sessions, failures=per), indent=1) + '\n')
    with (out / 'attempts.tsv').open('x', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), delimiter='\t')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(summary, indent=1))
    for k, v in sessions.items():
        print(k[-30:], v)


main(*sys.argv[1:4])
