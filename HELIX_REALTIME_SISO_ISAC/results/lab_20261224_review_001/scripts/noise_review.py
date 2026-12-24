"""Independent re-check of the "extra noise" observation (read-only, exploratory, written 2026-12-24 after the lab).

Different from joint_board_20261224_001/noise_hits.py on purpose:
  * channel per window and subcarrier from ALL 14 symbols (no symbol exclusion loop);
  * noise per window = mean |y - h x|^2; per band (12 x 145 subcarriers) and per symbol kept;
  * floor = session median of per-window noise, per band floor = session median of per-band noise;
  * "extra-noise window" at 4 x floor, with 2 x and 8 x also counted (threshold sensitivity);
  * excess spectrum of the extra-noise windows is compared with the channel spectrum |h|^2 of the same windows
    (if the excess followed |h|^2 it would look multiplicative, e.g. time variation; if not, additive);
  * per-window file position is kept, so a fixed-position artefact (one bad window per burst) shows up.
Uses the transmitted grid x from the session's own JOB/waveform files; this is a measurement of residual, not of
data content. Writes OUT/<session>/SESSION.json and OUT/<session>/bursts.tsv (mode 'x').

Usage: noise_review.py SESSION_ROOT OUT_DIR
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

N = 1740
G = 14 * N * 4
BANDS = 12
load = lambda p: json.loads(Path(p).read_text())


def grid(b, scale):
    a = np.frombuffer(b[:len(b) // G * G], '<i2').reshape(-1, 4).astype('f4') / scale
    return (a[:, :2] + 1j * a[:, 2:]).astype('c8').reshape(-1, 14, N)


def db(v):
    return 10 * np.log10(np.maximum(np.asarray(v, 'f8'), 1e-15))


def t0_of(root, first_start):
    try:
        a = load(root / 'authorizations/initial.json')
        return int(a['deadline_ns']) - int(a['seconds']) * 10**9, 'AUTH_INITIAL'
    except Exception:
        return first_start, 'FIRST_BURST'


def main(root, out):
    rows, win = [], []
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e.get('role') not in ('SENSE', 'JOINT', 'COMM') or not e.get('receipt'):
            continue
        d = Path(e['receipt']['path']).parent
        b = load(d / 'BURST.json')
        want = 2 if e['role'] == 'COMM' else 64
        y = grid((d / 'raw/iq.bin').read_bytes(), 1024)
        r = dict(burst=int(b['burst']), role=e['role'], start_ns=int(b['start_ns']), status=b['status'],
                 windows=len(y), missing=want - len(y),
                 crc={True: 'PASS', False: 'FAIL'}.get(e.get('crc'), '-'))
        if len(y):
            x = grid(Path(load(root / f"JOB_{b['burst']}.json")['waveform']['path']).read_bytes(), 16384)
            if e['role'] == 'COMM' and len(x) != len(y):
                r['note'] = 'COMM_WINDOW_COUNT_MISMATCH'
                x = x[:1]
            xx = x if len(x) == len(y) else np.broadcast_to(x[:1], y.shape)
            p2 = (abs(xx) ** 2).sum(1)
            h = (y * xx.conj()).sum(1) / np.maximum(p2, 1e-9)
            e2 = abs(y - h[:, None, :] * xx) ** 2
            nb = e2.reshape(len(y), 14, BANDS, N // BANDS).mean((1, 3))
            ns = e2.mean(2)
            ch = (abs(h) ** 2).reshape(len(y), BANDS, N // BANDS).mean(2)
            for w in range(len(y)):
                win.append((r['burst'], w, nb[w], ns[w], ch[w]))
        rows.append(r)
    t0, t0_src = t0_of(root, min(r['start_ns'] for r in rows))
    for r in rows:
        r['t_s'] = round((r.pop('start_ns') - t0) / 1e9, 3)
    tb = {r['burst']: r['t_s'] for r in rows}
    NB = np.array([w[2] for w in win])
    NS = np.array([w[3] for w in win])
    CH = np.array([w[4] for w in win])
    nw = NB.mean(1)
    floor = float(np.median(nw))
    floor_b = np.median(NB, 0)
    bad = nw > 4 * floor
    pos = np.array([w[1] for w in win])
    bur = np.array([w[0] for w in win])
    t = np.array([tb[x] for x in bur])
    per_burst_bad = {}
    for x, k in zip(bur, bad):
        per_burst_bad[int(x)] = per_burst_bad.get(int(x), 0) + int(k)
    for r in rows:
        sel = bur == r['burst']
        r['bad_windows'] = per_burst_bad.get(r['burst'], 0)
        r['median_noise_db_re_floor'] = round(float(db(np.median(nw[sel])) - db(floor)), 2) if sel.any() else ''
        r['w1_noise_db_re_floor'] = round(float(db(nw[sel][1]) - db(floor)), 2) if sel.sum() > 1 else ''

    def shape(mask):
        if not mask.any():
            return None
        ex = np.median(NB[mask] / floor_b, 0)
        chn = np.median(CH[mask], 0)
        exc_abs = np.median(NB[mask] - floor_b, 0)
        return dict(windows=int(mask.sum()),
                    excess_over_floor_db=[round(float(v), 2) for v in db(ex)],
                    channel_db_re_mean=[round(float(v), 2) for v in db(chn) - db(chn).mean()],
                    excess_abs_over_channel_db_re_mean=[round(float(v), 2) for v in
                                                         db(np.maximum(exc_abs, 1e-15) / chn) -
                                                         db(np.maximum(exc_abs, 1e-15) / chn).mean()],
                    symbols_hit_hist=np.bincount((NS[mask] > 4 * floor).sum(1), minlength=15).tolist(),
                    file_position_hist={str(k): int(v) for k, v in
                                        zip(*np.unique(pos[mask], return_counts=True))})

    minutes = []
    for lo in range(0, int(max(r['t_s'] for r in rows)) + 1, 60):
        m = (t >= lo) & (t < lo + 60)
        q = [r for r in rows if lo <= r['t_s'] < lo + 60]
        minutes.append(dict(t_s=[lo, lo + 60], windows=int(m.sum()),
                            extra_pct=round(100 * float(bad[m].mean()), 2) if m.any() else None,
                            missing=sum(r['missing'] for r in q),
                            crc_fail=sum(r['crc'] == 'FAIL' for r in q),
                            crc_n=sum(r['crc'] != '-' for r in q),
                            shape=shape(m & bad)))
    tail_lo = max(r['t_s'] for r in rows) - 60
    m_tail = t >= tail_lo
    s = dict(schema='HELIX_NOISE_REVIEW_SESSION_V1', session=str(root), t0=t0_src, bursts=len(rows),
             windows=int(len(nw)), missing=sum(r['missing'] for r in rows),
             crc_fail=sum(r['crc'] == 'FAIL' for r in rows), crc_n=sum(r['crc'] != '-' for r in rows),
             floor_db=round(float(db(floor)), 2),
             floor_band_db=[round(float(v), 2) for v in db(floor_b)],
             extra_pct={str(k): round(100 * float((nw > k * floor).mean()), 2) for k in (2, 4, 8)},
             all_extra=shape(bad), minutes=minutes,
             last_60s=dict(t_s=[round(tail_lo, 2), None], extra_pct=round(100 * float(bad[m_tail].mean()), 2),
                           missing=sum(r['missing'] for r in rows if r['t_s'] >= tail_lo),
                           shape=shape(m_tail & bad)))
    out.mkdir(parents=True, exist_ok=False)
    (out / 'SESSION.json').open('x').write(json.dumps(s, indent=1) + '\n')
    keys = ['burst', 'role', 't_s', 'status', 'windows', 'missing', 'crc', 'bad_windows',
            'median_noise_db_re_floor', 'w1_noise_db_re_floor', 'note']
    with (out / 'bursts.tsv').open('x', newline='') as f:
        w = csv.DictWriter(f, keys, delimiter='\t', extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    print(root.name, s['bursts'], s['windows'], s['extra_pct'], s['floor_db'])


if __name__ == '__main__':
    r = Path(sys.argv[1]).resolve()
    main(r, Path(sys.argv[2]) / r.name)
