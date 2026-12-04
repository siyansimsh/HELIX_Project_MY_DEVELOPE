"""Cross-check the final offline qualification and publish its small review manifest."""
from collections import Counter
from pathlib import Path
import subprocess
from demo import HERE, SUB, V1, BUILD, atomic_json, checked, descriptor, load
from timing import calc


def verify():
    pins={}
    tests={}
    for n in ('mixed30_final','ratio2_final','aperture64_final','partial_final','bounds_final','operator_final','archive_final'):
        p=HERE/n/'VERIFIED.json'
        d=load(p)
        assert d['status']=='PASS'
        pins[n]=descriptor(p)
        tests[n]=d
    t=calc()
    assert t==load(HERE/'TIMING.json')
    r=load(BUILD/'BUILD_RECEIPT.json')
    binary=checked(r['binary'])
    assert r['status']=='PASS' and r['tdm_abi']==2
    for d in r['linked_objects']:
        checked(d)
    for k in ('shim','main','tdm_source','tdm_files','burst_source','drain_source','burst_guard','boot_registry'):
        checked(r[k])
    captures={}
    for n in ('mixed30_final','ratio2_final','aperture64_final','partial_final'):
        q=tests[n];tdm=load(checked(q['tdm']));native=load(checked(q['native']));em=load(checked(q['emulator']))
        cfg=load(checked(tdm['config']));assert cfg['build']==descriptor(BUILD/'BUILD_RECEIPT.json')
        assert native['mode']=='OFFLINE_SHIM' and not em['hardware_accessed'] and em['error'] is None
        assert native['status']=='COMPLETE' and native['initializations']=='1'
        assert em['commands']['initPlatform']==1 and int(native['trigger_tx_calls'])==len(em['tx'])
        assert native['cleanup_error']==native['first_error']=='' and native['rx_enabled_after']=='false'
        u={k:int(v) for k,v in native['usage']['used'].items()}
        captures[n]=dict(initializations=1,uploads=len(em['tx']),used=u,received=q['windows_witnessed'],
                         crc_and_jpeg_sha_pass=q['crc_and_jpeg_sha_pass'],rd_maps=q['rd_maps'],partial=q['partial'])
    assert captures['mixed30_final']['received']==540
    assert captures['partial_final']['received']==70
    fallback=HERE/'v1_fallback/TDM_RECEIPT.json';v=load(fallback)
    assert (v['status'],v['decoded_frames'],v['crc_pass'],v['crc_gaps'])==('COMPLETE',1,1,0)
    assert [load(checked(e))['role'] for e in v['events']]==['SENSE','COMM','SENSE']
    rc=SUB/'results/p3_lab_20261202_P3P_001/S2/p3_run/P3_SESSION_RECEIPT.json'
    s=load(rc)
    freq=Counter(load(p)['tx_sha256'] for p in rc.parent.glob('Grid_*.json'))
    assert s['initializations']=='1' and sorted(freq.values())==[10,10,10]
    matched=subprocess.run(['git','diff','--quiet','9e305f477379','--','results/demo_prep_001'],cwd=SUB).returncode==0
    assert matched
    out=dict(schema='P3_TDM_DEMO_REVIEW_V2',verdict='PASS_HOST_OFFLINE',scope='LOCALHOST_SHIM and explicitly identified SAVED CONDUCTED REPLAY',
             new_physical_runs=0,sd_writes=0,pl_or_firmware_changes=0,rf_operations=0,
             hardware_mixed_session_rate='UNMEASURED',baseline=dict(commit='9e305f477379',demo_001_tracked_diff_empty=matched,
             build=load(V1/'tdm16_001/TDM_CONFIG.json')['build'],fallback_regression=descriptor(fallback)),
             build_receipt=descriptor(BUILD/'BUILD_RECEIPT.json'),binary=descriptor(binary),shim=r['shim'],
             prior_board_evidence=dict(receipt=descriptor(rc),initializations=1,n_zero_grids_per_tx_sha=dict(freq)),
             authorization=dict(schema='P3_TDM_RF_AUTH_V2',physical_confirmations=tests['bounds_final']['operator']['confirmed_fields'],
                                rejected_single_no=7,physical_authorizations_issued_in_test=0,
                                native_denominators=tests['bounds_final']['cases']),
             captures=captures,checks=pins,performance=descriptor(HERE/'TIMING.json'),
             headline=[dict(n=x['n'],sensing_per_jpeg=x['sensing_per_jpeg'],warm=x['warm'],estimated=x['physical_estimate']) for x in t['cases']],
             host_sources={name:descriptor(HERE/name) for name in ['demo.py','viewer.py','usage.js','exercise.py','test_bounds.py',
                          'test_operator.py','test_archive.py','timing.py','review.py']},
             report=descriptor(HERE/'REPORT.md'),runbook=descriptor(HERE/'RUNBOOK.md'))
    atomic_json(HERE/'REVIEW.json',out)
    print(out['verdict'],out['binary']['sha256'])


if __name__=='__main__': verify()
