"""Sensing display products of demo_prep_007 (display only; nothing here decides anything about the session).

Per complete burst (role JOINT, or SENSE), from raw/iq.bin and the burst's own transmitted grid x:
  * motion strength q_b, exactly the definition and arithmetic of
    results/joint_v1_board_entry_20261223_001/scripts/segment_rd.py (burst_q; SHA pinned in SEGMENT_RD_SHA256):
        y = 64 RX windows (int16 / 1024), x = TX grid (int16 / 16384)
        h[w,k] = sum over 14 symbols of y * conj(x) / sum |x|^2
        f = FFT over w of h / 64;  P = |IFFT over k of f|^2
        t_b = argmax P[DC];  q_b = (P[+1] + P[+2] + P[-1] + P[-2]) at t_b / P[DC] at t_b;   shown as 10 log10 q_b
    and the same admission (status COMPLETE, 64 rows, missing_iq 0, consecutive stamps, container SHA, TX SHA);
  * static-removed RD: h minus its slow-time mean over the 64 windows (each burst), then the same FFT / IFFT;
    stored as 10 log10 (P_dyn / P[DC] at t_b), i.e. dB relative to that burst's static direct-path power,
    cropped to +-CROP range bins around t_b, Doppler fftshifted. The dashboard draws it on a FIXED colour scale
    (COLOR_DB), never normalised per map. Axes are bin indices only (no metres, no Hz or m/s);
  * extra-noise flag: per-window residual noise n_w = mean |y - h x|^2 (all 14 symbols, all subcarriers; the
    noise_review.py measure of 12/24) against a causal floor = median of the per-burst median n_w of up to
    FLOOR_BURSTS earlier unflagged bursts (the first burst uses its own median). A window above 4 x floor is an
    extra-noise window; a burst with one or more is flagged EXTRA_NOISE (its q_b is still computed and shown, marked).
Bursts that fail the admission get no q_b and are flagged INCOMPLETE (or EMPTY).
"""
from collections import deque
import hashlib
import json
from pathlib import Path

import numpy as np

N = 1740
WINDOWS = 64
TICKS = 123776
G = 97440
CROP = 24
COLOR_DB = (-80.0, -45.0)      # static-removed RD colour scale, dB re the burst's static direct-path power
CURVE_DB = (-62.0, -22.0)      # q_b axis of the motion-strength curve
NOISE_FACTOR = 4.0
FLOOR_BURSTS = 30
SEGMENT_RD = Path(__file__).resolve().parents[1] / 'joint_v1_board_entry_20261223_001/scripts/segment_rd.py'
SEGMENT_RD_SHA256 = '985f01c2f4606e1db745555bb9eee33a457f5a86873a28a0cd61509544aa00a7'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def grid(b, scale, rows):
    a = np.frombuffer(b, '<i2').reshape(-1, 4)
    return ((a[:, :2] + 1j * a[:, 2:]) / scale).reshape(rows, 14, N)


def admit(folder, wave_path, wave_sha):
    """segment_rd.burst_q's admission. Returns (raw, x, None) or (None, None, reason)."""
    raw = (folder / 'raw/iq.bin').read_bytes()
    idx = load(folder / 'Grid.index.json')
    if sha(raw) != idx['container']['sha256'] or len(idx['rows']) != WINDOWS or len(raw) != WINDOWS * G:
        return None, None, 'RAW_IDENTITY_OR_COUNT'
    w = load(folder / 'WINDOWS.json')
    st = w['stamps']
    if (int(w['missing_iq']) or len(st) != WINDOWS or
            any(int(b['seq']) - int(a['seq']) != 1 or int(b['tick']) - int(a['tick']) != TICKS for a, b in zip(st, st[1:]))):
        return None, None, 'STAMPS'
    tx = Path(wave_path).read_bytes()
    if sha(tx) != wave_sha or any(r['tx_waveform']['sha256'] != wave_sha for r in idx['rows']):
        return None, None, 'TX_IDENTITY'
    return raw, grid(tx, 16384, 1)[0], None


def motion(raw, x):
    """q_b (segment_rd arithmetic), the static-removed crop and the per-window residual noise."""
    y = grid(raw, 1024, WINDOWS)
    h = (y * (x.conj() / np.sum(abs(x) ** 2, axis=0))).sum(axis=1)
    f = np.fft.fft(h, axis=0) / WINDOWS
    p = abs(np.fft.ifft(f, axis=1)) ** 2
    tap = int(np.argmax(p[0]))
    if p[0, tap] <= 0:
        return None
    q = float(p[[1, 2, -1, -2], tap].sum() / p[0, tap])
    dyn = h - h.mean(axis=0)
    pd = abs(np.fft.ifft(np.fft.fft(dyn, axis=0) / WINDOWS, axis=1)) ** 2
    rel = 10 * np.log10(np.maximum(pd / p[0, tap], 1e-30))
    crop = np.fft.fftshift(np.take(rel, range(tap - CROP, tap + CROP + 1), axis=1, mode='wrap'), axes=0)
    # noise_review.py residual (per-window channel from all 14 symbols, same h as above).
    p2 = (abs(x) ** 2).sum(0)
    hn = (y * x.conj()).sum(1) / np.maximum(p2, 1e-9)
    nw = (abs(y - hn[:, None, :] * x) ** 2).mean((1, 2))
    return dict(q=q, tap=tap, static=float(p[0, tap]), crop=crop.astype('float32'), noise=nw)


class NoiseFloor:
    """Causal floor: median of the per-burst median noise of up to FLOOR_BURSTS earlier unflagged bursts."""
    def __init__(self):
        self.history = deque(maxlen=FLOOR_BURSTS)

    def judge(self, nw):
        med = float(np.median(nw))
        floor = float(np.median(self.history)) if self.history else med
        bad = int(np.sum(nw > NOISE_FACTOR * floor))
        if not bad:
            self.history.append(med)
        return dict(floor=floor, bad_windows=bad, median_db_re_floor=round(10 * np.log10(med / floor), 2),
                    max_db_re_floor=round(float(10 * np.log10(nw.max() / floor)), 2), floor_bursts=len(self.history))


def product(folder, wave_path, wave_sha, floor, status):
    """(summary dict, crop array or None). summary has q_db, tap, flags, noise."""
    if status != 'COMPLETE':
        return dict(q_db=None, flags=['INCOMPLETE'], reason='STATUS_' + str(status)), None
    raw, x, why = admit(folder, wave_path, wave_sha)
    if why:
        return dict(q_db=None, flags=['INCOMPLETE'], reason=why), None
    m = motion(raw, x)
    if m is None:
        return dict(q_db=None, flags=['INCOMPLETE'], reason='ZERO_STATIC'), None
    noise = floor.judge(m['noise'])
    flags = ['EXTRA_NOISE'] if noise['bad_windows'] else []
    return dict(q=m['q'], q_db=round(10 * np.log10(m['q']), 3), tap=m['tap'], static=m['static'], flags=flags,
                noise=noise, color_db=list(COLOR_DB), crop_bins=CROP), m['crop']
