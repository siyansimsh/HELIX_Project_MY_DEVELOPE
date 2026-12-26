"""Slide figure: burst 72, the same received IQ with three reference grids, side by side.

Top row: raw Range-Doppler (no clutter removal), all 64 Doppler bins, range -8..+56 bins from the direct tap.
Bottom row: the dashboard view (MTI + amp_mean, +-8 range bins, |f| <= 300 Hz).
Every panel is in dB relative to the direct-path static power of case (a) (own grid); one colour scale per row.
Reads OUT_DIR/burst72_products.npz and OUT_DIR/SUMMARY.json (grid_reference.py). Usage: plot_burst72.py OUT_DIR
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

CASES = (('own', '(a) Own transmitted grid'), ('f101', '(b) Fixed TDM grid (frame101)'),
         ('prev', '(c) Previous JOINT burst grid'))
RAW_DB, MTI_DB = (-80, 0), (-80, -20)


def main(out):
    d = np.load(out / 'burst72_products.npz')
    s = json.load(open(out / 'SUMMARY.json'))['main']
    tap, freq = int(d['own_tap']), d['own_freq']
    nsc = d['own_raw'].shape[1]
    plt.rcParams.update({'font.size': 16, 'axes.titlesize': 19, 'axes.labelsize': 17})
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, layout='constrained')
    rows = fig.subfigures(2, 1, hspace=0.04)
    spec = (('raw', -8, 56, None, RAW_DB, 'raw_floor_db', 'Raw RD (no clutter removal), all Doppler bins'),
            ('mti_amp', -8, 8, 300.0, MTI_DB, 'mti_floor_db', 'Dashboard RD (MTI + amp_mean, ±8 range bins, ±300 Hz)'))
    for i, (key, lo, hi, zf, rng, cl, label) in enumerate(spec):
        axs = rows[i].subplots(1, 3)
        rows[i].suptitle(label, fontsize=18, weight='bold', x=0.02, ha='left')
        for j, (c, title) in enumerate(CASES):
            m = s[c]
            cols = [(tap + o) % nsc for o in range(lo, hi + 1)]
            keep = np.ones(len(freq), bool) if zf is None else abs(freq) <= zf
            img = 10 * np.log10(np.maximum(d[f'{c}_{key}'][np.ix_(keep, cols)], 1e-30))
            f = freq[keep]
            df = f[1] - f[0]
            ax = axs[j]
            im = ax.imshow(img, origin='lower', aspect='auto', cmap='viridis', vmin=rng[0], vmax=rng[1],
                           extent=(lo - .5, hi + .5, f[0] - df / 2, f[-1] + df / 2), interpolation='nearest')
            ax.set_xlabel('Range bin from direct path')
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            if j == 0:
                ax.set_ylabel('Doppler (Hz)')
            ax.set_title(title)
            gap = m['peak_db'] - m[cl]
            ax.text(0.02, 0.97, f"peak {m['peak_db']:+.1f} dB\nfar floor (≥100 bins) {m[cl]:.1f} dB\ngap {gap:.1f} dB",
                    transform=ax.transAxes, va='top', ha='left', fontsize=15, color='white',
                    bbox=dict(facecolor='black', alpha=.55, edgecolor='none', pad=4))
        cb = rows[i].colorbar(im, ax=axs, shrink=.95, pad=.01)
        cb.set_label('dB re direct-path power\n(own grid)')
    fig.suptitle('BOOT11 joint, burst 72 (64 windows, CRC pass): same received IQ, three reference grids · 2.87 m / range bin',
                 fontsize=20)
    path = out / 'figures' / 'burst72_three_references.png'
    path.parent.mkdir(exist_ok=False)
    with open(path, 'xb') as fh:
        fig.savefig(fh, format='png')
    print(path)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
