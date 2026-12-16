"""Per-run metrics and checks for one fsync A/B run (runs/<label>). Read-only on the session; writes
METRICS.json, SHA256SUMS.txt and EVIDENCE_CHECK.json next to it.

Warm window: same boundary as TIMING.json (demo.py summarize): successful JPEG publications from the
2nd to the last. fsync totals are clipped to that window; Python totals come from HOST_TIMES.jsonl
python_fsync rows, native totals from native_sync.tsv (HELIX_TDM_SYNC_TRACE, -Wl,--wrap=fsync).
Disk figures are whole-device /proc/diskstats deltas from SYSTEM.jsonl (1 Hz), so they include other
users' I/O on the same NVMe."""
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

SUB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SUB / 'src'))
from helix_isac.storage import checked, sha256  # noqa: E402

DISK = 'nvme0n1'


def lines(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def dist(values):
    a = np.asarray(list(values), dtype=float)
    if not len(a):
        return None
    return dict(n=int(len(a)), mean=float(a.mean()), p95=float(np.percentile(a, 95)), max=float(a.max()), min=float(a.min()))


def union(iv):
    merged = []
    for s, e in sorted(iv):
        if not merged or s > merged[-1][1]:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)
    return sum(e - s for s, e in merged)


def clip(iv, lo, hi):
    return [(max(s, lo), min(e, hi)) for s, e in iv if e > lo and s < hi]


def disk(rows, lo, hi):
    inside = [r for r in rows if lo <= r['monotonic_ns'] <= hi and DISK in r['diskstats']]
    if len(inside) < 2:
        return None
    a, b = inside[0], inside[-1]
    dt = (b['monotonic_ns'] - a['monotonic_ns']) / 1e9
    d = [j - i for i, j in zip(a['diskstats'][DISK], b['diskstats'][DISK])]
    ca, cb = a['cpu_jiffies'], b['cpu_jiffies']
    dc = [j - i for i, j in zip(ca, cb)]
    return dict(seconds=dt, util_pct=100 * d[9] / (dt * 1000), write_mb_s=d[6] * 512 / dt / 1e6,
                write_iops=d[4] / dt, flush_per_s=(d[15] / dt) if len(d) > 15 else None,
                write_await_ms=(d[7] / d[4]) if d[4] else None,
                cpu_iowait_pct=100 * dc[4] / sum(dc), cpu_busy_pct=100 * (sum(dc) - dc[3] - dc[4]) / sum(dc),
                loadavg_end=b['loadavg'])


def metrics(base):
    root = base / 'session'
    t = json.loads((root / 'TDM_RECEIPT.json').read_text())
    timing = json.loads((root / 'TIMING.json').read_text())
    pubs = json.loads((root / 'PUBLICATIONS.json').read_text())['events']
    comm_ok = []
    for p in pubs:
        if p['role'] != 'COMM':
            continue
        e = json.loads((root / 'events' / f"{p['number']:04d}.json").read_text())
        if e.get('delivery') == 'FRAME_COMPLETE':
            comm_ok.append(p)
    lo, hi = comm_ok[1]['published_ns'], comm_ok[-1]['published_ns']
    n_int = len(comm_ok) - 2
    py = [(r['start_ns'], r['end_ns']) for r in lines(root / 'HOST_TIMES.jsonl') if r.get('kind') == 'python_fsync']
    nat = []
    for line in open(root / 'native_sync.tsv'):
        s, e, rc, _ = line.rstrip('\n').split('\t', 3)
        nat.append((int(s), int(e)))
    pyw, natw = clip(py, lo, hi), clip(nat, lo, hi)
    fs = dict(window_s=(hi - lo) / 1e9, jpeg_intervals=n_int,
              python_calls=len(pyw), python_sum_ms=sum(e - s for s, e in pyw) / 1e6, python_union_ms=union(pyw) / 1e6,
              native_calls=len(natw), native_sum_ms=sum(e - s for s, e in natw) / 1e6,
              all_union_ms=union(pyw + natw) / 1e6,
              python_max_call_ms=max((e - s for s, e in py), default=0) / 1e6,
              native_max_call_ms=max((e - s for s, e in nat), default=0) / 1e6,
              python_calls_session=len(py), native_calls_session=len(nat))
    for k in ('python_sum_ms', 'python_union_ms', 'native_sum_ms', 'all_union_ms'):
        fs[k.replace('_ms', '_ms_per_jpeg')] = fs[k] / n_int if n_int else None
    system = lines(root / 'SYSTEM.jsonl')
    ages = timing['jpeg_ingress_to_publication_s']
    ota = t.get('ota_demo') or {}
    return dict(label=base.name, status=t['status'], end_reason=t['end_reason'], elapsed_s=t['elapsed_s'],
                jpeg_frames=t['jpeg_frames'], rd_maps=t['rd_maps'], degraded=t['degraded'], events=t['events'],
                crc=(ota.get('crc') or {}), replaced_before_taken=t.get('replaced_before_taken'),
                storage_peak_bytes=t.get('storage_peak_observed'),
                jpeg_interval_warm_s=dist(timing['jpeg_intervals_s']), comm_cycle_warm_s=dist(timing['intervals_s']),
                image_age_s=dist(ages), image_age_warm_s=dist(ages[1:]), age_unmatched=len(timing['age_unmatched_frame_ids']),
                fsync=fs, disk_warm=disk(system, lo, hi))


def evidence(base):
    """Every event's pinned files (receipt, window census, frame, decoder proof, RD) still match path+size+SHA."""
    root = base / 'session'
    retired = {}
    for p in (root / 'retired').glob('*.json'):
        for pin in json.loads(p.read_text())['payloads']:
            retired[pin['path']] = pin['sha256']
    counts, problems = {}, []
    for p in sorted((root / 'events').glob('*.json'), key=lambda p: int(p.stem)):
        e = json.loads(p.read_text())
        for key in ('receipt', 'window_census', 'frame', 'decoder_proof', 'rd'):
            pin = e.get(key)
            if not isinstance(pin, dict) or 'path' not in pin:
                continue
            try:
                if pin['path'] in retired and not Path(pin['path']).exists():
                    assert retired[pin['path']] == pin['sha256']
                    counts[key + '_retired'] = counts.get(key + '_retired', 0) + 1
                else:
                    checked(pin)
                    counts[key] = counts.get(key, 0) + 1
            except Exception as exc:
                problems.append(f'{p.name} {key}: {exc}')
    return dict(status='PASS' if not problems else 'FAIL', checked=counts, problems=problems[:20])


def sums(base):
    """Same file list and method as demo-day's SHA256SUMS.txt (session part; no boot directory here)."""
    root = base / 'session'
    names = ['TDM_CONFIG.json', 'TDM_RECEIPT.json', 'REPLACED.jsonl', 'TIMING.json', 'PUBLICATIONS.json',
             'p3_run/P3_SESSION_RECEIPT.json', 'INJECTIONS.json', 'P3_EMULATOR_RECEIPT.json', 'CYCLE_TIMING.json']
    files = [root / n for n in names if (root / n).is_file()]
    out = base / 'SHA256SUMS.txt'
    out.write_text(''.join(f'{sha256(f)}  {os.path.relpath(f, base)}\n' for f in files))
    rc = subprocess.run(['sha256sum', '--quiet', '-c', out.name], cwd=base).returncode
    return dict(files=len(files), verify_rc=rc, status='PASS' if rc == 0 else 'FAIL')


if __name__ == '__main__':
    base = Path(sys.argv[1]).resolve()
    m = metrics(base)
    m['sha256sums'] = sums(base)
    m['evidence'] = evidence(base)
    (base / 'METRICS.json').write_text(json.dumps(m, indent=2))
    print(json.dumps({k: m[k] for k in ('label', 'status', 'end_reason', 'jpeg_frames', 'jpeg_interval_warm_s', 'image_age_s')}),
          m['sha256sums']['status'], m['evidence']['status'])
