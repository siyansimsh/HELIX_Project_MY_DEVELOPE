"""Same publication-to-publication boundary as the December 7 review."""
import hashlib
import json
from pathlib import Path
from statistics import mean,median
import numpy as np
HERE=Path(__file__).resolve().parent
def get(p):return json.loads(p.read_bytes())
def pct(v,p=95):return float(np.percentile(v,p))
def measure(base):
    root=base/'session'
    term=get(root/'TDM_RECEIPT.json')
    assert term['status']=='COMPLETE' and term['crc_pass']==term['jpeg_frames']==term['rd_maps']
    events=get(root/'PUBLICATIONS.json')['events']
    comm=[x for x in events if x['role']=='COMM']
    times=[];fields={};workers=[]
    def add(k,x):fields.setdefault(k,[]).append(x)
    traced={}
    if (root/'native_sync.tsv').exists():
        for line in (root/'native_sync.tsv').read_text().splitlines():
            a,b,rc,path=line.split('\t',3)
            if '/p3_run/Burst_' not in path:continue
            rest=path.split('/p3_run/Burst_')[1]
            key,_,file=rest.partition('/')
            if file.startswith('Grid_') or file.startswith('Grid.index'):
                tag='grid_file_sync_ms'
            elif file.startswith('raw/'):tag='raw_file_sync_ms'
            else:continue
            traced.setdefault((int(key),tag),[]).append((int(b)-int(a))/1e6)
    for prev,cur in zip(comm[1:],comm[2:]):
        times.append((cur['published_ns']-prev['published_ns'])/1e9)
        for pe in events[prev['number']:cur['number']]:
            e=get(root/'events'/f"{pe['number']:04d}.json")
            b=get(Path(e['receipt']['path']))
            role=e['role'].lower();index=int(b['burst'])
            add(role+'_capture_ms',(int(b['capture_end_ns'])-int(b['start_ns']))/1e6)
            add(role+'_product_ms',(e['product_end_ns']-e['product_start_ns'])/1e6)
            add(role+'_publish_ms',(pe['published_ns']-e['product_end_ns'])/1e6)
            add(role+'_raw_sync_ms',float(b['raw_group_sync_ms']))
            for key in ['grid_file_sync_ms','raw_file_sync_ms']:
                if (index,key) in traced:add(role+'_'+key,sum(traced[index,key]))
    # V2's rolling slots only retain two workers' internal timing traces.
    for p in sorted((root/'decoder/jobs').glob('SLOT_*/analysis/split7_2x/PERSISTENT_EVENTS.json')):
        data=get(p)['events'];ts={t['label']:int(t['monotonic_ns']) for t in data}
        workers.append((ts['job.end']-ts['job.begin'])/1e6)
    out=dict(n=len(times),cycle_s_mean=mean(times),cycle_s_p95=pct(times),intervals_s=times,
             mean_ms={k:mean(v) for k,v in fields.items()},last_two_worker_job_ms=workers,
             receipt=term['end_reason'],jpeg=len(comm),rd=term['rd_maps'],wall_s=term['wall_s'])
    worker_log=root/'worker_jobs.jsonl'
    trace=root/'HOST_TIMES.jsonl'
    if worker_log.is_file() or trace.is_file():
        records=[json.loads(line) for line in (worker_log if worker_log.is_file() else trace).read_text().splitlines()]
        samples=[]
        for record in records:
            worker=record.get('trace') if worker_log.is_file() else record.get('worker')
            if not worker or int(record['ordinal'])<2:continue
            stamps={e['label']:int(e['monotonic_ns']) for e in worker['events']}
            samples.append((stamps['job.end']-stamps['job.begin'])/1e6)
        if samples:out['warm_worker_jobs_ms']=samples
    out['evidence']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [
        root/'TDM_RECEIPT.json',root/'PUBLICATIONS.json',root/'p3_run/P3_SESSION_RECEIPT.json',base/'condition.json']}
    if (base/'mirror.json').exists():out['pcap_load']=get(base/'mirror.json')
    return out
if __name__=='__main__':
    stats={}
    for p in sorted((HERE/'bench').iterdir()):
        if (p/'condition.json').exists() and get(p/'condition.json')['exit']==0:
            stats[p.name]=measure(p)
            print(p.name,stats[p.name]['n'],round(stats[p.name]['cycle_s_mean'],3),round(stats[p.name]['cycle_s_p95'],3))
    (HERE/'BENCHMARKS.json').write_text(json.dumps(stats,indent=2)+'\n')
