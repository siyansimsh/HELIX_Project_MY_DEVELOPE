#!/usr/bin/env python3
"""Whole-device disk activity next to this session's own fsync calls (read-only, offline).

Usage: disk_timeline.py OUT_JSON LABEL=SESSION_ROOT ...

SYSTEM.jsonl: 1-s samples of /proc/diskstats for nvme0n1 (fields after the name: 4 writes completed,
6 sectors written, 7 ms writing, 15 flush requests completed, 16 ms flushing) and /proc/stat cpu jiffies
(4 = iowait). The counters cover the whole device, every process and every user of the host: they cannot
be attributed to a process. native fsync calls: native_sync.tsv. Python fsync calls: HOST_TIMES.jsonl
(in deferred mode the skipped calls are still logged; DURABILITY.json gives kept/skipped counts).
Output is written with mode 'x'."""
import json, sys
from pathlib import Path


def samples(root):
    out = []
    for line in open(root / 'SYSTEM.jsonl'):
        d = json.loads(line)
        ds = d.get('diskstats', {}).get('nvme0n1')
        if ds and len(ds) >= 17:
            out.append((d['monotonic_ns'], ds, d['cpu_jiffies']))
    return out


def window(a, b):
    dt = (b[0] - a[0]) / 1e9
    w = b[1][4] - a[1][4]
    tot = sum(b[2]) - sum(a[2])
    return dict(device_flush_per_s=round((b[1][15] - a[1][15]) / dt, 2),
                device_write_mb_s=round((b[1][6] - a[1][6]) * 512 / 1e6 / dt, 2),
                device_write_await_ms=round((b[1][7] - a[1][7]) / w, 2) if w else None,
                device_flush_await_ms=round((b[1][16] - a[1][16]) / (b[1][15] - a[1][15]), 2)
                if b[1][15] > a[1][15] else None,
                iowait_pct=round(100 * (b[2][4] - a[2][4]) / tot, 2) if tot else None)


def main():
    out = Path(sys.argv[1])
    res = {}
    for arg in sys.argv[2:]:
        label, root = arg.split('=', 1)
        root = Path(root)
        s = samples(root)
        t0, t1 = s[0][0], s[-1][0]
        dur = (t1 - t0) / 1e9
        nat = [int(l.split('\t', 1)[0]) for l in open(root / 'native_sync.tsv')]
        nat = [t for t in nat if t0 <= t <= t1]
        py = [json.loads(l) for l in open(root / 'HOST_TIMES.jsonl')]
        py = [d for d in py if d.get('kind') == 'python_fsync' and t0 <= d['start_ns'] <= t1]
        dur_rec = root / 'DURABILITY.json'
        kept = skipped = None
        if dur_rec.exists():
            d = json.load(open(dur_rec))
            kept, skipped = d.get('kept_calls'), d.get('skipped_calls')
        bins = []
        for i in range(0, len(s) - 30, 30):
            bins.append(dict(t_s=round((s[i][0] - t0) / 1e9, 1), **window(s[i], s[i + 30])))
        res[label] = dict(root=root.name, write_mode='DEFERRED' if dur_rec.exists() else 'STRICT',
                          system_t0_ns=t0, seconds=round(dur, 1), whole=window(s[0], s[-1]),
                          native_fsync_per_s=round(len(nat) / dur, 2),
                          python_fsync_logged_per_s=round(len(py) / dur, 2),
                          python_fsync_kept=kept, python_fsync_skipped=skipped, bins_30s=bins)
    with open(out, 'x') as f:
        json.dump(dict(schema='DISK_TIMELINE_V1', device='nvme0n1 (whole device, all users)', sessions=res), f, indent=1)
    for k, v in res.items():
        print(k, v['write_mode'], v['whole'], 'native/s', v['native_fsync_per_s'], 'py/s', v['python_fsync_logged_per_s'],
              'kept', v['python_fsync_kept'])


if __name__ == '__main__':
    main()
