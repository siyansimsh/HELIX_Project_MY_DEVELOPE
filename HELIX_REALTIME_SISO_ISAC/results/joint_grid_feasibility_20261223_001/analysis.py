from pathlib import Path as P
import numpy as np, zlib,struct,hashlib,ctypes,csv,json,sys,os
assert P.cwd().name=='joint_grid_feasibility_20261223_001'
root=P('..')
base=P('../../../results/isac_jpeg_offline_20261112_003/plan')
mat=P('../../../matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat')
graph=P('/usr/local/MATLAB/R2025b/toolbox/5g/5g/+nr5g/+internal/+ldpc/baseGraph.mat')
wave=root/'p3_replay_test_003/inputs/frame101_Waveform_0.bin'
sha=lambda a:hashlib.sha256(a).hexdigest()
def var(p,name):
 b=p.read_bytes()[128:]
 while b:
  t,n=struct.unpack_from('<II',b); a=zlib.decompress(b[8:8+n]); b=b[8+n:]
  if a[48:].startswith(name+b'\0'):return a
 raise ValueError(name)
def grid(b,scale):
 a=np.frombuffer(b,'<i2').reshape(-1,4)
 return ((a[:,:2]+1j*a[:,2:])/scale).reshape(-1,14,1740)
def gold():
 n=43734+1600
 a=np.zeros(n+31,'i1');b=a.copy();a[0]=1
 b[:31]=[(32993>>i)&1 for i in range(31)]
 for j in range(n):
  a[j+31]=a[j+3]^a[j]; b[j+31]=b[j+3]^b[j+2]^b[j+1]^b[j]
 return 1-2*(a^b)[1600:n]
sign=gold()
x=grid(wave.read_bytes(),16384)[0]
canon=grid((base/'profile/canonical_waveform.bin').read_bytes(),16384)[0]
k=np.arange(1740)
l=np.arange(14)[:,None]
ssb=(l>=8)&(l<=11)&(k>=744)&(k<996)
dm=(l==2)&(k%6<2)
coded=np.frombuffer(var(mat,b'codedTrBlocks'),'i1',43734,72)
def bits(q):return np.stack([q.real,q.imag],-1).reshape(-1)<0
pt=(l!=2)&(k%24==0)&~ssb
data=~(ssb|dm|pt)
assert np.array_equal(bits(canon[data])^(sign<0),coded)
assert np.array_equal(canon[dm|pt],x[dm|pt])
bg=np.frombuffer(var(graph,b'BG1S6'),'<i2',46*68,64).reshape(46,68,order='F').copy()
lib=ctypes.CDLL('./decoder.so')
lib.decode.argtypes=[ctypes.c_void_p]*4
lib.decode.restype=None
def decode(z):
 v=np.stack([z.real,z.imag],-1).reshape(-1)*sign
 ll=np.ascontiguousarray(v/np.mean(abs(v)),np.float32)
 assert np.isfinite(ll).all()
 tb=np.zeros(2688,'u1');s=np.zeros(7,'i4')
 lib.decode(ll.ctypes.data,bg.ctypes.data,tb.ctypes.data,s.ctypes.data)
 return list(s)+[sha(tb)]
def eq(y):
 # Average adjacent DMRS pairs, interpolate; reject high-delay noise.
 d=(y[:,dm]/canon[dm]).reshape(len(y),290,2).mean(2)
 h=np.array([np.interp(k,k[::6]+.5,row) for row in d])
 hf=np.fft.fft(h,axis=-1)
 hf[:,90:-89]=0
 h=np.fft.ifft(hf,axis=-1)
 z=y*h[:,None,:].conj()
 phase=np.angle((z*np.where(pt,canon.conj(),0)).sum(2))
 return (z*np.exp(-1j*phase[:,:,None]))[:,data]
expected='2bcfa391537bee1b2f134e82f058b9224ed7e27ce92463dc543f570f9bd2c3a3'
for tx,want in [(canon,sha((base/'profile/canonical.tb').read_bytes())),(x,expected)]:
 for row in (tx[data],eq(tx[None])[0]):
  s=decode(row)
  print(s,want)
  assert not any(s[:4]) and s[-1]==want
assert any(decode(np.random.default_rng(7).normal(size=21867)+1j*np.random.default_rng(8).normal(size=21867))[:4])
def load(p):
 b=p.read_bytes()
 manifest.write(f'{sha(b)}  {p}\n')
 return b
def read(p):return json.loads(load(p))
rec=root/'P3PDUA_A2_20261214_OTA01_walk_rd2'
wd=root/'delay_origin_offline_20261222_001/measured/windows.tsv'
with open('INPUTS.sha256','w') as manifest,open('crc.tsv','w') as f,open('bursts.tsv','w') as g:
 for p in [wave,mat,graph,base/'profile/canonical_waveform.bin',base/'profile/canonical.tb',base/'profile/phy_contract.json',rec/'SUMMARY.tsv',rec/'WINDOW_CENSUS.json',wd]:load(p)
 ref={(a['group'],int(a['burst']),int(a['w'])):a['raw_sha256'] for a in csv.DictReader(wd.open(),delimiter='\t') if a['group'] in ('OFF','WALK')}
 txid=sha(wave.read_bytes())
 assert txid=='1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2'
 table=csv.writer(f,delimiter='\t',lineterminator='\n')
 table.writerow('scene burst w tick raw_sha256 cb0 cb1 cb2 tb iter0 iter1 iter2 decoded_sha256 crc_pass match rd'.split())
 summary=csv.writer(g,delimiter='\t',lineterminator='\n')
 summary.writerow('scene burst request seen unopened crc_pass match rd upload_ms status'.split())
 for scene in ('OFF','WALK'):
  run=root/f'P3PDUA_A2_20261214_OTA01_a2_{scene.lower()}_w64'
  cfg=read(run/'TDM_CONFIG.json')
  assert cfg['waveform']['sha256']==txid and cfg['mode']=='PHYSICAL_OTA'
  pool=[]; ids=[];c=0
  for path in sorted((run/'p3_run').glob('Burst_*'),key=lambda p:int(p.name.split('_')[1])):
   if not (path/'BURST.json').is_file():
    assert not (path/'Grid.index.json').exists() and not (path/'raw/iq.bin').exists()
    continue
   b=json.loads((path/'BURST.json').read_bytes())
   if b['role']!='SENSE':continue
   load(path/'BURST.json')
   i=int(b['burst']);w=read(path/'WINDOWS.json');idx=read(path/'Grid.index.json')
   raw=load(path/'raw/iq.bin');rows=idx['rows'];n=len(rows)
   assert sha(raw)==idx['container']['sha256'] and len(raw)==n*97440
   assert b['run_id']==w['run_id']==cfg['run_id'] and w['role']=='SENSE' and int(w['burst'])==i
   assert int(w['requested'])==64 and n==int(w['stamp_count'])==int(w['raw_count'])==len(w['stamps']) and not int(w['missing_iq'])
   for j,r in enumerate(rows):
    st=r['stamp'];a=r['raw']
    assert int(r['ordinal'])==j and int(a['offset'])==97440*j and int(a['size_bytes'])==97440
    assert r['capture']['complete'] in ('true',True) and r['tx_waveform']['sha256']==txid
    assert st['tick']==w['stamps'][j]['tick'] and st['seq']==w['stamps'][j]['seq'] and not int(st['lost']) and int(st['tick_hz'])==245760000
    assert sha(raw[97440*j:97440*(j+1)])==a['sha256']==ref.pop((scene,i,j))
   rd=n==64 and b['status']=='COMPLETE' and all(int(t['seq'])-int(s['seq'])==1 and int(t['tick'])-int(s['tick'])==123776 for s,t in zip(w['stamps'],w['stamps'][1:]))
   y=grid(raw,1024);good=match=0
   for j,row in enumerate(eq(y)):
    s=decode(row);ok=int(not any(s[:4]));m=int(s[-1]==expected)
    good+=ok;match+=m
    table.writerow([scene,i,j,rows[j]['stamp']['tick'],rows[j]['raw']['sha256'],*s,ok,m,int(rd)])
   summary.writerow([scene,i,64,n,64-n,good,match,int(rd),b['upload_ms'],b['status']])
   if rd:
    h=(y*(x.conj()/np.sum(abs(x)**2,axis=0))).sum(axis=1)
    pool.append(np.fft.fft(h,axis=0)[[0,1,2,-1,-2]]/64)
    ids.append(i)
   c+=1
   if c%10==0:print(scene,c,n,good,match,len(ids),flush=True)
  np.savez(scene+'.npz',burst=ids,H=pool)
 assert not ref

