"""Clock grid checks. Adjacent means same recorded session only. No cross-boot pairing."""
from common import *
from collections import Counter,defaultdict
B0=tsv('bursts.tsv'); W=tsv('windows.tsv'); C=tsv('comm.tsv')
tick={(r['group'],int(r['burst']),int(r['w'])):int(r['tick']) for r in W}
step=1740*30000/245.76e6
details=[];mods=[];miss=[]
def add(s,b,ref,d,kind,w,prev):
    tickdiff=tick[s,b,w]-tick[s,ref,prev]
    n=round(d/step)
    for m in (1,2,4,8):
        y=d/step/m
        e=abs(y-round(y))
        row=dict(series=kind,group=s,previous=ref,current=b,prev_w=prev if kind=='COMM' else 'all',
                  current_w=w if kind=='COMM' else 'all',delta_bins=d,spacing_ticks=m,ratio=y,
                  nearest=round(y),nearest_ticks=m*round(y),error=e,absolute_error_ticks=e*m,
                  above_005=int(e>.05),above_010=int(e>.10),above_fixed_005_tick=int(e*m>.05),
                  nearest_one_tick=n,one_tick_mod_m=n%m,
                  rx_tick_diff=tickdiff,rx_mod32=tickdiff%32,plus_mod32=(tickdiff+n)%32,minus_mod32=(tickdiff-n)%32)
        details.append(row)
        if e>.05:miss.append(row)
for r in B0:
    if r['delta_f']:
        s=r['group'];b=int(r['burst']);a=int(r['prev_burst'])
        assert b==a+1
        add(s,b,a,float(r['delta_f']),'cable' if s.startswith('G') else 'OTA',0,0)
for r in C:
    if r['w']=='0':
        assert int(r['ref_w'])==15
        add(r['group'],int(r['burst']),int(r['ref_burst']),float(r['delta_f']),'COMM',0,15)
assert len(details)==4*(419+32)
write('pairs.tsv',details);write('exceptions.tsv',miss)
sums=[]
for m in [1,2,4,8]:
    for label in ['cable','OTA','COMM','adjacent','G04_short','G04_long','OFF','WALK','OFF_r3']:
        a=[r for r in details if r['spacing_ticks']==m and (label==r['series'] or
          (r['series']!='COMM' and label in ('adjacent',r['group'])))]
        d=np.array([r['error'] for r in a])
        med,p95,hi=np.percentile(d,[50,95,100])
        hist=np.histogram(d,np.linspace(0,.5,11))[0]
        summary=dict(spacing=m,series=label,n=len(a),median=med,p95=p95,maximum=hi,
            above_005=sum(d>.05),above_010=sum(d>.10),above_fixed_005_tick=sum(d*m>.05),
            indivisible=sum(r['one_tick_mod_m']!=0 for r in a),**{'h%d'%j:h for j,h in enumerate(hist)})
        if m==1:
            for q in [2,4,8,16,32]:
                mods.append(dict(series=label,n=len(a),modulus=q,
                      match_plus=sum((r['rx_tick_diff']+r['nearest_one_tick'])%q==0 for r in a),
                      match_minus=sum((r['rx_tick_diff']-r['nearest_one_tick'])%q==0 for r in a)))
        sums.append(summary)
        if label in ['cable','OTA','COMM','adjacent']:print(m,label,len(d),*[round(x,6) for x in [med,p95,hi]],summary['above_005'],summary['above_010'],summary['indivisible'])
write('clock_summary.tsv',sums);write('rx_modulo.tsv',mods)
for label in ['OFF','WALK','OFF_r3']:
    print(label,[(r['current'],round(r['error'],4)) for r in miss if r['group']==label and r['spacing_ticks']==1 and r['error']>.1])
# For provenance, inventory field names for receipt and grid records in the PINNED set.
def keys(d,prefix=''):
    if isinstance(d,dict):
        for k,v in d.items():yield from keys(v,prefix+'.'+k)
    elif isinstance(d,list):
        for x in d:yield from keys(x,prefix+'[]')
    else:yield prefix[1:]
fields=defaultdict(Counter);counts=Counter()
for f in pins:
    if f.suffix!='.json' or f.is_relative_to(A):continue
    name='Grid_N.json' if f.name.startswith('Grid_') else ('JOB_N.json' if f.name.startswith('JOB_') else ('events' if f.parent.name=='events' else f.name))
    counts[name]+=1
    fields[name].update(set(keys(json.loads(archive(f)))))
write('receipt_keys.tsv',[dict(file_type=n,files=counts[n],field=k,observed=v) for n in sorted(fields) for k,v in sorted(fields[n].items())])
print(counts.most_common(12))
print([(n,k) for n in fields for k in fields[n] if 'tick' in k.lower() or 'tx_start' in k.lower()][:32])
seal('clock_inputs.sha256')

