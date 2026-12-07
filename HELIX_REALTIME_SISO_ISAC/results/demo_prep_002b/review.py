"""Assemble the independently checkable V2.1 review from actual session products."""
import hashlib
import json
from pathlib import Path
from statistics import mean
HERE=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def summary():
    bench=read(HERE/'BENCHMARKS.json');layout=read(HERE/'LAYOUT.json')
    old,new=bench['combined'],bench['candidate']
    for name in ('combined','candidate','aligned_old','aligned_packed'):
        condition=read(HERE/f'bench/{name}/condition.json')
        assert condition['workers']==[0,0,0] and condition['exit']==0
    assert read(HERE/'bench/session_clean/condition.json')['workers']==[]
    archive={}
    for name in ['BOOT02','BOOT03','a','b','c']:
        maps=read(HERE/f'replay_maps/{name}/EQUIVALENCE.json')['rd']
        jpeg=read(HERE/f'replay_jpeg/{name}/EQUIVALENCE.json')['jpeg']
        archive[name]=dict(sense=len(maps),identical_rd_arrays=sum(len(m['arrays']) for m in maps),
                           identical_polarity=len(maps),identical_jpeg=len(jpeg),
                           maps_receipt=sha(HERE/f'replay_maps/{name}/EQUIVALENCE.json'),
                           jpeg_receipt=sha(HERE/f'replay_jpeg/{name}/EQUIVALENCE.json'))
    assert sum(x['identical_jpeg'] for x in archive.values())==33
    assert sum(x['sense'] for x in archive.values())==62
    assert sum(x['identical_rd_arrays'] for x in archive.values())==65
    check=read(HERE/'CANDIDATE_CHECK.json')
    assert old['jpeg']==old['rd']==new['jpeg']==new['rd']==check['jpeg']==check['maps']==30
    assert len(check['rows'])==60 and sum(r['n'] for r in check['rows'])==540
    assert check['seen_done32']==540 and check['worker_jobs']==30
    compact={k:{j:x[j] for j in ('n','cycle_s_mean','cycle_s_p95','jpeg','rd','mean_ms','last_two_worker_job_ms','wall_s','evidence')}
             for k,x in bench.items()}
    for k,v in bench.items():
        if 'warm_worker_jobs_ms' in v:
            compact[k]['warm_worker_mean_ms']=mean(v['warm_worker_jobs_ms'])
            compact[k]['warm_worker_n']=len(v['warm_worker_jobs_ms'])
    groups={}
    for policy in ['file','burst','session']:
        rows=[r for r in layout if r['policy']==policy]
        groups[policy]=dict(cycles=sum(len(r['cycle_ms']) for r in rows),warm_storage_ms=mean(r['mean_ms'] for r in rows),
                inclusive_ms=mean(r['inclusive_ms_per_cycle'] for r in rows),finish_ms=mean(r['terminal_sync_ms'] for r in rows))
    return dict(version='V2.1',scope='Localhost and archived conducted IQ; no new physical operations',status='PASS',
        qualification='offline',bench=compact,layout=groups,snaplen=read(HERE/'SNAPLEN.json'),native=read(HERE/'native/BUILD_RECEIPT.json')['binary'],
        old_mean_s=old['cycle_s_mean'],new_mean_s=new['cycle_s_mean'],old_p95_s=old['cycle_s_p95'],new_p95_s=new['cycle_s_p95'],
        mean_reduction=1-new['cycle_s_mean']/old['cycle_s_mean'],p95_reduction=1-new['cycle_s_p95']/old['cycle_s_p95'],
        archive=archive,reader_check=read(HERE/'READER_CHECK.json'),camera_verified=read(HERE/'camera_test/VERIFIED.json')['count'],
        extra_stamp_and_stop=read(HERE/'fault_checks/VERIFIED.json'),http_order=read(HERE/'camera_test/ORDER_CHECK.json'),
        browser_ready=read(HERE/'browser_ready/VERIFIED.json'),
        final_camera_receipt_sha=sha(HERE/'camera_gate_final/VERIFIED.json'),
        timing_breakdown=sha(HERE/'PERF_BREAKDOWN.json'),
        physical_reference=dict(source='../demo_onboard_20261207/REVIEW.json',sha256=sha(HERE.parent/'demo_onboard_20261207/REVIEW.json')),
        boot_files_changed=0,rf_operations=0,
        receipts={p.name:sha(p) for p in [HERE/'CANDIDATE_CHECK.json',HERE/'BENCHMARKS.json',HERE/'LAYOUT.json',HERE/'native/BUILD_RECEIPT.json',
             HERE/'READER_CHECK.json',HERE/'SNAPLEN.json',HERE/'BENCH_NATIVE_IDENTITY.json']},
        camera_receipt_sha=sha(HERE/'camera_test/VERIFIED.json'),
        sources={p.name:sha(p) for p in [HERE/'native.patch',HERE/'sync_trace.cpp',HERE/'demo.py',
            HERE/'controller.py',HERE/'telemetry.py',HERE/'viewer.py',HERE/'producer.py',HERE/'camera_web.py',HERE/'camera_ready.js',
            HERE.parents[1]/'src/helix_isac/capture/p3/packed_grid.py',HERE.parents[1]/'src/helix_isac/capture/p3/tdm_grid.py']})
if __name__=='__main__':(HERE/'REVIEW.json').write_text(json.dumps(summary(),ensure_ascii=False,indent=2)+'\n')
