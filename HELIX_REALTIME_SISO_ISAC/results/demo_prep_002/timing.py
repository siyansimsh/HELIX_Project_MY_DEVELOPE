"""Price each captured burst between the same two guard reads on shim and saved RF."""
from pathlib import Path
from statistics import mean,median
import numpy as np
from demo import HERE, SUB, atomic_json, checked, descriptor, load


def brackets(rc):
    spans=[]
    begin=end=None
    for row in rc['p3_status_samples_unflushed']:
        if row['phase']=='BEFORE_BURST':
            if begin is not None:
                assert end is not None
                spans.append((end-begin)/1e6)
            begin=int(row['host_monotonic_ns']);end=None
        if row['phase']=='P3P_BURST_COMPLETE':
            assert begin is not None
            end=int(row['host_monotonic_ns'])
    if begin is not None:
        assert end is not None
        spans.append((end-begin)/1e6)
    return spans


def calc():
    physical={}
    for name,folder,stage in [('03_16','p3_lab_20261203_P3PDU_002','S4'),
                              ('03_64','p3_lab_20261203_P3PDU_002','S5'),
                              ('04_16','p3_lab_20261203_P3PDU_boot4','S4')]:
        p=SUB/'results'/folder/stage/'p3_run/P3_SESSION_RECEIPT.json'
        r=load(p);s=r['stats']
        assert r['status']=='COMPLETE' and int(r['replay_copies'])==int(r['drain_received'])
        span,=brackets(r)
        physical[name]=dict(bracket_ms=span,source=descriptor(p),session_s=float(r['session_seconds']),
                            **{k:float(s[k]) for k in ('preflight_ms','arm_commands_ms','upload_ms',
                                                'drain_receive_save_terminal_ms','stamps_and_raw_verify_ms')})
    # No BOOT03/04 N=2 physical receipt. Back-extrapolate from the N=16 and N=64 BOOT03 guard spans.
    slope=(physical['03_64']['bracket_ms']-physical['03_16']['bracket_ms'])/48
    for boot in ('03','04'):
        physical[boot+'_2_model_ms']=physical[boot+'_16']['bracket_ms']-14*slope
    cases=[]
    for n,k,name in [(16,1,'mixed30_final'),(16,2,'ratio2_final'),(64,1,'aperture64_final')]:
        root=HERE/name/'session'
        receipt=load(root/'TDM_RECEIPT.json')
        rc=load(checked(receipt['native']));span=brackets(rc)
        a=load(checked(receipt['publications']))['events']
        camera=[e for e in a if e['role']=='COMM']
        events=[load(root/'events'/f'{e["number"]:04d}.json') for e in a]
        assert len(events)==len(span)==len(camera)*(k+1) and all(e['state']=='COMPLETE' for e in a)
        warm=[];estimates={boot:[] for boot in (('03','04') if n==16 else ('03',))}
        parts={key:[] for key in ('encode_wall','matlab_encode','camera_product','rd_product','sense_capture','comm_capture',
                                   'sense_drain','sense_raw_sync','sense_stamps','stamp_pop_within_stamps')}
        enc=load(root/'encoder/ENCODE_RECEIPT.json')
        for prev,cur in zip(camera[1:],camera[2:]):
            # From previous complete JPEG actually published through the next complete JPEG actually published.
            period=(cur['published_ns']-prev['published_ns'])/1e6
            warm.append(period)
            idx=cur['number']//(k+1)-1
            et=load(root/'encode_times'/f'{idx:04d}.json')
            parts['encode_wall'].append((et['end_ns']-et['start_ns'])/1e6)
            parts['matlab_encode'].append(enc['jobs'][idx]['canonical_encode_ms'])
            rows=events[prev['number']:cur['number']]
            assert [r['role'] for r in rows]==['SENSE']*k+['COMM']
            for e in rows:
                b=load(checked(e['receipt']))
                sense=e['role']=='SENSE'
                parts['sense_capture' if sense else 'comm_capture'].append((int(b['capture_end_ns'])-int(b['start_ns']))/1e6)
                parts['rd_product' if sense else 'camera_product'].append((e['product_end_ns']-e['product_start_ns'])/1e6)
                if sense:
                    for key,src in [('sense_drain','drain_receive_save_terminal_ms'),('sense_raw_sync','raw_group_sync_ms'),
                                    ('sense_stamps','stamps_and_raw_verify_ms'),('stamp_pop_within_stamps','stamp_pop_command_ms')]:
                        parts[key].append(float(b[src]))
            shim_core=sum(span[prev['number']:cur['number']])
            for boot,pred in estimates.items():
                pred.append(period-shim_core+k*physical[f'{boot}_{n}']['bracket_ms']+physical[boot+'_2_model_ms'])
        def rates(ms):
            cycle=mean(ms)/1000
            return dict(cycle_s=cycle,fps=1/cycle,rd_hz=k/cycle)
        cases.append(dict(name=name,n=n,sensing_per_jpeg=k,frames=len(camera),rd_maps=len(camera)*k,
             warm_intervals=len(warm),warm=rates(warm),p50_ms=median(warm),p95_ms=float(np.percentile(warm,95)),
             first_jpeg_s=(camera[0]['published_ns']-receipt['started_ns'])/1e9,
             entire_wall_s=receipt['wall_s'],entire_fps=len(camera)/receipt['wall_s'],entire_rd_hz=len(camera)*k/receipt['wall_s'],
             warm_stage_medians_ms={key:median(values) for key,values in parts.items()},
             physical_estimate={boot:rates(pred) for boot,pred in estimates.items()},flow=descriptor(root/'TDM_RECEIPT.json')))
    return dict(boundary='CLOCK_MONOTONIC after atomic LATEST publication, camera 2 to last; RF interval BEFORE_BURST to last P3P_BURST_COMPLETE',
                estimate='replace disjoint shim guard spans in each serial full publication period with archived guard spans; N=2 inferred; other Host time retained',
                physical=physical,cases=cases)


if __name__=='__main__':
    data=calc()
    atomic_json(HERE/'TIMING.json',data)
    for c in data['cases']:
        print(c['name'],c['warm'],c['physical_estimate'])
