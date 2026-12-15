"""Offline only. Run from HELIX_REALTIME_SISO_ISAC with one CPU, nice 19 and Python -B.
Print JSON to stdout. No network or device access. The two original result trees are required.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

R = Path(__file__).resolve().parents[1]
M = R/'P3PDUA_20261215_BOOT04_ota_demo_m1'
A = R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot1_1797335800934605094'
L = R/'p3_lab_20261215_P3PDUA_A2_boot1'
sys.path.insert(0, str(R/'lab_20261215_analysis_001/scripts'))


def load(p):
    return json.loads(p.read_text())


def pin(item):
    p = Path(item['path'])
    assert p.is_relative_to(R) and sha256(p.read_bytes()).hexdigest() == item['sha256'], p
    return p


def signal(root):
    # Same per-burst signal statistic as weak.py, including partials with >=16 IQ.
    levels = []
    for f in (root/'p3_run').glob('Burst_*/Grid.index.json'):
        w = load(f.parent/'WINDOWS.json')
        if w['role'] != 'SENSE' or int(w['raw_count']) < 16:
            continue
        j = load(f)
        n = len(j['rows'])
        assert n == int(w['raw_count'])
        raw = np.fromfile(pin(j['container']), '<i2').reshape(n, -1, 4)
        y = (raw[:, :, :2].reshape(n, -1) + 1j*raw[:, :, 2:].reshape(n, -1)).astype('c8')/1024
        template = np.median(y.real, 0) + 1j*np.median(y.imag, 0)
        levels.append(10*np.log10((abs(template)**2).mean()))
    return dict(n=len(levels), p10_median_p90_db=np.percentile(levels, [10, 50, 90]).tolist())


def radio(root):
    from demo_summary import summarise
    summary = summarise(root)
    census = defaultdict(Counter)
    for f in (root/'p3_run').glob('Burst_*/WINDOWS.json'):
        w = load(f)
        c = census[w['role']]
        assert int(w['stamp_count']) == int(w['missing_iq']) + int(w['raw_count'])
        c.update({k: int(w[k]) for k in ('requested', 'stamp_count', 'raw_count', 'missing_iq')})
        c.update(bursts=1, missing_bursts=int(int(w['missing_iq']) != 0))
    return dict(summary=summary, windows=census, signal=signal(root))

def lines(p):
    return [json.loads(x) for x in p.read_text().splitlines()]


def union(intervals, low, high):
    # Clip to parent span. Count coincident calls once.
    cursor = low
    used = 0
    for a, b in sorted(intervals):
        used += max(0, min(high, b) - max(a, cursor))
        cursor = max(cursor, b)
    return used / 1e6


def stats(seq):
    return dict(n=len(seq), mean=round(float(np.mean(seq)), 4),
                p95=round(float(np.percentile(seq, 95)), 4))


def timing(root):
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
    for prev, cur in zip(frames, frames[1:]):
        lo, hi = prev['published_ns'], cur['published_ns']
        ix = cur['number']
        assert ix == prev['number'] + 2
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
                phase('RD', 'rd.verify_compute_save', True)
                groups = [(u,v) for u,v in spans[b,'ipc.group_commit']
                          if e['product_start_ns'] <= u <= v <= e['product_end_ns']]
                assert len(groups) == int(e['state']=='COMPLETE')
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
        # Explicit fields only. The parent latest.rename_and_sync is not another fsync.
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
    assert np.allclose([r['interval']/1000 for r in rows[1:]], load(root/'TIMING.json')['jpeg_intervals_s'])
    def means(group):
        return {k: round(float(np.mean([r[k] for r in group])), 3)
                for k in ['interval','sync_covered','other','pre_S','after_S','pre_C','after_C','RD']}
    return dict(root=root.name, keep=cfg['keep'], cap_MiB=cfg['cap_bytes']/2**20,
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
                ms={k:stats([r[k] for r in rows]) for k in rows[0]})


if __name__ == '__main__':
    analyze = {'radio': radio, 'timing': timing}[sys.argv[1]]
    print(json.dumps({name: analyze(root) for name, root in [('m1', M), ('A2', A)]}, indent=2))
