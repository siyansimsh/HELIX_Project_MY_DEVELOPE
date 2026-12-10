"""AGC output wrap check on saved grids, and the peak margin of QMC x2; offline, read-only.

The PL delivers frame101 grids after AGC, two half-band decimations and the FFT, so the AGC's own
time-domain output is not saved. A wrapped AGC sample (low 16 bits of the product, no saturation)
is an error of about 2^16 codes in one sample; after decimation and FFT it is a flat, broadband
error over every subcarrier of that OFDM symbol (for one wrap: about -12 dB re the per-RE signal in
conducted, +2 dB in OTA, i.e. >= +13 dB over the noise floor in both). The checks are therefore:

  saturation   grid components with |I| or |Q| >= 32000 (and >= 16384)
  polarity     per-symbol complex scale against the burst median: |arg| > 160 deg
  amplitude    the same scale outside +-6 dB
  broadband    per-symbol residual, median over the active subcarriers, against the median of
               that symbol over the burst's windows: > +6 dB ("broadband excess"); also the share
               of subcarriers elevated by > 6 dB, to tell broadband (> 50 %) from the known
               narrowband interference (about 330 of 1740 subcarriers)
  empty        windows whose median symbol scale is below -10 dB: the signal is absent (a missing
               signal also gives a broadband residual, but it is not an added error)
  wrap-like    broadband excess on > 50 % of subcarriers while the symbol scale stays within +-3 dB,
               the window is not empty, and 90 % of the added residual energy needs >= 1,000
               subcarriers (white): the signature of an added impulsive error. Excess symbols that
               fail the last test are counted as interference.
  injection    self-test: one wrapped AGC sample (error 2^16 codes, scaled to grid units through the
               burst's own signal level and the estimated AGC output RMS) is added to one symbol of a
               conducted and an OTA burst; it must come out wrap-like
  crest        in-band time-domain crest from the IFFT of the received grid (contiguous mapping,
               4x oversampled; checked against the DAC vector: 10.80 vs 10.91 dB PAPR)

w0 of every burst is reported separately: its first symbols are the AGC lock transient.
"""
import argparse
import glob
import hashlib
import json
import math
from pathlib import Path

import numpy as np

NSC, NFFT = 1740, 2048 * 4
N90_WRAP = 1000
SUB = Path(__file__).resolve().parents[3]
TX = SUB / 'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin'


def grid(b):
    q = np.frombuffer(b, dtype='<i2').reshape(-1, 4)
    return (q[:, :2].ravel() + 1j*q[:, 2:].ravel()).reshape(NSC, 14, order='F').astype(complex)


def raw_parts(b):
    return np.frombuffer(b, dtype='<i2')


ACT = np.abs(grid(TX.read_bytes())) > 0
IDX = np.arange(NSC) - 870


def crest(G):
    """Per window/symbol: component peak / complex RMS of the in-band time signal."""
    X = np.zeros((G.shape[0], 14, NFFT), complex)
    X[:, :, IDX] = np.transpose(G, (0, 2, 1))
    x = np.fft.ifft(X, axis=2)
    rms = np.sqrt(np.mean(np.abs(x)**2, axis=2))
    comp = np.maximum(np.abs(x.real).max(axis=2), np.abs(x.imag).max(axis=2))
    return comp / rms, 20*np.log10(np.abs(x).max(axis=2)/rms)


def check(G, raws, do_crest):
    """G: windows x 1740 x 14 of one burst. Returns per-burst counters."""
    out = dict(windows=len(G))
    v = np.concatenate([raw_parts(r) for r in raws]) if raws else np.zeros(1, np.int16)
    out.update(components=int(v.size), max_abs=int(np.abs(v.astype(np.int32)).max()),
               ge_32000=int(np.sum(np.abs(v.astype(np.int32)) >= 32000)),
               ge_16384=int(np.sum(np.abs(v.astype(np.int32)) >= 16384)))
    if len(G) < 4:
        return out
    m = np.median(G.real, axis=0) + 1j*np.median(G.imag, axis=0)
    c = np.full((len(G), 14), np.nan + 0j)
    res = np.zeros((len(G), NSC, 14))
    for s in range(14):
        a = ACT[:, s]
        den = np.vdot(m[a, s], m[a, s]).real
        if den <= 0:
            continue
        c[:, s] = (G[:, a, s] @ np.conj(m[a, s])) / den
        res[:, :, s] = np.abs(G[:, :, s] - c[:, s, None]*m[None, :, s])**2 * a
    ok = ~np.isnan(c)
    ang = np.degrees(np.abs(np.angle(np.where(ok, c, 1))))
    amp = 20*np.log10(np.maximum(np.abs(np.where(ok, c, 1)), 1e-6))
    flip = ok & (ang > 160) & (np.abs(c) > .25)
    jump = ok & (np.abs(amp) > 6)
    med_sc = np.array([[np.median(res[w, ACT[:, s], s]) for s in range(14)] for w in range(len(G))])
    base = np.median(med_sc, axis=0)
    excess = 10*np.log10(np.maximum(med_sc, 1e-12) / np.maximum(base, 1e-12))
    base_sc = np.median(res, axis=0)
    elev = np.array([[np.mean(res[w, ACT[:, s], s] > 4*np.maximum(base_sc[ACT[:, s], s], 1e-12))
                      for s in range(14)] for w in range(len(G))])
    bb = excess > 6
    wide = bb & (elev > .5)
    # A window whose signal is absent (median symbol scale below -10 dB) also shows a broadband
    # residual, but it is a missing signal, not an added error: count it apart.
    empty_w = np.nanmedian(np.where(ok, amp, np.nan), axis=1) < -10
    cand = wide & (np.abs(amp) < 3) & ~empty_w[:, None]
    # Spectral spread of the added residual: a wrapped sample is white over the band (90 % of the
    # excess energy needs ~1,500 subcarriers); the known interference needs ~250-420.
    n90 = np.zeros((len(G), 14), int)
    for w, s in zip(*np.where(bb & ~empty_w[:, None])):
        e = np.maximum(res[w, :, s] - base_sc[:, s], 0)
        srt = np.sort(e)[::-1]
        n90[w, s] = int(np.searchsorted(np.cumsum(srt), .9*srt.sum())) + 1 if srt.sum() > 0 else 0
    wrap_like = cand & (n90 >= N90_WRAP)
    interference = bb & ~empty_w[:, None] & ~wrap_like
    w0 = np.zeros_like(flip); w0[0] = True
    rest = ~w0
    out.update(symbols=int(ok.sum()), symbols_w0=int(ok[0].sum()),
               polarity_flips=int((flip & rest).sum()), polarity_flips_w0=int((flip & w0).sum()),
               amplitude_jumps=int((jump & rest).sum()), amplitude_jumps_w0=int((jump & w0).sum()),
               broadband_excess=int((bb & rest).sum()), broadband_excess_w0=int((bb & w0).sum()),
               broadband_wide=int((wide & rest).sum()), broadband_wide_w0=int((wide & w0).sum()),
               empty_windows=int(empty_w[1:].sum()), empty_windows_w0=int(empty_w[0]),
               wrap_like=int((wrap_like & rest).sum()), wrap_like_w0=int((wrap_like & w0).sum()),
               interference_symbols=int((interference & rest).sum()),
               n90_max_non_empty=int(n90[1:].max()) if len(G) > 1 else 0,
               excess_max_db_signal_present=float(np.max(np.where(~empty_w[:, None] & rest & ok, excess, -99))),
               excess_max_db=float(excess[1:].max()), excess_max_db_w0=float(excess[0].max()),
               flagged=[dict(window=int(w), symbol=int(s), excess_db=round(float(excess[w, s]), 2),
                             elevated_share=round(float(elev[w, s]), 3), angle_deg=round(float(ang[w, s]), 1),
                             amp_db=round(float(amp[w, s]), 2), n90=int(n90[w, s]))
                        for w, s in zip(*np.where((wrap_like | flip) | (bb & ~empty_w[:, None])))][:40])
    if do_crest:
        k, p = crest(G[1:])
        out.update(crest_component=[float(x) for x in np.percentile(k, [50, 99, 100])],
                   papr_db=[float(x) for x in np.percentile(p, [50, 99, 100])])
    return out


def injection(G, rms_agc_out, seed):
    """Add one wrapped AGC-output sample to window 5, symbol 7 and return the check of that burst.

    Error per RE relative to signal per RE = (2^16)^2 * (52.2/491.52) / (16384 * R^2), R the AGC
    output RMS: one sample of the 16,384 per symbol at 491.52 MS/s, the in-band share of a white
    impulse; phase is a linear ramp of a random sample position."""
    rng = np.random.default_rng(seed)
    G = G.copy()
    m = np.median(G.real, axis=0) + 1j*np.median(G.imag, axis=0)
    w, s = 5, 7
    sig = np.sqrt(np.mean(np.abs(m[ACT[:, s], s])**2))
    ratio = (2**16)**2 * (52.2/491.52) / (16384 * rms_agc_out**2)
    n0 = rng.integers(0, 2048)
    G[w, :, s] += np.sqrt(ratio) * sig * np.exp(-2j*np.pi*IDX*n0/2048)
    r = check(G, [], False)
    hit = [f for f in r['flagged'] if f['window'] == w and f['symbol'] == s]
    return dict(rms_agc_out=rms_agc_out, error_re_signal_db=10*math.log10(ratio), detected_wrap_like=r['wrap_like'] >= 1,
                flagged=hit, wrap_like_total=r['wrap_like'])


def bursts(run):
    for w in sorted(glob.glob(f'{run}/p3_run/Burst_*/WINDOWS.json'), key=lambda p: int(Path(p).parent.name[6:])):
        folder = Path(w).parent
        if not (folder/'raw/iq.bin').is_file():
            continue
        data = (folder/'raw/iq.bin').read_bytes()
        rows = json.loads((folder/'Grid.index.json').read_text())['rows']
        raws = [data[int(r['raw']['offset']):int(r['raw']['offset'])+int(r['raw']['size_bytes'])] for r in rows]
        yield folder.name, np.array([grid(r) for r in raws]), raws


def packets(pattern):
    files = sorted(glob.glob(str(SUB/pattern)), key=lambda p: int(Path(p).stem.split('_')[1]))
    raws = [Path(f).read_bytes() for f in files]
    yield 'S4', np.array([grid(r) for r in raws]), raws


SUM = ('windows', 'components', 'ge_32000', 'ge_16384', 'symbols', 'symbols_w0', 'polarity_flips', 'polarity_flips_w0',
       'amplitude_jumps', 'amplitude_jumps_w0', 'broadband_excess', 'broadband_excess_w0', 'broadband_wide',
       'broadband_wide_w0', 'empty_windows', 'empty_windows_w0', 'wrap_like', 'wrap_like_w0', 'interference_symbols')


def dataset(name, it, crest_bursts):
    tot = {k: 0 for k in SUM}
    mx, ex, ex0, exs, cr, pa, flagged, n, n90 = 0, -99.0, -99.0, -99.0, [], [], [], 0, 0
    for i, (b, G, raws) in enumerate(it):
        r = check(G, raws, i < crest_bursts)
        n += 1
        for k in SUM:
            tot[k] += r.get(k, 0)
        mx = max(mx, r['max_abs'])
        ex = max(ex, r.get('excess_max_db', -99)); ex0 = max(ex0, r.get('excess_max_db_w0', -99))
        exs = max(exs, r.get('excess_max_db_signal_present', -99))
        n90 = max(n90, r.get('n90_max_non_empty', 0))
        if 'crest_component' in r:
            cr.append(r['crest_component'][2]); pa.append(r['papr_db'][2])
        for f in r.get('flagged', []):
            if len(flagged) < 60:
                flagged.append(dict(burst=b, **f))
    return dict(bursts=n, **tot, grid_max_abs=mx, excess_max_db=ex, excess_max_db_w0=ex0,
                excess_max_db_signal_present=exs, n90_max_non_empty=n90,
                crest_component_max=max(cr) if cr else None, papr_db_max=max(pa) if pa else None,
                flagged_examples=flagged)


def margins(crest_meas):
    """Peak margin at the AGC output (wrap at 32768) for the scenarios of agc_gain_survey_20261211_001."""
    est = json.loads((SUB/'results/agc_gain_survey_20261211_001/ESTIMATE.json').read_text())
    cap = est['constants']['cap']
    k_gauss = 6.11 / math.sqrt(2)            # component peak / complex RMS of complex Gaussian at 1e-9 per sample
    k = max(crest_meas, k_gauss)
    # Out-of-band noise is inside the AGC's view but outside the grid: flat ADC noise over 491.52 MHz
    # against 1740 x 30 kHz; in-band SNR per RE from LEVELS_AND_GAPS (OTA 12.7-13.3 dB, conducted 24.7-26.7 dB).
    wide = lambda snr_db: math.sqrt(1 + 10**(-(snr_db - 10*math.log10(491.52/52.2))/10))
    db = lambda x: 20*math.log10(x)
    ota = est['scenarios']['ota_13cm']['now_codes'][1]
    rows = {}
    for name, rms, snr, qmc_follows in (('conducted_vref800', 708.0, 24.7, False), ('ota_13cm', ota, 12.7, True),
                                        ('ota_13cm_book', est['scenarios']['book']['now_codes'][1], 10.7, True)):
        for q in (1.0, 2.0):
            r = rms * (q if qmc_follows else 1.0) * wide(snr)
            peak = k * r
            rows[f'{name}_qmc{q:g}'] = dict(agc_out_rms=round(r, 1), agc_out_component_peak=round(peak, 1),
                                           margin_db=round(db(32767/peak), 2))
    # Worst case whatever the AGC state: gain <= cap, so a wrap needs an ADC component >= 32768/(cap*qmc).
    adc = {'conducted': 708.0/ (cap*10**(0.95/20)) * wide(24.7), 'ota_13cm': ota/cap*wide(12.7)}
    worst = {}
    for name, rms in adc.items():
        for q in (1.0, 2.0):
            lim = 32768/(cap*q)
            worst[f'{name}_qmc{q:g}'] = dict(adc_rms=round(rms, 1), adc_component_peak=round(k*rms, 1),
                                             adc_component_for_wrap=round(lim, 1),
                                             adc_component_for_wrap_dbfs=round(db(lim/32768), 2),
                                             headroom_db=round(db(lim/(k*rms)), 2))
    return dict(crest_used=k, crest_measured_inband=crest_meas, crest_gauss_1e9=k_gauss,
                wideband_factor=dict(conducted=wide(24.7), ota=wide(12.7)), typical=rows, worst_case_gain_at_cap=worst)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--crest-bursts', type=int, default=4)
    a = p.parse_args()
    sets = {}
    for b in ('boot1', 'boot2'):
        sets[f'conducted_20261209_{b}_S4'] = packets(f'results/p3_lab_20261209_P3PDUA_{b}/BOOT_GATE/S4/p3_run/engine/raw/Packet_*.bin')
    for run in sorted(glob.glob(str(SUB/'results/tdm3_phone_day_p3_lab_20261209_P3PDUA_boot*'))):
        sets['conducted_20261209_' + Path(run).name.split('_')[-2] + '_tdm3'] = bursts(run)
    for b in ('BOOT01', 'BOOT02'):
        sets[f'conducted_20261210_{b}_S4'] = packets(f'results/p3_lab_P3PDUA_20261210_{b}/BOOT_GATE/S4/p3_run/engine/raw/Packet_*.bin')
    for run in sorted(glob.glob(str(SUB/'results/P3PDUA_20261210_BOOT0*'))):
        if glob.glob(run + '/p3_run/Burst_*/raw/iq.bin'):
            sets['ota_' + Path(run).name[len('P3PDUA_20261210_'):]] = bursts(run)
    res = {}
    for name, it in sets.items():
        res[name] = dataset(name, it, a.crest_bursts)
        r = res[name]
        print(name, r['bursts'], r['windows'], 'max', r['grid_max_abs'], 'sat', r['ge_32000'], 'flip', r['polarity_flips'],
              'empty', r['empty_windows'], 'wrap_like', r['wrap_like'], 'w0', r['wrap_like_w0'],
              'interf', r['interference_symbols'], 'n90max', r['n90_max_non_empty'],
              'ex_sig', round(r['excess_max_db_signal_present'], 1), 'crest', r['crest_component_max'], flush=True)
    meas = max(r['crest_component_max'] for r in res.values() if r['crest_component_max'])
    est = json.loads((SUB/'results/agc_gain_survey_20261211_001/ESTIMATE.json').read_text())
    _, Gc, _ = next(packets('results/p3_lab_P3PDUA_20261210_BOOT02/BOOT_GATE/S4/p3_run/engine/raw/Packet_*.bin'))
    _, Go, _ = next(b for b in bursts(SUB/'results/P3PDUA_20261210_BOOT02_off_w64_direct') if len(b[1]) == 64)
    inj = dict(conducted_BOOT02_S4=injection(Gc, 708.0, 1),
               ota_off_w64_direct=injection(Go, est['scenarios']['ota_13cm']['now_codes'][1], 2),
               ota_off_w64_direct_qmc2=injection(Go, 2*est['scenarios']['ota_13cm']['now_codes'][1], 3))
    print(json.dumps(inj, indent=1))
    out = dict(schema='AGC_WRAP_CHECK_V1',
               script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
                           sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
               tx_check=dict(papr_db_contiguous=10.80, dac_vector_papr_db=10.91, component_ratio=3.43, dac_component_ratio=3.44),
               injection=inj, datasets=res, margins=margins(meas))
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    print(json.dumps(out['margins'], indent=1))


if __name__ == '__main__':
    main()
