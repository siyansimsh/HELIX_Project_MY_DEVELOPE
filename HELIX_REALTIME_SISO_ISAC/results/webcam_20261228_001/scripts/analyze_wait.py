"""--joint-image-wait (12/29): burst mix, fallback timing, SENSE quota and the dashboard source line per run.
Measured values only; nothing in a session is written. Complements analyze.py (intervals and latency).

Per run (session/; Host CLOCK_MONOTONIC throughout):
  bursts            native p3_run/Burst_*/BURST.json: role, start_ns. In a joint session every native SENSE burst is
                    the fixed-grid fallback (demo.py joint_cycle), so fallback = SENSE bursts there.
  fallback split    before the first JOINT burst (opening, no JPEG yet), inside webcam outages (WEBCAM.jsonl STATE
                    DISCONNECTED .. CONNECTED), and the rest ("steady").
  fallback spacing  start-to-start of consecutive fallback SENSE bursts inside outages / in the opening.
  quota             (rf_window_s / last_burst_start_s: native clock from usage.started_ns.) TDM_RECEIPT usage: sensing_bursts used / limit (1 JOINT = 1 SENSE + 1 COMM). When all were used:
                    elapsed_s of the SENSE/JOINT event that used the last one (demo.py's clock from its own start, the
                    definition of REPORT 5.x '38.9 s'), against the receipt's elapsed_s (session length).
  source line       browser/LIVE.json 'source' (dashboard ts-source, sampled ~1 s): share of samples reading
                    '影像與 RD 來自同一個 burst' from 5 s after the first JOINT to the RF deadline (after it the
                    session's HTTP server closes and the page reads 'Failed to fetch'), outside outages (+3 s after each).
  wait receipt      TDM_RECEIPT joint_image_wait and TDM_CONFIG joint.fallback / joint.image_wait_s.
Usage: analyze_wait.py OUT_JSON RUN_DIR [RUN_DIR ...]   (OUT_JSON written with mode 'x')
"""
import json
from pathlib import Path
import statistics
import sys

NS = 1e9
SAME = '影像與 RD 來自同一個 burst'


def load(p):
    return json.loads(Path(p).read_text())


def lines(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()] if Path(p).is_file() else []


def dist(xs):
    xs = sorted(xs)
    if not xs:
        return None
    return dict(n=len(xs), median=round(statistics.median(xs), 3), min=round(xs[0], 3), max=round(xs[-1], 3))


def run(base):
    base = Path(base)
    root = base / 'session'
    cfg, r = load(root / 'TDM_CONFIG.json'), load(root / 'TDM_RECEIPT.json')
    bursts = sorted((int(b['burst']), int(b['start_ns']), b['role'])
                    for b in (load(p) for p in (root / 'p3_run').glob('Burst_*/BURST.json')))
    usage = r.get('usage') or {}
    started = int(usage['started_ns']) if usage.get('started_ns') else None
    states = [s for s in lines(root / 'WEBCAM.jsonl') if s.get('kind') == 'STATE']
    outages, down = [], None
    for s in states:
        if s['state'] == 'DISCONNECTED' and down is None:
            down = s['monotonic_ns']
        elif s['state'] == 'CONNECTED' and down is not None:
            outages.append((down, s['monotonic_ns']))
            down = None
    if down is not None:
        outages.append((down, None))
    inside = lambda t: any(a <= t <= (b or float('inf')) for a, b in outages)
    joint_run = cfg.get('schedule') == 'joint'
    joints = [t for _, t, role in bursts if role == 'JOINT']
    first_joint = joints[0] if joints else None
    sense = [t for _, t, role in bursts if role == 'SENSE']
    opening = [t for t in sense if joint_run and (first_joint is None or t < first_joint)]
    out_fb = [t for t in sense if joint_run and t not in opening and inside(t)]
    steady = [t for t in sense if t not in opening and not inside(t)]
    spacing = lambda ts: [(b - a) / NS for a, b in zip(ts, ts[1:])]
    quota = None
    if usage:
        limit = int(usage['limits']['sensing_bursts'])
        used = int(usage['used']['sensing_bursts'])
        pubs = load(root / 'PUBLICATIONS.json')['events']
        rd = [e for e in (load(root / 'events' / f"{p['number']:04d}.json") for p in pubs) if e['role'] in ('SENSE', 'JOINT')]
        quota = dict(limit=limit, used=used, joint=int(usage['used'].get('joint_bursts', 0)),
                     all_used_at_elapsed_s=round(rd[limit - 1]['elapsed_s'], 1) if used >= limit and len(rd) >= limit else None,
                     session_elapsed_s=round(r['elapsed_s'], 1),
                     # native clock: the RF window (deadline - start) and where the last burst started in it
                     rf_window_s=round((int(usage['deadline_ns']) - started) / NS, 1),
                     last_burst_start_s=round((bursts[-1][1] - started) / NS, 1) if bursts else None)
    src = None
    live = base / 'browser/LIVE.json'
    if live.is_file() and first_joint is not None:
        ok = [x for x in load(live)['samples'] if 'error' not in x and x.get('source')]
        quiet = lambda t: not any(a - NS <= t <= (b or float('inf')) + 3 * NS for a, b in outages)
        end = int(usage['deadline_ns']) if usage else float('inf')
        sel = [x for x in ok if first_joint + 5 * NS <= x['monotonic_ns'] <= end and quiet(x['monotonic_ns'])]
        other = [x['source'] for x in sel if not x['source'].startswith(SAME)]
        src = dict(samples=len(sel), same_burst=len(sel) - len(other), other=len(other), other_text=other[:8])
    return dict(run=base.name, schedule=cfg.get('schedule'), status=r['status'], end_reason=r['end_reason'],
                joint_cfg={k: (cfg.get('joint') or {}).get(k) for k in ('fallback', 'image_wait_s')},
                joint_image_wait=r.get('joint_image_wait'),
                bursts=dict(total=len(bursts), joint=len(joints), sense=len(sense)),
                fallback=dict(opening=len(opening), outage=len(out_fb), steady=len(steady)) if cfg.get('schedule') == 'joint' else None,
                first_joint_after_start_s=round((first_joint - started) / NS, 2) if first_joint and started else None,
                joint_spacing_s=dist(spacing(joints)),
                fallback_spacing_opening_s=dist(spacing(opening)),
                fallback_spacing_outage_s=dist([g for a, b in outages
                                                for g in spacing([t for t in out_fb if a <= t <= (b or float('inf'))])]),
                outages=[dict(seconds=round(((b or 0) - a) / NS, 2) if b else None,
                              fallback=sum(a <= t <= (b or float('inf')) for t in out_fb)) for a, b in outages],
                quota=quota, source_line=src)


if __name__ == '__main__':
    target = Path(sys.argv[1])
    rows = [run(p) for p in sys.argv[2:]]
    target.open('x').write(json.dumps(dict(method=__doc__, runs=rows), indent=1, ensure_ascii=False))
    for x in rows:
        print(json.dumps(x, ensure_ascii=False))
