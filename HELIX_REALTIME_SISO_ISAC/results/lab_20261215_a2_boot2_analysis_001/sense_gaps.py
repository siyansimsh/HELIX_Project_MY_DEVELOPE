"""Offline only. A2 boot2 SENSE: where the unopened windows are, and whether their neighbours carry interference.

Gap = consecutive stamps whose tick step is 2x the burst's usual step with contiguous seq and lost 0
(the RX window was not opened; nothing was dropped in transport).
Interference per window: 12/14 weak.py residual (burst median template, scale fit, in-band k541-795 vs control
k1100-1360, each over this run's median), hit = any symbol with in-band minus control excess > 6 dB
(INTERFERENCE_RATE.json rule). Run-wide SENSE hit rate gives the chance level for the neighbour check.
Prints JSON. Reads only.
"""
from collections import Counter
import json
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parents[1]
ROOT = R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520'
IN, CTRL = slice(541, 796), slice(1100, 1360)


def burst(b):
    w = json.loads((ROOT/f'p3_run/Burst_{b}/WINDOWS.json').read_text())
    if w['role'] != 'SENSE':
        return None
    j = json.loads((ROOT/f'p3_run/Burst_{b}/Grid.index.json').read_text())
    rows = j['rows']
    raw = np.fromfile(j['container']['path'], '<i2').reshape(len(rows), -1, 4)
    y = ((raw[:, :, :2].reshape(len(rows), -1) + 1j*raw[:, :, 2:].reshape(len(rows), -1)).astype('c8')/1024).reshape(len(rows), 14, 1740)
    t = np.median(y.real, 0) + 1j*np.median(y.imag, 0)
    c = (y*t.conj()).sum((1, 2), keepdims=True)/(abs(t)**2).sum()
    p = abs(y - c*t)**2
    ticks = [int(r['stamp']['tick']) for r in rows]
    seqs = [int(r['stamp']['seq']) for r in rows]
    step = Counter(np.diff(ticks).tolist()).most_common(1)[0][0]
    gaps = [i for i, d in enumerate(np.diff(ticks)) if d != step]
    assert all(np.diff(ticks)[i] == 2*step for i in gaps) and all(np.diff(seqs) == 1)
    assert all(int(r['stamp']['lost']) == 0 for r in rows)
    return dict(burst=b, requested=int(w['requested']), n=len(rows), gaps=gaps,
                a=p[:, :, IN].mean(2), o=p[:, :, CTRL].mean(2))


def main():
    all_bursts = sorted(int(p.name.split('_')[1]) for p in (ROOT/'p3_run').glob('Burst_*'))
    unfinished = [b for b in all_bursts if not (ROOT/f'p3_run/Burst_{b}/WINDOWS.json').is_file()]
    bursts = [b for b in all_bursts if b not in unfinished]
    res = [r for r in map(burst, bursts) if r]
    na = np.median(np.concatenate([r['a'] for r in res]))
    no = np.median(np.concatenate([r['o'] for r in res]))
    for r in res:
        d = 10*np.log10(r.pop('a')/na) - 10*np.log10(r.pop('o')/no)
        r['hit'] = (d > 6).any(1)
        r['peak'] = d.max(1)
    allhit = np.concatenate([r['hit'] for r in res])
    gaps = []
    for r in res:
        for i in r['gaps']:
            # stamps i and i+1 straddle the unopened window
            gaps.append(dict(burst=r['burst'], before_ordinal=i, after_ordinal=i+1,
                             before_hit=bool(r['hit'][i]), after_hit=bool(r['hit'][i+1]),
                             before_peak_db=round(float(r['peak'][i]), 1), after_peak_db=round(float(r['peak'][i+1]), 1)))
    neigh = [g['before_hit'] or g['after_hit'] for g in gaps]
    rate = float(allhit.mean())
    print(json.dumps(dict(
        run=ROOT.name, empty_precreated_dirs=unfinished, sense_bursts=len(res), sense_windows=int(allhit.size),
        unopened=sum(len(r['gaps']) for r in res), bursts_with_gap=[r['burst'] for r in res if r['gaps']],
        sense_hit_pct=round(100*rate, 2),
        gaps=gaps, gaps_with_hit_neighbour=sum(neigh),
        chance_any_of_two_neighbours_pct=round(100*(1-(1-rate)**2), 2)), indent=1))


if __name__ == '__main__':
    main()
