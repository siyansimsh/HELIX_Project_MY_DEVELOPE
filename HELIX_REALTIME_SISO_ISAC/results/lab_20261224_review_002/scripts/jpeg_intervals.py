"""JPEG publication intervals per session with session time, optionally cut at a time (read-only, exploratory).

JPEG publication = PUBLICATIONS.json event whose events/<number>.json has delivery FRAME_COMPLETE (role COMM or JOINT).
Warm intervals = adjacent JPEG publications, dropping the first interval (as TIMING.json jpeg_intervals_s: n = JPEGs - 2);
the script checks that, without a cut, its mean and count reproduce TIMING.json jpeg_interval_s.
Session time t = published_ns - (authorizations/initial.json deadline_ns - seconds).
Usage: jpeg_intervals.py OUT_JSON SESSION_ROOT[:CUT_S] ...
"""
import json
import sys
from pathlib import Path

import numpy as np

load = lambda p: json.loads(Path(p).read_text())


def one(root, cut=None):
    a = load(root / 'authorizations/initial.json')
    t0 = int(a['deadline_ns']) - int(a['seconds']) * 10**9
    pubs = load(root / 'PUBLICATIONS.json')['events']
    times = []
    for e in pubs:
        p = root / 'events' / f"{e['number']:04d}.json"
        if e['role'] in ('COMM', 'JOINT') and p.is_file() and load(p).get('delivery') == 'FRAME_COMPLETE':
            times.append((int(e['published_ns']) - t0) / 1e9)
    full = np.diff(times)[1:]
    ref = load(root / 'TIMING.json').get('jpeg_interval_s', {})
    out = dict(jpegs=len(times), warm_n=int(len(full)), warm_mean=round(float(full.mean()), 3) if len(full) else None,
               timing_json=dict(n=ref.get('n'), mean=round(ref['mean'], 3) if ref.get('mean') is not None else None),
               reproduces_timing=bool(len(full) == ref.get('n') and ref.get('mean') is not None
                                      and abs(full.mean() - ref['mean']) < 1e-6))
    if cut is not None:
        kept = [t for t in times if t < cut]
        part = np.diff(kept)[1:]
        out['cut_s'] = cut
        out['cut'] = dict(jpegs=len(kept), warm_n=int(len(part)), mean=round(float(part.mean()), 3),
                          p95=round(float(np.percentile(part, 95)), 3), max=round(float(part.max()), 3))
    else:
        out['p95'] = round(float(np.percentile(full, 95)), 3) if len(full) else None
    return out


def main(out, items):
    res = {}
    for it in items:
        path, _, cut = it.partition(':')
        root = Path(path).resolve()
        res[root.name] = r = one(root, float(cut) if cut else None)
        print(root.name[-44:], r)
    Path(out).open('x').write(json.dumps(res, indent=1, ensure_ascii=False) + '\n')


main(sys.argv[1], sys.argv[2:])
