"""Speed comparison of the alternating loopback sessions (12/24 entries vs --tuned): measured values only.

Per run (runs/<label>/session, OFFLINE_SHIM, file producer posting the next JPEG 1.0 s after the encoder takes one):
  image_interval_s   gaps between successive FRAME_COMPLETE publications (published_ns, CLOCK_MONOTONIC); the first
                     gap is dropped (warm), as joint_v1_impl_20261223_001/scripts/analyze.py does;
  phone_to_display_s published_ns of the FRAME_COMPLETE event minus host_received_monotonic_ns of the same camera
                     frame (ingress/camera/<source>/<frame>/FRAME.json, same clock); the frame is matched by frame_id and
                     its JPEG SHA-256 must agree (JOINT: joint.jpeg_sha256; COMM: decoded frame sha256);
  rd_interval_s      gaps between RD map publications (warm);
  stages             STAGES.jsonl per role, COMPLETE events: median and p95 (nearest rank) of each *_ms key;
  cpu_busy           host CPU busy share over the session (SYSTEM.jsonl /proc/stat samples, first to last).
Pooled per entry and schedule: every interval / latency / stage value of the repeated runs together.
Usage: speed_analysis.py OUT_JSON LABEL [LABEL ...]   (OUT_JSON written with mode 'x')
"""
import json
import math
from pathlib import Path
import statistics
import sys

RUNS = Path(__file__).resolve().parents[1] / 'runs'
NS = 1e9
KEYS = ('encode_ms', 'encode_end_to_job_ms', 'job_to_burst_start_ms', 'upload_ms', 'capture_ms', 'identity_ms',
        'rd_ms', 'decode_ms', 'redecode_extra_ms', 'motion_ms', 'rd_decode_wall_ms', 'direct_path_ms', 'publish_ms',
        'capture_end_to_published_ms')


def load(p):
    return json.loads(Path(p).read_text())


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    q = lambda f: xs[min(len(xs) - 1, max(0, math.ceil(f * len(xs)) - 1))]
    return dict(n=len(xs), median=statistics.median(xs), p95=q(.95), max=xs[-1])


def run(label):
    base = RUNS / label
    root = base / 'session'
    pre = load(base / 'PRE.json')
    r = load(root / 'TDM_RECEIPT.json')
    pubs = load(root / 'PUBLICATIONS.json')['events']
    pub = {p['number']: p['published_ns'] for p in pubs}
    evs = [load(root / 'events' / f"{p['number']:04d}.json") for p in pubs]
    images = [e for e in evs if e.get('delivery') == 'FRAME_COMPLETE']
    maps = [e for e in evs if e['role'] in ('SENSE', 'JOINT') and (e.get('rd_source') or {}).get('event') == e['number']]
    gaps = lambda sel: [(b - a) / NS for a, b in zip([pub[e['number']] for e in sel], [pub[e['number']] for e in sel][1:])][1:]
    latency, unmatched = [], 0
    for e in images:
        frame = root / 'ingress/camera/tdm-file-producer' / f"{int(e['frame_id']):016d}" / 'FRAME.json'
        want = (e.get('joint') or {}).get('jpeg_sha256') or (e.get('frame') or {}).get('sha256')
        if not frame.is_file() or load(frame)['jpeg_sha256'] != want:
            unmatched += 1
            continue
        latency.append((pub[e['number']] - int(load(frame)['host_received_monotonic_ns'])) / NS)
    stages = [json.loads(l) for l in (root / 'STAGES.jsonl').open()]
    by_role = {}
    for role in ('JOINT', 'SENSE', 'COMM'):
        rows = [s for s in stages if s['role'] == role and s['state'] == 'COMPLETE']
        if rows:
            by_role[role] = dict(n=len(rows), **{k: [s.get(k) for s in rows] for k in KEYS
                                               if any(s.get(k) is not None for s in rows)})
    cpu = None
    samples = [json.loads(l) for l in (root / 'SYSTEM.jsonl').open()] if (root / 'SYSTEM.jsonl').is_file() else []
    if len(samples) >= 2:
        a, b = samples[0]['cpu_jiffies'], samples[-1]['cpu_jiffies']
        total = sum(b) - sum(a)
        idle = (b[3] + b[4]) - (a[3] + a[4])
        cpu = (total - idle) / total if total else None
    entry = Path(pre['entry']).parent.name
    return dict(label=label, entry=entry, schedule=load(root / 'TDM_CONFIG.json').get('schedule'),
                status=r['status'], end_reason=r['end_reason'], started_unix=pre['started_unix'],
                openblas_env=pre.get('openblas_env'), images=len(images), rd_maps=len(maps),
                image_interval_s=gaps(images), rd_interval_s=gaps(maps), phone_to_display_s=latency,
                unmatched_frames=unmatched, stages=by_role, cpu_busy=cpu,
                crc=dict(decoded=sum('crc' in e for e in evs), failed=sum(e.get('crc') is False for e in evs)))


def summary(rows):
    out = dict(runs=[x['label'] for x in rows], n_runs=len(rows),
               image_interval_s=stats(sum((x['image_interval_s'] for x in rows), [])),
               phone_to_display_s=stats(sum((x['phone_to_display_s'] for x in rows), [])),
               rd_interval_s=stats(sum((x['rd_interval_s'] for x in rows), [])),
               images=[x['images'] for x in rows], rd_maps=[x['rd_maps'] for x in rows],
               cpu_busy=[x['cpu_busy'] for x in rows], unmatched_frames=sum(x['unmatched_frames'] for x in rows),
               crc_failed=sum(x['crc']['failed'] for x in rows), end_reasons=[x['end_reason'] for x in rows], stages={})
    for role in ('JOINT', 'SENSE', 'COMM'):
        keys = sorted({k for x in rows for k in x['stages'].get(role, {}) if k != 'n'})
        if keys:
            out['stages'][role] = {k: stats(sum((x['stages'].get(role, {}).get(k, []) for x in rows), [])) for k in keys}
    return out


if __name__ == '__main__':
    out, labels = Path(sys.argv[1]), sys.argv[2:]
    rows = [run(l) for l in labels]
    groups = {}
    for x in rows:
        groups.setdefault(f"{x['entry']}|{x['schedule']}", []).append(x)
    record = dict(schema='JOINT_TUNED_SPEED_V1', definitions=__doc__,
                  per_run=[{k: (stats(v) if k in ('image_interval_s', 'rd_interval_s', 'phone_to_display_s') else
                                {r: {kk: (stats(vv) if isinstance(vv, list) else vv) for kk, vv in d.items()}
                                 for r, d in v.items()} if k == 'stages' else v)
                            for k, v in x.items()} for x in rows],
                  pooled={k: summary(v) for k, v in sorted(groups.items())})
    with out.open('x') as f:
        json.dump(record, f, indent=1, ensure_ascii=False)
    f = lambda s: '—' if not s else f"{s['median']:.3f}/{s['p95']:.3f} (n={s['n']})"
    for k, s in record['pooled'].items():
        print(k, 'runs', s['runs'], 'img', f(s['image_interval_s']), 'p2d', f(s['phone_to_display_s']),
              'rd', f(s['rd_interval_s']), 'cpu', [round(c, 3) for c in s['cpu_busy'] if c is not None],
              'unmatched', s['unmatched_frames'], 'crcfail', s['crc_failed'])
        for role, d in s['stages'].items():
            print('   ', role, ' '.join(f"{kk}={v['median']:.0f}/{v['p95']:.0f}" for kk, v in d.items() if v))
