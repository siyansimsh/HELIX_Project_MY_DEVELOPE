from pathlib import Path as P
import csv, json, hashlib
import numpy as np
assert P.cwd().name=='joint_grid_feasibility_20261223_001'
prefix='P3PDUA_A2_20261214_OTA01'
src=P('..')/(prefix+'_walk_rd2')/'ANALYSIS.json'
sha=lambda a:hashlib.sha256(a).hexdigest()
P('RD_INPUT.sha256').write_text(f'{sha(src.read_bytes())}  {src}\n')
ref=json.loads(src.read_bytes())
manifest={p:h for h,p in (r.split('  ') for r in P('INPUTS.sha256').read_text().splitlines())}
def grid(p,scale):
 b=p.read_bytes();assert sha(b)==manifest[str(p)]
 a=np.frombuffer(b,'<i2').reshape(-1,4)
 return ((a[:,:2]+1j*a[:,2:])/scale).reshape(-1,14,1740)
N=1740
k=np.arange(N)
x=grid(P('../p3_replay_test_003/inputs/frame101_Waveform_0.bin'),16384)[0]
W=x.conj()/np.sum(abs(x)**2,axis=0)
masks={}
for d in (1,2,4,8):
 m=len(k[::d]);a=(N-m)//2
 for style,offset,stride in [('block',a,1),('comb',0,d)]:
  if d==1 and style=='comb':continue
  masks['full' if d==1 else style+str(d)]=(offset+np.arange(m)*stride,stride)
freq=np.fft.fftfreq(64,123776/245760000)
band=(abs(freq)>=150)&~((freq>=770)&(freq<=900))
db=lambda p:10*np.log10(p)
C=299792458/60000
rng=np.random.default_rng(20261223)
M=10000
draw={};results={};alt={}
assert ref['phase_ref']=='tap3'
crc=list(csv.DictReader(open('bursts.tsv'),delimiter='\t'))
metrics=['four','dop_floor','dop_max','range_floor','range_max','far_rd']
with open('per_burst.tsv','w') as out:
 writer=csv.writer(out,delimiter='\t',lineterminator='\n')
 writer.writerow(['scene','burst','mask','tap',*metrics])
 for scene in ['OFF','WALK']:
  record=next(r for r in ref['runs'] if r['label']==scene)
  saved=np.load(scene+'.npz');ids=saved['burst'];assert ids.tolist()==record['bursts_used']
  draw[scene]=rng.integers(len(ids),size=(M,len(ids)))
  for j,i in enumerate(ids):
   p=P('..')/record['run']/'p3_run'/f'Burst_{i}'/'raw/iq.bin'
   y=grid(p,1024);h=(y*W).sum(1)
   # Slow FFT and delay IFFT commute. Filtering k before/after per-k matching is identical.
   f=np.fft.fft(h,axis=0)/64
   assert np.allclose(f[[0,1,2,-1,-2]],saved['H'][j],rtol=1e-12,atol=1e-14)
   for name,(sel,s) in masks.items():
    z=np.zeros_like(f);z[:,sel]=f[:,sel]
    profiles=np.fft.ifft(z,axis=1)
    pw=abs(profiles)**2
    principal=np.minimum(k,N-k)<N/(2*s)
    tap=np.argmax(pw[0]*principal)
    if name=='full':
     assert tap==record['per_burst'][j]['tap']
    p=np.fft.ifft(profiles[:,(tap+np.arange(-1,2))%N],axis=0)*64
    u=p.mean(axis=0)
    c=p@u.conj()/np.sum(abs(u)**2)
    for method,q,weights in [('amp_mean',p[:,1]/abs(c),np.ones(64)),('new',p[:,1]*np.exp(-1j*np.angle(c)),np.hanning(65)[:-1])]:
     a=abs(np.fft.fft((q-q.mean())*weights/weights.sum())[[1,2,-1,-2]])**2/pw[0,tap]
     alt.setdefault((scene,name,method),[]).append(a)
    pw/=pw[0,tap]
    r=pw[:,tap]
    # 8x sampling for off-grid stationary peak and strongest secondary, including exact aliases.
    dense=abs(np.fft.ifft(z[0],n=N*8))**2
    u=np.arange(N*8); peak=np.argmax(dense*(np.minimum(u,N*8-u)<4*N/s))
    dr=np.abs(u-peak);side=np.minimum(dr,N*8-dr)>=8*N/(len(sel)*s)-1e-8
    v=[r[[1,2,-1,-2]].sum(),np.median(r[band]),np.max(r[band]),
       np.median(dense[side])/dense[peak],np.max(dense[side])/dense[peak],
       np.median(pw[band,100:-100])]
    results.setdefault((scene,name),[]).append(v)
    writer.writerow([scene,i,name,tap,*v])
def report(a,b):
 lo,hi=np.percentile(b,[2.5,97.5]);return f'{a:.3f} [{lo:.3f}, {hi:.3f}]'
with open('metrics.tsv','w') as o:
 wr=csv.writer(o,delimiter='\t',lineterminator='\n')
 wr.writerow(['mask','n','k0','stride','active','resolution_m','period_m','contrast_db','paired_vs_full_db']+[s+'_'+t for s in ['OFF','WALK'] for t in metrics])
 for name,(sel,s) in masks.items():
  model=[];row=[]
  for scene in ('OFF','WALK'):
   v=np.array(results[scene,name])
   for j,a in enumerate(v.T):
    fn=np.median if j else np.mean
    pt=db(fn(a));samples=db(fn(a[draw[scene]],axis=1))
    if j==0:model.append(np.r_[pt,samples])
    row.append(report(pt,samples))
  diff=model[1]-model[0]
  if name=='full':
   original=diff
   assert abs(diff[0]-8.939)<.0005
  wr.writerow([name,len(sel),sel[0],s,np.count_nonzero(x[:,sel]),C/(s*len(sel)),C/s,report(diff[0],diff[1:]),report(diff[0]-original[0],diff[1:]-original[1:]),*row])
with open('crc_summary.tsv','w') as o:
 wr=csv.writer(o,delimiter='\t',lineterminator='\n');wr.writerow(['scene','subset','pass','windows','percent'])
 for scene in ('OFF','WALK'):
  for only in (False,True):
   rows=[r for r in crc if r['scene']==scene and (not only or int(r['rd']))]
   v=np.array([[int(r['crc_pass']),int(r['seen'])] for r in rows])
   idx=rng.integers(len(v),size=(M,len(v)))
   y,n=v.sum(0);a,b=v[idx].sum(1).T
   wr.writerow([scene,'rd' if only else 'all',y,n,report(100*y/n,100*a/b)])

with open('other_methods.tsv','w') as o:
 wr=csv.writer(o,delimiter='\t',lineterminator='\n')
 wr.writerow(['method','mask','contrast_db','paired_vs_full_db'])
 for method in ('amp_mean','new'):
  fn=np.mean if method=='amp_mean' else np.median
  for name in masks:
   points=[]
   for scene in ['OFF','WALK']:
    a=np.asarray(alt[scene,name,method])
    points.append(db(np.r_[fn(a,axis=0).sum(),fn(a[draw[scene]],axis=1).sum(1)]))
   diff=points[1]-points[0]
   if name=='full':
    original=diff
    assert abs(diff[0]-{'amp_mean':20.566,'new':3.284}[method])<.0005
   wr.writerow([method,name,report(diff[0],diff[1:]),report(diff[0]-original[0],diff[1:]-original[1:])])

