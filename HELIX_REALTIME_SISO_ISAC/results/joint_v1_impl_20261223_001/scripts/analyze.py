"""Joint V1 loopback analysis: A/B (T1,T2 tdm vs J1,J2 joint), stage times (item D), disk per burst (item E).

Clock: published_ns in PUBLICATIONS.json (CLOCK_MONOTONIC). 'warm' drops the first interval of each series (as
002c/audit.py and TIMING.json do). Before-quota: only publications before the first *_QUOTA_EXHAUSTED note in
ROLE_SCHEDULER.jsonl (native SENSE/COMM quota = 1 per second of authorization).
Output: ANALYSIS.json (and a printed table).
"""
import csv
import json
import math
import os
from pathlib import Path
import statistics
import sys

OUT = Path(__file__).resolve().parents[1]
RUNS = OUT / 'runs'
NS = 1e9


def load(p):
    return json.loads(Path(p).read_text())


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    q = lambda f: xs[min(len(xs) - 1, max(0, math.ceil(f * len(xs)) - 1))]
    return dict(n=len(xs), median=statistics.median(xs), mean=statistics.fmean(xs), p95=q(.95), max=xs[-1])


def du(path):
    seen, total = set(), 0
    for dirpath, dirs, files in os.walk(path):
        for name in [*dirs, *files]:
            st = os.lstat(os.path.join(dirpath, name))
            if (st.st_dev, st.st_ino) in seen:
                continue
            seen.add((st.st_dev, st.st_ino))
            total += max(st.st_size, st.st_blocks * 512)
    return total


def session(label):
    root = RUNS / label / 'session'
    r = load(root / 'TDM_RECEIPT.json')
    pubs = load(root / 'PUBLICATIONS.json')['events']
    pub = {p['number']: p['published_ns'] for p in pubs}
    evs = [load(root / 'events' / f"{p['number']:04d}.json") for p in pubs]
    quota = None
    log = root / 'ROLE_SCHEDULER.jsonl'
    if log.is_file():
        for line in log.open():
            row = json.loads(line)
            if row['reason'].endswith('_QUOTA_EXHAUSTED'):
                quota = row['monotonic_ns']
                break
    t0 = min(pub.values())
    images = [e for e in evs if e.get('delivery') == 'FRAME_COMPLETE']
    maps = [e for e in evs if e['role'] in ('SENSE', 'JOINT') and (e.get('rd_source') or {}).get('event') == e['number']]
    def gaps(sel, until=None):
        t = [pub[e['number']] for e in sel if until is None or pub[e['number']] < until]
        g = [(b - a) / NS for a, b in zip(t, t[1:])]
        return g[1:]
    span_q = ((quota or max(pub.values())) - t0) / NS
    bursts = [e for e in evs if e['role'] in ('SENSE', 'JOINT', 'COMM') and e.get('receipt')]
    crc = [e for e in evs if 'crc' in e]
    stages = [json.loads(l) for l in (root / 'STAGES.jsonl').open()] if (root / 'STAGES.jsonl').is_file() else []
    keys = ('encode_ms', 'encode_end_to_job_ms', 'job_to_burst_start_ms', 'upload_ms', 'capture_ms', 'identity_ms',
            'rd_ms', 'decode_ms', 'direct_path_ms', 'publish_ms', 'capture_end_to_published_ms')
    by_role = {}
    for role in ('JOINT', 'SENSE', 'COMM'):
        rows = [s for s in stages if s['role'] == role and s['state'] == 'COMPLETE']
        if rows:
            by_role[role] = {k: stats([s.get(k) for s in rows]) for k in keys if any(s.get(k) is not None for s in rows)}
            by_role[role]['n'] = len(rows)
    fb = [e for e in evs if e['role'] == 'SENSE' and e.get('joint_fallback')]
    js = [e for e in evs if e['role'] == 'JOINT']
    out = dict(label=label, schedule=load(root / 'TDM_CONFIG.json').get('schedule'), status=r['status'], end_reason=r['end_reason'],
               native_used=r['usage']['used'], native_limits=r['usage']['limits'],
               publication_span_s=(max(pub.values()) - t0) / NS, quota_exhausted_at_s=(quota - t0) / NS if quota else None,
               images=len(images), rd_maps=len(maps),
               image_interval_warm_s=stats(gaps(images)), rd_interval_warm_s=stats(gaps(maps)),
               image_interval_before_quota_s=stats(gaps(images, quota)), rd_interval_before_quota_s=stats(gaps(maps, quota)),
               image_rate_before_quota_hz=len([e for e in images if quota is None or pub[e['number']] < quota]) / span_q,
               rd_rate_before_quota_hz=len([e for e in maps if quota is None or pub[e['number']] < quota]) / span_q,
               crc=dict(decoded=len(crc), failed=sum(e['crc'] is False for e in crc)),
               degraded=dict(events=len(bursts), degraded=sum(e['state'] == 'DEGRADED' for e in bursts)),
               joint=len(js), fallback_sense=len(fb), fallback_share=len(fb) / (len(js) + len(fb)) if js or fb else None,
               same_burst_frames=sum(1 for e in js if e.get('delivery') == 'FRAME_COMPLETE' and e.get('same_burst')),
               stages=by_role, session_bytes=du(root), storage_peak=r.get('storage_peak_observed'),
               disk_limit=r.get('disk_limit_bytes'),
               rf_bursts=int(r['usage']['used']['sensing_bursts']) + (0 if js else int(r['usage']['used']['communication_tbs'])))
    return out


def regression(rows):
    xs = [r['joint'] + r['fallback_sense'] for r in rows]
    ys = [r['session_bytes'] for r in rows]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return dict(points=[dict(label=r['label'], bursts=x, bytes=y) for r, x, y in zip(rows, xs, ys)],
                bytes_per_burst=slope, fixed_bytes=my - slope * mx,
                max_bytes_per_burst=max(y / x for x, y in zip(xs, ys) if x))


if __name__ == '__main__':
    labels = sys.argv[1:] or ['T1', 'J1', 'T2', 'J2']
    res = {l: session(l) for l in labels if (RUNS / l / 'session/TDM_RECEIPT.json').is_file()}
    extra = [l for l in ('INJ', 'RENEW', 'CRC5') if (RUNS / l / 'session/TDM_RECEIPT.json').is_file()]
    joint_rows = [r for r in res.values() if r['schedule'] == 'joint'] + [session(l) for l in extra]
    reg = regression(joint_rows) if len(joint_rows) >= 2 else None
    tdm_rows = [r for r in res.values() if r['schedule'] == 'tdm']
    out = dict(runs=res, disk_joint=reg,
               disk_tdm=[dict(label=r['label'], rf_bursts=r['rf_bursts'], bytes=r['session_bytes']) for r in tdm_rows])
    (OUT / 'ANALYSIS.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    for l, r in res.items():
        f = lambda s: '—' if not s else f"{s['median']:.3f}/{s['p95']:.3f} (n={s['n']})"
        print(l, r['schedule'], r['end_reason'], 'quota@', r['quota_exhausted_at_s'], 'img', f(r['image_interval_warm_s']),
              'rd', f(r['rd_interval_warm_s']), 'imgQ', f(r['image_interval_before_quota_s']), 'rdQ', f(r['rd_interval_before_quota_s']),
              'fb', r['fallback_sense'], r['fallback_share'], 'crc', r['crc'], 'deg', r['degraded'], 'bytes', r['session_bytes'])
    if reg:
        print('disk joint per burst', round(reg['bytes_per_burst']), 'fixed', round(reg['fixed_bytes']), 'max', round(reg['max_bytes_per_burst']))
