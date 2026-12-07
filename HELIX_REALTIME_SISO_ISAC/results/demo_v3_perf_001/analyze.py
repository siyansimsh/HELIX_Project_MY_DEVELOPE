"""Compare warm JPEG publication boundaries and nested stages on one monotonic clock."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'demo_prep_002c'))
from audit import stats, union, system, read, lines, pin


def run(root):
    base=root/'session'
    public=read(base/'PUBLICATIONS.json')['events']
    comm=[e for e in public if e['role']=='COMM']
    assert len(comm)==30
    bounds=[e['published_ns'] for e in comm[1:]]
    a,b=bounds[0],bounds[-1]
    n=len(bounds)-1
    events=[read(base/'events'/f"{e['number']:04d}.json") for e in public]
    assert all(e.get('crc') and e['delivery']=='FRAME_COMPLETE' for e in events if e['role']=='COMM')
    phases=defaultdict(list)
    cpu=system([s for s in lines(base/'SYSTEM.jsonl') if a<=s['monotonic_ns']<=b])
    timed=lines(base/'HOST_TIMES.jsonl')
    def add(name,start,end):
        if start<b and end>a:phases[name].append((max(start,a),min(end,b)))
    for e in timed:
        if e['kind']=='span':add(e['phase'],e['start_ns'],e['end_ns'])
        elif e['kind']=='python_fsync':add('python.sync',e['start_ns'],e['end_ns'])
    for e in (base/'native_sync.tsv').read_text().splitlines():
        start,end,_,path=e.split('\t',3)
        add('native.sync',int(start),int(end))
        if path.endswith('/WINDOWS.json'):add('census.file_sync',int(start),int(end))
        if path.endswith('/RF_RESERVATIONS.tsv'):add('reservation.file_sync',int(start),int(end))
    for label,start,end in read(root/'probes.json'):add(label,start,end)
    lookup={e['number']:e for e in public}
    metrics=defaultdict(list)
    for e in events:
        end=lookup[e['number']]['published_ns']
        if e['role'] not in ('SENSE','COMM'):continue
        rec=read(Path(e['receipt']['path']))
        start=int(rec['job_verify_end_ns'])
        add('reservations.and_layout',start,int(rec['start_ns']))
        if e['role']=='SENSE':
            spans=[r for r in timed if r['kind']=='span' and r['phase']=='SENSE.native_handoff' and r['burst']==int(rec['burst'])]
            if len(spans)!=1:raise ValueError('SENSE handoff identity')
            add('sense.submit_to_rd_event',spans[0]['start_ns'],end)
        if a<end<=b:
            metrics['stamp_verify_ms'].append(float(rec['stamps_and_raw_verify_ms']))
            metrics['drain_receive_ms'].append(float(rec['drain_receive_save_terminal_ms']))
    periods=[(r-l)/1e9 for l,r in zip(bounds,bounds[1:])]
    stage={key:{'ms_per_cycle':union(value)/1e6/n,'sum_ms_per_cycle':sum(r-l for l,r in value)/1e6/n,
                'calls_per_cycle':len(value)/n} for key,value in phases.items()}
    # Aggregates use the time union of both roles within the same JPEG interval.
    cycles=[]
    for i,(l,r) in enumerate(zip(bounds,bounds[1:]),3):
        selected={k:union([(max(l,s), min(r,t)) for s,t in spans if s<r and l<t])/1e6 for k,spans in phases.items()}
        cycles.append(dict(jpeg=i,elapsed_s=(r-l)/1e9,stage_ms=selected))
    return dict(root=str(base),verified=read(root/'VERIFIED.json'),mode=read(base/'TDM_CONFIG.json')['mode'],
                scopes=read(root/'condition.json'),terminal=pin(base/'TDM_RECEIPT.json'),
                warm=dict(**stats(periods),max=max(periods),over2=sum(t>2 for t in periods)),system=cpu,
                stages=stage,cycles=cycles,burst_stats={k:stats(v) for k,v in metrics.items()})

if __name__=='__main__':
    data={label:run(D/label) for label in sys.argv[1:]}
    (D/'METRICS.json').write_text(json.dumps(data,indent=2)+'\n')
    for key,r in data.items():print(key,r['warm'],r['system'])
