"""Offline control: does the JOINT Range-Doppler depend on using the burst's own transmitted grid as the reference?

Data: 12/24 BOOT11 joint session (read only). For every JOINT burst with a complete 64-window aperture, the same received
IQ goes through demo_prep_005's own RD path (ota_live.joint_channel -> demo_prep_003 ota_live.burst_product: matched
filter conj(x)/sum_symbols|x|^2 per subcarrier, IFFT over subcarriers, slow-time FFT, MTI / amp_mean) three times; only
the matched-filter grid x changes:
  (a) own   : the burst's own transmitted grid, verified by joint.joint_reference (what the live dashboard uses)
  (b) f101  : the fixed TDM SENSE grid frame101 (TDM_CONFIG waveform, pinned by sha256)
  (c) prev  : the grid of the previous JOINT burst (its sha256 must differ from (a))
Everything else (acceptance checks incl. the per-window tx identity against the burst's own grid, tap, MTI, floors) is
the same code with the same arguments.

Metrics per burst and case, in dB relative to the direct-path static power of case (a), S_a (same reference for all):
  peak          raw map at 0 Hz on the case's own direct tap = that case's S (|slot-mean profile at tap|^2)
  raw floor     median of the raw RD (no clutter removal), all 64 Doppler bins, far range bins
  mti floor     median of the MTI+amp_mean RD (the dashboard default), non-zero Doppler bins, far range bins
  far range     circular offset from the case-(a) tap of 100 .. NSC-100 bins (>= 287 m either way; a room has nothing
                there, so this is the noise / self-interference level)
  gap           peak - floor
  q_b           raw[Doppler +-1,+-2] / raw[0] at the tap (the motion-strength ratio of sensing7 / segment_rd)
  grid overlap  share of resource elements where x_case == x_a (1/16384 tolerance), per OFDM symbol, and the coherent
                gain the grids alone predict for the direct-path peak, 20 log10 |mean_k g_k| (see overlap())
Usage: grid_reference.py OUT_DIR   (OUT_DIR must not exist; files written with mode 'x')
"""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'demo_prep_005'))
import base  # noqa: E402,F401  (005 import order)
import ota_live as L5  # noqa: E402  (demo_prep_005/ota_live.py)

O = L5.O               # demo_prep_003/ota_live.py
B = O.base             # scripts/ota-fan-rd (grid, checked, TX_101, SIZE)
JOINT = R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954'
TDM = R / 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117176866981905'
MAIN = 72
FAR = 100
CASES = ('own', 'f101', 'prev')


def load(p):
    return json.loads(Path(p).read_text())


def tree_digest(root):
    """sha256 over (relative path, size, sha256 of content) of every file: the read-only check."""
    h, n = hashlib.sha256(), 0
    for dirpath, dirnames, files in os.walk(root):
        dirnames.sort()
        for f in sorted(files):
            p = Path(dirpath) / f
            d = hashlib.sha256()
            with open(p, 'rb') as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b''):
                    d.update(chunk)
            h.update(f'{p.relative_to(root)}\t{p.stat().st_size}\t{d.hexdigest()}\n'.encode())
            n += 1
    return dict(files=n, digest=h.hexdigest())


def grid_x(wave):
    return B.grid(B.checked(wave, size=B.SIZE), 16384)


def metrics(h, S_a_db, tap_a):
    product, _ = O.burst_product(h)
    tap, S_db = product['tap'], product['static_db']
    scale = 10 ** ((S_db - S_a_db) / 10)                 # rel (re this case's S) -> re S_a
    raw, mti = product['rel']['raw'] * scale, product['rel']['mti_amp'] * scale
    freq = product['freq']
    nsc = raw.shape[1]
    off = (np.arange(nsc) - tap_a) % nsc
    far = (off >= FAR) & (off <= nsc - FAR)
    nz = freq != 0
    z = int(np.flatnonzero(freq == 0)[0])
    db = lambda v: float(10 * np.log10(v))
    raw_floor = db(np.median(raw[:, far]))
    mti_floor = db(np.median(mti[np.ix_(nz, far)]))
    peak = S_db - S_a_db
    q = (raw[z + 1, tap] + raw[z + 2, tap] + raw[z - 1, tap] + raw[z - 2, tap]) / raw[z, tap]
    return dict(tap=tap, peak_db=peak, raw_floor_db=raw_floor, raw_gap_db=peak - raw_floor,
                raw_floor_0hz_db=db(np.median(raw[z, far])), raw_floor_nonzero_db=db(np.median(raw[np.ix_(nz, far)])),
                mti_floor_db=mti_floor, mti_gap_db=peak - mti_floor,
                dashboard_floor_db=product['floors']['mti_amp'] + S_db - S_a_db, q_b_db=db(q)), product


def overlap(xa, xc):
    """RE agreement of a reference grid xc with the burst's own grid xa, and the coherent gain it predicts.
    With y = H x_a, the matched filter gives H g_k on subcarrier k, g_k = sum_s conj(xc) x_a / sum_s |xc|^2; the
    direct-path peak of the slot-mean profile then scales by |mean_k g_k|^2 relative to case (a), where g_k = 1."""
    same = np.isclose(xa, xc, rtol=0, atol=1 / 16384)
    g = np.sum(np.conj(xc) * xa, axis=1) / np.sum(abs(xc) ** 2, axis=1)
    return dict(re_share=float(same.mean()), identical_symbols=[int(s) for s in np.flatnonzero(same.all(axis=0))],
                symbol_share=[round(float(v), 4) for v in same.mean(axis=0)],
                predicted_peak_db=float(20 * np.log10(abs(g.mean()))))


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    before = {s.name: tree_digest(s) for s in (JOINT, TDM)}
    cfg = load(JOINT / 'TDM_CONFIG.json')
    N, run_id = int(cfg['limits']['sensing_copies']), cfg['run_id']
    f101 = cfg['waveform']
    if f101['sha256'] != B.TX_101:
        raise SystemExit('frame101 pin')
    M_f101 = O.Matched(f101).matched
    x_f101 = grid_x(f101)
    events = [load(p) for p in sorted((JOINT / 'events').glob('*.json'))]
    for k, e in enumerate(events, 1):
        e['number'] = k
    joint = sorted((e for e in events if e['role'] == 'JOINT'), key=lambda e: e['joint']['burst'])
    res = {int(r['burst']): r for r in csv.DictReader(open(JOINT / 'RF_RESERVATIONS.tsv'), delimiter='\t')}
    rows, skipped, products = [], [], {}
    prev = None
    for e in joint:
        b, wave = e['joint']['burst'], e['joint']['waveform']
        if res[b]['role'] != 'JOINT' or res[b]['wave_sha256'] != wave['sha256']:
            raise SystemExit(f'burst {b}: reservation identity')
        folder = Path(e['receipt']['path']).parent
        ref = L5.joint_reference(JOINT, folder, candidate=wave)          # (a) verified as the live viewer does
        M_own = L5.grid_matched(ref['waveform'])
        h_a, reason = L5.joint_channel(folder, N, run_id, M_own, wave['sha256'])
        p_wave = prev
        prev = wave
        if h_a is None:
            skipped.append(dict(burst=b, event=e['number'], reason=reason))
            continue
        if p_wave is None:
            skipped.append(dict(burst=b, event=e['number'], reason='NO_PREVIOUS_JOINT (all three cases skipped)'))
            continue
        if p_wave['sha256'] == wave['sha256'] or p_wave['sha256'] == f101['sha256']:
            skipped.append(dict(burst=b, event=e['number'], reason='PREVIOUS_GRID_NOT_DIFFERENT'))
            continue
        x_a, x_p = grid_x(ref['waveform']), grid_x(p_wave)
        h = dict(own=h_a)
        for name, M in (('f101', M_f101), ('prev', L5.grid_matched(p_wave))):
            h[name], r2 = L5.joint_channel(folder, N, run_id, M, wave['sha256'])
            if h[name] is None:
                raise SystemExit(f'burst {b}: {name} rejected ({r2}) although own accepted')
        S_a_db = float(10 * np.log10(abs(np.fft.ifft(h_a, axis=1).mean(axis=0)).max() ** 2))
        tap_a = L5.tap_of(h_a)
        row = dict(burst=b, event=e['number'], crc=e.get('crc'), state=e['state'], own_sha=wave['sha256'],
                   prev_sha=p_wave['sha256'], f101_sha=f101['sha256'], S_a_db=S_a_db,
                   overlap_f101=overlap(x_a, x_f101), overlap_prev=overlap(x_a, x_p))
        for name in CASES:
            m, prod = metrics(h[name], S_a_db, tap_a)
            row[name] = m
            if b == MAIN:
                products[name] = prod
        if abs(row['own']['peak_db']) > 1e-9:
            raise SystemExit(f'burst {b}: own reference not 0 dB')
        rows.append(row)
    if MAIN not in [r['burst'] for r in rows]:
        raise SystemExit(f'burst {MAIN} not usable')
    main_row = next(r for r in rows if r['burst'] == MAIN)
    if main_row['crc'] is not True:
        raise SystemExit(f'burst {MAIN}: CRC not PASS')
    np.savez(out / f'burst{MAIN}_products.npz', **{f'{c}_{k}': np.asarray(products[c][k] if k != 'rel' else 0)
                                                  for c in CASES for k in ('tap', 'freq')},
             **{f'{c}_raw': products[c]['rel']['raw'] * 10 ** ((products[c]['static_db'] - main_row['S_a_db']) / 10)
                for c in CASES},
             **{f'{c}_mti_amp': products[c]['rel']['mti_amp'] * 10 ** ((products[c]['static_db'] - main_row['S_a_db']) / 10)
                for c in CASES})
    keys = ('peak_db', 'raw_floor_db', 'raw_gap_db', 'raw_floor_0hz_db', 'raw_floor_nonzero_db', 'mti_floor_db',
            'mti_gap_db', 'dashboard_floor_db', 'q_b_db')
    summary = dict(n_bursts=len(rows), skipped=skipped, far_offset_bins=FAR, main=main_row, cases={})
    for c in CASES:
        summary['cases'][c] = {k: float(np.median([r[c][k] for r in rows])) for k in keys}
        summary['cases'][c]['tap_same_as_own'] = sum(r[c]['tap'] == r['own']['tap'] for r in rows)
        if c != 'own':
            summary['cases'][c]['delta_vs_own_median'] = {k: float(np.median([r[c][k] - r['own'][k] for r in rows]))
                                                          for k in keys}
            summary['cases'][c]['delta_vs_own_range'] = {k: [float(min(r[c][k] - r['own'][k] for r in rows)),
                                                             float(max(r[c][k] - r['own'][k] for r in rows))] for k in keys}
    for c in ('f101', 'prev'):
        ov = [r[f'overlap_{c}'] for r in rows]
        summary[f'overlap_{c}'] = dict(predicted_peak_db_median=float(np.median([o['predicted_peak_db'] for o in ov])),
                                       predicted_minus_measured_db=[float(min(r[f'overlap_{c}']['predicted_peak_db'] - r[c]['peak_db'] for r in rows)),
                                                                    float(max(r[f'overlap_{c}']['predicted_peak_db'] - r[c]['peak_db'] for r in rows))],
                                       symbol_share_median=[float(np.median([o['symbol_share'][k] for o in ov])) for k in range(14)],
                                       re_share_median=float(np.median([o['re_share'] for o in ov])),
                                       re_share_range=[min(o['re_share'] for o in ov), max(o['re_share'] for o in ov)],
                                       identical_symbols=sorted({tuple(o['identical_symbols']) for o in ov}))
    with open(out / 'PER_BURST.tsv', 'x', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['burst', 'event', 'crc', 'state', 'own_sha', 'prev_sha', 'S_a_db'] +
                   [f'{c}_{k}' for c in CASES for k in ('tap',) + keys] + ['f101_re_share', 'prev_re_share'])
        for r in rows:
            w.writerow([r['burst'], r['event'], r['crc'], r['state'], r['own_sha'][:16], r['prev_sha'][:16],
                        f"{r['S_a_db']:.3f}"] + [r[c][k] if k == 'tap' else f'{r[c][k]:.3f}' for c in CASES
                                                for k in ('tap',) + keys] +
                       [f"{r['overlap_f101']['re_share']:.5f}", f"{r['overlap_prev']['re_share']:.5f}"])
    after = {s.name: tree_digest(s) for s in (JOINT, TDM)}
    summary['sessions_read_only'] = dict(before=before, after=after, unchanged=before == after)
    (out / 'SUMMARY.json').open('x').write(json.dumps(summary, indent=1, ensure_ascii=False, default=list))
    print(json.dumps({c: summary['cases'][c] for c in CASES}, indent=1, default=list))
    print('skipped', len(skipped), 'unchanged', before == after)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
