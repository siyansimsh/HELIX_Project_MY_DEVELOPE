"""Read the sealed V2.1 traces; separate synchronous wall spans, fsync sums and worker clocks."""
import argparse
import json
from pathlib import Path
import re
from collections import defaultdict
from controller import checked,load

def profile(root):
    receipt=load(root/'TDM_RECEIPT.json')
    files={k:checked(v,root=root) for k,v in receipt['performance'].items()}
    host=[json.loads(line) for line in files['HOST_TIMES.jsonl'].read_text().splitlines()]
    sys=[json.loads(line) for line in files['SYSTEM.jsonl'].read_text().splitlines()]
    cycles=[e for e in host if e['kind']=='span' and e['phase']=='cycle']
    rows=defaultdict(lambda:dict(spans_ms={},native_fsync_ms=0,native_fsync_count=0,
                                  python_fsync_ms=0,python_fsync_count=0,ack_fsync_ms=0))
    for e in host:
        cycle=e['cycle']
        if cycle==0 and 'start_ns' in e:
            cycle=next((c['cycle'] for c in cycles if c['start_ns']<=e['start_ns']<=c['end_ns']),0)
        row=rows[(cycle,e['burst'])]
        if e['kind']=='worker_clock':
            t={x['label']:int(x['monotonic_ns']) for x in e['worker']['events']}
            row['worker_job_ms']=(t['job.end']-t['job.begin'])/1e6
        if 'end_ns' not in e:continue
        elapsed=(e['end_ns']-e['start_ns'])/1e6
        if e['kind']=='span':
            spans=row['spans_ms'];spans[e['phase']]=spans.get(e['phase'],0)+elapsed
        elif e['kind']=='python_fsync':
            row['python_fsync_count']+=1;row['python_fsync_ms']+=elapsed
            if Path(e['path']).name.lstrip('.').startswith('ACK'):row['ack_fsync_ms']+=elapsed
    jobs={int(load(p)['burst']):load(p) for p in (root/'p3_run').glob('Burst_*/BURST.json')}
    native_to_cycle={e['burst']:e['cycle'] for e in host if e.get('phase') in ('SENSE.native_handoff','COMM.native_handoff') and e['kind']=='span'}
    for b,record in jobs.items():
        row=rows[(native_to_cycle.get(b,0),b)];row['role']=record['role']
        row['done32_after']=int(record['done32_after']);row['sealed_raw']=int(record['drain_received'])
        row['native_stages_ms']={key:float(record[key]) for key in ('arm_commands_ms','upload_ms','drain_receive_save_terminal_ms',
                'raw_group_sync_ms','stamps_and_raw_verify_ms','stamp_pop_command_ms') if key in record}
        for key in ('waveform_verified','job_verify','index_persist'):
            row['native_stages_ms'][key]=(int(record[key+'_end_ns'])-int(record[key+'_start_ns']))/1e6
    for line in files['native_sync.tsv'].read_text().splitlines():
        begin,end,rc,path=line.split('\t',3)
        match=re.search(r'/p3_run/Burst_(\d+)(?:/|$)',path)
        b=int(match[1]) if match else 0
        cycle=native_to_cycle.get(b,0) if b else next((c['cycle'] for c in cycles if c['start_ns']<=int(begin)<=c['end_ns']),0)
        row=rows[(cycle,b)];row['native_fsync_count']+=1;row['native_fsync_ms']+=(int(end)-int(begin))/1e6
    for c in cycles:
        samples=[s for s in sys if c['start_ns']<=s['monotonic_ns']<=c['end_ns']]
        rows[(c['cycle'],0)]['system_samples']=len(samples)
    return dict(clock='CLOCK_MONOTONIC; nested spans and fsync sums overlap; worker durations use worker clock',
                source=receipt['performance'],rows=[dict(cycle=c,burst=b,**r) for (c,b),r in sorted(rows.items())])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('session',type=Path);p.add_argument('new_output',type=Path)
    a=p.parse_args()
    with a.new_output.open('x') as f:json.dump(profile(a.session.resolve()),f,indent=2)
