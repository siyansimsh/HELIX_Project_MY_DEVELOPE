"""Processing time and update periods for the OTA dashboard at 16 and 64 windows (read-only on runs).

Per run (archived receipts only, nothing is re-run on hardware):
  ota_live      per accepted SENSE burst: channel (IQ read + matched filter), profiles, the three RD
                maps with floors, waterfall row, view slicing; this host, one thread (OPENBLAS 1)
  sense_period  interval between consecutive SENSE publications (PUBLICATIONS.json published_ns)
  rd_period     interval between consecutive SENSE bursts that ota_live draws (accepted apertures)
  burst_ms      native BURST.json capture_end_ns - start_ns (trigger to verified drain)
  host_rd_ms    event product_end_ns - product_start_ns (the Host's own RD/save step, as recorded)
  jpeg_period   TIMING.json jpeg_intervals_s (warm JPEG publication interval), runs with a camera
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
SUB = HERE.parents[3]
sys.path.insert(0, str(SUB/'results/demo_prep_003'))
sys.path.insert(0, str(SUB/'src'))
import ota_live  # noqa: E402
from helix_isac.storage import atomic_json, descriptor, load  # noqa: E402


def stats(x):
    x = np.asarray(list(x), float)
    if not len(x):
        return None
    return dict(n=int(len(x)), median=round(float(np.median(x)), 3), p95=round(float(np.percentile(x, 95)), 3),
                max=round(float(x.max()), 3), mean=round(float(x.mean()), 3))


def survey(run, live_processing=True):
    cfg = load(run/'TDM_CONFIG.json')
    pubs = load(run/'PUBLICATIONS.json')['events']
    sense = [p for p in pubs if p['role'] == 'SENSE']
    out = dict(run=run.name, rf_setup=cfg.get('rf_setup', 'CONDUCTED_10DB'), windows=int(cfg['limits']['sensing_copies']),
               terminal=load(run/'TDM_RECEIPT.json')['end_reason'],
               sense_period_s=stats((b['published_ns']-a['published_ns'])/1e9 for a, b in zip(sense, sense[1:])))
    burst_ms, host_ms = [], []
    for p in sense:
        e = load(run/'events'/f"{p['number']:04d}.json")
        if e.get('receipt'):
            b = load(Path(e['receipt']['path']))
            burst_ms.append((int(b['capture_end_ns'])-int(b['start_ns']))/1e6)
        if e.get('product_start_ns') and e.get('product_end_ns'):
            host_ms.append((int(e['product_end_ns'])-int(e['product_start_ns']))/1e6)
    out.update(burst_ms=stats(burst_ms), host_rd_ms=stats(host_ms))
    if (run/'TIMING.json').is_file():
        t = load(run/'TIMING.json')
        out['jpeg_period_s'] = stats(t.get('jpeg_intervals_s', []))
        out['comm_cycle_s'] = stats(t.get('intervals_s', []))
    if live_processing and (run/'p3_run').is_dir():
        live = ota_live.Live(run)
        drawn, timing = [], []
        pub_ns = {p['number']: p['published_ns'] for p in sense}
        for e in live.sense_events(len(pubs)):
            t0 = time.perf_counter()
            got = live.burst(e)
            if got['reason'] is None:
                for mode in ota_live.MODES:
                    ota_live.window(got['product'], mode, True)
                timing.append(dict(got['timing'], total_ms=(time.perf_counter()-t0)*1e3))
                drawn.append(pub_ns[e['number']])
        out['rd_period_s'] = stats((b-a)/1e9 for a, b in zip(drawn, drawn[1:]))
        out['ota_live_ms'] = {k: stats(t[k] for t in timing) for k in ('channel_ms', 'profile_ms', 'rd_ms', 'waterfall_row_ms', 'total_ms')}
        out['drawn_bursts'] = len(drawn)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ota', nargs='+', type=Path, default=[], help='OTA runs (ota_live is timed on them)')
    p.add_argument('--camera', nargs='+', type=Path, default=[], help='runs with a camera (JPEG cadence only)')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    rows = [survey(r.resolve()) for r in a.ota] + [survey(r.resolve(), live_processing=False) for r in a.camera]
    for r in rows:
        print(r['run'], r['windows'], r.get('ota_live_ms', {}).get('total_ms'), r['sense_period_s'], r.get('rd_period_s'),
              r.get('jpeg_period_s'), flush=True)
    atomic_json(a.out, dict(schema='OTA_DEMO_TIMING_V1', host='this workstation, OPENBLAS_NUM_THREADS=1, single thread',
                            ota_live=descriptor(Path(ota_live.__file__)), script=descriptor(HERE), runs=rows))


if __name__ == '__main__':
    main()
