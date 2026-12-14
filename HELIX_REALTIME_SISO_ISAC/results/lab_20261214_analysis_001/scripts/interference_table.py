"""Interference rate and strength per OTA run, from weak.py's weak.pkl (residual after removing each burst's median window).
usage: interference_table.py weak.pkl OUT.json ; offline, read only."""
import json,pickle,sys
import numpy as np
res=pickle.load(open(sys.argv[1],'rb'));out={}
for d,o in res:
    A=np.concatenate([a[2] for a in o]);O=np.concatenate([a[3] for a in o]);D=A-O
    noise=float(np.median([a[4] for a in o]));sig=float(np.median([a[5] for a in o]))
    hit=(D>6).any(1);pk=D.max(1)[hit]
    per=[float((np.atleast_2d(a[2]-a[3])>6).any(1).mean()) for a in o]
    rng=np.random.default_rng(0);p=np.array([((a[2]-a[3])>6).any(1).sum() for a in o]);n=np.array([len(a[2]) for a in o])
    idx=rng.integers(0,len(o),(2000,len(o)));bs=p[idx].sum(1)/n[idx].sum(1)
    m=float(np.median(pk))
    out[d]=dict(bursts=len(o),windows=len(D),signal_db=round(sig,2),noise_db=round(noise,2),
        windows_over_db={str(x):round(100*float((D>x).any(1).mean()),2) for x in(3,6,10,15)},
        over6_ci95_pct=[round(100*float(v),2) for v in np.percentile(bs,[2.5,97.5])],
        hit_peak_excess_db=dict(median=round(m,2),p90=round(float(np.percentile(pk,90)),2),max=round(float(pk.max()),2)),
        interference_abs_db=round(noise+m,2),interference_to_signal_db=round(noise+m-sig,2))
json.dump(dict(schema='OTA_INTERFERENCE_RATE_V1',in_band='k541-795',control='k1100-1360',hit='any symbol, in-band excess minus control > 6 dB',
    note='excess = band mean residual over the run noise floor; peak = strongest symbol in a hit window; CI resamples bursts',runs=out),open(sys.argv[2],'x'),indent=1)
for d,v in out.items():print(d[-28:],v['windows'],'sig',v['signal_db'],'noise',v['noise_db'],'%',v['windows_over_db'],v['over6_ci95_pct'],v['hit_peak_excess_db'],'abs',v['interference_abs_db'],'I/S',v['interference_to_signal_db'])
