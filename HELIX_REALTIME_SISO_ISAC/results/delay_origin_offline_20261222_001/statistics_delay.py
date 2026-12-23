"""Summaries; preserve same-burst pairing in every bootstrap draw."""
import gate as g
from gate import np,sys,csv,DIR,table,OTA
import collections
assert len(sys.argv)==2 and g.P(sys.argv[1]).name==sys.argv[1]
out=g.OUT=DIR/sys.argv[1]
def read(name):return list(csv.DictReader((out/name).open(),delimiter='\t'))
B=read('bursts.tsv');W=read('windows.tsv');T=read('target_power.tsv');C=read('comm.tsv')
def vec(rows,k):return np.array([float(r[k]) for r in rows if r[k]!=''])
def stats(rows,k,absolute=False):
    x=vec(rows,k)
    if absolute:x=abs(x)
    a=np.percentile(x,[0,5,50,95,100]) if len(x) else ['']*5
    return dict(field=k,abs=int(absolute),n=len(x),lo=a[0],p05=a[1],med=a[2],p95=a[3],hi=a[4],
                mean=np.mean(x) if len(x) else '',rms=np.sqrt(np.mean(x*x)) if len(x) else '')
summ=[]
for s in [*g.CABLE.values(),*OTA,'G04','OTA','OTA_complete','cable']:
    keys={'G04':list(g.CABLE.values())[2:],'OTA':OTA,'OTA_complete':OTA,'cable':g.CABLE.values()}.get(s,[s])
    for role in ['ALL','SENSE','COMM']:
        br=[r for r in B if r['group'] in keys and role in ('ALL',r['role']) and (s!='OTA_complete' or r['used']=='64')]
        if not br:continue
        ids={(r['group'],r['burst']) for r in br}
        wr=[r for r in W if (r['group'],r['burst']) in ids]
        def collect(unit,rows,k,absolute=False):
            summ.append(dict(group=s,role=role,unit=unit,**stats(rows,k,absolute)))
        for k in ['peak_i','peak_f','within_max','within_p95','check16_w0']:
            collect('burst',br,k)
        if role=='ALL':
            for k in ['delta_i','delta_f']:
                for a in [False,True]:collect('adjacent',br,k,a)
        for k in ['raw','integer','fractional','within']:
            for a in [False,True]:collect('window',wr,k,a)
        for k in ['residual_raw','residual_i','residual_f']:
            collect('burst',br,k,True)
        if role=='COMM':
            for j in ('0','1'):
                for k in ['delta_i','delta_f']:
                    collect('COMM_w'+j,[r for r in C if r['w']==j and r['group'] in keys],k)
table('distribution.tsv',summ)
rng=np.random.default_rng(20261222)
N=10000
def db(a):return 10*np.log10(a)
def pack(x):
    lo,hi=np.percentile(x[1:],[2.5,97.5])
    return (x[0],lo,hi)
def report(s,a):
    print(s,' '.join(f'{x:.5f}' for x in pack(a)))
res=[];curves={}
for s in OTA:
    a=[r for r in T if r['group']==s and r['subset']=='odd' and r['method']=='integer']
    n=len(a)
    ix=rng.integers(n,size=(N,n))
    weights=np.array([np.bincount(v,minlength=n) for v in ix],dtype=float)
    weights=np.vstack([np.ones(n),weights])/n
    for subset in ('odd','full'):
        for m in ('integer','fractional'):
            q=[r for r in T if r['group']==s and r['subset']==subset and r['method']==m]
            assert [r['burst'] for r in q]==[r['burst'] for r in a]
            for k in ['zero','near','all_range','own_dc','static_ratio']:
                curves[s,subset,m,k]=db(weights@vec(q,k))
        assert np.max(abs(curves[s,subset,'integer','all_range']-curves[s,subset,'fractional','all_range']))<1e-9
for subset in ('odd','full'):
    for k in ['zero','near','own_dc','all_range','static_ratio']:
        for x,y in [('OFF',None),('WALK',None),('OFF_r3',None),('WALK','OFF'),('WALK','OFF_r3'),('OFF_r3','OFF')]:
            def calc(m):return curves[x,subset,m,k]-(curves[y,subset,m,k] if y else 0)
            u,v=calc('integer'),calc('fractional')
            r=dict(subset=subset,metric=k,contrast=x if not y else x+'-'+y)
            for m,z in [('int',u),('frac',v),('diff',v-u)]:
                for suffix,t in zip(['','_lo','_hi'],pack(z)):r[m+suffix]=t
            res.append(r)
            if y and k!='static_ratio':
                print(subset,k,x,y,*[round(r[j],4) for j in ['int','frac','diff','diff_lo','diff_hi']])
table('bootstrap.tsv',res)
for s in [*g.CABLE.values(),*OTA,'G04','OTA','OTA_complete','cable']:
    print(s)
    for r in summ:
        if r['group']==s and r['role']=='ALL' and (r['abs'] and r['field'] in ['integer','fractional','raw','within','delta_f'] or not r['abs'] and r['field'] in ['peak_f','delta_f','delta_i']):
            print(r['field'],r['abs'],r['n'],*[round(float(r[k]),6) if r[k]!='' else '-' for k in ['lo','med','p95','hi','rms']])
for s in [*g.CABLE.values(),*OTA]:
    a=[r for r in B if r['group']==s]
    print(s,'origins',sum(r['origin_i']!=r['peak_i'] for r in a),'changes',sum(r['delta_i'] not in ['','0'] for r in a),'signs',collections.Counter(r['delta_i'] for r in a))
print('comm',collections.Counter(int(r['delta_i']) for r in C if r['w']=='0'),stats(C,'delta_f'))
print('integer window diff',sum(abs(float(r['peak_i'])-float(r['peak_f']))>.5 for r in W))

