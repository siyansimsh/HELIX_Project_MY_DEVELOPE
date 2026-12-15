"""Offline only. Run from HELIX_REALTIME_SISO_ISAC with one CPU, nice 19 and Python -B.

Three-run comparison with the same method as ../lab_20261215_a2_analysis_001/compare.py (imported, not modified).
timing3() is compare.timing() with two changes, both needed for a run with a CRC hold:
  1. an interval whose two FRAME_COMPLETE publications are not adjacent (a CRC_GAP_HOLD COMM in between)
     is kept in the interval list but not decomposed;
  2. a DEGRADED SENSE may or may not have a map group commit (the RD was computed), so the
     group-commit count is checked against the RD span rather than against state == COMPLETE.
`python3 -B compare3.py selftest` proves timing3 == compare.timing for m1 and A2 boot1 (no gap, no such SENSE).
Extra fields (python/native fsync distributions, disk write rate and await, CPU split) are added in extra().
No network or device access.
"""
from collections import defaultdict
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
R = HERE.parent
sys.path.insert(0, str(R/'lab_20261215_a2_analysis_001'))
import compare as C  # noqa: E402
from compare import load, pin, lines, union, stats  # noqa: E402

RUNS = {
    'm1_P3PDUA_norec': R/'P3PDUA_20261215_BOOT04_ota_demo_m1',
    'A2_boot1_rec': R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot1_1797335800934605094',
    'A2_boot2_norec': R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520',
}


def timing3(root):
    cfg = load(root/'TDM_CONFIG.json')
    rec = load(root/'TDM_RECEIPT.json')
    build = load(pin(cfg['build']))
    k1 = load(pin(cfg['k1']))
    gate = load(pin(cfg['boot_gate']))
    assert gate['verdict'] == 'PASS' and cfg['boot_sha256'] == gate['boot_sha256'] == k1['boot_sha256']
    for item in [build['binary'], *build['effective_sources']]:
        pin(item)
    native = load(pin(rec['native']))
    assert native['boot_sha256_pinned'] == cfg['boot_sha256']
    pubs = load(root/'PUBLICATIONS.json')['events']
    host = lines(root/'HOST_TIMES.jsonl')
    spans = defaultdict(list)
    worker = {}
    sync = defaultdict(list)
    retires = []
    native_sync = []
    for line in (root/'native_sync.tsv').read_text().splitlines():
        u, v, rc, path = line.split('\t', 3)
        assert int(rc) == 0
        native_sync.append((int(u), int(v), path))
    for r in host:
        b = r['burst']
        if r['kind'] == 'worker_clock':
            times = {e['label']: int(e['monotonic_ns']) for e in r['worker']['events']}
            worker[b] = (times['job.end'] - times['job.begin']) / 1e6
            continue
        pair = (r['start_ns'], r['end_ns'])
        if r['kind'] == 'span':
            spans[b, r['phase']].append(pair)
        elif r['kind'] == 'python_fsync':
            if r['path'].startswith(str(root/'retired')):
                retires.append(pair)
            if r.get('group_commit'):
                sync[r['owner_burst'], 'batch'].append(pair)
            else:
                sync[b, r['phase']].append(pair)
    events = {}
    for p in pubs:
        i = p['number']
        e = load(root/'events'/f'{i:04d}.json')
        assert (e['number'], e['role'], e['state']) == (i, p['role'], p['state'])
        events[i] = e
    frames = [p for p in pubs if events[p['number']].get('delivery') == 'FRAME_COMPLETE']
    assert len(frames) == rec['jpeg_frames']
    rows = []
    gaps = []
    all_intervals = []
    for prev, cur in zip(frames, frames[1:]):
        lo, hi = prev['published_ns'], cur['published_ns']
        ix = cur['number']
        all_intervals.append((hi-lo)/1e6)
        if ix != prev['number'] + 2:  # change 1
            between = [dict(number=n, role=events[n]['role'], state=events[n]['state'],
                            delivery=events[n].get('delivery')) for n in range(prev['number']+1, ix)]
            assert any(x['delivery'] == 'CRC_GAP_HOLD' for x in between), between
            gaps.append(dict(interval=(hi-lo)/1e6, from_event=prev['number'], to_event=ix, between=between))
            continue
        row = dict(interval=(hi-lo)/1e6)
        accounted = []
        def phase(label, name, optional=False):
            hits = [(a, z) for a, z in spans[b, name] if lo <= a <= z <= hi]
            assert len(hits) == 1 or (optional and not hits), (b, name, hits)
            row[label] = sum(z-a for a, z in hits)/1e6
            accounted.extend(hits)
            return hits[0] if hits else (0, 0)

        for role, i in [('SENSE', ix-1), ('COMM', ix)]:
            e = events[i]
            assert e['role'] == role
            br = load(pin(e['receipt']))
            b = int(br['burst'])
            assert e['name'] == f'{role}_{b:04d}' and br['run_id'] == cfg['run_id']
            prefix = role[0]
            key = role + '.native_handoff'
            a, z = phase(prefix+'_handoff', key)
            fs = [(u, v) for u, v, path in native_sync if u < z and v > a and
                  (path.startswith(str(root/f'p3_run/Burst_{b}/')) or path.endswith('/RF_RESERVATIONS.tsv'))]
            py = sync[b, key]
            row[prefix+'_job_file'] = (py[0][1] - py[0][0])/1e6
            row[prefix+'_native_sync_calls'] = len(fs)
            row[prefix+'_sync'] = union(fs+py, a, z)
            row[prefix+'_non_sync'] = row[prefix+'_handoff'] - row[prefix+'_sync']
            for k in ['arm_commands_ms', 'upload_ms', 'drain_receive_save_terminal_ms', 'burst_csr_read_ms']:
                row[prefix+'_'+k] = float(br[k])
            if role == 'SENSE':
                row['pre_S'] = (a-lo)/1e6
                row['after_S'] = (e['product_start_ns']-z)/1e6
                rd_hit = phase('RD', 'rd.verify_compute_save', True)
                groups = [(u,v) for u,v in spans[b,'ipc.group_commit']
                          if e['product_start_ns'] <= u <= v <= e['product_end_ns']]
                if e['state'] == 'COMPLETE':
                    assert len(groups) == 1
                else:  # change 2
                    assert len(groups) <= int(rd_hit != (0, 0)), (b, groups)
                    row['degraded_sense'] = b
                accounted.extend(groups)
                row['map_commit'] = sum(v-u for u,v in groups)/1e6
                row['map_sync'] = sum(union(sync[b,'batch'],u,v) for u,v in groups)
                phase('join', 'encoder.join')
            else:
                row['pre_C'] = (a-pubs[ix-2]['published_ns'])/1e6
                row['after_C'] = (e['product_start_ns']-z)/1e6
                for name in ['decoder.source_verify','decoder.slot_prepare_publish','decoder.wait_validate_ack',
                             'jpeg.write_verify','decoder.seal_generation','comm.verify_group_commit']:
                    u, v = phase(name, name)
                    if name == 'comm.verify_group_commit':
                        row['evidence_sync'] = union(sync[b,'batch'] + sync[b,name],u,v)
                    if name == 'decoder.slot_prepare_publish':
                        row['slot_sync'] = union(sync[b,name],u,v)
                row['MATLAB_job'] = worker[b]
                row['slot_recycle'] = union(spans[b,'decoder.slot_retire'],lo,hi)
            for name in ['event.persist', 'latest.rename_and_sync']:
                u, v = phase(prefix+'_'+name, name)
                row[prefix+'_'+name+'_sync'] = union(sync[b,name],u,v)
        assert all(y <= u for (_, y), (u, _) in zip(sorted(accounted), sorted(accounted)[1:]))
        row['other'] = row['interval'] - union(accounted,lo,hi)
        row['event_latest'] = sum(row[p+'_'+k] for p in 'SC' for k in ['event.persist','latest.rename_and_sync'])
        row['sync_covered'] = sum(row[k] for k in (
            'S_sync', 'C_sync', 'map_sync', 'slot_sync', 'evidence_sync',
            'S_event.persist_sync', 'S_latest.rename_and_sync_sync',
            'C_event.persist_sync', 'C_latest.rename_and_sync_sync'))
        assert 0 <= row['sync_covered'] <= row['interval'] - row['RD'] - row['other']
        row['uncovered'] = row['interval'] - row['sync_covered']
        row['retire_concurrent'] = union(retires,lo,hi)
        rows.append(row)
    samples = [s for s in lines(root/'SYSTEM.jsonl')
               if frames[0]['published_ns'] <= s['monotonic_ns'] <= frames[-1]['published_ns']]
    seconds = (samples[-1]['monotonic_ns']-samples[0]['monotonic_ns'])/1e9
    counters = np.subtract(samples[-1]['diskstats']['nvme0n1'], samples[0]['diskstats']['nvme0n1'])
    t0, t1 = (int(native['usage'][k]) for k in ('started_ns','deadline_ns'))
    startup = [(r['end_ns']-r['start_ns'])/1e6 for r in host
               if r['kind'] == 'python_fsync' and r['end_ns'] < t0]
    assert np.allclose([x/1000 for x in all_intervals[1:]], load(root/'TIMING.json')['jpeg_intervals_s'])
    def means(group):
        return {k: round(float(np.mean([r[k] for r in group])), 3)
                for k in ['interval','sync_covered','other','pre_S','after_S','pre_C','after_C','RD']}
    keys = [k for k in rows[0] if all(k in r for r in rows)]
    out = dict(root=root.name, keep=cfg['keep'], cap_MiB=cfg['cap_bytes']/2**20,
               build_sha=cfg['build']['sha256'], binary_sha=build['binary']['sha256'],
               boot=cfg['boot_sha256'], k1_sha=cfg['k1']['sha256'],
               retired_files=rec['retired_payloads'], retired_groups=len(list((root/'retired').glob('*.json'))),
               retire_sync_calls=len(retires), retire_sync_total_ms=sum(v-u for u,v in retires)/1e6,
               observed_MiB=round(rec['storage_peak_observed']/2**20,2),
               startup_python_fsync_ms={**stats(startup), 'median': float(np.median(startup))},
               start_to_first_s=(frames[0]['published_ns']-t0)/1e9,
               last_to_deadline_s=(t1-frames[-1]['published_ns'])/1e9,
               jpegs=len(frames), intervals=len(rows),
               means_complete_RD=means([r for r in rows if r['RD']]),
               complete_RD_n=sum(bool(r['RD']) for r in rows),
               first_7=means(rows[:7]), last_7=means(rows[-7:]),
               disk=dict(samples=len(samples), seconds=seconds, busy_pct=100*float(counters[9])/1000/seconds,
                         writes_per_s=float(counters[4])/seconds, flush_ms=float(counters[16]/counters[15])),
               ms={k:stats([r[k] for r in rows]) for k in keys})
    if gaps:  # only added when there is a gap, so no-gap output stays identical to compare.timing
        out['gaps'] = gaps
        out['all_intervals'] = dict(n=len(all_intervals), mean_s=float(np.mean(all_intervals))/1000,
                                    p95_s=float(np.percentile(all_intervals, 95))/1000)
        out['degraded_sense_in_decomposed'] = [r['degraded_sense'] for r in rows if 'degraded_sense' in r]
    return out, rows


def dist(seq):
    seq = np.asarray(seq, float)
    return dict(n=int(seq.size), mean=round(float(seq.mean()), 3), median=round(float(np.median(seq)), 3),
                p95=round(float(np.percentile(seq, 95)), 3), max=round(float(seq.max()), 3),
                total_s=round(float(seq.sum())/1000, 3))


def extra(root):
    """Same-clock fsync and whole-host disk/CPU indicators, all from files the run wrote."""
    rec = load(root/'TDM_RECEIPT.json')
    native = load(pin(rec['native']))
    t0, t1 = (int(native['usage'][k]) for k in ('started_ns', 'deadline_ns'))
    host = lines(root/'HOST_TIMES.jsonl')
    py_pre, py_run, py_run_main = [], [], []
    for r in host:
        if r['kind'] != 'python_fsync':
            continue
        d = (r['end_ns']-r['start_ns'])/1e6
        if r['end_ns'] < t0:
            py_pre.append(d)
        elif r['start_ns'] <= t1:
            py_run.append(d)
            if not r['path'].startswith(str(root/'retired')):
                py_run_main.append(d)
    nat = []
    for line in (root/'native_sync.tsv').read_text().splitlines():
        u, v, rc, path = line.split('\t', 3)
        if t0 <= int(u) <= t1:
            nat.append((int(v)-int(u))/1e6)
    samples = [s for s in lines(root/'SYSTEM.jsonl') if t0 <= s['monotonic_ns'] <= t1]
    pre = [s for s in lines(root/'SYSTEM.jsonl') if s['monotonic_ns'] < t0]
    def window(ss):
        sec = (ss[-1]['monotonic_ns']-ss[0]['monotonic_ns'])/1e9
        d = np.subtract(ss[-1]['diskstats']['nvme0n1'], ss[0]['diskstats']['nvme0n1']).astype(float)
        cj = np.subtract(ss[-1]['cpu_jiffies'], ss[0]['cpu_jiffies']).astype(float)
        tot = cj.sum()
        return dict(seconds=round(sec, 2), busy_pct=round(100*d[9]/1000/sec, 2),
                    writes_per_s=round(d[4]/sec, 2), write_MiB_s=round(d[6]*512/2**20/sec, 3),
                    write_await_ms=round(d[7]/d[4], 3) if d[4] else None,
                    reads_per_s=round(d[0]/sec, 2),
                    flush_per_s=round(d[15]/sec, 2), flush_ms=round(d[16]/d[15], 3) if d[15] else None,
                    cpu_pct=dict(user=round(100*(cj[0]+cj[1])/tot, 2), system=round(100*cj[2]/tot, 2),
                                 iowait=round(100*cj[4]/tot, 2), idle=round(100*cj[3]/tot, 2)),
                    loadavg_1m_end=float(ss[-1]['loadavg'][0]))
    return dict(python_fsync_before_native_ms=dist(py_pre), python_fsync_session_ms=dist(py_run),
                python_fsync_session_main_ms=dist(py_run_main), native_fsync_session_ms=dist(nat),
                host_session=window(samples), host_before_native=window(pre) if len(pre) > 1 else None)


if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        for name in ('m1_P3PDUA_norec', 'A2_boot1_rec'):
            want = json.loads(json.dumps(C.timing(RUNS[name])))
            got = json.loads(json.dumps(timing3(RUNS[name])[0]))
            assert got == want, name
            print(name, 'timing3 == compare.timing')
    elif sys.argv[1] == 'timing':
        out = {}
        for name, root in RUNS.items():
            summary, rows = timing3(root)
            out[name] = dict(timing=summary, extra=extra(root))
        print(json.dumps(out, indent=2))
    elif sys.argv[1] == 'radio':
        print(json.dumps({name: C.radio(root) for name, root in RUNS.items()}, indent=2))
