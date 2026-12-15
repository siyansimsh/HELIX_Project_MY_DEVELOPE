"""OTA demo session summary in the format of the 12/14 BOOT02 line (read only, offline).

usage: demo_summary.py OUT.json RUN_DIR [RUN_DIR ...]
Per run: JPEG / RD / DEGRADED (split by role and delivery), CRC, empty bursts, publication age and
interval (the same formulas as scripts/demo-day summary()), SENSE window census, and the dashboard
waterfall gaps (ota_live.Live, the dashboard's own code) for the final 60-row view and the whole run.
"""
import collections
import json
import sys
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(SUB/'results/demo_prep_003')]
import ota_live  # noqa: E402


def load(p):
    return json.loads(Path(p).read_text())


def dist(values):
    if not values:
        return None
    v = sorted(values)
    i = .95*(len(v)-1)
    a = int(i)
    p95 = v[a]+(i-a)*(v[min(a+1, len(v)-1)]-v[a])
    return dict(n=len(v), mean=round(sum(v)/len(v), 3), p95=round(p95, 3), max=round(max(v), 3))


def summarise(root):
    root = Path(root)
    t = load(root/'TDM_RECEIPT.json')
    timing = load(root/'TIMING.json') if (root/'TIMING.json').is_file() else {}
    pubs = load(root/'PUBLICATIONS.json')['events']
    events = {p['number']: load(root/'events'/f"{p['number']:04d}.json") for p in pubs}
    ok = [p['published_ns'] for p in pubs if p['role'] == 'COMM' and events[p['number']].get('delivery') == 'FRAME_COMPLETE']
    kinds = collections.Counter(f"{e['role']} {e.get('delivery') or '-'}" for e in events.values() if e['state'] == 'DEGRADED')
    census = collections.Counter()
    for f in sorted((root/'p3_run').glob('Burst_*/WINDOWS.json')):
        w = load(f)
        if w['role'] == 'SENSE':
            census['bursts'] += 1
            census['requested'] += int(w['requested'])
            census['stamps'] += int(w['stamp_count'])
            census['missing_iq'] += int(w['missing_iq'])
            census['full'] += int(w['stamp_count']) == int(w['requested']) and not int(w['missing_iq'])
            census['empty'] += w.get('empty_burst') in (True, 'true')
    live = ota_live.Live(root)
    last = max(events)
    final = live.view(last)['waterfall']['rows']
    whole = collections.Counter()
    for e in live.sense_events(last):
        r = live.burst(e)['reason']
        whole['drawn' if r is None else r.split()[0]] += 1
    demo = t.get('ota_demo', {})
    return dict(
        end_reason=t['end_reason'], elapsed_s=round(t['elapsed_s'], 1), usage=t['usage']['used'],
        jpeg=t['jpeg_frames'], rd=t['rd_maps'], degraded=t['degraded'], degraded_by_kind=dict(kinds),
        replaced_before_taken=t['replaced_before_taken'], crc=demo.get('crc'),
        empty_bursts=[f"#{e['burst']} {e['role']}" for e in demo.get('empty_bursts', [])],
        age_s=dist(timing.get('jpeg_ingress_to_publication_s', [])),
        age_unmatched=len(timing.get('age_unmatched_frame_ids', [])),
        interval_all_s=dist([(b-a)/1e9 for a, b in zip(ok, ok[1:])]),
        interval_warm_s=dist(timing.get('jpeg_intervals_s', [])),
        sense_census=dict(census, missing_pct=round(100*(census['requested']-census['stamps'])/census['requested'], 2)),
        waterfall_final=dict(rows=len(final), gaps=sum(1 for r in final if r.get('gap')),
                             empty=sum(1 for r in final if r.get('gap') == 'EMPTY_BURST')),
        waterfall_whole=dict(whole),
        rx_enabled_after=t['rx_enabled_after'])


if __name__ == '__main__':
    out = {Path(r).name: summarise(r) for r in sys.argv[2:]}
    with open(sys.argv[1], 'x') as f:
        json.dump(dict(schema='OTA_DEMO_SUMMARY_V1', runs=out), f, ensure_ascii=False, indent=1)
    for name, s in out.items():
        print(name[-40:])
        for k, v in s.items():
            print(f'  {k}: {v}')
