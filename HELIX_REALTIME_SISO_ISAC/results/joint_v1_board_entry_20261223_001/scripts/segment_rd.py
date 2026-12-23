"""Segmented RD analysis of one session: 0-100 s nobody, 100-200 s walking, 200-300 s nobody.

DEFINITION (fixed on 2026-12-23 before any board run; not to be changed afterwards. A different analysis goes in
a new file with a new name; this one keeps its SHA-256, which segment results record):

  Session clock   t0 = authorizations/initial.json deadline_ns - seconds * 1e9 (CLOCK_MONOTONIC, the start of the
                  authorized initial period; the dashboard's remaining seconds count down from this deadline).
                  Burst time t = BURST.json start_ns - t0 (native CLOCK_MONOTONIC, start of the burst's capture).
  Segments        A (nobody) 0 <= t < 95 s; B (walking) 105 <= t < 195 s; C (nobody) 205 <= t < 300 s.
                  Bursts in [95, 105) and [195, 205) (5 s either side of each transition) and at t >= 300 s
                  (renewal time) are excluded.
  Bursts used     --schedule joint: role JOINT; --schedule tdm: role SENSE. Fallback SENSE bursts
                  (events joint_fallback) are excluded. A burst is used only with a full aperture: BURST.json
                  status COMPLETE, 64 rows in Grid.index.json, WINDOWS.json missing_iq 0, consecutive stamps
                  (seq + 1, tick + 123,776), raw/iq.bin SHA-256 equal to the index container.
  Per burst       "original" method of joint_grid_feasibility_20261223_001/sensitivity.py (full band), with
                  this burst's own transmitted grid x (JOINT: its camera TB grid; tdm SENSE: frame101):
                    y = RX grid of the 64 windows (int16 / 1024), x = TX grid (int16 / 16384);
                    h[w,k] = sum over 14 symbols of y * conj(x) / sum |x|^2      (per window w, subcarrier k)
                    f = FFT over w of h / 64  (rectangular window; DC bin = slow-time mean)
                    profile = IFFT over k of f; P = |profile|^2
                    direct tap t_b = argmax over range bins of P[DC]    (integer bin, no sub-bin alignment)
                    q_b = (P[+1] + P[+2] + P[-1] + P[-2]) at t_b / P[DC] at t_b
                  (Doppler bins +-1, +-2 = +-31.024 and +-62.048 Hz with 64 windows every 123,776 ticks).
  Per segment     S = linear mean of q_b over the segment's bursts; reported as 10 log10 S (dB re static).
  Contrasts       B-A, B-C, C-A, B-(A u C) in dB (A u C: the pooled bursts of A and C).
  Interval        burst bootstrap 95 % CI: 10,000 resamples, numpy default_rng(20261223), each segment's bursts
                  drawn with replacement in its own count, percentiles 2.5 / 97.5; the pooled A u C uses the
                  A and C draws of the same resample. No correction for time correlation or multiple contrasts.
  Not computed    absolute range, sub-bin alignment, CRC (the image path), any other method.

Usage: segment_rd.py SESSION_ROOT [--out DIR]   (writes DIR/SEGMENTS.json and DIR/per_burst.tsv; reads only)
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

N = 1740
WINDOWS = 64
TICKS = 123776
SEGMENTS = dict(A=(0, 95), B=(105, 195), C=(205, 300))
SEED = 20261223
RESAMPLES = 10000
DOPPLER_HZ = 245760000 / TICKS / WINDOWS


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def grid(b, scale, rows):
    a = np.frombuffer(b, '<i2').reshape(-1, 4)
    return ((a[:, :2] + 1j * a[:, 2:]) / scale).reshape(rows, 14, N)


def burst_q(folder, wave_path, wave_sha):
    raw = (folder / 'raw/iq.bin').read_bytes()
    idx = load(folder / 'Grid.index.json')
    if sha(raw) != idx['container']['sha256'] or len(idx['rows']) != WINDOWS or len(raw) != WINDOWS * 97440:
        return None, 'RAW_IDENTITY_OR_COUNT'
    w = load(folder / 'WINDOWS.json')
    st = w['stamps']
    if (int(w['missing_iq']) or len(st) != WINDOWS or
            any(int(b['seq']) - int(a['seq']) != 1 or int(b['tick']) - int(a['tick']) != TICKS for a, b in zip(st, st[1:]))):
        return None, 'STAMPS'
    tx = Path(wave_path).read_bytes()
    if sha(tx) != wave_sha or any(r['tx_waveform']['sha256'] != wave_sha for r in idx['rows']):
        return None, 'TX_IDENTITY'
    x = grid(tx, 16384, 1)[0]
    y = grid(raw, 1024, WINDOWS)
    h = (y * (x.conj() / np.sum(abs(x) ** 2, axis=0))).sum(axis=1)
    f = np.fft.fft(h, axis=0) / WINDOWS
    p = abs(np.fft.ifft(f, axis=1)) ** 2
    tap = int(np.argmax(p[0]))
    if p[0, tap] <= 0:
        return None, 'ZERO_STATIC'
    return dict(tap=tap, q=float(p[[1, 2, -1, -2], tap].sum() / p[0, tap]), static=float(p[0, tap])), None


def db(v):
    return float(10 * np.log10(v)) if v > 0 else None


def analyse(root):
    cfg = load(root / 'TDM_CONFIG.json')
    schedule = cfg.get('schedule', 'tdm')
    role = 'JOINT' if schedule == 'joint' else 'SENSE'
    init = load(root / 'authorizations/initial.json')
    t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
    rows, skipped = [], {}
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e['role'] not in ('SENSE', 'JOINT') or not e.get('receipt'):
            continue
        folder = Path(e['receipt']['path']).parent
        b = load(folder / 'BURST.json')
        t = (int(b['start_ns']) - t0) / 1e9
        why = None
        if e.get('joint_fallback'):
            why = 'FALLBACK_SENSE'
        elif e['role'] != role:
            why = 'ROLE_' + e['role']
        elif b['status'] != 'COMPLETE':
            why = 'STATUS_' + b['status']
        seg = next((s for s, (lo, hi) in SEGMENTS.items() if lo <= t < hi), None)
        if why is None and seg is None:
            why = 'TRANSITION_OR_OUTSIDE'
        row = dict(event=e['number'], burst=int(b['burst']), role=e['role'], t_s=round(t, 6), segment=seg)
        if why is None:
            job = load(root / f"JOB_{b['burst']}.json")
            q, why = burst_q(folder, job['waveform']['path'], job['waveform']['sha256'])
            if q:
                row.update(q)
        row['excluded'] = why
        if why:
            skipped[why] = skipped.get(why, 0) + 1
        rows.append(row)
    used = {s: np.array([r['q'] for r in rows if r['segment'] == s and not r['excluded']]) for s in SEGMENTS}
    rng = np.random.default_rng(SEED)
    draws = {s: (rng.integers(len(v), size=(RESAMPLES, len(v))) if len(v) else None) for s, v in used.items()}
    def boot(s):
        return used[s][draws[s]].mean(axis=1) if len(used[s]) else None
    point = {s: (float(v.mean()) if len(v) else None) for s, v in used.items()}
    samples = {s: boot(s) for s in SEGMENTS}
    if len(used['A']) and len(used['C']):
        pooled = np.concatenate([used['A'], used['C']])
        point['AC'] = float(pooled.mean())
        samples['AC'] = np.concatenate([used['A'][draws['A']], used['C'][draws['C']]], axis=1).mean(axis=1)
    def interval(a, b=None):
        if a is None or (b is None and False):
            return None
        with np.errstate(divide='ignore'):
            x = 10 * np.log10(a) - (10 * np.log10(b) if b is not None else 0)
        x = x[np.isfinite(x)]
        return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))] if len(x) else None
    seg_out = {s: dict(bursts=int(len(used[s])), range_s=list(SEGMENTS[s]), mean_q_db=db(point[s]) if point[s] is not None else None,
                       ci95_db=interval(samples[s]) if samples[s] is not None else None) for s in SEGMENTS}
    contrasts = {}
    for name, (a, b) in dict(B_minus_A=('B', 'A'), B_minus_C=('B', 'C'), C_minus_A=('C', 'A'), B_minus_AC=('B', 'AC')).items():
        if point.get(a) and point.get(b):
            contrasts[name] = dict(db=db(point[a]) - db(point[b]), ci95_db=interval(samples[a], samples[b]))
        else:
            contrasts[name] = None
    return dict(schema='P3_SEGMENT_RD_V1', session=str(root), schedule=schedule, role_used=role, run_id=cfg['run_id'],
                mode=cfg['mode'], t0_ns=t0, seconds=int(init['seconds']), doppler_bin_hz=DOPPLER_HZ,
                segments=seg_out, contrasts=contrasts, excluded=skipped, bursts_total=len(rows),
                definition_sha256=sha(Path(__file__).read_bytes()), seed=SEED, resamples=RESAMPLES), rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('session', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=False)
    result, rows = analyse(a.session.resolve())
    with (out / 'per_burst.tsv').open('w') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        keys = ['event', 'burst', 'role', 't_s', 'segment', 'excluded', 'tap', 'q', 'static']
        w.writerow(keys)
        for r in rows:
            w.writerow([r.get(k, '') if r.get(k) is not None else '' for k in keys])
    (out / 'SEGMENTS.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(segments=result['segments'], contrasts=result['contrasts'], excluded=result['excluded']),
                     ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
