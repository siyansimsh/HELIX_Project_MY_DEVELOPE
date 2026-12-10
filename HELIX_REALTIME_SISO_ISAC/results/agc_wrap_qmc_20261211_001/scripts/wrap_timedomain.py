"""Time-domain wrap injection through decimation and FFT, checked with wrap_check.check; offline, read-only.

The three injections in WRAP_CHECK.json were made in the grid: an analytic flat-magnitude, linear-phase
error per symbol. This script injects the wrap where it happens, at the AGC output (491.52 MS/s), and
carries it to the grid the way the receiver does:

  AGC output error e[n]  one component of one sample (or a short run) set to -/+A, A = 65536 (a wrap
                         relative to the unwrapped waveform) or 32768 (an isolated spike that wraps,
                         relative to the clean signal: the conservative case)
  8x decimation          491.52 -> 61.44 MS/s, two stand-ins for FILTER_DS_x8 (the RTL filter is not
                         run here: no XSim). 'ideal' = brickwall |f| < 30.72 MHz; 'fir' = 193-tap
                         Kaiser lowpass (beta 5.65, cut 30.72 MHz), linear phase, delay removed
  CP removal and FFT     slot of 30,944 samples at 61.44 MS/s, CP 400 then 13 x 144 (frame101),
                         2048-point FFT on [CP end, CP end + 2048) of each symbol, subcarrier k at bin
                         (k - 870) mod 2048 (the contiguous mapping checked against the DAC vector)
  scale                  grid units -> AGC output codes by a = R / RMS of the window's own in-band
                         time signal, R the AGC output RMS used in WRAP_CHECK.json (708, 144.1, 288.2)

The error grid is added to one window of a real burst and the burst goes through the unchanged
wrap_check.check. A closure test sends the window's own signal through the same interpolation,
decimation and FFT and compares it with the grid. Positions: fixed (middle of symbol 7's FFT window,
2 samples at 61.44 MS/s before its end, inside its CP) and a uniform random sweep over the slot.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('wrap_check', HERE / 'wrap_check.py')
WC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(WC)

FS, OS, N = 491.52e6, 8, 2048
CP = np.array([400] + [144] * 13)
START = np.concatenate([[0], np.cumsum(N + CP)[:-1]])
WIN = START + CP
SLOT61 = int(START[-1] + CP[-1] + N)          # 30944 = 123776 ticks x 2 lanes / 8
SLOT = SLOT61 * OS
BINS = WC.IDX % N
W, S = 5, 7


def kaiser_lowpass(taps=193, beta=5.65, cut=30.72e6):
    n = np.arange(taps) - (taps - 1) / 2
    h = 2 * cut / FS * np.sinc(2 * cut / FS * n) * np.kaiser(taps, beta)
    return h / h.sum()


H_FIR = kaiser_lowpass()


def decimate(x, kind):
    if kind == 'ideal':
        X = np.fft.fft(x)
        X[np.abs(np.fft.fftfreq(len(x), 1 / FS)) >= FS / OS / 2] = 0
        return np.fft.ifft(X)[::OS]
    d = (len(H_FIR) - 1) // 2
    return np.convolve(x, H_FIR)[d:d + len(x)][::OS]


def synth61(Gw):
    x = np.zeros(SLOT61, complex)
    for s in range(14):
        X = np.zeros(N, complex)
        X[BINS] = Gw[:, s]
        t = np.fft.ifft(X)
        x[START[s]:WIN[s]] = t[-CP[s]:]
        x[WIN[s]:WIN[s] + N] = t
    return x


def interp(x61):
    X = np.fft.fft(x61)
    Y = np.zeros(len(x61) * OS, complex)
    h = len(x61) // 2
    Y[:h], Y[-h:] = X[:h], X[-h:]
    return np.fft.ifft(Y) * OS


def analyze61(x61):
    return np.stack([np.fft.fft(x61[WIN[s]:WIN[s] + N])[BINS] for s in range(14)], axis=1)


def scale(Gw, R):
    x = synth61(Gw)
    r = np.sqrt(np.mean(np.abs(np.concatenate([x[WIN[s]:WIN[s] + N] for s in range(14)]))**2))
    return R / r


def closure(Gw, a, kind):
    back = analyze61(decimate(interp(synth61(Gw) * a), kind)) / a
    act = WC.ACT
    err = np.sum(np.abs(back[act] - Gw[act])**2) / np.sum(np.abs(Gw[act])**2)
    return float(10 * np.log10(err))


def error(pos, shape):
    e = np.zeros(SLOT, complex)
    amp = 32768 if '32768' in shape else 65536
    run = 3 if shape.endswith('x3') else 1
    for k in range(run):
        e[pos + k] += -amp * (1 + 1j if shape.startswith('IQ') else 1)
    return e


def locate(pos):
    p = pos / OS
    s = int(np.searchsorted(START, p, side='right') - 1)
    return s, ('cp' if p < WIN[s] else 'fft')


def inject(G, a, base, pos, shape, kind):
    G2 = G.copy()
    G2[W] += analyze61(decimate(error(pos, shape), kind)) / a
    r = WC.check(G2, [], False)
    s, region = locate(pos)
    hits = [f for f in r['flagged'] if f['window'] == W]
    return dict(position_491=int(pos), symbol=s, region=region, shape=shape, filter=kind,
                wrap_like_added=r['wrap_like'] - base['wrap_like'],
                broadband_added=r['broadband_excess'] - base['broadband_excess'],
                interference_added=r['interference_symbols'] - base['interference_symbols'],
                flagged=[{k: f[k] for k in ('symbol', 'excess_db', 'elevated_share', 'n90', 'amp_db')} for f in hits])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--sweep', type=int, default=64)
    a = p.parse_args()
    est = json.loads((WC.SUB / 'results/agc_gain_survey_20261211_001/ESTIMATE.json').read_text())
    r_ota = est['scenarios']['ota_13cm']['now_codes'][1]
    _, Gc, _ = next(WC.packets('results/p3_lab_P3PDUA_20261210_BOOT02/BOOT_GATE/S4/p3_run/engine/raw/Packet_*.bin'))
    _, Go, _ = next(b for b in WC.bursts(WC.SUB / 'results/P3PDUA_20261210_BOOT02_off_w64_direct') if len(b[1]) == 64)
    cases = dict(conducted_BOOT02_S4=(Gc, 708.0), ota_off_w64_direct=(Go, r_ota), ota_off_w64_direct_qmc2=(Go, 2 * r_ota))
    mid = (WIN[S] + N // 2) * OS + 3
    edge = (WIN[S] + N - 2) * OS + 3
    cp = (START[S] + CP[S] // 2) * OS + 3
    rng = np.random.default_rng(20261211)
    sweep_pos = rng.integers(0, SLOT - 4, a.sweep)
    out = dict(schema='AGC_WRAP_TIMEDOMAIN_V1',
               script=dict(path=str(Path(__file__).resolve().relative_to(WC.SUB)),
                           sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                           wrap_check_sha256=hashlib.sha256((HERE / 'wrap_check.py').read_bytes()).hexdigest()),
               model=dict(fs_agc=FS, decimation=OS, fft=N, cp=CP.tolist(), slot_61=SLOT61, window=W, symbol=S,
                          fir=dict(taps=len(H_FIR), beta=5.65, cut_hz=30.72e6,
                                   gain_db_at_26p1MHz=float(20*np.log10(abs(np.sum(H_FIR*np.exp(-2j*np.pi*26.1e6/FS*np.arange(len(H_FIR)))))))),
                          cp_share=float(CP.sum() / SLOT61)),
               cases={})
    for name, (G, R) in cases.items():
        base = WC.check(G, [], False)
        sc = scale(G[W], R)
        c = dict(agc_out_rms=R, grid_to_codes=sc, closure_db={k: closure(G[W], sc, k) for k in ('ideal', 'fir')},
                 baseline=dict(wrap_like=base['wrap_like'], broadband_excess=base['broadband_excess']), fixed=[], sweep={})
        for kind in ('ideal', 'fir'):
            for shape in ('I_65536', 'I_32768', 'IQ_65536', 'I_65536_x3'):
                for label, pos in (('mid', mid), ('edge', edge), ('cp', cp)):
                    c['fixed'].append(dict(at=label, **inject(G, sc, base, pos, shape, kind)))
            for shape in ('I_65536', 'I_32768'):
                rows = [inject(G, sc, base, int(q), shape, kind) for q in sweep_pos]
                fft_rows = [r for r in rows if r['region'] == 'fft']
                cp_rows = [r for r in rows if r['region'] == 'cp']
                c['sweep'][f'{kind}_{shape}'] = dict(
                    positions=len(rows), in_fft_window=len(fft_rows), in_cp=len(cp_rows),
                    detected_in_fft_window=sum(r['wrap_like_added'] >= 1 for r in fft_rows),
                    detected_in_cp=sum(r['wrap_like_added'] >= 1 for r in cp_rows),
                    any_flag_in_cp=sum(bool(r['flagged']) for r in cp_rows),
                    missed=[{k: r[k] for k in ('position_491', 'symbol', 'region', 'wrap_like_added', 'interference_added', 'flagged')}
                            for r in fft_rows if r['wrap_like_added'] < 1])
        out['cases'][name] = c
        print(name, 'closure', {k: round(v, 1) for k, v in c['closure_db'].items()}, flush=True)
        for f in c['fixed']:
            print(' ', f['filter'], f['shape'], f['at'], f['region'], 'wrap+', f['wrap_like_added'],
                  [(x['symbol'], x['excess_db'], x['n90']) for x in f['flagged']], flush=True)
        for k, v in c['sweep'].items():
            print(' ', k, {kk: vv for kk, vv in v.items() if kk != 'missed'}, len(v['missed']), flush=True)
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
        f.write('\n')


if __name__ == '__main__':
    main()
