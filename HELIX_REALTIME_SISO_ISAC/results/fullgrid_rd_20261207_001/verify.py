"""Verify plots, lineage, and the archived complex profiles independently of the FFT implementation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
SUB=HERE.parents[1]


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def seal(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grid(data, scale):
    packet=np.frombuffer(data,dtype=[('i','<i2',2),('q','<i2',2)])
    return ((packet['i'].astype(float)+1j*packet['q']).reshape(14,1740).T)/scale


def verify(products):
    report=json.loads((products/'SUMMARY.json').read_bytes())
    all_inputs=records(products/'INPUTS.tsv')
    assert len(all_inputs)==len({(r['session'],r['seq']) for r in all_inputs})==656
    assert report['saved_dmrs_arrays_identical']==32 and report['saved_dmrs_max_abs_db']==0
    complete={(r['session'],r['burst'],r['w']):(r['tx_sha'],r['raw_sha'],r['tick'],r['seq']) for r in all_inputs}
    for f in report['figures']:
        inventory=products/f['inputs']
        assert seal(inventory)==f['inputs_sha256']
        with Image.open(products/f['image']) as image:
            assert f['inputs_sha256'] in image.info['Description'] and image.info['Title']
            image.verify()
        assert seal(products/f['image'])==f['sha256']
        refs=records(inventory)
        assert len(refs)==f['windows']
        for r in refs:
            assert complete[r['session'],r['burst'],r['w']]==(r['tx_sha'],r['raw_sha'],r['tick'],r['seq'])
    peaks=records(products/'SENSE.tsv')
    assert len(peaks)==68 and all(float(i['doppler_peak_hz'])==0 for i in peaks)
    pairs=[(peaks[i],peaks[i+1]) for i in range(0,len(peaks),2)]
    assert all(a['peak_bin']==b['peak_bin'] and a['burst']==b['burst'] and a['session']==b['session'] for a,b in pairs)
    # Direct evaluation of the inverse DFT at several delays (including every measured maximum).
    # Independent complex128 unpack, division and explicit sums, without calling the analysis code.
    k=np.arange(1740)
    mask=k%6<2
    weights=np.hanning(1740)
    idx=records(products/'PROFILE_INDEX.tsv')
    comparisons=0
    worst=0.
    xs={}
    iq={}
    with np.load(products/'COMM_PROFILES.npz',allow_pickle=False) as profiles:
        for r in idx:
            tx,raw=SUB/r['tx_path'],SUB/r['raw_path']
            if tx not in xs:
                assert seal(tx)==r['tx_sha']
                xs[tx]=grid(tx.read_bytes(),16384)
            if raw not in iq:iq[raw]=raw.read_bytes()
            offset=int(r['offset'])
            buf=iq[raw][offset:offset+int(r['length'])]
            assert hashlib.sha256(buf).hexdigest()==r['raw_sha']
            x=xs[tx]
            y=grid(buf,1024)
            for method in ('DMRS','FULL'):
                if method=='DMRS':
                    measured=y[mask,2]/x[mask,2]
                    response=weights[mask]*measured/weights[mask].sum()
                    bins=k[mask]
                else:
                    active=x!=0
                    h=np.divide(y,x,where=active,out=np.zeros_like(y))
                    response=weights*(h.sum(axis=1)/active.sum(axis=1))/weights.sum()
                    bins=k
                stored=profiles[method][int(r['row'])]
                for q in {0,5,6,7,290,int(abs(stored).argmax())}:
                    prediction=np.sum(response*np.exp(2j*np.pi*bins*q/1740))
                    error=float(abs(prediction-stored[q]))
                    assert error<2e-10,(r['session'],r['burst'],r['w'],method,q,error)
                    worst=max(error,worst)
                    comparisons+=1
    paths=[HERE/f for f in ('analyze.py','evidence.py','charts.py','compare_comm.py','verify.py')]
    paths.extend(SUB/f for f in ('results/demo_prep_001/polarity.py','src/helix_isac/capture/p3/packed_grid.py',
        'src/helix_isac/capture/p3/rd_loop.py','src/helix_isac/sensing/p3p_replay.py'))
    return dict(status='PASS',scope='OFFLINE_ANALYSIS_OF_SAVED_CONDUCTED_RF',input_windows=len(all_inputs),
        sense_bursts_same_peak=len(pairs),zero_doppler_both=len(pairs),archived_dmrs_arrays_byte_identical=32,
        complex_profile_rows=len(idx),independent_direct_dft_checks=comparisons,max_complex_error=worst,
        figure_provenance_checked=len(report['figures']),known_tone=report['known_tone'],
        code_sha256={str(p.relative_to(SUB)):seal(p) for p in paths},
        product_sha256={p.name:seal(p) for p in sorted(products.iterdir()) if p.is_file()})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('products',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    result=verify(args.products)
    with args.output.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print(result['status'], result['independent_direct_dft_checks'], result['max_complex_error'])
