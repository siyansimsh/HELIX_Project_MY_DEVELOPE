"""Assemble the offline review from completed named runs, never from the filenames alone."""
from pathlib import Path
from base import D,R,v23
from controller import checked,descriptor,load,atomic_json
from audit import stats
from storage import Retention

def release():
    root=D/'soak_release'
    s=load(root/'VERIFIED.json');ret=load(root/'RETENTION_VERIFY.json')
    b=load(D/'native_final/BUILD_RECEIPT.json');binary=checked(b['binary'])
    assert b['continuous_abi']==3 and b['binary']['sha256']=='103d0ded8e2b4ce5d20a07f13f35dc0d6da8174ec9ef8042c3ea1e7d36c23477'
    cfg=load(root/'TDM_CONFIG.json')
    assert checked(cfg['build'])==D/'native_final/BUILD_RECEIPT.json'
    assert s['status']==ret['status']=='PASS' and len(s['faults'])==3
    matrix=load(D/'cases_release/RESULTS.json')
    assert not matrix['errors'] and {r['case'] for r in matrix['results']}=={
        'stop','ctrl_c','expire','decline','extra_sense','extra_comm','fault','disk','crc','bad_seq','lost'}
    for r in matrix['results']:
        record=load(checked(r['terminal']))
        assert checked(load(Path(r['terminal']['path']).parent/'TDM_CONFIG.json')['build'])==D/'native_final/BUILD_RECEIPT.json'
        assert record['rx_enabled_after']=='false' and record['mode']=='OFFLINE_SHIM'
    t=load(checked(s['terminal']))
    native=load(checked(t['native']))
    assert native['initializations']=='1' and native['hardware_accessed']=='false' and not native['cleanup_error']
    assert t['degraded']==3 and t['jpeg_frames']>=10
    history=load(root/'PUBLICATIONS.json')['events']
    public=[load(root/'events'/f"{e['number']:04d}.json") for e in history]
    good=[i for i,e in enumerate(public) if e.get('delivery')=='FRAME_COMPLETE']
    adjacent=[(history[j]['published_ns']-history[i]['published_ns'])/1e9 for i,j in zip(good[1:],good[2:])
              if all(e['role'] in ('COMM','SENSE') and e['state']=='COMPLETE' for e in public[i:j+1])]
    timing=load(root/'CYCLE_TIMING.json');clock=load(root/'TIMING.json')
    assert timing['v23_audit']['cycle_s']==clock['cycle_s']
    fixture=D/'producer_release';fc=load(fixture/'TDM_CONFIG.json');ft=load(fixture/'TDM_RECEIPT.json')
    census=load(fixture/'p3_run/Burst_1/WINDOWS.json')
    assert fc['camera_source']=='LOCAL_HTTP_FILE_PRODUCER' and int(census['missing_iq'])==2
    assert int(census['raw_count'])==14 and int(census['stamp_count'])==16 and ft['jpeg_frames']>=1
    assert load(fixture/'events/0001.json')['delivery']=='RD_SKIPPED'
    disk=D/'cases_release/disk'
    actual=Retention(disk,3,32*1024**2).size()
    assert actual<32*1024**2 and load(disk/'TDM_RECEIPT.json')['end_reason']=='DISK_LIMIT'
    auth=root/'authorizations'
    grant=load(auth/'renew_1.json');ack=load(auth/'accepted_1.json')
    assert int(ack['cumulative_reserved_rf_ticks'])==123776*int(ack['used_grids'])
    assert s['ordinal_tick_sha_matches']==ret['counters']['paired_sha_tick_seq']
    sources=[p for p in D.iterdir() if p.suffix in ('.py','.m','.js','.inc','.patch')]
    sources.extend([v23.SUB/'scripts/p3-session',R/'demo_prep_002b/producer.py'])
    return dict(schema='P3_CONTINUOUS_DEMO_V3_OFFLINE_REVIEW',status='PASS',scope='LOCALHOST_SHIM_ACTUAL_MATLAB',
        hardware_accessed=False,physical_rf_operations=0,base=descriptor(R/'demo_prep_002d/native/p3_continuous_session'),
        native=descriptor(binary),build=descriptor(D/'native_final/BUILD_RECEIPT.json'),shim=b['shim'],
        delivery_sources=[descriptor(p) for p in sorted(sources)],
        soak=dict(verification=descriptor(root/'VERIFIED.json'),active_s=s['active_publication_span_s'],
                  initializations=int(native['initializations']),terminal=descriptor(root/'TDM_RECEIPT.json'),
                  admitted={k:int(v) for k,v in t['usage']['used'].items()},jpeg=t['jpeg_frames'],rd=t['rd_maps'],
                  degraded=t['degraded'],injections=s['faults'],camera_gap_s=s['disconnected_s'],
                  sensing_while_disconnected=s['sense_while_disconnected'],oracle_pairs=s['ordinal_tick_sha_matches']),
        lease=dict(initial=descriptor(auth/'initial.json'),renewal=descriptor(auth/'renew_1.json'),
                   accepted=descriptor(auth/'accepted_1.json'),decline=descriptor(auth/'declined_2.json'),
                   cumulative_authorized_s=grant['cumulative_authorized_seconds'],
                   confirmed_seconds_before_expiry=(grant['previous_deadline_ns']-grant['confirmed_ns'])/1e9,
                   nominal_reserved_rf_seconds_at_native_ack=int(ack['cumulative_reserved_rf_ticks'])/245760000),
        timing=dict(warm_comm=clock['cycle_s'],warm_jpeg=clock['jpeg_interval_s'],connected_successive_jpeg=stats(adjacent),
                    max_interval_s=clock['max_s'],over_2s=clock['over_2s'],cycles=len(timing['cycles']),
                    per_cycle=descriptor(root/'CYCLE_TIMING.json'),intervals=descriptor(root/'TIMING.json')),
        rolling=dict(verification=descriptor(root/'RETENTION_VERIFY.json'),counters=ret['counters'],
                     retired_payloads=ret['retired_payloads'],disk_cap_test_bytes_actual=actual,disk_cap_test_bytes=32*1024**2),
        end_cases=matrix['results'],policy=descriptor(D/'POLICY_TEST.json'),standalone_native=descriptor(D/'native_lease_tests/VERIFIED.json'),
        browser=descriptor(D/'browser_release/VERIFIED.json'),http_producer_14_of_16=descriptor(fixture/'TDM_RECEIPT.json'))
if __name__=='__main__':
    p=D/'REVIEW.json'
    if p.exists():raise FileExistsError(p)
    atomic_json(p,release())
