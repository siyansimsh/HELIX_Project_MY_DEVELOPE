"""Real wall-clock acceptance, actual V3 executable, camera API and MATLAB workers."""
import argparse
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from base import D,R
from producer import send
from helix_isac.storage import atomic_json,descriptor,load

class InterruptedCamera:
    def __init__(self,files):
        self.files=files
        self.gap=None
    def __getitem__(self,i):return self.files[i]
    def __iter__(self):
        for i,file in enumerate(itertools.cycle(self.files)):
            if i==8:
                start=time.monotonic_ns()
                time.sleep(130)
                self.gap=[start,time.monotonic_ns()]
            yield file

def test(root):
    if root.exists():raise FileExistsError(root)
    camera=InterruptedCamera(sorted((R/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg')))
    argv=[sys.executable,'-B',D/'demo.py',root,'--port','0','--seconds','315','--extend','300','--keep','3',
          '--drop-seq','8','--drop-seq','17','--drop-seq','62']
    with root.with_suffix('.log').open('x') as log,subprocess.Popen(argv,stdin=subprocess.PIPE,text=True,
                  stdout=log,stderr=subprocess.STDOUT,env=dict(os.environ,OPENBLAS_NUM_THREADS='1')) as proc:
        producer_result=[]
        def produce():
            try:producer_result.append(send(root,camera,True,.08))
            except Exception as error:producer_result.append(str(error))
        thread=threading.Thread(target=produce,daemon=True);thread.start()
        answered=set()
        until=time.monotonic()+800
        while proc.poll() is None:
            if time.monotonic()>until:raise TimeoutError('V3 soak')
            path=root/'LEASE.json'
            if path.exists():
                lease=load(path)
                n=lease['number']
                if lease['state']=='RENEWAL_DUE' and n not in answered:
                    proc.stdin.write('yes\n' if n==0 else 'no\n');proc.stdin.flush();answered.add(n)
            time.sleep(.08)
        thread.join(5)
    t=load(root/'TDM_RECEIPT.json');em=load(root/'P3_EMULATOR_RECEIPT.json')
    native=load(root/'p3_run/P3_SESSION_RECEIPT.json');injected=load(root/'INJECTIONS.json')['events']
    timeline=load(root/'PUBLICATIONS.json')['events']
    first=load(root/'authorizations/initial.json');renew=load(root/'authorizations/renew_1.json')
    accepted=load(root/'authorizations/accepted_1.json')
    rows=[]
    for hit in injected:
        burst=hit['burst'];folder=root/'p3_run'/f'Burst_{burst}'
        windows=load(folder/'WINDOWS.json')
        event=next(e for e in (load(p) for p in (root/'events').glob('*.json')) if e.get('name')==f"{windows['role']}_{burst:04d}")
        assert event['state']=='DEGRADED' and int(windows['missing_iq'])==1
        assert all('stamp' not in row for row in load(folder/'Grid.index.json')['rows'])
        assert hit['seq'] in [int(s['seq']) for s in windows['stamps']]
        assert windows['pairing']=='AMBIGUOUS_UNTAGGED_IQ'
        assert not (root/'maps'/event['name']).exists() and 'decoder_proof' not in event
        next_ok=next(e for e in timeline if e['number']>event['number'] and e['state']=='COMPLETE')
        rows.append(dict(injection=hit,role=windows['role'],event=event['number'],next_complete=next_ok['number'],
                         windows=descriptor(folder/'WINDOWS.json')))
    assert sorted(i['seq'] for i in injected)==[8,17,62]
    assert t['degraded']==3 and t['end_reason']=='SECONDS_LIMIT' and t['status']=='STOPPED'
    assert native['initializations']=='1' and native['rx_enabled_after']=='false' and em['hardware_accessed'] is False
    assert camera.gap and camera.gap[1]-camera.gap[0]>=120e9
    gap_sense=[e for e in timeline if e['role']=='SENSE' and camera.gap[0]<e['published_ns']<camera.gap[1]]
    assert gap_sense and any(e['role']=='COMM' and e['published_ns']>camera.gap[1] for e in timeline)
    span=(timeline[-1]['published_ns']-timeline[0]['published_ns'])/1e9
    assert span>=600 and renewed_in_time(first,renew,accepted) and t['retired_payloads']>0
    assert all(em['synthetic_window_witness'][str(int(s['seq']))]['tick']==int(s['tick'])
               for x in rows for s in load(Path(x['windows']['path']))['stamps'])
    checked_pairs=0
    for path in (root/'p3_run').glob('Burst_*/Grid.index.json'):
        for row in load(path)['rows']:
            if row['pairing']=='UNASSIGNED':
                assert 'stamp' not in row
                continue
            stamp=row['stamp']
            witness=em['synthetic_window_witness'][str(int(stamp['seq']))]
            assert witness['tick']==int(stamp['tick']) and witness['raw_sha256']==row['raw']['sha256']
            checked_pairs+=1
    assert not em['lost_stamps'] and t['session_bytes_before_terminal']<t['disk_limit_bytes']
    assert len(list((root/'authorizations').glob('accepted_*.json')))==1
    assert (root/'authorizations/declined_2.json').is_file()
    atomic_json(root/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST_SHIM_ACTUAL_MATLAB',
        active_publication_span_s=span,terminal=descriptor(root/'TDM_RECEIPT.json'),disconnected_s=(camera.gap[1]-camera.gap[0])/1e9,
        sense_while_disconnected=len(gap_sense),camera_producer=producer_result,faults=rows,
        ordinal_tick_sha_matches=checked_pairs,
        renewal=descriptor(root/'authorizations/accepted_1.json'),timing=descriptor(root/'TIMING.json')))

def renewed_in_time(first,renew,accepted):
    return (renew['confirmed_ns']<first['deadline_ns'] and int(accepted['deadline_ns'])==first['deadline_ns']+300_000_000_000
            and renew['cumulative_authorized_seconds']==615)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
    test(p.parse_args().root.resolve())
