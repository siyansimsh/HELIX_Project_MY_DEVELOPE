"""Measure all versions on the adjacent JPEG intervals beginning at publication two."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import mean
import numpy as np

D=Path(__file__).resolve().parent
R=D.parent
def read(p):return json.loads(p.read_bytes())
def lines(p):return [json.loads(line) for line in p.read_text().splitlines()]
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def stats(values):
    a=list(values)
    return dict(n=len(a),mean=mean(a),p95=float(np.percentile(a,95))) if a else None

def union(intervals):
    merged=[]
    for a,b in sorted(intervals):
        if not merged or a>merged[-1][1]:merged.append([a,b])
        else:merged[-1][1]=max(merged[-1][1],b)
    return sum(b-a for a,b in merged)

def system(rows):
    a,b=rows[0],rows[-1]
    key='monotonic_ns' if 'monotonic_ns' in a else 't_ns'
    seconds=(b[key]-a[key])/1e9
    cpu='cpu_jiffies' if 'cpu_jiffies' in a else 'cpu'
    dt=[y-x for x,y in zip(a[cpu],b[cpu])]
    total=sum(dt[:8])
    dev='nvme0n1'
    delta=[y-x for x,y in zip(a['diskstats'][dev],b['diskstats'][dev])]
    result=dict(samples=len(rows),duration_s=seconds,load1_mean=mean(float(row.get('loadavg',row.get('load'))[0]) for row in rows),
                busy_pct=100*(total-dt[3]-dt[4])/total,iowait_pct=100*dt[4]/total,
                write_MBps=delta[6]*512/seconds/1e6,write_await_ms=delta[7]/max(delta[4],1),
                flush_ms=delta[16]/max(delta[15],1) if len(delta)>16 else None)
    if 'vmstat' in a:
        result.update(affinity=a['affinity'],blas=a['blas'],swap_start_kib=a['swap_used_kib'],swap_end_kib=b['swap_used_kib'],
                      min_mem_available_kib=min(x['mem_available_kib'] for x in rows),
                      vm_delta={k:b['vmstat'][k]-v for k,v in a['vmstat'].items()})
    return result

def summarize(root):
    term=read(root/'TDM_RECEIPT.json')
    pub=read(root/'PUBLICATIONS.json')['events']
    comm=[e for e in pub if e['role']=='COMM']
    times=[(b['published_ns']-a['published_ns'])/1e9 for a,b in zip(comm[1:],comm[2:])]
    left,right=comm[1]['published_ns'],comm[-1]['published_ns']
    n=len(times);fields=defaultdict(list)
    for e in pub:
        if not left<e['published_ns']<=right or e['role'] not in ('SENSE','COMM'):continue
        record=read(root/'events'/f"{e['number']:04d}.json");receipt=read(Path(record['receipt']['path']))
        role=e['role'].lower()+'_'
        fields[role+'capture_ms'].append((int(receipt['capture_end_ns'])-int(receipt['start_ns']))/1e6)
        fields[role+'raw_sync_ms'].append(float(receipt['raw_group_sync_ms']))
        fields[role+'product_ms'].append((record['product_end_ns']-record['product_start_ns'])/1e6)
        fields[role+'publication_ms'].append((e['published_ns']-record['product_end_ns'])/1e6)
    out=dict(source=str(root),receipt=pin(root/'TDM_RECEIPT.json'),end=term['end_reason'],total_jpeg=term['jpeg_frames'],
             total_maps=term['rd_maps'],cycle_s=stats(times),intervals_s=times,stages_ms={k:mean(v) for k,v in fields.items()})
    if (root/'SYSTEM.jsonl').is_file():
        rows=lines(root/'SYSTEM.jsonl');out['system']=system([r for r in rows if left<=r['monotonic_ns']<=right])
        host=lines(root/'HOST_TIMES.jsonl')
        groups=defaultdict(list)
        for row in host:
            if row['kind']=='span' and row['cycle']>=3:
                groups[row['phase']].append((row['end_ns']-row['start_ns'])/1e6)
        out['spans_ms']={k:stats(v) for k,v in groups.items()}
        def sync(numbers):
            w=[(max(a,left),min(b,right)) for a,b in numbers if a<right and b>left]
            return dict(calls=len(w),calls_per_cycle=len(w)/n,sum_ms_per_cycle=sum(b-a for a,b in w)/1e6/n,
                        union_ms_per_cycle=union(w)/1e6/n,call_ms=stats((b-a)/1e6 for a,b in w))
        out['python_sync']=sync((r['start_ns'],r['end_ns']) for r in host if r['kind']=='python_fsync')
        out['native_sync']=sync((int(c[0]),int(c[1])) for l in (root/'native_sync.tsv').read_text().splitlines()
                                if (c:=l.split('\t',3)))
        out['worker_ms']=stats((int(s['job.end'])-int(s['job.begin']))/1e6 for r in host
                if r['kind']=='worker_clock' and r['ordinal']>=2
                if (s:={v['label']:v['monotonic_ns'] for v in r['worker']['events']}))
    observed=root.parent/'conditions.jsonl'
    if observed.is_file():
        out['bench_conditions']=system([r for r in lines(observed) if left<=r['t_ns']<=right])
    return out

def waits(root):
    result={}
    scopes=defaultdict(list)
    for role,items in read(root/'IPC_WAITS.json').items():
        regular=[r for r in items if 'DONE' in Path(r['path']).name]
        scopes[role+'_Python_DONE']=[(r['end']-r['begin'])/1e6 for r in regular[2:]]
        assert len(regular)==30 and all(r['inotify'] for r in regular)
    for role in ('encoder','decoder'):
        groups=defaultdict(list)
        for line in (root/role/'MATLAB_WAITS.tsv').read_text().splitlines():
            tag,path,a,b=line.split('\t')
            label=Path(path).stem.split('_')[0] if tag=='file' else tag
            groups[label].append((int(b)-int(a))/1e6)
        for label,values in groups.items():scopes[role+'_MATLAB_'+label]=values[2:30]
    scopes['encoder_compute']=[read(p)['canonical_encode_ms'] for p in sorted((root/'encoder/ipc').glob('DONE_*.json'))[2:]]
    return {k:stats(v) for k,v in scopes.items()}

ROOTS=dict(dec04=R/'demo_prep_002/mixed30_final/session',v2_idle=R/'demo_prep_002b/bench/idle/session',
           v2_phys=R/'tdm2_30_20261207_180847',v21_loaded=R/'demo_prep_002b/bench/candidate/session',
           v21_phys=R/'tdm21_20261207_202542',v21_normal=D/'baseline/session',pilot=D/'candidate/session',
           grouped=D/'release/session',v22_normal=D/'qualified/session')
if __name__=='__main__':
    for key in ('affinity4','affinity4_busy','natural_repeat'):
        if (D/key/'condition.json').is_file():ROOTS[key]=D/key/'session'
    trials={k:summarize(p) for k,p in ROOTS.items()}
    print([(k,round(v['cycle_s']['mean'],3)) for k,v in trials.items()])
    result=dict(trials=trials,waits=waits(D/'qualified/session'))
    (D/'TIMING.json').write_text(json.dumps(result,indent=2)+'\n')
