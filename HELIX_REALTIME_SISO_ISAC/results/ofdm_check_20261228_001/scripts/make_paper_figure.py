#!/usr/bin/env python3
"""Paper figure for the A02_RX8 OFDM check: English labels, large fonts, no file names or hashes.

Reads ANALYSIS_DIR/arrays.npz and RESULTS.json written by ofdm_grid_check.py and the same raw capture
(for the spectrum panel). Writes FIG_DIR/ofdm_check_paper.png (300 dpi) and .pdf, both opened with mode 'x'.

Usage: python3 -I -B make_paper_figure.py ANALYSIS_DIR FIG_DIR
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ofdm_grid_check import load_rx, FS, N, CP  # noqa: E402

ana, figdir = sys.argv[1], sys.argv[2]
a = np.load(os.path.join(ana, 'arrays.npz'))
res = json.load(open(os.path.join(ana, 'RESULTS.json')))
os.makedirs(figdir, exist_ok=False)
x = load_rx()

plt.rcParams.update({'font.size': 16, 'axes.titlesize': 17, 'axes.labelsize': 16, 'legend.fontsize': 13,
                     'xtick.labelsize': 14, 'ytick.labelsize': 14, 'pdf.fonttype': 42, 'ps.fonttype': 42})
fig, ax = plt.subplots(2, 2, figsize=(14, 10.5))

# (a) spectrum
S = np.array([np.fft.fftshift(abs(np.fft.fft(x[j:j + 1024] * np.hanning(1024))) ** 2)
              for j in range(0, len(x) - 1024, 512)]).mean(0)
f = (np.arange(1024) - 512) * FS / 1024 / 1e6
ax[0, 0].plot(f, 10 * np.log10(S / np.median(S)), lw=1.2)
ax[0, 0].axvspan(-26.1, 26.1, color='orange', alpha=.18, label='1740 subcarriers x 30 kHz = 52.2 MHz')
ax[0, 0].set(title='(a) Received spectrum', xlabel='Offset from carrier (MHz)', ylabel='Relative power (dB)')
ax[0, 0].legend(loc='lower center')

# (b) autocorrelation, zoomed around one useful-symbol length
lag_us = a['lag'] / FS * 1e6
rho = a['rho_rx']
sel = (lag_us >= 26) & (lag_us <= 41)
ax[0, 1].plot(lag_us[sel], rho[sel], lw=0.9, label='Received')
pred = (N + CP + np.arange(-12, 12) * N / 24) / FS * 1e6           # (N + CP) - m N/24: PT-RS comb, same in every symbol
pred = pred[(pred >= 26) & (pred <= 41)]
ax[0, 1].plot(pred, np.full(len(pred), 0.083), 'v', color='C2', ms=8,
              label='Predicted from PT-RS\n(every 24 subcarriers, 1.39 \u00b5s)')
i0 = int(np.argmin(abs(a['lag'] - N)))
ax[0, 1].annotate('1/30 kHz = 33.33 \u00b5s', xy=(lag_us[i0], rho[i0]), xytext=(lag_us[i0] + 1.0, 0.066),
                  fontsize=14, arrowprops=dict(arrowstyle='->', lw=1.2))
ax[0, 1].set(title='(b) Autocorrelation', xlabel='Lag (\u00b5s)', ylabel='Normalized |R(\u03c4)|', ylim=(0, 0.11))
ax[0, 1].legend(loc='upper left')

# (c) cyclic-prefix metric
m = a['cp_metric']
ax[1, 0].plot(np.arange(len(m)) / FS * 1e6, m, lw=1.0)
ax[1, 0].set(title=f'(c) Cyclic-prefix match: {len(a["cp_positions"])} OFDM symbols',
             xlabel='Time (\u00b5s)', ylabel='Normalized CP correlation')

# (d) constellation (blind equalization: PSS/SSS land on two QPSK corners, so they are drawn with the data)
R = a['R']; blank = a['blank']; occ = ~blank
e = res['evm_pct']
ax[1, 1].plot(R[occ].real, R[occ].imag, '.', ms=1.5, alpha=.3, color='C0',
              label=f'Occupied REs, EVM {e["blind_excluding_blanks"]:.1f} %')
ax[1, 1].plot(R[blank].real, R[blank].imag, '.', ms=3, alpha=.8, color='C1', label='Empty REs (zero)')
ax[1, 1].set(title='(d) Blind-equalized constellation', xlabel='In-phase', ylabel='Quadrature',
             xlim=(-1.8, 1.8), ylim=(-1.8, 1.8), aspect='equal')
ax[1, 1].legend(loc='upper center', markerscale=5, fontsize=12, framealpha=0.9)

fig.tight_layout()
for ext, kw in (('png', {'dpi': 300}), ('pdf', {})):
    with open(os.path.join(figdir, f'ofdm_check_paper.{ext}'), 'xb') as fh:
        fig.savefig(fh, format=ext, bbox_inches='tight', metadata={'Software': None} if ext == 'png' else {'Creator': None, 'Producer': None}, **kw)
print('saved', figdir)
