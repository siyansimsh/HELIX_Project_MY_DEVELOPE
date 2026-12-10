"""Check the OTA dashboard processing (demo_prep_003/ota_live.py) against ota-fan-rd2's offline result.

Read-only on the archived runs. For each run, every SENSE event is passed through ota_live exactly as
the dashboard does; over the bursts ota-fan-rd2 used (ANALYSIS.json bursts_used), the mean of the
per-burst tap rows must reproduce ANALYSIS.json's spectrum_tap_dbc and floor_cell_median_dbc for
'original' (mti) and 'amp_mean' (mti_amp). Also reports, per burst, the displayed level (dB above the
floor) of the +-31 Hz cells at the burst's tap, and times each step at the run's window count.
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
from helix_isac.storage import atomic_json, descriptor  # noqa: E402


def stats(x):
    x = np.asarray(x, float)
    if not len(x):
        return None
    return dict(n=int(len(x)), median=float(np.median(x)), p95=float(np.percentile(x, 95)), max=float(x.max()),
                mean=float(x.mean()))


def run_check(run, entry, cells_hz):
    live = ota_live.Live(run)
    total = len(list((run/'events').glob('*.json')))
    events = live.sense_events(total)
    used = set(entry['bursts_used']) if entry else None
    rows = {m: [] for m in ota_live.MODES}
    levels, gaps, timings, per_burst = [], {}, [], []
    for e in events:
        t0 = time.perf_counter()
        got = live.burst(e)
        if got['reason'] is not None:
            gaps[got['reason'].split()[0]] = gaps.get(got['reason'].split()[0], 0)+1
            continue
        view_t0 = time.perf_counter()
        for mode in ota_live.MODES:
            ota_live.window(got['product'], mode, True)
            ota_live.window(got['product'], mode, False)
        timings.append(dict(got['timing'], window_slices_ms=(time.perf_counter()-view_t0)*1e3,
                            total_ms=(time.perf_counter()-t0)*1e3))
        p = got['product']
        freq = p['freq']
        idx = [int(np.argmin(abs(freq-f))) for f in cells_hz]
        lv = {mode: [float(10*np.log10(p['rows'][mode][i])-p['floors'][mode]) for i in idx] for mode in ota_live.MODES}
        per_burst.append(dict(burst=got['burst'], tap=p['tap'], floor_dbc={m: p['floors'][m] for m in ota_live.MODES},
                              cells_db_above_floor=lv))
        if used is None or got['burst'] in used:
            for mode in ota_live.MODES:
                rows[mode].append(p['rows'][mode])
            levels.append(lv)
    out = dict(run=run.name, sense_events=len(events), accepted=len(per_burst), gaps=gaps, compared_bursts=len(levels))
    if entry:
        ax = ota_live.RD2.Axes(live.N)
        out['bursts_match_rd2'] = sorted(b['burst'] for b in per_burst if b['burst'] in used) == sorted(used)
        out['tap_match_rd2'] = all(b['tap'] == r['tap'] for b, r in
                                   zip([b for b in per_burst if b['burst'] in used], entry['per_burst']))
        for mode, method in (('mti', 'original'), ('mti_amp', 'amp_mean')):
            mean = np.mean(rows[mode], axis=0)
            spec = 10*np.log10(mean[ax.nonzero])
            ref = np.array(entry['methods'][method]['spectrum_tap_dbc'])
            floor = float(10*np.log10(np.median(mean[ax.nonzero])))
            out[f'{mode}_vs_rd2_{method}'] = dict(max_abs_diff_db=float(np.max(abs(spec-ref))),
                                                 floor_diff_db=floor-entry['methods'][method]['floor_cell_median_dbc'],
                                                 cells_dbc={f'{f:+.1f}': float(spec[list(ax.freq[ax.nonzero]).index(ax.freq[i])])
                                                            for f, i in zip(cells_hz, [int(np.argmin(abs(ax.freq-f))) for f in cells_hz])},
                                                 rd2_cells_dbc={f'{f:+.1f}': float(ref[list(ax.freq[ax.nonzero]).index(ax.freq[i])])
                                                                for f, i in zip(cells_hz, [int(np.argmin(abs(ax.freq-f))) for f in cells_hz])})
    out['displayed_cells_db_above_floor'] = {mode: dict(zip([f'{f:+.1f}' for f in cells_hz],
                                                            [stats([lv[mode][k] for lv in levels]) for k in range(len(cells_hz))]))
                                             for mode in ota_live.MODES}
    out['timing_ms'] = {k: stats([t[k] for t in timings]) for k in timings[0]} if timings else None
    out['per_burst'] = per_burst
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analysis', type=Path, required=True, help='ota-fan-rd2 ANALYSIS.json (V3)')
    p.add_argument('--runs', nargs='+', required=True, help='LABEL=RUN_DIR (label as in ANALYSIS.json, or - for none)')
    p.add_argument('--cells', nargs='+', type=float, default=[-31.0, 31.0])
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    analysis = json.loads(a.analysis.read_text())
    if analysis['script']['sha256'] != descriptor(SUB/'scripts/ota-fan-rd2')['sha256']:
        raise SystemExit('ANALYSIS.json was made by another ota-fan-rd2')
    by_label = {r['label']: r for r in analysis['runs']}
    result = dict(schema='OTA_DEMO_RD2_CHECK_V1', analysis=descriptor(a.analysis), ota_live=descriptor(Path(ota_live.__file__)),
                  ota_fan_rd2=descriptor(SUB/'scripts/ota-fan-rd2'), cells_hz=a.cells, runs=[],
                  rule='mean over ota-fan-rd2 bursts_used of per-burst tap rows == spectrum_tap_dbc (1e-6 dB)')
    for item in a.runs:
        label, path = item.split('=', 1)
        run = Path(path).resolve()
        entry = by_label.get(label)
        if entry and entry['run'] != run.name:
            raise SystemExit(f'{label}: ANALYSIS.json run is {entry["run"]}')
        r = run_check(run, entry, a.cells)
        r['label'] = label
        result['runs'].append(r)
        print(label, {k: v for k, v in r.items() if k not in ('per_burst', 'displayed_cells_db_above_floor', 'timing_ms')}, flush=True)
    checks = [r[k]['max_abs_diff_db'] for r in result['runs'] for k in r if k.endswith(('_original', '_amp_mean'))]
    result['status'] = 'PASS' if checks and max(checks) < 1e-6 and all(r.get('bursts_match_rd2', True) and
                                                                     r.get('tap_match_rd2', True) for r in result['runs']) else 'FAIL'
    atomic_json(a.out, result)
    print(result['status'], a.out, flush=True)


if __name__ == '__main__':
    main()
