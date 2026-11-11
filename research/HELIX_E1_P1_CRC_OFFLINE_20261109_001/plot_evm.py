#!/usr/bin/env python3
"""Plot saved-data per-symbol metrics produced by analyze_equalized.py."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent


def main():
    raw = json.loads((OUT/'raw_metrics/RESULT.json').read_text())
    rows = list(csv.DictReader((OUT/'metrics/per_symbol.csv').open()))
    pairs = raw['primary_pairs']
    fig, axes = plt.subplots(3, 2, figsize=(13, 11), constrained_layout=True)
    for col, (bad, good) in enumerate(pairs):
        selected = {}
        for label in (bad, good):
            selected[label] = sorted([r for r in rows if r['label'] == label],key=lambda r:int(r['symbol']))
            assert [int(r['symbol']) for r in selected[label]] == list(range(14))
        power = [r for r in raw['paired_power'] if r['fail'] == bad]
        assert [r['symbol'] for r in power] == list(range(14))
        axes[0,col].plot(range(14),[r['mean_noncenter_power_ratio_db'] for r in power],'o-',color='tab:red')
        axes[0,col].axhline(0,color='gray',linewidth=.7)
        axes[0,col].set(title=f'{bad} / {good}',ylabel='Noncenter numeric power ratio (dB)')
        for label,color in ((bad,'tab:red'),(good,'tab:blue')):
            data=selected[label]
            axes[1,col].plot(range(14),[float(r['known_tx_evm_percent']) for r in data],'o-',color=color,label=f'{label}: known TX')
            axes[1,col].plot(range(14),[float(r['dd_evm_percent']) for r in data],'--',color=color,label=f'{label}: decision directed')
            axes[2,col].plot(range(14),[int(float(r['hard_bit_errors'])) for r in data],'o-',color=color,label=label)
        axes[1,col].set(ylabel='Saved equalized PDSCH EVM (%)')
        axes[1,col].legend(fontsize=7)
        axes[2,col].set(ylabel='Pre-FEC hard-decision bit errors',xlabel='OFDM symbol (zero-based)')
        axes[2,col].legend(fontsize=8)
        for ax in axes[:,col]:
            ax.grid(alpha=.3)
            ax.set_xticks(range(14))
            ax.axvline(2,color='purple',linestyle=':',alpha=.5)
    fig.suptitle('P1 saved-data comparison: power, EVM, error location\nDotted vertical line: configured DMRS symbol 2; no new RF or decoding')
    dest=OUT/'figures/SYMBOL_POWER_EVM_ERRORS'
    fig.savefig(dest.with_suffix('.png'),dpi=160)
    fig.savefig(dest.with_suffix('.pdf'))
    plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(13,7),constrained_layout=True)
    for row,(bad,good) in enumerate(pairs):
        for col,label in enumerate((bad,good)):
            with np.load(OUT/f'metrics/per_capture/{label}.npz') as n:
                grid=n['hard_bit_errors_grid']
                assert grid.shape==(1740,14)
                im=axes[row,col].imshow(grid,origin='lower',aspect='auto',vmin=0,vmax=2,cmap='magma',interpolation='nearest')
            axes[row,col].set(title=label,xlabel='OFDM symbol (zero-based)',ylabel='Bin index')
            fig.colorbar(im,ax=axes[row,col],label='Hard bit errors per QPSK RE (0/1/2)')
    fig.suptitle('P1 hard-decision error distribution against pinned TX symbols\nBlank cells are not PDSCH; these are pre-FEC errors, not CRC remainders')
    dest=OUT/'figures/HARD_BIT_ERROR_MAPS'
    fig.savefig(dest.with_suffix('.png'),dpi=180)
    fig.savefig(dest.with_suffix('.pdf'))
    print('Wrote per-symbol and frequency-grid error figures')


if __name__=='__main__':
    main()
