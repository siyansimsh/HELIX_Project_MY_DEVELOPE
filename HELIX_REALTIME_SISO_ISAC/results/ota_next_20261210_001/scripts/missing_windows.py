"""Window census of the normally completed 12/10 OTA runs (BOOT01, BOOT02); offline, read-only.

For every SENSE burst: requested N, stamps, raw grids, missing IQ, and the stamp tick gaps.
A stamp is the PL's window-open time (one per PSS detection that opened a window), so
  missed opening  = N - stamp_count     (no stamp, no IQ: the window never opened)
     interior     = sum(round(gap/SLOT) - 1) over stamp gaps of >= 2 slots
     edge         = missed - interior   (before the first or after the last stamp; the
                                         receipts cannot tell which)
  missing IQ      = stamp_count - raw_count (opened, IQ not delivered: transport, not PSS)
  jitter          = gaps within +-64 ticks of one slot but not equal to it (e.g. 123744/123808)
Per window level: mean |Y|^2 over the active REs of the frame101 grid (direct path dominated,
per-RE SNR 10-13 dB in these runs), in dB; per burst its median. For interior gaps, the level
of the last window before the gap and the first after, relative to the burst median.
"""
import argparse
import glob
import hashlib
import json
from pathlib import Path

import numpy as np

SLOT, NSC = 123776, 1740
SUB = Path(__file__).resolve().parents[3]
TX = SUB / 'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin'


def grid(b):
    q = np.frombuffer(b, dtype='<i2').reshape(-1, 4)
    return (q[:, :2].ravel() + 1j*q[:, 2:].ravel()).reshape(NSC, 14, order='F')


ACT = np.abs(grid(TX.read_bytes())) > 0


def burst(folder):
    w = json.loads((folder/'WINDOWS.json').read_text())
    n, stamps = int(w['requested']), w['stamps']
    ticks = [int(s['tick']) for s in stamps]
    gaps = [(b-a) % 2**64 for a, b in zip(ticks, ticks[1:])]
    slots = [round(g/SLOT) for g in gaps]
    interior_pos, k = [], 0
    for g, s in zip(gaps, slots):
        k += 1
        if s >= 2:
            interior_pos += list(range(k, k+s-1))
            k += s-1
    missed = n - len(stamps)
    interior = sum(max(s-1, 0) for s in slots)
    jitter = sum(1 for g, s in zip(gaps, slots) if s == 1 and g != SLOT)
    levels = []
    idx = folder/'Grid.index.json'
    raw = folder/'raw/iq.bin'
    if idx.is_file() and raw.is_file():
        data = raw.read_bytes()
        for r in json.loads(idx.read_text())['rows']:
            o, size = int(r['raw']['offset']), int(r['raw']['size_bytes'])
            seq = int(r['stamp']['seq']) if 'stamp' in r else None   # unpaired rows (AMBIGUOUS_UNTAGGED_IQ)
            levels.append((seq, float(10*np.log10(np.mean(np.abs(grid(data[o:o+size])[ACT])**2)))))
    lv = {k: v for k, v in levels if k is not None}
    med = float(np.median([v for _, v in levels])) if levels else None
    around = []
    for (a, b), s in zip(zip(stamps, stamps[1:]), slots):
        if s >= 2 and med is not None and int(a['seq']) in lv and int(b['seq']) in lv:
            around.append(dict(before_db=lv[int(a['seq'])]-med, after_db=lv[int(b['seq'])]-med,
                               missing=s-1))
    return dict(burst=int(w['burst']), requested=n, stamps=len(stamps), raw=int(w['raw_count']),
                missing_iq=int(w['missing_iq']), missed=missed, interior=interior, edge=missed-interior,
                interior_positions=interior_pos, jitter_gaps=jitter, level_median_db=med,
                level_iqr_db=float(np.subtract(*np.percentile([v for _, v in levels], [75, 25]))) if levels else None,
                around_gaps=around)


def run(path):
    tdm = json.loads((path/'TDM_RECEIPT.json').read_text())
    bursts = []
    for f in glob.glob(str(path/'p3_run/Burst_*/WINDOWS.json')):
        w = json.loads(Path(f).read_text())
        if w.get('role') == 'SENSE':
            bursts.append(burst(Path(f).parent))
    bursts.sort(key=lambda b: b['burst'])
    return dict(run=str(path.relative_to(SUB)), status=tdm['status'], end_reason=tdm['end_reason'], bursts=bursts)


def summary(r):
    b = r['bursts']
    n = b[0]['requested']
    complete = [x for x in b if x['stamps'] == n and x['raw'] == n and x['jitter_gaps'] == 0]
    opened_short = [x for x in b if 1 <= x['missed'] <= 3]
    pos = [p for x in b for p in x['interior_positions']]
    lvl = {k: [x['level_median_db'] for x in b if x['level_median_db'] is not None and cond(x)]
           for k, cond in (('no_missed', lambda x: x['missed'] == 0), ('missed_1_3', lambda x: 1 <= x['missed'] <= 3),
                           ('missed_gt3', lambda x: x['missed'] > 3))}
    around = [a for x in b for a in x['around_gaps']]
    return dict(windows=n, bursts=len(b), complete_regular=len(complete),
                missed_windows=sum(x['missed'] for x in b), missed_rate=sum(x['missed'] for x in b)/(n*len(b)),
                bursts_missed_0=sum(x['missed'] == 0 for x in b), bursts_missed_1_3=len(opened_short),
                bursts_missed_gt3=sum(x['missed'] > 3 for x in b),
                missed_interior=sum(x['interior'] for x in b), missed_edge=sum(x['edge'] for x in b),
                missed_1_3_interior=sum(x['interior'] for x in opened_short),
                missed_1_3_edge=sum(x['edge'] for x in opened_short),
                interior_position_quartiles=[int(sum(q*n//4 <= p < (q+1)*n//4 for p in pos)) for q in range(4)],
                bursts_with_missing_iq=sum(x['missing_iq'] > 0 for x in b), missing_iq_windows=sum(x['missing_iq'] for x in b),
                bursts_with_jitter=sum(x['jitter_gaps'] > 0 for x in b),
                bursts_jitter_and_missing_iq=sum(x['jitter_gaps'] > 0 and x['missing_iq'] > 0 for x in b),
                level_median_db={k: (float(np.median(v)) if v else None, len(v)) for k, v in lvl.items()},
                level_before_gap_db=float(np.nanmedian([a['before_db'] for a in around])) if around else None,
                level_after_gap_db=float(np.nanmedian([a['after_db'] for a in around])) if around else None,
                gaps_with_level=len(around))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('runs', type=Path, nargs='+')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out = dict(schema='OTA_WINDOW_CENSUS_V1', script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
               sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()), slot_ticks=SLOT, runs=[])
    for path in a.runs:
        r = run(path.resolve())
        r['summary'] = summary(r)
        out['runs'].append(r)
    with a.output.open('x') as f:
        json.dump(out, f, indent=1, allow_nan=True)
        f.write('\n')
    for r in out['runs']:
        print(Path(r['run']).name, json.dumps(r['summary']))


if __name__ == '__main__':
    main()
