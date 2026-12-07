"""Per-cycle monotonic spans, with the same warm COMM boundary as the V2.3 lab audit."""
import argparse
from collections import defaultdict
from pathlib import Path

from base import D
from audit import stats,read,lines,summarize
from helix_isac.storage import atomic_json,descriptor


def report(root):
    rows=lines(root/'HOST_TIMES.jsonl')
    spans=defaultdict(list)
    cycles={}
    for row in rows:
        if row.get('kind')!='span' or row.get('cycle',0)<=0:continue
        i=row['cycle']
        if row['phase']=='cycle':
            cycles[i]=dict(cycle=i,start_ns=row['start_ns'],end_ns=row['end_ns'],
                           elapsed_s=(row['end_ns']-row['start_ns'])/1e9)
        else:
            spans[i].append(dict(phase=row['phase'],burst=row['burst'],elapsed_ms=(row['end_ns']-row['start_ns'])/1e6))
    for i,cycle in cycles.items():cycle['phases']=spans[i]
    timing=read(root/'TIMING.json')
    result=dict(terminal=descriptor(root/'TDM_RECEIPT.json'),cycles=list(cycles.values()),
                all_cycle_s=stats(c['elapsed_s'] for c in cycles.values()),warm_comm=timing['cycle_s'],
                warm_jpeg=timing['jpeg_interval_s'],warm_max_s=timing['max_s'],over_2s=timing['over_2s'])
    comm=[e for e in read(root/'PUBLICATIONS.json')['events'] if e['role']=='COMM']
    if len(comm)>=3:
        samples=[r for r in lines(root/'SYSTEM.jsonl') if comm[1]['published_ns']<=r['monotonic_ns']<=comm[-1]['published_ns']]
        if len(samples)>=2:
            legacy=summarize(root)
            assert legacy['intervals_s']==timing['intervals_s']
            result['v23_audit']={k:legacy[k] for k in ('cycle_s','stages_ms','system','native_sync','python_sync')}
    atomic_json(root/'CYCLE_TIMING.json',result)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('root',type=Path)
    report(ap.parse_args().root.resolve())
