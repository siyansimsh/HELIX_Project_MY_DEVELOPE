"""Reconstitute 001 fractional range powers by burst. Match its tables before inference."""
from common import *
sys.path.insert(0,str(A))
import gate as g
assert P(g.__file__)==A/'gate.py'
K=g.K
runs=tsv('bursts.tsv')
old={(r['group'],int(r['burst']),r['subset']):r for r in tsv('target_power.tsv') if r['method']=='fractional'}
maps=np.load(io.BytesIO(archive(M/'rd.npz')))
win={(r['group'],int(r['burst']),int(r['w'])):r['raw_sha256'] for r in tsv('windows.tsv')}
identity(A/'measure.py',pins[A/'measure.py'])
x=np.arange(-320,321)/128
E=np.exp(2j*np.pi*np.arange(K)[:,None]*x/K)/K
powers=[];meta=[];errs=[];qa=[]
for label,suffix in g.OTA.items():
    path=R/(g.PREFIX+'_a2_'+suffix)
    sub=[r for r in runs if r['group']==label and int(r['used'])==64]
    assert len(sub)==(113 if label=='OFF' else 116)
    for r in sub:
        b=int(r['burst'])
        base=path/'p3_run'/f'Burst_{b}'
        rows=json.loads(archive(base/'Grid.index.json'))['rows']
        raw=archive(base/'raw/iq.bin')
        tx=P(rows[0]['tx_waveform']['path']);archive(tx)
        assert len(rows)==64 and len(raw)==64*g.SIZE
        assert all(v['raw']['sha256']==win[label,b,j] and v['tx_waveform']['sha256']==g.fg.rd.TX_101 for j,v in enumerate(rows))
        assert np.all(np.diff([int(row['stamp']['tick']) for row in rows])==g.STEP)
        h=g.profiles([g.window(v,raw) for v in rows],tx,g.fg.rd.TX_101)
        # Use 001 even-window origins and its common integer zero-bin DC denominator.
        H=np.fft.fft(h,axis=1)*np.exp(2j*np.pi*np.arange(K)*float(r['origin_f'])/K)
        for subset,sl in [('odd',slice(1,None,2)),('full',slice(None))]:
            a=H[sl];n=len(a)
            den=abs(h[sl,int(r['origin_i'])].mean())**2
            band=np.array([-2,-1,1,2])
            v=(np.fft.fft(a-a.mean(0),axis=0)/n)[band]
            p=(abs(np.fft.ifft(v,axis=1))**2).sum(0)/den
            smooth=(abs(v@E)**2).sum(0)/den
            o=old[label,b,subset]
            err=max(abs(p[0]/float(o['zero'])-1),abs(p[[0,1,-1]].sum()/float(o['near'])-1),
                    abs(p.sum()/float(o['all_range'])-1),np.max(abs(smooth[64::128]/p[np.arange(-2,3)]-1)))
            assert err<1e-9
            errs.append(err)
            powers.append(smooth)
            meta.append(dict(group=label,burst=b,subset=subset,neg2=p[-2],neg1=p[-1],zero=p[0],pos1=p[1],pos2=p[2],relative_error=err))
    print(label,'complete',len(sub),flush=True)
assert len(meta)==690
write('side_power.tsv',meta)
powers=np.array(powers)
np.savez(out/'power.npz',x=x,power=powers)
for label in g.OTA:
    for mode in ('odd','full'):
        z=maps[f'{label}_{mode}_fractional']
        ref=z[len(z)//2+np.array([-2,-1,1,2])].sum(0)
        mask=[r['group']==label and r['subset']==mode for r in meta]
        test=powers[mask].mean(0)[64::128]
        error=np.max(abs(test/ref[10:15]-1))
        assert error<1e-9
        qa.append(dict(group=label,subset=mode,n=sum(mask),max_rel_error=error,original_peak_bin=ref.argmax()-12))
print('max_rel_error',max(errs))
write('map_check.tsv',qa)
seal('profile_inputs.sha256')

