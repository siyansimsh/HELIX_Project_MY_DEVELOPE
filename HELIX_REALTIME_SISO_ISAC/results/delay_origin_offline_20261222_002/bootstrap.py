"""Post hoc. Bootstrap bursts independently by scene, keeping both distance sides paired."""
from common import *
def db(x):return 10*np.log10(x)
def ci(z):
    v=np.percentile(z[1:],[2.5,97.5])
    return dict(estimate=z[0],low=v[0],high=v[1])
q=np.load(out/'power.npz')
x=q['x'];power=q['power']
rows=list(csv.DictReader((out/'side_power.tsv').open(),delimiter='\t'))
rng=np.random.default_rng(20261222);N=10000
scenes=['OFF','WALK','OFF_r3']
sid=[];profiles=[];peaks=[]
def peak(y):
    # maximum in central +/-2.5 bins. Linear powers subtracted before fitting.
    j=y.argmax(1)
    l,m,r=[y[np.arange(len(y)),np.clip(j+v,0,len(x)-1)] for v in [-1,0,1]]
    off=.5*(l-r)/(l-2*m+r)
    return x[j]+np.where((j==0)|(j==len(x)-1),0,off)/128
weights={}
for s in scenes:
    n=sum(t['group']==s and t['subset']=='odd' for t in rows)
    w=np.array([np.bincount(t,minlength=n) for t in rng.integers(n,size=(N,n))])
    weights[s]=np.vstack([np.ones(n),w])/n
for subset in ('odd','full'):
    avg={}
    for s in scenes:
        mask=[t['group']==s and t['subset']==subset for t in rows]
        avg[s]=weights[s]@power[mask]
        for k in [1,2]:
            z=avg[s][:,320+k*128]/avg[s][:,320-k*128]
            sid.append(dict(subset=subset,scene=s,offset=k,n=sum(mask),**ci(db(z))))
    for base in ['OFF','OFF_r3']:
        y=avg['WALK']-avg[base]
        loc=peak(y)
        peaks.append(dict(subset=subset,subtract=base,**ci(loc),positive=int(np.sum(y[1:].max(1)>0)),
                  edge=int((np.abs(loc[1:])>=2.5).sum()),expected_low=1.2/2.8715752682,expected_high=1.5/2.8715752682))
        for k in [1,2]:
            ratio=y[0,320+k*128]/y[0,320-k*128]
            print('difference',subset,base,k,ratio)
    for j,t in enumerate(x):
        profiles.append(dict(subset=subset,bin=t,**{s:avg[s][0,j] for s in scenes},
              walk_minus_off=avg['WALK'][0,j]-avg['OFF'][0,j],walk_minus_r3=avg['WALK'][0,j]-avg['OFF_r3'][0,j]))
write('asymmetry.tsv',sid)
write('difference_peak.tsv',peaks)
write('profiles.tsv',profiles)

