"""Grid level, per-slot amplitude and gap-adjacent corruption of the 12/10 OTA runs; offline, read-only.

All numbers come from the frame101 grids the PL delivered (after AGC, downsampling and FFT):
  level      per-RE power of the burst-mean grid (signal) and of the residual about it (noise),
             over the active REs of frame101; conducted references are the same boot's S4 and the
             12/03 P3PD Vref 800/512 A/B (results/p3pd_agc_ab_tM7BP9k0)
  amplitude  per-slot common complex scale against the burst mean, split into the slot-common part
             (mean over the 14 OFDM symbols) and the within-slot part (per-symbol scale minus it)
  gaps       stamp gaps of >= 2 slots in ORDERED_CANDIDATE bursts: residual power of the window
             before and after the gap, per OFDM symbol (re the per-symbol baseline of the burst) and
             the number of subcarriers that hold 90 % of a corrupted window's residual (> +6 dB)
"""
import argparse
import glob
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

SLOT, NSC = 123776, 1740
SUB = Path(__file__).resolve().parents[3]
TX = SUB / 'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin'


def grid(b):
    q = np.frombuffer(b, dtype='<i2').reshape(-1, 4)
    return (q[:, :2].ravel() + 1j*q[:, 2:].ravel()).reshape(NSC, 14, order='F').astype(complex)


ACT = np.abs(grid(TX.read_bytes())) > 0
DB = lambda x: float(10*np.log10(x))


def level(G):
    m = G.mean(axis=0)
    sig = np.mean(np.abs(m[ACT])**2)
    noise = np.mean(np.abs((G-m)[:, ACT])**2)*len(G)/(len(G)-1)
    return dict(windows=len(G), signal_db=DB(sig), noise_db=DB(noise), snr_re_db=DB(sig/noise))


def amplitude(G):
    m = G.mean(axis=0)
    c = np.empty((len(G), 14), complex)
    for s in range(14):
        a = ACT[:, s]
        c[:, s] = (G[:, a, s] @ np.conj(m[a, s]))/np.vdot(m[a, s], m[a, s]) if a.any() else np.nan
    A = 20*np.log10(np.abs(c[:, ~np.isnan(c).any(axis=0)]))
    slot = A.mean(axis=1)
    return dict(slot_std_db=float(np.std(slot)), within_slot_std_db=float(np.std(A-slot[:, None])),
                lag1_corr=float(np.corrcoef(slot[:-1], slot[1:])[0, 1]))


def bursts(run, limit=None):
    for w in sorted(glob.glob(f'{run}/p3_run/Burst_*/WINDOWS.json'), key=lambda p: int(Path(p).parent.name[6:]))[:limit]:
        d = json.loads(Path(w).read_text())
        folder = Path(w).parent
        if d.get('role') != 'SENSE' or not (folder/'raw/iq.bin').is_file():
            continue
        data = (folder/'raw/iq.bin').read_bytes()
        rows = json.loads((folder/'Grid.index.json').read_text())['rows']
        G = np.array([grid(data[int(r['raw']['offset']):int(r['raw']['offset'])+int(r['raw']['size_bytes'])]) for r in rows])
        yield d, G


def run_levels(run, limit):
    lv, am = [], []
    for d, G in bursts(run, limit):
        if len(G) >= 8:
            lv.append(level(G))
            am.append(amplitude(G))
    med = lambda rows, k: float(np.median([r[k] for r in rows]))
    return dict(bursts=len(lv), **{k: med(lv, k) for k in ('signal_db', 'noise_db', 'snr_re_db')},
                signal_db_std_across_bursts=float(np.std([r['signal_db'] for r in lv])),
                amplitude={k: med(am, k) for k in am[0]})


def run_gaps(run):
    before, after, corrupted, deviation = [], [], [], Counter()
    n_near, n_far, hi_near, hi_far = 0, 0, 0, 0
    gaps_per_burst, spacing = Counter(), Counter()
    for d, G in bursts(run):
        t = [int(s['tick']) for s in d['stamps']]
        gaps = [i for i, (a, b) in enumerate(zip(t, t[1:])) if round((b-a)/SLOT) >= 2]
        for a, b in zip(t, t[1:]):
            s = round((b-a)/SLOT)
            deviation[f'{s}:{b-a-s*SLOT:+d}'] += 1
        gaps_per_burst[len(gaps)] += 1
        starts = [(t[i]-t[0])/SLOT for i in gaps]
        for a, b in zip(starts, starts[1:]):
            spacing[round(b-a)] += 1
        if d['pairing'] != 'ORDERED_CANDIDATE' or len(G) < 8:
            continue
        m = np.median(G.real, axis=0) + 1j*np.median(G.imag, axis=0)
        c = (G[:, ACT] @ np.conj(m[ACT]))/np.vdot(m[ACT], m[ACT])
        R = np.abs(G - c[:, None, None]*m)**2*ACT
        base = np.median(R.sum(axis=1), axis=0)
        total = R.sum(axis=(1, 2))
        near = {k for i in gaps for k in (i, i+1)}
        rel = 10*np.log10(total/np.median(total))
        for k in range(len(G)):
            if k in near:
                n_near += 1; hi_near += rel[k] > 3
            else:
                n_far += 1; hi_far += rel[k] > 3
        for i in gaps:
            for k, store in ((i, before), (i+1, after)):
                store.append(10*np.log10(np.maximum(R[k].sum(axis=0)/np.maximum(base, 1e-9), 1e-3)))
                if rel[k] > 6:
                    sc = R[k].sum(axis=1)
                    srt = np.sort(sc)[::-1]
                    corrupted.append((int(np.searchsorted(np.cumsum(srt), .9*srt.sum()))+1,
                                      int(np.argmax(np.convolve(sc, np.ones(50), 'same')))))
    out = dict(gap_tick_deviation=dict(deviation.most_common(8)), gaps_per_burst=dict(sorted(gaps_per_burst.items())),
               gap_spacing_slots=dict(spacing.most_common(8)),
               windows_next_to_gap=n_near, windows_next_to_gap_residual_gt3db=float(hi_near/n_near) if n_near else None,
               other_windows=n_far, other_windows_residual_gt3db=float(hi_far/n_far) if n_far else None)
    if before:
        out.update(before_gap_residual_by_symbol_db=[round(float(x), 2) for x in np.median(before, axis=0)],
                   after_gap_residual_by_symbol_db=[round(float(x), 2) for x in np.median(after, axis=0)])
    if corrupted:
        c = np.array(corrupted)
        out.update(corrupted_windows=len(c), subcarriers_holding_90pct_median=float(np.median(c[:, 0])),
                   residual_peak_subcarrier_median=float(np.median(c[:, 1])),
                   residual_peak_subcarrier_iqr=[float(x) for x in np.percentile(c[:, 1], [25, 75])])
    return out


def conducted(pattern):
    G = np.array([grid(Path(f).read_bytes()) for f in sorted(glob.glob(str(SUB/pattern)))])
    return dict(**level(G), amplitude=amplitude(G), source=pattern)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--level-runs', type=Path, nargs='+', required=True)
    p.add_argument('--gap-runs', type=Path, nargs='+', required=True)
    p.add_argument('--level-bursts', type=int, default=15, help='first N SENSE bursts per run for levels')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    S4 = 'results/p3_lab_P3PDUA_20261210_{}/BOOT_GATE/S4/p3_run/engine/raw/Packet_*.bin'
    AB = 'results/p3pd_agc_ab_tM7BP9k0/{}/p3_run/engine/raw/Packet_*.bin'
    out = dict(schema='OTA_LEVEL_AND_GAPS_V1', script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
               sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
               conducted={f'S4_{b}': conducted(S4.format(b)) for b in ('BOOT01', 'BOOT02')},
               agc_ab_20261203={t: conducted(AB.format(t)) | dict(vref=800 if t[0] in 'AS' else 512)
                                for t in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'S4')},
               agc_ab_note='A1 had 6 sign-inverted windows (results/p3pd_boot_variation_001), so its burst mean is not a level',
               ota={}, gaps={})
    for r in a.level_runs:
        out['ota'][r.name] = run_levels(r.resolve(), a.level_bursts)
    for r in a.gap_runs:
        out['gaps'][r.name] = run_gaps(r.resolve())
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    print(json.dumps({k: out['conducted'][k]['signal_db'] for k in out['conducted']}),
          json.dumps({k: round(v['signal_db'], 2) for k, v in out['ota'].items()}))


if __name__ == '__main__':
    main()
