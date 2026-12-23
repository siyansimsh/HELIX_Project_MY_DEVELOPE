"""Saved-IQ only. Evaluate held-out delay, then make Doppler products on complete bursts."""
import gate as g
from gate import np,os,sys,P,fg,sha,pin,get,json,table,R,DIR,STEP,K,OTA,PREFIX
from collections import defaultdict
assert len(sys.argv)==2 and P(sys.argv[1]).name==sys.argv[1]
out=g.OUT=DIR/sys.argv[1]
assert out.resolve().parent==DIR
out.mkdir()
cable=g.gate()
def threads():
    return len(os.listdir('/proc/self/task'))
assert threads()<=8
runs=[];wrows=[];crows=[];targets=[];sums=defaultdict(list)
def ota_cases(label,suffix):
    p=R/(PREFIX+'_a2_'+suffix)
    t=json.loads(get(p/'TDM_RECEIPT.json'))
    cfg=json.loads(get(p/'TDM_CONFIG.json'))
    native=json.loads(pin(t['native'],p/'p3_run/P3_SESSION_RECEIPT.json'))
    h=sha(get(p/'P3_SESSION_CONFIG.json'))
    run=cfg['run_id'];tx=cfg['waveform'];gate=json.loads(pin(cfg['boot_gate']))
    assert native['config_sha256']==h and run==native['run_id']==t['run_id']
    assert cfg['session_id']==gate['session']==PREFIX and gate['boot_sha256']==cfg['boot_sha256']==native['boot_sha256_pinned']
    assert cfg['mode']==t['mode']=='PHYSICAL_OTA' and tx['sha256']==fg.rd.TX_101
    events=[]
    for f in sorted((p/'events').glob('*.json')):
        e=json.loads(get(f))
        if e['role']=='SENSE':events.append(e)
    assert len(events)==120
    for b,e in enumerate(events,1):
        root=p/'p3_run'/f'Burst_{b}'
        w=json.loads(pin(e['window_census'],root/'WINDOWS.json'))
        u=json.loads(pin(e['receipt'],root/'BURST.json'))
        job=json.loads(pin(u['job'],p/f'JOB_{b}.json'))
        assert job['index']==int(w['burst'])==int(u['burst'])==b and run==w['run_id']==u['run_id']
        assert u['config_sha256']==job['config_sha256']==h and job['waveform']==tx
        assert int(w['requested'])==int(u['replay_copies'])==64
        assert w['role']==job['role']==u['role']=='SENSE'
        idx=json.loads(pin(u['grid_index'],root/'Grid.index.json'))
        raw=pin(idx['container'],root/'raw/iq.bin')
        n=len(idx['rows'])
        assert int(w['stamp_count'])==int(w['raw_count'])==n==len(w['stamps']) and len(raw)==n*g.SIZE
        assert not int(w['missing_iq']) and not int(u['lost_after'])
        ticks=[];seqs=[];samples=[]
        for j,(r,z) in enumerate(zip(idx['rows'],w['stamps'])):
            assert int(r['ordinal'])==j and int(r['raw']['offset'])==j*g.SIZE
            assert r['tx_waveform']['sha256']==tx['sha256'] and r['tx_waveform']['path']==tx['path']
            assert z['seq']==r['stamp']['seq'] and z['tick']==r['stamp']['tick']
            ticks.append(int(z['tick']));seqs.append(int(z['seq']))
            samples.append(g.window(r,raw))
        assert np.all(np.diff(seqs)==1) and np.all(np.diff(ticks)>0) and np.all(np.diff(ticks)%STEP==0)
        slots=(np.array(ticks)-ticks[0])//STEP
        assert slots[-1]<64
        prof=g.profiles(samples,P(tx['path']),tx['sha256'])
        yield b,prof,slots,idx['rows']
def signed(x):return (x+K/2)%K-K/2
def locate(H,z=8):
    # H is the FFT of the original complex range profile (Hann already applied).
    a=np.abs(np.fft.ifft(H,n=z*K,axis=-1))**2
    ii=a.argmax(1)
    idx=np.arange(len(ii))
    l,m,r=[np.log(a[idx,(ii+i)%(K*z)]) for i in [-1,0,1]]
    d=.5*(l-r)/(l-2*m+r)
    assert np.all(abs(d)<=.500001)
    return signed((ii+d)/z)
def static(q):
    m=q.mean(0,keepdims=True)
    return int(signed(abs(m).argmax())),locate(np.fft.fft(m))[0]
def rd(q):
    v=q-q.mean(0,keepdims=True)
    return abs(np.fft.fftshift(np.fft.fft(v,axis=0),axes=0)/len(v))**2
def target(s,i,qa,qb):
    for subset,sl in [('odd',slice(1,None,2)),('full',slice(None))]:
        a,b=qa[sl],qb[sl]; n=len(a)
        den=abs(a[:,0].mean())**2
        band=np.array([-2,-1,1,2])+n//2
        for method,q in [('integer',a),('fractional',b)]:
            z=rd(q)/den
            norm=abs(q[:,0].mean())**2/den
            sums[s,subset,method].append(z[:,np.arange(-12,13)%K])
            f=z[band].sum(0)
            targets.append(dict(group=s,burst=i,subset=subset,method=method,
                  zero=f[0],near=f[[K-1,0,1]].sum(),all_range=f.sum(),own_dc=f[0]/norm,static_ratio=norm,
                  minus2=z[band[0],0],minus1=z[band[1],0],plus1=z[band[2],0],plus2=z[band[3],0]))
def measure(s,i,role,q,slots,info):
    n=len(q);ota=s in OTA
    even=slots%2==0;odd=~even
    assert even.any() and odd.any()
    u,v=static(q)
    ei,ef=static(q[even])
    H=np.fft.fft(q,axis=1)
    p=locate(H)
    k=signed(abs(q).argmax(1)).astype(int)
    med=np.median(p)
    assert np.max(abs(p-med))<K/2
    shift=lambda x:np.fft.ifft(H*np.exp(2j*np.pi*np.arange(K)*x/K),axis=1)
    qa=shift(ei);qb=shift(ef)
    ri=locate(np.fft.fft(qa[odd]));rf=locate(np.fft.fft(qb[odd]))
    assert np.max(abs(ri-signed(p[odd]-ei)))<1e-7
    test=locate(H[:1],16)[0]
    req=64 if ota else n
    gaps=','.join(map(str,sorted(set(range(int(slots[-1])+1))-set(slots))))
    rec=dict(group=s,burst=i,role=role,requested=req,used=n,unopened=req-n,missing_iq=0,
             missing_internal=gaps,edge_unknown=req-1-slots[-1],peak_i=u,peak_f=v,
             median_window=med,within_p95=np.percentile(abs(p-med),95),within_max=max(abs(p-med)),
             even_n=int(even.sum()),odd_n=int(odd.sum()),origin_i=ei,origin_f=ef,
             residual_raw=np.median(p[odd]),residual_i=np.median(ri),residual_f=np.median(rf),
             check16_w0=abs(p[0]-test),delta_i='',delta_f='',prev_burst='')
    if runs and runs[-1]['group']==s:
        a=runs[-1]
        rec.update(prev_burst=a['burst'],delta_i=u-a['peak_i'],delta_f=v-a['peak_f'])
    if role=='COMM':
        assert runs[-1]['role']=='SENSE' and i==runs[-1]['burst']+1
        prev=wrows[-1]
        for j in range(2):
            crows.append(dict(group=s,burst=i,w=j,ref_burst=i-1,ref_w=prev['w'],delta_i=k[j]-prev['peak_i'],
               delta_f=p[j]-prev['peak_f'],burst_delta_i=rec['delta_i'],burst_delta_f=rec['delta_f']))
    runs.append(rec)
    a=0
    for j,r in enumerate(info):
        win=dict(group=s,burst=i,role=role,w=j,relative_slot=slots[j],seq=r['stamp']['seq'] if ota else r['seq'],
                 tick=r['stamp']['tick'] if ota else r['tick'],peak_i=k[j],peak_f=p[j],within=p[j]-med,
                 split='odd' if odd[j] else 'even',raw=p[j] if odd[j] else '',integer=ri[a] if odd[j] else '',
                 fractional=rf[a] if odd[j] else '',raw_sha256=r['raw']['sha256'] if ota else r['raw_sha'])
        wrows.append(win)
        a+=int(odd[j])
    if ota and n==64:
        assert np.array_equal(slots,np.arange(64))
        target(s,i,qa,qb)
cinfo=defaultdict(list)
for r in g.tsv(g.F/'products/INPUTS.tsv'):
    cinfo[g.CABLE[r['session']],int(r['burst'])].append(r)
for key,q in cable.items():
    s,b,role=key.rsplit('_',2)
    measure(s,int(b),role,q,np.arange(len(q)),cinfo[s,int(b)])
for s,suffix in OTA.items():
    for b,q,slots,info in ota_cases(s,suffix):
        measure(s,b,'SENSE',q,slots,info)
        if b%40==0:print(s,b,threads(),flush=True)
assert len(wrows)==23674 and len(runs)==426 and len(targets)==345*4
table('windows.tsv',wrows);table('bursts.tsv',runs);table('comm.tsv',crows)
table('target_power.tsv',targets)
for key,v in sums.items():
    assert len(v)==(113 if key[0]=='OFF' else 116)
np.savez(out/'rd.npz',**{'_'.join(k):np.mean(v,axis=0) for k,v in sums.items()})
g.get(R/(PREFIX+'_walk_rd2')/'SUMMARY.tsv')
g.manifest('inputs.sha256')
print('END',len(wrows),len(runs),threads(),os.nice(0),np.__version__,sys.version)

