"""Offline replay of archived OTA runs through the V3 dashboard (OTA page) with headless Chrome screenshots.

Read-only on the runs: the dashboard (demo_prep_003/viewer.py serve) is started in this process on
loopback over the archived run directory; GET endpoints only read, and its POST endpoints refuse a
closed session (TDM_RECEIPT.json present). The run tree (path, size, mtime_ns) is listed before and
after and must be identical. Each shot pins one event (?event=N), so the four panels show the state
as published at that event; the matching /api/ota JSON is saved next to the PNG with the displayed
levels of the +-31 Hz cells at the tap. No board, no RF.

  --shot LABEL=RUN:EVENT:MODE:ZOOM   EVENT is an event number, 'last', or 'burstNNN' (that burst's
                                     SENSE event); MODE raw|mti|mti_amp; ZOOM 1|0
"""
import argparse
import json
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
SUB = HERE.parents[3]
D = SUB/'results/demo_prep_003'
sys.path[:0] = [str(D), str(SUB/'src')]
from helix_isac.storage import atomic_json, descriptor, load  # noqa: E402


def listing(run):
    return sorted((str(p.relative_to(run)), p.lstat().st_size, p.lstat().st_mtime_ns) for p in run.rglob('*'))


def resolve_event(run, spec):
    events = sorted(int(p.stem) for p in (run/'events').glob('*.json'))
    if spec == 'last':
        return events[-1]
    if spec.startswith('burst'):
        want = int(spec[5:])
        for n in events:
            e = load(run/'events'/f'{n:04d}.json')
            if e['role'] == 'SENSE' and e.get('receipt') and Path(e['receipt']['path']).parent.name == f'Burst_{want}':
                return n
        raise ValueError(f'{run.name}: no SENSE event for burst {want}')
    return int(spec)


def cells(view, freqs=(-31.0, 31.0)):
    """Displayed level (dB above floor) of the +-31 Hz cells at the tap: RD map and waterfall rows."""
    out = {}
    rd = view['rd']
    if rd:
        hz = np.array(rd['hz'])
        col = -rd['range_offsets'][0]
        out['rd_tap'] = {f'{f:+.0f}': rd['db'][int(np.argmin(abs(hz-f)))][col] for f in freqs}
    hz = np.array(view['waterfall']['hz'])
    rows = [r for r in view['waterfall']['rows'] if not r.get('gap')]
    lo = view['color_db'][0]
    for f in freqs:
        v = np.array([r['db'][int(np.argmin(abs(hz-f)))] for r in rows])
        out[f'waterfall_{f:+.0f}'] = dict(rows=len(v), above_colour_floor=int((v > lo).sum()),
                                          median_db=float(np.median(v)) if len(v) else None)
    either = np.array([max(r['db'][int(np.argmin(abs(hz-f)))] for f in freqs) for r in rows])
    out['waterfall_either'] = dict(rows=len(either), above_colour_floor=int((either > lo).sum()),
                                   bursts_above=[r['burst'] for r, v in zip(rows, either) if v > lo])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--shot', action='append', required=True)
    p.add_argument('--out', type=Path, required=True, help='fresh directory')
    p.add_argument('--size', default='1500,1350')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    import viewer
    groups = {}
    for item in a.shot:
        label, rest = item.split('=', 1)
        run, event, mode, zoom = rest.rsplit(':', 3)
        groups.setdefault(Path(run).resolve(), []).append((label, event, mode, zoom))
    record = dict(schema='OTA_DEMO_REPLAY_V1', viewer=descriptor(D/'viewer.py'), ota_js=descriptor(D/'ota.js'),
                  ota_live=descriptor(D/'ota_live.py'), chrome='google-chrome --headless=new', shots=[], runs=[])
    for run, shots in groups.items():
        before = listing(run)
        http = viewer.serve(run, 0)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        port = http.server_port
        try:
            for label, event, mode, zoom in shots:
                n = resolve_event(run, event)
                q = f'event={n}&mode={mode}&zoom={zoom}'
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/ota?{q}', timeout=60) as r:
                    view = json.loads(r.read())
                stem = f'{label}_e{n:04d}_{mode}_z{zoom}'
                atomic_json(a.out/(stem+'.json'), view)
                png = a.out/(stem+'.png')
                with tempfile.TemporaryDirectory(prefix='ota-shot-') as profile:
                    subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-first-run', '--hide-scrollbars',
                                    '--disable-background-networking', '--disable-component-update', '--disable-sync',
                                    '--disable-extensions', '--user-data-dir='+profile, f'--window-size={a.size}',
                                    '--virtual-time-budget=6000', f'--screenshot={png}',
                                    f'http://127.0.0.1:{port}/?{q}'],
                                   check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                row = dict(label=label, run=run.name, event=n, event_spec=event, mode=mode, zoom=zoom == '1',
                           png=descriptor(png), view=descriptor(a.out/(stem+'.json')),
                           rd_burst=view['rd'] and view['rd']['burst'], tap=view['rd'] and view['rd']['tap'],
                           floor_dbc=view['rd'] and view['rd']['floor_dbc'], cells=cells(view))
                record['shots'].append(row)
                print(stem, json.dumps(row['cells']), flush=True)
        finally:
            http.shutdown()
            http.server_close()
        after = listing(run)
        record['runs'].append(dict(run=run.name, files=len(before), unchanged=before == after))
        if before != after:
            raise SystemExit(f'{run}: run tree changed during replay')
    record['status'] = 'PASS'
    atomic_json(a.out/'REPLAY.json', record)
    print('PASS', a.out/'REPLAY.json', flush=True)


if __name__ == '__main__':
    main()
