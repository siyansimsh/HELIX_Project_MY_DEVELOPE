"""Offline only. Per-symbol interference check on every COMM window of A2 boot2 (read only, prints JSON).

Same band split and hit rule as lab_20261215_ab_interference_002/INTERFERENCE_RATE.json (12/14 weak.py family):
  in-band k541-795 (where the 4894.6 MHz image lands), control k1100-1360,
  hit = any OFDM symbol whose in-band residual excess minus control excess > 6 dB,
  excess = residual power over this run's median for that band.
COMM has only 2 windows, so the 64-window median template of weak.py cannot be used. Instead the
known TX grid is used: H[k] = complex median over the 14 symbols of Y/X (robust to a few hit symbols),
residual E = Y - H X. Decoder outcome per TB comes from decode_proof/<job>.zip summary.json.
"""
import io
import json
from pathlib import Path
import sys
import zipfile
import numpy as np

R = Path(__file__).resolve().parents[1]
ROOT = R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520'
IN, CTRL = slice(541, 796), slice(1100, 1360)


def grid(b, scale):
    q = np.frombuffer(b, '<i2').reshape(-1, 4)
    z = q[:, :2].ravel() + 1j*q[:, 2:].ravel()
    return z.reshape(1740, 14, order='F')/scale


def main():
    pubs = json.loads((ROOT/'PUBLICATIONS.json').read_text())['events']
    recs = []
    for p in pubs:
        if p['role'] != 'COMM':
            continue
        e = json.loads((ROOT/'events'/f"{p['number']:04d}.json").read_text())
        burst = int(e['name'].split('_')[1])
        j = json.loads((ROOT/f'p3_run/Burst_{burst}/Grid.index.json').read_text())
        raw = Path(j['container']['path']).read_bytes()
        proof = e.get('decoder_proof')
        dec = None
        if proof:
            with zipfile.ZipFile(proof['path']) as z:
                s = json.loads(z.read('analysis/split7_2x/summary.json'))['packets'][0]
                used = z.read('source_archive/raw/Packet_0.bin')
            dec = dict(crc=s['nr_tb_crc_pass'], evm=s['evm_rms_percent'], cb_err=[int(bool(x)) for x in s['code_block_crc_errors']],
                       used_sha=s['raw_sha256'])
        for r in j['rows']:
            o = int(r['raw']['offset'])
            yb = raw[o:o+97440]
            x = grid(Path(r['tx_waveform']['path']).read_bytes(), 16384)
            y = grid(yb, 1024)
            with np.errstate(divide='ignore', invalid='ignore'):
                ratio = np.where(x != 0, y/x, np.nan)  # empty REs (if any) do not vote
            h = np.nanmedian(ratio.real, 1) + 1j*np.nanmedian(ratio.imag, 1)
            hx = h[:, None]*x
            err = y - hx
            pw = abs(err)**2
            recs.append(dict(event=p['number'], burst=burst, window=int(r['ordinal']), tick=int(r['stamp']['tick']),
                             decoded=bool(dec) and __import__('hashlib').sha256(yb).hexdigest() == dec['used_sha'],
                             dec=dec, state=e['state'],
                             a=pw[IN].mean(0), c=pw[CTRL].mean(0),
                             sinr_sym=10*np.log10((abs(hx)**2).mean(0)/pw.mean(0)),
                             sig=10*np.log10((abs(hx)**2).mean())))
    ni = np.median(np.concatenate([r['a'] for r in recs]))
    nc = np.median(np.concatenate([r['c'] for r in recs]))
    for r in recs:
        r['d'] = 10*np.log10(r.pop('a')/ni) - 10*np.log10(r.pop('c')/nc)
        r['hit'] = bool((r['d'] > 6).any())
    dw = [r for r in recs if r['decoded']]
    out = dict(
        method=__doc__.strip().splitlines()[0], run=ROOT.name, windows=len(recs), comm_events=len({r['event'] for r in recs}),
        hit_windows=sum(r['hit'] for r in recs), hit_pct=round(100*np.mean([r['hit'] for r in recs]), 2),
        decoded_windows=len(dw), decoded_hit=sum(r['hit'] for r in dw),
        decoded_window_index=sorted({r['window'] for r in dw}),
        crc_fail_events=[r['event'] for r in dw if not r['dec']['crc']],
        crc_fail_among_hit=sum((not r['dec']['crc']) for r in dw if r['hit']),
        crc_fail_among_clean=sum((not r['dec']['crc']) for r in dw if not r['hit']),
        evm_pct_clean=dict(zip(['p50', 'p95', 'max'], np.percentile([r['dec']['evm'] for r in dw if not r['hit']], [50, 95, 100]).round(2).tolist())),
        evm_pct_hit_pass=sorted(round(r['dec']['evm'], 2) for r in dw if r['hit'] and r['dec']['crc']),
        sinr_db_median_all=round(float(np.median(np.concatenate([r['sinr_sym'] for r in recs]))), 2),
        hit_list=[dict(event=r['event'], burst=r['burst'], window=r['window'], decoded=r['decoded'],
                       crc=(r['dec'] or {}).get('crc') if r['decoded'] else None,
                       evm=round(r['dec']['evm'], 2) if r['decoded'] else None,
                       hit_symbols=np.flatnonzero(r['d'] > 6).tolist(), max_excess_db=round(float(r['d'].max()), 1))
                  for r in recs if r['hit']],
        burst_209=[dict(window=r['window'], decoded=r['decoded'], tick=r['tick'], hit=r['hit'],
                        excess_db_by_symbol=r['d'].round(1).tolist(), sinr_db_by_symbol=r['sinr_sym'].round(1).tolist(),
                        dec=r['dec'] if r['decoded'] else None)
                   for r in recs if r['burst'] == 209],
    )
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
