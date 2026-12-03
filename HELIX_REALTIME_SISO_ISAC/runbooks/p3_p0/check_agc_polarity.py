"""Read one saved frame101 replay burst. Preserve the sign of every measured CFR."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

SUB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(SUB/'results/p3pd_boot_variation_001'))
from analyze import ce, ev, grid, historical_tx, pilots, transmit_pilots
from pilot_ab import pilot_metrics

TX_SHA='1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def evaluate(folder,n):
    tx=historical_tx()
    if digest(tx)!=TX_SHA: raise ValueError('frame101 reference SHA differs')
    x=grid(tx,16384)
    k,mask=pilots()
    transmit_pilots(tx,k,mask)
    windows=[]
    tap=[]
    files=list(folder.glob('Grid_*.json'))
    if len(files)!=n: raise ValueError(f'{len(files)} Grid receipts, expected {n}')
    previous=None
    for i in range(n):
        row=json.loads((folder/f'Grid_{i}.json').read_text())
        raw=Path(row['raw']['path'])
        if int(row['ordinal'])!=i or row['tx_waveform']['sha256']!=TX_SHA or raw.stat().st_size!=97440 or digest(raw)!=row['raw']['sha256']:
            raise ValueError(f'grid identity mismatch at w{i}')
        stamp=tuple(int(row['stamp'][f]) for f in ('seq','tick','lost'))
        if stamp[2] or previous and ((stamp[0]-previous[0])%2**32!=1 or (stamp[1]-previous[1])%2**64!=123776):
            raise ValueError(f'timestamp or loss at w{i}')
        previous=stamp
        y=grid(raw,1024)
        h=y[k,2]/x[k,2]
        H,_=ce(k,h)
        eq=y/H[:,None]
        beta=(x.conj()*eq).sum(axis=0)/(np.abs(x)**2).sum(axis=0)
        coherence=np.abs((x.conj()*eq).sum(axis=0))/(np.linalg.norm(eq,axis=0)*np.linalg.norm(x,axis=0))
        angles=np.angle(beta,deg=True)
        cfr=np.zeros(1740,complex)
        cfr[k]=h*np.hanning(1740)[k]
        tap.append(np.fft.ifft(cfr))
        windows.append(dict(w=i,seq=stamp[0],tick=stamp[1],raw_sha256=row['raw']['sha256'],
                 evm_pct=ev(eq-x,x),pilot_snr_db=pilot_metrics(raw)['all'][0],
                 symbol_phase_deg=angles.tolist(),symbol_coherence=coherence.tolist(),
                 reversed_symbols=np.flatnonzero((abs(angles)>160)&(coherence>.95)).tolist(),
                 ambiguous_symbols=np.flatnonzero((coherence<=.95)|((abs(angles)>20)&(abs(angles)<=160))).tolist()))
    tap=np.stack(tap)
    r=int(np.argmax(np.median(abs(tap[1:])**2,axis=0)))
    ref=tap[1,r]
    if abs(ref)==0:raise ValueError('zero reference tap on w1')
    for w,val in zip(windows,tap[:,r]/ref):
        w.update(tap_phase_vs_w1_deg=float(np.angle(val,deg=True)),amplitude_vs_w1=float(abs(val)))
        w['reversed_vs_w1']=abs(w['tap_phase_vs_w1_deg'])>160 and .5<=abs(val)<=2
    return dict(scope='CONDUCTED_STATIC | REPLAY | SAVED_IQ',waveform_sha256=TX_SHA,range_bin=r,
            reference_ordinal=1,windows=windows,
            reversed_vs_w1=[w['w'] for w in windows if w['reversed_vs_w1']],
            reversed_within=[w['w'] for w in windows if w['reversed_symbols']],
            w0_transient=bool(windows[0]['ambiguous_symbols']),
            steady_quality_pass=all(abs(w['tap_phase_vs_w1_deg'])<=20 and .5<=w['amplitude_vs_w1']<=2 and
                not w['reversed_symbols'] and not w['ambiguous_symbols'] and w['evm_pct']<=10 for w in windows[1:]) and
                float(np.median([w['pilot_snr_db'] for w in windows[1:]]))>=23)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('grid_directory',type=Path)
    p.add_argument('--windows',type=int,required=True,choices=[16,64])
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    result=evaluate(args.grid_directory,args.windows)
    with args.output.open('x') as f: json.dump(result,f,indent=2,allow_nan=False,default=lambda v:v.item())
    print({k:result[k] for k in ('range_bin','reversed_vs_w1','reversed_within','w0_transient','steady_quality_pass')})
