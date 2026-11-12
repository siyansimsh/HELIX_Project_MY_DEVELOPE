"""Saved finite runtime timing; clocks and measurement coverage remain explicit."""
import cProfile
from pathlib import Path
import pstats
import statistics
import time
from ..capture.runtime import validate_grid
from ..communication.trace import verify_runtime_display
from ..storage import checked,descriptor,load


def summary(values):
    if not values:return dict(count=0,min_ms=None,median_ms=None,max_ms=None,total_ms=0)
    return dict(count=len(values),min_ms=min(values),median_ms=statistics.median(values),max_ms=max(values),total_ms=sum(values))


def matlab_durations(events):
    """Only subtract matched marks within one MATLAB job's nanoTime domain."""
    labels={};last=None
    for event in events:
        value=int(event['monotonic_ns']);label=event['label']
        if last is not None and value<last:raise ValueError('MATLAB event clock regressed')
        if label in labels:raise ValueError('ambiguous duplicate MATLAB event label')
        labels[label]=value;last=value
    result={}
    for name in ['dmrs','job','unpack','ce_eq_ptrs','demap','ldpc_highlevel','ldpc_crosscheck','metrics','save','summary']:
        start,end=name+'.begin',name+'.end'
        if (start in labels)!=(end in labels):raise ValueError('incomplete MATLAB stage '+name)
        result[name+'_ms']=(labels[end]-labels[start])/1e6 if start in labels else None
    return result


def event_pairs(events,start,end):
    begun={};finished={}
    for e in events:
        if e['event'] not in (start,end):continue
        target=begun if e['event']==start else finished;ordinal=e['ordinal']
        if ordinal in target:raise ValueError('duplicate controller job event')
        target[ordinal]=e['host_monotonic_ns']
    if set(begun)!=set(finished):raise ValueError('incomplete controller job timing denominator')
    if any(finished[i]<begun[i] for i in begun):raise ValueError('controller event clock regressed')
    return [dict(ordinal=i,milliseconds=(finished[i]-begun[i])/1e6) for i in sorted(begun)]


def profile_runtime(runtime_path):
    path=Path(runtime_path).resolve(strict=True);root=path.parent
    trace=verify_runtime_display(path,root/'chrome/BROWSER_RECEIPT.json')
    encoder=load(root/'encoder/ENCODE_RECEIPT.json');decoder=load(root/'decoder/DECODE_RECEIPT.json')
    rolling=load(checked(decoder['rolling_evidence'])) if decoder.get('rolling_evidence') else None
    pins=[descriptor(root/x) for x in ['RUNTIME_RECEIPT.json','CONFIG.json','RUNTIME_SESSION.json','CAPTURE_INPUT.json',
        'encoder/ENCODE_RECEIPT.json','encoder/CONTROLLER_EVENTS.json','decoder/DECODE_RECEIPT.json']]
    rows=[];dec_events=[]
    for ordinal,job in enumerate(decoder['completed_jobs']):
        if job['ordinal']!=ordinal:raise ValueError('decoder job order mismatch')
        if rolling:
            witness=load(checked(rolling['observations'][ordinal]));done_pin=witness['originals']['done']['copy'];events=checked(witness['originals']['events']['copy'])
            pins.append(rolling['observations'][ordinal]);dec_events.extend(witness['controller_events'])
        else:
            done_pin=descriptor(root/f'decoder/ipc/DONE_{ordinal:03d}.json');events=checked(load(checked(done_pin))['events'])
        pins.extend([done_pin,descriptor(events)])
        rows.append(dict(ordinal=ordinal,source_capture_id=job['source_capture_id'],**matlab_durations(load(events)['events'])))
    enc_events=load(root/'encoder/CONTROLLER_EVENTS.json')['events']
    if not rolling:
        dec_events=load(root/'decoder/CONTROLLER_EVENTS.json')['events'];pins.append(descriptor(root/'decoder/CONTROLLER_EVENTS.json'))
    else:pins.append(decoder['rolling_evidence'])
    pairs=dict(encoder=event_pairs(enc_events,'CAMERA_JOB_PUBLISHED','CAMERA_JOB_VALIDATED_AND_ACKED'),
        decoder=event_pairs(dec_events,'JOB_PUBLISHED','JOB_VALIDATED_AND_ACKED'))
    if len(pairs['encoder'])!=len(encoder['jobs']) or len(pairs['decoder'])!=len(rows):raise ValueError('profile timing denominator mismatch')
    # These are new offline hot-cache measurements, never retroactive production spans.
    samples=[];last=len(rows)-1
    for _ in range(5):
        start=time.monotonic_ns();validate_grid(root/'RUNTIME_SESSION.json',last);samples.append((time.monotonic_ns()-start)/1e6)
    profiler=cProfile.Profile();profiler.runcall(validate_grid,root/'RUNTIME_SESSION.json',last)
    top=[]
    for (file,line,name),(cc,nc,own,total,_) in sorted(pstats.Stats(profiler).stats.items(),key=lambda x:x[1][3],reverse=True)[:18]:
        top.append(dict(file=file,line=line,name=name,primitive_calls=cc,calls=nc,self_ms=own*1000,inclusive_ms=total*1000))
    stages=root/'HOST_STAGE_TIMING.json';observed=load(stages) if stages.exists() else None
    if observed:pins.append(descriptor(stages))
    return dict(schema='HELIX_RUNTIME_PROFILE_V1',status='PASS',scope='saved finite Host synthetic workload; not RF throughput or end-to-end latency',
        denominators=dict(encoded_frames=len(encoder['jobs']),decoded_grids=len(rows),decoded_frames=trace['decoded_frames'],
            browser_onloads=trace['displayed_frame_count'],native_initializations=1),
        clock_rules=['Python controller events are paired by exact ordinal on one Host monotonic clock',
            'MATLAB marks are subtracted only within each job; no Python/MATLAB/native/browser/RF epoch subtraction',
            'Inclusive controller stages can overlap; totals must not be added to infer pipeline latency'],
        canonical_encode_ms=[dict(ordinal=x['ordinal'],milliseconds=x['canonical_encode_ms']) for x in encoder['jobs']],
        python_controller_pairs=pairs,matlab_jobs=rows,
        matlab_summary={name:summary([r[name] for r in rows if r[name] is not None]) for name in rows[0] if name.endswith('_ms')},
        production_controller_timing=observed,
        production_dmrs_coverage=dict(measured_jobs=sum(r['dmrs_ms'] is not None for r in rows),total_jobs=len(rows),
            missing_meaning='METHOD_NOT_COVERED; historical job.begin occurs after DMRS export'),
        offline_validation=dict(scope='new five warm-cache full-source validate_grid calls against saved last grid; not old production cost',
            ordinal=last,samples_ms=samples,summary=summary(samples),profile_top=top),
        sources=pins,analyzer=descriptor(Path(__file__)),hardware_accessed=False,rf_operations=0)
