"""Read only the nominated archives. First reproduce the archived integer peak deltas."""
import os,sys,csv,json,hashlib,functools,collections
from pathlib import Path as P
assert __debug__ and os.nice(0)==19
for name in ('OMP','MKL','OPENBLAS','BLIS','NUMEXPR'):
    os.environ[name+'_NUM_THREADS']='1'
os.environ['VECLIB_MAXIMUM_THREADS']='1'
import numpy as np
DIR=P(__file__).resolve().parent
R=DIR.parent
H=R.parent
F=R/'fullgrid_rd_20261207_001'
sys.path.insert(0,str(F))
import analyze as fg
assert P(fg.__file__).resolve()==F/'analyze.py'
K=fg.K
STEP=fg.STEP
SIZE=fg.SIZE
assert K==1740 and SIZE==97440
OTA={'OFF':'off_w64','WALK':'walk_w64','OFF_r3':'off_w64_r3'}
PREFIX='P3PDUA_A2_20261214_OTA01'
CABLE=dict(zip(fg.GROUPS,['G01_S4','G01_S5','G04_short','G04_long']))
paths={}
def sha(a):return hashlib.sha256(a).hexdigest()
def get(p,expected=None):
    p=P(p).resolve()
    assert p.is_relative_to(H.parent)
    data=p.read_bytes()
    h=sha(data)
    assert expected is None or h==expected,p
    assert paths.setdefault(str(p.relative_to(H.parent)),h)==h
    return data
def pin(obj,loc=None):
    p=P(obj['path'])
    if loc is not None:assert p==loc,(p,loc)
    b=get(p,obj['sha256'])
    assert len(b)==int(obj['size_bytes'])
    return b
def table(name,rows):
    with (OUT/name).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def tsv(p):
    return list(csv.DictReader(get(p).decode().splitlines(),delimiter='\t'))
def manifest(name):
    for m in list(sys.modules.values()):
        p=getattr(m,'__file__',None)
        if p and P(p).resolve().is_relative_to(H.parent) and p.endswith('.py'):get(p)
    (OUT/name).write_text(''.join(f'{v}  {k}\n' for k,v in sorted(paths.items())))
@functools.lru_cache(None)
def reference(path,expected):
    get(path,expected)
    x=fg.rd.grid(path,16384)
    valid=abs(x)>0
    per=valid.sum(axis=1)
    assert per.min()>0
    return np.divide(1,x.astype(complex),out=np.zeros_like(x,dtype=complex),where=valid),per
def profiles(samples,tx,expected):
    inv,per=reference(tx,expected)
    return np.stack([fg.full_profile(fg.iq(s),inv,per) for s in samples])
def window(r,data):
    offset=int(r['raw'].get('offset',0))
    stamp=r['stamp']
    sample=data[offset:offset+SIZE]
    assert len(sample)==int(r['raw']['size_bytes'])==SIZE and sha(sample)==r['raw']['sha256']
    assert r['capture']['complete']=='true' and r['pairing'].startswith('ORDERED_CANDIDATE')
    assert int(stamp['lost'])==0 and int(stamp['tick_hz'])==fg.CLOCK
    return sample
def cable():
    rows=tsv(F/'products/INPUTS.tsv')
    assert len(rows)==656
    bins={};result={};groups=collections.defaultdict(list)
    for r in rows:groups[(r['session'],int(r['burst']))].append(r)
    assert set(k[0] for k in groups)==set(CABLE)
    for (s,i),g in groups.items():
        first=g[0];samples=[];role=first['role']
        tx=H/first['tx_path']
        receipt=json.loads(get(H/first['receipt_path'],first['receipt_sha']))
        assert receipt['run_id']==first['run_id']
        assert np.all(np.diff([int(r['tick']) for r in g])==STEP)
        assert np.all(np.diff([int(r['seq']) for r in g])==1)
        for j,r in enumerate(g):
            assert j==int(r['w']) and r['role']==role and r['tx_sha']==first['tx_sha']
            if j==0 or r['index_path']!=g[j-1]['index_path']:
                idx=json.loads(get(H/r['index_path'],r['index_sha']))
                data=get(H/r['raw_path'])
                if 'container' in idx:
                    assert sha(data)==idx['container']['sha256'] and P(idx['container']['path'])==H/r['raw_path']
            z=idx['rows'][j] if 'rows' in idx else idx
            assert int(z['ordinal'])==j and z['tx_waveform']['sha256']==r['tx_sha']
            assert int(r['seq'])==int(z['stamp']['seq']) and int(r['tick'])==int(z['stamp']['tick'])
            assert z['raw']['sha256']==r['raw_sha'] and int(z['raw'].get('offset',0))==int(r['offset'])
            samples.append(window(z,data))
        h=profiles(samples,tx,first['tx_sha'])
        bins[s,i]=abs(h).argmax(axis=1)
        result[f'{CABLE[s]}_{i}_{role}']=h
    checks=[]
    for r in tsv(F/'products/COMM.tsv'):
        if r['method']!='FULL' or r['ref_kind']!='prev_last':continue
        s=r['session'];i=int(r['burst']);j=int(r['w']);b=int(r['ref_burst'])
        assert b==i-1 and int(r['ref_w'])==15 and groups[s,b][-1]['role']=='SENSE'
        assert groups[s,i][j]['raw_sha']==r['raw_sha'] and groups[s,b][-1]['raw_sha']==r['ref_raw_sha']
        a=int(bins[s,i][j]);ref=int(bins[s,b][-1]);d=int(fg.delta(a,ref))
        ok=(a,ref,d)==tuple(int(r[k]) for k in ('peak_bin','ref_peak_bin','peak_delta_bins'))
        checks.append(dict(group=CABLE[s],burst=i,w=j,prev_sense=b,ref_w=15,peak=a,prev_peak=ref,delta=d,archived=r['peak_delta_bins'],match=ok))
    table('gate.tsv',checks)
    span=lambda w: (min(w),max(w))
    for j in [0,1]:
        sub=[x['delta'] for x in checks if x['w']==j]
        print('COMM w',j,len(sub),span(sub),flush=True)
        assert len(sub)==32 and span(sub)==(-6,5)
    assert len(result)==66 and len(checks)==64 and all(x['match'] for x in checks), 'STOP'
    assert len(set((x['group'],x['burst'],x['w']) for x in checks))==64
    for r in tsv(F/'products/SENSE.tsv'):
        if r['method']=='FULL':
            h=result[f"{CABLE[r['session']]}_{r['burst']}_SENSE"]
            assert int(r['peak_bin'])==np.argmax(np.sum(abs(h*np.hamming(len(h))[:,None])**2,axis=0))
    print('Gate PASS 64/64, all 34 SENSE matched',flush=True)
    return result
def inventory():
    rows=tsv(F/'products/INPUTS.tsv')
    data=[]
    for k,v in CABLE.items():
        e=[r for r in rows if r['session']==k]
        missing={r[key] for r in e for key in ['raw_path','tx_path','index_path','receipt_path'] if not (H/r[key]).is_file()}
        data.append(dict(group=v,session=k,requested=len(e),raw=sum((H/r['raw_path']).is_file() for r in e),missing_files=','.join(sorted(missing))))
    for s,suffix in OTA.items():
        p=R/(PREFIX+'_a2_'+suffix)
        cfg=json.loads(get(p/'TDM_CONFIG.json'))
        pin(cfg['waveform'])
        files=[p/'p3_run'/f'Burst_{i}'/f for i in range(1,121) for f in ('raw/iq.bin','Grid.index.json','WINDOWS.json','BURST.json')]
        missing=[str(f) for f in files if not f.is_file()]
        data.append(dict(group=s,session=p.name,requested=7680,raw=sum(f.stat().st_size//SIZE for f in files if f.name=='iq.bin' and f.is_file()),missing_files=','.join(missing)))
    table('inventory.tsv',data)
    assert not any(r['missing_files'] for r in data),data
def gate():
    inventory()
    h=cable()
    manifest('gate_inputs.sha256')
    return h
if __name__=='__main__':
    OUT=DIR/sys.argv[1]
    assert OUT.resolve().parent==DIR
    OUT.mkdir()
    gate()

