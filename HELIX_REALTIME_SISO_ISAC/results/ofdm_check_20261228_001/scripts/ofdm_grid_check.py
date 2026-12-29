#!/usr/bin/env python3
"""OFDM waveform check of A02_RX8_FIRST_LIVE_001 against the TX grid actually sent.

Read-only on every input. Outputs go to a new directory (files opened with mode 'x').

Inputs (SHA-256 checked before anything is computed):
  raw   results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/
        A02_RX8_FIRST_LIVE_001/engine/raw/Packet_0.bin
        SHA from POSTRUN_REPORT.md ("Raw SHA") and postrun/ORIGINAL_RUN_CHECKSUMS.sha256.
  grid  matlab/TX_data_BW_LOW_4P9/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt
        SHA = engine/manifest.json control.provenance.actual_tx_sha256 of that run.

Format notes:
  raw : LE int16 words I0 I1 Q0 Q1 (Q15), two complex samples per word group, 61.44 MS/s.
  grid: one integer per line, groups of four I0 I1 Q0 Q1 (Q14, 16384 = 1.0), exactly as
        matlab/generate_bw_low_full_slot_stimulus.m lines 48-52 read it, then reshaped
        1740 subcarriers x 14 symbols with the subcarrier index fastest.

Steps 1-3 repeat ~/ofdm_check/ofdm_check.py (copied to ../source/) line for line, so the
three original numbers are reproduced and asserted. Steps 4-6 use the grid.

Usage: python3 -I -B ofdm_grid_check.py OUT_DIR
"""
import hashlib, json, os, sys
import numpy as np

REPO = '/home/lab609/HELIX_Project_My_Develope'
RAW = REPO + '/results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/engine/raw/Packet_0.bin'
GRID = REPO + '/matlab/TX_data_BW_LOW_4P9/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt'
RAW_SHA = 'de275508a3e8032884a2304864dc9efa1484ac980376cde9b9e2c5fbaf82dbad'
GRID_SHA = 'fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c'
FS, N, CP, NSC = 61.44e6, 2048, 144, 1740
SSB_LO, SSB_HI = 744, 995            # 252-subcarrier SSB block, symbols 8-11


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load_rx():
    w = np.fromfile(RAW, '<i2').reshape(-1, 4) / 32768.0
    x = np.empty(2 * len(w), complex)
    x[0::2] = w[:, 0] + 1j * w[:, 2]
    x[1::2] = w[:, 1] + 1j * w[:, 3]
    return x


def load_grid():
    v = np.loadtxt(GRID, dtype=np.int64).reshape(-1, 4)
    re = np.empty(2 * len(v), complex)
    re[0::2] = v[:, 0] + 1j * v[:, 2]
    re[1::2] = v[:, 1] + 1j * v[:, 3]
    return re.reshape(14, NSC) / 16384.0


LAG = np.arange(200, 4001)


def autocorr(y):
    P = np.mean(abs(y) ** 2)
    return np.array([abs(np.vdot(y[:-L], y[L:])) / (P * (len(y) - L)) for L in LAG])


def side_peaks(r, thr=10):
    med = np.median(r); mad = np.median(abs(r - med))
    pk = [i for i in range(1, len(r) - 1) if r[i] > r[i - 1] and r[i] >= r[i + 1] and r[i] > med + thr * mad]
    return [i for i in pk if abs(LAG[i] - N) > 20]


def synth(G):
    out = []
    for s in range(14):
        X = np.zeros(N, complex); X[N // 2 - 870:N // 2 + 870] = G[s]
        t = np.fft.ifft(np.fft.ifftshift(X)); out.append(np.r_[t[-CP:], t])
    return np.concatenate(out)


def main(out):
    os.makedirs(out, exist_ok=False)
    res = {'inputs': {}}
    for name, p, want in (('raw', RAW, RAW_SHA), ('tx_grid', GRID, GRID_SHA)):
        got = sha(p)
        res['inputs'][name] = {'path': p, 'sha256': got, 'expected': want, 'match': got == want}
        if got != want:
            sys.exit(f'{name}: SHA mismatch {got} != {want}')
    x = load_rx(); G = load_grid(); P = np.mean(abs(x) ** 2)

    # 1-3: same as ofdm_check.py
    rho = autocorr(x); b = int(LAG[rho.argmax()])
    c = x[:-N].conj() * x[N:]; m = abs(np.convolve(c, np.ones(CP), 'valid')) / (CP * P)
    q = m.copy(); pk = []
    while len(pk) < 20 and q.max() > 0.5:
        i = int(q.argmax()); pk.append(i); q[max(0, i - 1000):i + 1000] = 0
    pk = sorted(pk)
    R = []; Yraw = []
    for i in pk:
        s = x[i + 130:i + 130 + N]
        Y = np.fft.fftshift(np.fft.fft(s))[N // 2 - 870:N // 2 + 870]
        Z = (Y / abs(Y)) ** 4; k = np.arange(NSC)
        F = abs(np.fft.fft(Z, 65536)); d = np.fft.fftfreq(65536)[F.argmax()]
        Z = Z * np.exp(-2j * np.pi * d * k); S = np.convolve(np.pad(Z, 30, 'edge'), np.ones(61), 'valid')
        ph = (np.unwrap(np.angle(S)) + 2 * np.pi * d * k) / 4 - np.pi / 4
        A = np.sqrt(np.convolve(np.pad(abs(Y) ** 2, 30, 'edge'), np.ones(61) / 61, 'valid'))
        R.append(Y * np.exp(-1j * ph) / A); Yraw.append(Y)
    R = np.array(R); Yraw = np.array(Yraw); r = R.ravel()
    ideal = (np.sign(r.real) + 1j * np.sign(r.imag)) / np.sqrt(2)
    evm = lambda msk: float(100 * np.sqrt(np.mean(abs(r[msk] - ideal[msk]) ** 2)))
    allm = np.ones(r.size, bool)
    res['original_numbers'] = {'autocorr_peak_lag': b, 'cp_found': len(pk), 'cp_positions': pk,
                               'blind_qpsk_evm_pct': round(evm(allm), 2)}
    assert b == 2048 and len(pk) == 14 and round(evm(allm), 1) == 13.1, res['original_numbers']

    # 4: symbol / subcarrier alignment of RX to the grid (score: 60-subcarrier coherent sum)
    align = []
    for j in range(14):
        s = x[pk[j] + 130:pk[j] + 130 + N]; Y = np.fft.fftshift(np.fft.fft(s))
        def sc(t, o):
            seg = Y[N // 2 - 870 + o:N // 2 + 870 + o] * np.conj(G[t])
            return float(np.mean(abs(np.convolve(seg, np.ones(60), 'valid'))) / 60 / np.sqrt(np.mean(abs(Y[N // 2 - 870:N // 2 + 870]) ** 2)))
        best = max(((sc(t, o), t, o) for t in range(14) for o in range(-4, 5)))
        align.append({'rx_symbol': j, 'tx_symbol': best[1], 'bin_offset': best[2], 'score': round(best[0], 3)})
    res['alignment'] = align
    assert all(a['tx_symbol'] == a['rx_symbol'] and a['bin_offset'] == 0 for a in align)

    # 5: PT-RS comb and the 1.39 us side peaks
    kk = np.arange(NSC)
    same = {rr: float(np.mean([np.mean(G[s, kk % 24 == rr] == G[t, kk % 24 == rr])
                               for s in range(14) for t in range(s + 1, 14)])) for rr in range(24)}
    cols = kk[kk % 24 == 0]
    mode = []
    for cc in cols:
        vals, cnt = np.unique(np.round(G[:, cc], 4), return_counts=True); mode.append(vals[cnt.argmax()])
    comb = np.zeros_like(G, bool)
    for s in range(14):
        comb[s, cols] = np.round(G[s, cols], 4) == np.array(mode)
    rng = np.random.default_rng(20261228)
    qpsk = lambda n: (rng.choice([-1, 1], n) + 1j * rng.choice([-1, 1], n)) / np.sqrt(2)
    rho_syn = autocorr(synth(G))
    Gp = G.copy(); Gp[comb] = qpsk(comb.sum()); rho_noptrs = autocorr(synth(Gp))
    Go = G.copy(); mo = (~comb) & (abs(G) > 0.5); Go[mo] = qpsk(mo.sum()); rho_onlyptrs = autocorr(synth(Go))
    off = abs(LAG - N) > 20
    rx_side = [int(LAG[i]) for i in side_peaks(rho)]
    res['ptrs'] = {
        'grid_same_value_fraction_by_k_mod_24': {str(kq): round(v, 3) for kq, v in same.items()},
        'comb_REs_k_mod_24_eq_0_same_in_all_symbols': int(comb.sum()),
        'comb_REs_per_symbol': comb.sum(1).tolist(),
        'reference_config_ptrs_REs': 905,
        'reference_config_source': 'test_rx73_fixture.m line 18: nrPDSCHPTRSIndices on slotFR2_CH1_NRE145.mat gives 905',
        'side_peak_spacing_samples': N / 24, 'side_peak_spacing_us': round(N / 24 / FS * 1e6, 4),
        'rx_side_peak_lags': rx_side,
        'rx_side_peak_lags_minus_symbol_period_over_spacing': [round((L - (N + CP)) / (N / 24), 2) for L in rx_side],
        'synthetic_tx_side_peak_lags': [int(LAG[i]) for i in side_peaks(rho_syn)],
        'max_side_peak': {'rx': round(float(rho[off].max()), 4), 'synthetic_tx': round(float(rho_syn[off].max()), 4),
                          'synthetic_ptrs_randomized': round(float(rho_noptrs[off].max()), 4),
                          'synthetic_all_but_ptrs_randomized': round(float(rho_onlyptrs[off].max()), 4)},
        'n_side_peaks': {'synthetic_ptrs_randomized': len(side_peaks(rho_noptrs)),
                         'synthetic_all_but_ptrs_randomized': len(side_peaks(rho_onlyptrs))},
    }
    assert len(side_peaks(rho_noptrs)) == 0 and len(side_peaks(rho_onlyptrs)) > 0

    # 6: blanks in the constellation centre, and EVM without them
    blank = (abs(G) < 0.01).ravel()
    onaxis = ((abs(G) > 0.5) & (np.round(np.degrees(np.angle(G))) % 90 == 0)).ravel()
    mag = abs(r)
    centre = {}
    for t in (0.2, 0.35, 0.5):
        cm = mag < t
        centre[str(t)] = {'points': int(cm.sum()), 'of_which_blank': int((cm & blank).sum()), 'blanks_total': int(blank.sum())}
    # blind phase: which symbols get a quadrant jump between the two sides of the SSB block
    qpsk_re = (abs(G) > 0.5) & ~onaxis.reshape(14, NSC)
    slips = []
    for s in range(14):
        dec = np.sign(R[s].real) + 1j * np.sign(R[s].imag); tx = np.sign(G[s].real) + 1j * np.sign(G[s].imag)
        rots = [min(range(4), key=lambda qq: np.mean(dec[msk] * (1j ** qq) != tx[msk]))
                for msk in (qpsk_re[s] & (kk < SSB_LO), qpsk_re[s] & (kk > SSB_HI))]
        if rots[0] != rots[1]:
            slips.append(s)
    # data-aided cross-check: channel from Y*conj(G) on non-blank REs. The FFT window starts inside the CP,
    # so first remove the linear phase slope (same idea as the blind step), average over 61 subcarriers,
    # put the slope back, equalize, and compare with G.
    Yeq = np.zeros_like(Yraw)
    for s in range(14):
        nz = (abs(G[s]) > 0.5).astype(float)
        h = Yraw[s] * np.conj(G[s]) * nz
        d = np.fft.fftfreq(65536)[abs(np.fft.fft(h, 65536)).argmax()]
        ramp = np.exp(2j * np.pi * d * kk)
        num = np.convolve(np.pad(h / ramp, 30), np.ones(61), 'valid')
        den = np.convolve(np.pad(nz, 30), np.ones(61), 'valid')
        H = np.full(NSC, np.nan + 0j); ok = den > 0          # den = 0 only inside the 125-RE blank run of symbol 8
        H[ok] = num[ok] / den[ok] * ramp[ok]
        with np.errstate(invalid="ignore"):
            Yeq[s] = Yraw[s] / H                         # NaN only at those blank REs, which are excluded
    ye = Yeq.ravel(); qp = qpsk_re.ravel(); txv = G.ravel()
    da_bad = ((np.sign(ye.real) != np.sign(txv.real)) | (np.sign(ye.imag) != np.sign(txv.imag))) & qp
    bad_k = np.where(da_bad.reshape(14, NSC))[1]
    res['blanks'] = {
        'blank_REs': int(blank.sum()), 'blank_location': 'symbols 8-11, subcarriers 744-995 (SSB block)',
        'blank_REs_per_symbol': (abs(G) < 0.01).sum(1).tolist(), 'centre_cluster': centre,
        'blank_magnitude_median': round(float(np.median(mag[blank])), 3),
        'nonblank_magnitude_p0_1': round(float(np.percentile(mag[~blank], 0.1)), 3),
    }
    res['evm_pct'] = {
        'blind_all_REs': round(evm(allm), 2),
        'blind_excluding_blanks': round(evm(~blank), 2),
        'blind_qpsk_REs_only_excluding_blanks_and_PSS_SSS': round(evm(qp), 2),
        'data_aided_qpsk_REs_only': round(float(100 * np.sqrt(np.mean(abs(ye[qp] - txv[qp]) ** 2))), 2),
        'data_aided_all_nonblank_REs': round(float(100 * np.sqrt(np.mean(abs(ye[~blank] - txv[~blank]) ** 2))), 2),
        'counts': {'all': int(r.size), 'blank': int(blank.sum()), 'pss_sss_bpsk': int(onaxis.sum()), 'qpsk': int(qp.sum())},
        'data_aided_hard_decision_errors_qpsk_REs': int(da_bad.sum()),
        'data_aided_errors_within_30_subcarriers_of_15p2MHz_tone_k1376': int(np.sum(abs(bad_k - 1376) < 30)),
        'blind_phase_quadrant_slip_across_ssb_block_symbols': slips,
    }
    res['per_symbol_blind_evm_excluding_blanks_pct'] = [
        round(float(100 * np.sqrt(np.mean(abs(R[s][abs(G[s]) > 0.01] - (np.sign(R[s][abs(G[s]) > 0.01].real) + 1j * np.sign(R[s][abs(G[s]) > 0.01].imag)) / np.sqrt(2)) ** 2))), 2)
        for s in range(14)]
    with open(os.path.join(out, 'RESULTS.json'), 'x') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    np.savez(os.path.join(out, 'arrays.npz'), lag=LAG, rho_rx=rho, rho_synth=rho_syn, rho_synth_ptrs_randomized=rho_noptrs,
             cp_metric=m, R=R, blank=blank.reshape(14, NSC), pss_sss=onaxis.reshape(14, NSC), cp_positions=np.array(pk))
    print(json.dumps({kq: res[kq] for kq in ('original_numbers', 'evm_pct')}, indent=1))
    print('PT-RS max side peaks', res['ptrs']['max_side_peak'], 'rx side lags', rx_side)
    print('centre', centre)


if __name__ == '__main__':
    main(sys.argv[1])
