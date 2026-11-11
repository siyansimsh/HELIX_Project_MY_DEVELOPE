#!/usr/bin/env python3
"""Read sealed E1 captures; write P1 raw metrics and figures only beside this file."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools/helix_live_monitor/python'))
from helix_monitor.canonical import CanonicalReaders


def load(p):
    return json.loads(Path(p).read_text())


def descriptor(p):
    p = Path(p)
    return dict(path=str(p), size_bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def verify(d):
    assert descriptor(d['path']) == d, d['path']


def main():
    rd = CanonicalReaders()
    output = OUT / 'raw_metrics'
    output.mkdir(exist_ok=True)
    figures = OUT / 'figures'
    figures.mkdir(exist_ok=True)
    captures, symbol_rows, arrays = [], [], {}
    for slot in (0, 1, 4, 5):
        receipt = load(ROOT / f'results/e1_attenuation_campaign_001/receipts/SLOT_{slot:02d}.json')
        verify(receipt['batch_result'])
        batch = load(receipt['batch_result']['path'])
        verify(batch['decode']['summary'])
        sp = Path(batch['decode']['summary']['path'])
        summary = load(sp)
        cfg = summary['configuration']
        assert cfg['rx_format'] == 'LE_int16_I0_I1_Q0_Q1'
        assert cfg['grid_dimensions'] == [1740, 14]
        assert cfg['grid_scaling'] == 1024 and cfg['tx_scale'] == 16384
        for pkt, ch in zip(summary['packets'], batch['chunks']):
            assert pkt['attempt_id'] == ch['attempt_id']
            i = pkt['packet_index']
            raw = sp.parents[2] / 'raw' / f'Packet_{i}.bin'
            raw_desc = descriptor(raw)
            assert raw_desc['sha256'] == pkt['raw_sha256'] == ch['transport']['raw_sha256']
            channel_desc = dict(pkt['channel_identity'])
            channel_path = Path(channel_desc['path'])
            if not channel_path.is_absolute():
                channel_path = sp.parent / channel_path
            channel_desc['path'] = str(channel_path.resolve())
            verify(channel_desc)
            m = rd.mat(Path(channel_desc['path']))
            assert int(m['packet_index'].item()) == i
            g = rd.complex_samples(raw, 97440).reshape((1740, 14), order='F').astype(np.complex128)
            # Independent literal beat unpack checks the imported canonical reader.
            words = np.fromfile(raw, dtype='<i2').reshape(-1, 4).astype(np.float64)
            literal = (words[:, :2] + 1j * words[:, 2:]).reshape(-1)
            assert np.array_equal(g.reshape(-1, order='F'), literal)
            power = np.abs(g) ** 2
            total = power.sum(axis=0)
            center = power[870]
            off = np.delete(power, 870, axis=0)
            tag = pkt['attempt_id'].split('_2c7a43_')[1]
            waveform = next(t['waveform'] for t in ch['host_time_observation']['transactions'] if t['role'] == 'MEASURED')
            verify(waveform)
            row = dict(tag=tag, attempt_id=pkt['attempt_id'], slot=slot,
                       phase='A10' if slot < 2 else 'APRIME10', replicate=slot % 2 + 1,
                       chunk=i, crc_pass=bool(pkt['crc_pass']), raw=raw_desc,
                       channel=channel_desc, summary=descriptor(sp), waveform=waveform,
                       mean_power_counts2=float(power.mean()),
                       center_grid_energy_percent=float(center.sum()/power.sum()*100),
                       max_center_symbol_percent=float(np.max(center/total)*100),
                       canonical_decision_directed_evm_percent=pkt['evm_rms_percent'],
                       canonical_raw_dmrs_correlation=pkt['dmrs_correlation'],
                       cb_crc_remainders=pkt['code_block_crc_errors'])
            captures.append(row)
            for s in range(14):
                symbol_rows.append(dict(tag=tag, symbol=s, crc_pass=bool(pkt['crc_pass']),
                    mean_power_counts2=float(power[:, s].mean()),
                    center_power_counts2=float(center[s]),
                    mean_noncenter_power_counts2=float(off[:, s].mean()),
                    median_noncenter_power_counts2=float(np.median(off[:, s])),
                    center_energy_percent=float(center[s]/total[s]*100),
                    largest_bin=int(np.argmax(power[:, s])),
                    largest_bin_energy_percent=float(power[:, s].max()/total[s]*100),
                    zero_complex_samples=int(np.count_nonzero(g[:, s] == 0)),
                    int16_rail_components=int(np.count_nonzero((g[:, s].real == -32768) | (g[:, s].real == 32767)) +
                                             np.count_nonzero((g[:, s].imag == -32768) | (g[:, s].imag == 32767)))))
            arrays[tag] = dict(grid=g, power=power, center_share=center/total*100,
                               mean_noncenter=off.mean(axis=0), equalized=m['equalizedPDSCH'].reshape(-1))

    pairs = [('A10_R1_C0', 'A10_R2_C0'), ('APRIME10_R1_C1', 'APRIME10_R2_C1')]
    paired = []
    for fail, good in pairs:
        f, g = arrays[fail], arrays[good]
        fm = next(x for x in captures if x['tag'] == fail)
        gm = next(x for x in captures if x['tag'] == good)
        assert fm['waveform'] == gm['waveform']
        for s in range(14):
            paired.append(dict(fail=fail, reference=good, symbol=s,
                mean_noncenter_power_ratio_db=float(10*np.log10(f['mean_noncenter'][s]/g['mean_noncenter'][s])),
                center_power_ratio_db=float(10*np.log10(f['power'][870, s]/g['power'][870, s])),
                total_power_ratio_db=float(10*np.log10(f['power'][:, s].sum()/g['power'][:, s].sum()))))
        fig, axes = plt.subplots(3, 2, figsize=(13, 11), constrained_layout=True)
        for col, (tag, data) in enumerate(((fail, f), (good, g))):
            im = axes[0, col].imshow(10*np.log10(np.maximum(data['power'], .1)),
                origin='lower', aspect='auto', vmin=-10, vmax=80, cmap='viridis')
            axes[0, col].set(title=f'{tag}: raw grid', xlabel='OFDM symbol (zero-based)', ylabel='Bin index')
            axes[0, col].axhline(870, color='r', linewidth=.5)
            fig.colorbar(im, ax=axes[0, col], label='10 log10(|I+jQ|^2), raw counts')
            eq = data['equalized']
            axes[2, col].scatter(eq.real, eq.imag, s=1, alpha=.25, rasterized=True)
            axes[2, col].scatter(np.array([-1,-1,1,1])/np.sqrt(2), np.array([-1,1,-1,1])/np.sqrt(2), marker='x', color='r')
            axes[2, col].set(xlim=(-2,2), ylim=(-2,2), aspect='equal',
                title=f'{tag}: saved MMSE + PTRS PDSCH', xlabel='I', ylabel='Q')
            nout = np.count_nonzero((abs(eq.real)>2) | (abs(eq.imag)>2))
            axes[2, col].text(.02,.97,f'{nout} points outside axes', transform=axes[2,col].transAxes, va='top')
        for tag, data in ((fail, f), (good, g)):
            axes[1,0].plot(range(14),data['center_share'],'o-',label=tag)
            axes[1,1].plot(range(14),10*np.log10(data['mean_noncenter']),'o-',label=tag)
        axes[1,0].set(xlabel='OFDM symbol',ylabel='Center-bin energy / symbol energy (%)',title='Center bin 870')
        axes[1,1].set(xlabel='OFDM symbol',ylabel='Mean noncenter power (dB raw counts)',title='Absolute numeric power; no display normalization')
        for ax in axes[1]:ax.legend(fontsize=8);ax.grid(alpha=.3);ax.set_xticks(range(14))
        fig.suptitle('Saved-data P1 comparison; no RF or new decoding',fontsize=14)
        fig.savefig(figures/f'{fail}_vs_{good}.png',dpi=160)
        fig.savefig(figures/f'{fail}_vs_{good}.pdf')
        plt.close(fig)
    for name, rows in [('per_symbol.csv',symbol_rows),('paired_power.csv',paired)]:
        with (output/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    result=dict(scope='SAVED_RX_NUMERIC_ANALYSIS_NO_RF_NO_DECODE',
                definitions=dict(grid='1740 bins x 14 symbols; zero based bin/symbol indices',
                    packing='LE int16 I0,I1,Q0,Q1; subcarrier-fast; canonical reader independently crosschecked',
                    power='Unnormalized integer-count squared magnitude; not calibrated RF power',
                    center_ratio='sum |X[870,s]|^2 / sum |X[k,s]|^2, per symbol or whole grid',
                    noncenter='1739 bins excluding index 870; includes other RE types',
                    EVM='Existing canonical decision-directed MMSE+PTRS EVM, not known-TX EVM',
                    saturation='int16 grid component rail count only; not ADC clipping evidence'),
                captures=captures, primary_pairs=pairs, per_symbol=symbol_rows, paired_power=paired,
                reader_provenance=rd.provenance, script=descriptor(__file__))
    (output/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    for fail, good in pairs:
        print(fail, 'vs', good)
        print('noncenter dB', [round(x['mean_noncenter_power_ratio_db'],2) for x in paired if x['fail']==fail])
        print('center dB', [round(x['center_power_ratio_db'],2) for x in paired if x['fail']==fail])
    print('Saved', output/'RESULT.json')


if __name__ == '__main__':
    main()
