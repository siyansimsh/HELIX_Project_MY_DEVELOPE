"""Compare steady JPEG-to-JPEG intervals and audit the actual charge/COMM commit order."""
import csv
import json
import statistics
from itertools import pairwise
from pathlib import Path
import numpy as np
import demo
from check import validate
from controller import load, descriptor, checked, atomic_json

D=Path(__file__).resolve().parent

def spans_ns(entries):
    return [(e['start_ns'],e['end_ns']) for e in entries]

def intersection_ms(intervals,begin,end):
    cursor=begin
    total=0
    for a,b in sorted(intervals):
        lo,hi=max(a,cursor),min(b,end)
        if lo<hi:
            total+=hi-lo
            cursor=hi
    return total/1e6

def stats(values):
    return dict(n=len(values),mean=float(np.mean(values)),p95=float(np.percentile(values,95,method='linear')),
                maximum=max(values),over_2s=sum(v>2 for v in values))

def audit(label):
    base=D/label;r=base/'session'
    t=load(r/'TDM_RECEIPT.json'); em=load(r/'P3_EMULATOR_RECEIPT.json'); cfg=load(r/'TDM_CONFIG.json')
    assert t['status']=='COMPLETE' and t['end_reason']=='GRID_LIMIT' and not em['hardware_accessed']
    assert t['jpeg_frames']==t['rd_maps']==t['crc_pass']==30 and not t['partial_bursts']
    verification=validate(r)
    control=load(checked(t['native']))
    assert len(em['tx'])==60 and control['initializations']=='1'
    pubs=load(checked(t['publications']))['events']; assert len(pubs)==60
    comm=[e for e in pubs if e['role']=='COMM']
    timing=[json.loads(l) for l in (r/'HOST_TIMES.jsonl').read_text().splitlines()]
    rows=[z.split('\t',3) for z in (r/'native_sync.tsv').read_text().splitlines()]
    assert all(int(row[2])==0 for row in rows)
    native=[(int(a),int(b),p) for a,b,_,p in rows]
    charges=[b for _,b,p in native if Path(p).name=='RF_RESERVATIONS.tsv']
    schedule=cfg.get('encoder_schedule','v22')
    if t['version']=='2.3':
        with (r/'RF_RESERVATIONS.tsv').open() as f: ledger=list(csv.DictReader(f,delimiter='\t'))
        ready=[e for e in em['events'] if e['event']=='DRAIN_READY']
        assert len(ledger)==len(ready)==60 and len(charges)==61
        for i,(row,ack,tx) in enumerate(zip(ledger,ready,em['tx']),1):
            folder=r/'p3_run'/f'Burst_{i}'
            b=load(folder/'BURST.json');job=descriptor(r/f'JOB_{i}.json')
            assert row['job_sha256']==job['sha256']==b['job']['sha256']
            assert row['run_id']==b['run_id']==control['run_id']
            assert row['config_sha256']==b['config_sha256']==control['config_sha256']
            assert int(row['burst'])==i and row['role']==b['role']
            assert int(row['copies'])==ack['count']==int(b['replay_copies'])
            assert row['wave_sha256']==tx['sha256']
            assert int(row['grids'])==int(b['done32_after'])==int(row['senses'])*16+int(row['comms'])*2
            assert charges[i]<=int(b['start_ns'])<=ack['t_ns']<int(row['deadline_ns'])
            if row['role']=='COMM':
                assert (folder/'CAPTURE.ready.json').samefile(folder/'BURST.json')
                hold=[x for x in timing if x.get('owner_burst')==i and x.get('group_commit') and x['kind']=='python_fsync']
                paths={Path(x['path']) for x in hold}
                assert {folder/'raw/iq.bin',folder/'Grid.index.json',folder/'CAPTURE.ready.json',folder,folder/'raw',r/'decode_proof'}<=paths
                assert any(p.parent==r/'decode_proof' and '.zip.' in p.name for p in paths)
                assert max(x['end_ns'] for x in hold)<pubs[i-1]['published_ns']
    stages=[];seconds=[]
    phases={name:[x for x in timing if x['kind']=='span' and x['phase']==name]
            for name in ('SENSE.native_handoff','COMM.native_handoff','encoder.join','comm.verify_group_commit')}
    for prev,current in pairwise(comm[1:]):
        b=current['number'];n=b//2;start,end=prev['published_ns'],current['published_ns']
        seconds.append((end-start)/1e9)
        def phase(key):
            return intersection_ms(spans_ns(phases[key]),start,end)
        sh=next(x for x in phases['SENSE.native_handoff'] if x['cycle']==n)
        enc_sync=[x for x in timing if x['kind']=='python_fsync' and x.get('owner_cycle')==n and x.get('owner_burst')==b
                  and any(Path(x['path']).is_relative_to(r/key) for key in ('encoder','taken','encode_times'))]
        before=after=0
        for num in (b-1,b):
            burst=load(r/'p3_run'/f'Burst_{num}'/'BURST.json')
            before+=(int(burst['start_ns'])-int(burst['job_verify_end_ns']))/1e6
            after+=(int(burst['waveform_verified_start_ns'])-int(burst['start_ns']))/1e6
        stages.append(dict(cycle=n,seconds=seconds[-1],sense_ms=phase('SENSE.native_handoff'),
                     comm_ms=phase('COMM.native_handoff'),encoder_join_ms=phase('encoder.join'),
                     sync_during_sense_ms=intersection_ms(spans_ns(enc_sync),sh['start_ns'],sh['end_ns']),
                     native_sync_ms=intersection_ms([(a,b) for a,b,p in native],start,end),
                     native_fsyncs=sum(start<=b<end for a,b,p in native),
                     reservations_and_layout_ms=before,after_reserve_to_wave_check_ms=after,
                     comm_group_ms=phase('comm.verify_group_commit')))
    assert len(seconds)==28
    env=load(r/'HOST_START.json');mirror=load(base/'mirror.json')
    assert env['affinity']==list(range(20)) and env['blas']==dict(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS=None,MKL_NUM_THREADS=None)
    assert mirror['bursts']==60 and mirror['bytes_written']==58881624
    return dict(label=label,version=t['version'],schedule=schedule,s=stats(seconds),cycles=stages,
                sum_fsync=len(native),release=cfg['build'],receipt=descriptor(r/'TDM_RECEIPT.json'),
                publications=descriptor(r/'PUBLICATIONS.json'),native_sync=descriptor(r/'native_sync.tsv'),
                system=descriptor(r/'SYSTEM.jsonl'),capture_mirror=descriptor(base/'mirror.json'),
                auth_charges_verified=max(0,len(charges)-1),comm_groups_verified=30 if charges else 0,
                proof_generations=len(verification['validated_decoder_proofs']),lost_images=0,
                load1=env['load'][0],swap_used_kib=env['swap_used_kib'])

def report(labels):
    trials=[audit(k) for k in labels]
    pooled={}
    for version in sorted({t['schedule'] for t in trials}):
        cycles=[c for t in trials if t['schedule']==version for c in t['cycles']]
        pooled[version]=dict(s=stats([c['seconds'] for c in cycles]),
              stage_means_ms={key:statistics.mean(c[key] for c in cycles) for key in cycles[0] if key.endswith('_ms') or key=='native_fsyncs'})
    return dict(clock='CLOCK_MONOTONIC / consecutive COMM publication, JPEG2->3 through JPEG29->30',
            percentile='linear',scope='LOCALHOST_SHIM',trials=trials,pooled=pooled)
if __name__=='__main__':
    labels=['baseline22','overlap1','stagger1','stagger2','overlap2','baseline22_end','sync1','overlap3','sync2']
    atomic_json(D/'PERFORMANCE.json',report(labels))
