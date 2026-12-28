"""Webcam loopback runs vs the demo_prep_007 file-producer runs (joint_tuned_20261225_001/runs/abn*, the 12/25 layout
A/B with the same headless dashboard attached). Measured values only; nothing in a session is written.

Per run (session/ of each run; every clock is the Host CLOCK_MONOTONIC):
  image_interval_s          gaps between FRAME_COMPLETE publications (PUBLICATIONS.json published_ns), first gap
                            dropped (warm), as joint_tuned_20261225_001/scripts/speed_analysis.py;
  ingress_to_publication_s  published_ns - host_received_monotonic_ns of the same JPEG (ingress FRAME.json, joined by
                            SHA-256 to the LAST reception at or before that publication: the file producer cycles 30
                            fixtures, so one SHA is received many times; the first version took an arbitrary one and
                            gave 007 p95 of 21-26 s, superseded 12/29): the 12/25 "phone_to_display" definition;
  ingress_to_display_s      display_loads onload_host_ns (dashboard <img> onload, browser report) - host_received;
  capture_to_display_s / capture_to_publication_s / capture_to_ingress_s  (webcam only; WEBCAM.jsonl capture_ns =
                            when the JPEG left GStreamer's pipe; publication from STAGES.jsonl as WEBCAM.json);
  rd_interval_s, fallback SENSE bursts, CRC, and for UNPLUG runs the outage window from WEBCAM.jsonl with what was
  published inside it (images, fallback SENSE, RD maps) and the time from replug to the first new image displayed.
Usage: analyze.py OUT_JSON RUN_DIR [RUN_DIR ...]   (OUT_JSON written with mode 'x')
"""
import json
import math
from pathlib import Path
import statistics
import sys

NS = 1e9


def load(p):
    return json.loads(Path(p).read_text())


def stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    q = lambda f: xs[min(len(xs) - 1, max(0, math.ceil(f * len(xs)) - 1))]
    return dict(n=len(xs), median=round(statistics.median(xs), 4), p95=round(q(.95), 4), max=round(xs[-1], 4))


def lines(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()] if Path(p).is_file() else []


def run(base):
    base = Path(base)
    root = base / 'session'
    cfg, r = load(root / 'TDM_CONFIG.json'), load(root / 'TDM_RECEIPT.json')
    pubs = load(root / 'PUBLICATIONS.json')['events']
    pub = {p['number']: p['published_ns'] for p in pubs}
    evs = [load(root / 'events' / f"{p['number']:04d}.json") for p in pubs]
    images = [e for e in evs if e.get('delivery') == 'FRAME_COMPLETE']
    maps = [e for e in evs if e['role'] in ('SENSE', 'JOINT') and (e.get('rd_source') or {}).get('event') == e['number']]
    gaps = lambda sel: [(b - a) / NS for a, b in zip([pub[e['number']] for e in sel], [pub[e['number']] for e in sel][1:])][1:]
    ingress = {}
    for f in (root / 'ingress/camera').glob('*/*/FRAME.json'):
        rec = load(f)
        ingress.setdefault(rec['jpeg_sha256'], []).append(rec['host_received_monotonic_ns'])
    shown = {}
    for f in (root / 'display_loads').glob('*.json') if (root / 'display_loads').is_dir() else []:
        shown[int(f.stem)] = load(f)['onload_host_ns']
    cam = {}
    for row in lines(root / 'WEBCAM.jsonl'):
        if row.get('kind') == 'POST' and row.get('result') == 'ACCEPTED':
            cam.setdefault(row['jpeg_sha256'], row['capture_ns'])
    stage_pub = {row['event']: row['published_ns'] for row in lines(root / 'STAGES.jsonl')}
    i2p, i2d, c2d, c2p, c2i, unmatched = [], [], [], [], [], 0
    for e in images:
        sha, fid = e['frame']['sha256'], int(Path(e['frame']['path']).stem)
        rec = max((t for t in ingress.get(sha, ()) if t <= pub[e['number']]), default=None)
        if rec is None:
            unmatched += 1
            continue
        i2p.append((pub[e['number']] - rec) / NS)
        if fid in shown:
            i2d.append((shown[fid] - rec) / NS)
        if sha in cam:
            c2i.append((rec - cam[sha]) / NS)
            if fid in shown:
                c2d.append((shown[fid] - cam[sha]) / NS)
            if e['number'] in stage_pub:
                c2p.append((stage_pub[e['number']] - cam[sha]) / NS)
    fallback = [e for e in evs if e['role'] == 'SENSE' and e.get('joint_fallback')]
    out = dict(run=base.name, schedule=cfg.get('schedule'), camera_source=cfg.get('camera_source'),
               upload_period_s=cfg.get('upload_period_s'), status=r['status'], end_reason=r['end_reason'],
               images=len(images), rd_maps=len(maps), fallback_sense=len(fallback),
               joint_bursts=sum(e['role'] == 'JOINT' for e in evs),
               crc=dict(decoded=sum(e.get('crc') is not None for e in evs), failed=sum(e.get('crc') is False for e in evs)),
               image_interval_s=stats(gaps(images)), rd_interval_s=stats(gaps(maps)),
               ingress_to_publication_s=stats(i2p), ingress_to_display_s=stats(i2d), displayed=len(i2d),
               capture_to_ingress_s=stats(c2i), capture_to_publication_s=stats(c2p), capture_to_display_s=stats(c2d),
               unmatched=unmatched, receipt_webcam=r.get('webcam'))
    states = [row for row in lines(root / 'WEBCAM.jsonl') if row.get('kind') == 'STATE']
    post = load(base / 'POST.json') if (base / 'POST.json').is_file() else {}
    out['driver_timeline'] = post.get('timeline')
    out['gst_left_running'] = post.get('gst_left_running')
    if any(s['state'] == 'DISCONNECTED' for s in states):
        down = next(s for s in states if s['state'] == 'DISCONNECTED')
        up = next((s for s in states if s['state'] == 'CONNECTED' and s['monotonic_ns'] > down['monotonic_ns']), None)
        t0, t1 = down['monotonic_ns'], (up or {}).get('monotonic_ns')
        inside = [e for e in evs if t0 <= pub[e['number']] <= (t1 or float('inf'))]
        after = [e for e in images if t1 and pub[e['number']] > t1]
        first_after = after[0] if after else None
        fid = int(Path(first_after['frame']['path']).stem) if first_after else None
        unplug = next((t for t in post.get('timeline', []) if t[2].startswith('UNPLUG')), None)
        replug = next((t for t in post.get('timeline', []) if t[2].startswith('REPLUG')), None)
        out['outage'] = dict(
            reason=down['reason'], unplug_to_detected_s=(t0 - unplug[1]) / NS if unplug else None,
            replug_to_connected_s=(t1 - replug[1]) / NS if replug and t1 else None,
            seconds=(t1 - t0) / NS if t1 else None,
            published_inside=dict(images=sum(e.get('delivery') == 'FRAME_COMPLETE' for e in inside),
                                  fallback_sense=sum(e['role'] == 'SENSE' and bool(e.get('joint_fallback')) for e in inside),
                                  sense=sum(e['role'] == 'SENSE' for e in inside), joint=sum(e['role'] == 'JOINT' for e in inside),
                                  rd_maps=sum(e in maps for e in inside)),
            images_inside_detail=[dict(event=e['number'], t_after_detect_s=(pub[e['number']] - t0) / NS)
                                  for e in inside if e.get('delivery') == 'FRAME_COMPLETE'],
            replug_to_first_image_published_s=(pub[first_after['number']] - replug[1]) / NS if first_after and replug else None,
            replug_to_first_image_displayed_s=(shown[fid] - replug[1]) / NS if first_after and replug and fid in shown else None)
    browser = base / 'browser/LIVE.json'
    if browser.is_file():
        b = load(browser)
        good = [x for x in b['samples'] if 'error' not in x]
        out['browser'] = dict(samples=len(good), phone_words_max=max((x.get('phone_words', 0) for x in good), default=None),
                              camera_text=sorted({x.get('camera') for x in good if x.get('camera')}),
                              outage_shown_samples=sum(bool(x.get('outage_shown')) for x in good),
                              status_bottom_px=max((x.get('status_bottom', 0) for x in good), default=None),
                              shots=[s['png'] for s in b['shots']])
    return out


def pooled(rows, key):
    return [r[key] for r in rows]


if __name__ == '__main__':
    target = Path(sys.argv[1])
    rows = [run(p) for p in sys.argv[2:]]
    target.open('x').write(json.dumps(dict(
        method=__doc__.split('\n\n')[1] if '\n\n' in __doc__ else __doc__, runs=rows), indent=1, ensure_ascii=False))
    for r in rows:
        print(r['run'], r['schedule'], r['camera_source'], r['status'], 'images', r['images'],
              'interval', r['image_interval_s'] and (r['image_interval_s']['median'], r['image_interval_s']['p95']),
              'i2p', r['ingress_to_publication_s'] and (r['ingress_to_publication_s']['median'], r['ingress_to_publication_s']['p95']),
              'i2d', r['ingress_to_display_s'] and (r['ingress_to_display_s']['median'], r['ingress_to_display_s']['p95']),
              'c2d', r['capture_to_display_s'] and (r['capture_to_display_s']['median'], r['capture_to_display_s']['p95']),
              'fallback', r['fallback_sense'], 'outage', r.get('outage'))
