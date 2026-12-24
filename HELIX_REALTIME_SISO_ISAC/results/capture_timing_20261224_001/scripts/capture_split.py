#!/usr/bin/env python3
"""Split the native capture interval of each 64-window burst into phases (read-only, offline).

Usage: capture_split.py OUT_DIR LABEL=SESSION_ROOT ...

capture = BURST.json capture_end_ns - start_ns (the same quantity as STAGES.jsonl capture_ms).
All clocks are CLOCK_MONOTONIC on the host: the native mono() is std::chrono::steady_clock,
the native fsync trace (native_sync.tsv, sync_trace.cpp) uses clock_gettime(CLOCK_MONOTONIC),
SYSTEM.jsonl uses Python time.monotonic_ns.

Phases (code: demo_prep_005/native_joint2 tdm_session.hpp, burst.hpp, drain.hpp):
  pre_tx        start -> tx_start          waveform read, stale-stamp drain, replay setting, reserve, enable RX
  trigger       tx_start -> tx_complete    arm commands + TX upload (triggerTX)
  first_data    tx_complete -> first datagram of window 0   (board starts streaming)
  receive       sum over windows of time inside collect_drain_grid, minus first_data
  receive_timeout  PARTIAL bursts only: the last collect_drain_grid call that ended without data
                (its transport report is saved too; drain_received < number of reports)
  write_gaps    sum of gaps between windows: packed.write + flush (no fsync) + SHA-256 of 97,440 bytes
  terminal      last window received -> drain terminal status read
  raw_sync      raw_group_sync_ms: close iq.bin + fsync(iq.bin) + fsync(raw/)
  post_unsplit  raw_sync end -> index_persist_start minus stamps_verify and minus the WINDOWS.json fsyncs:
                64 transport reports (no fsync), guard finish, disable RX, window census writes
  stamps_verify stamps_and_raw_verify_ms: iq.bin read-back + SHA + stamp CSR reads
  census_fsync  native fsync of WINDOWS.json and the burst directory inside post (from native_sync.tsv)
  index_persist Grid.index.json write + fsync + directory fsync
  tail          index_persist_end -> capture_end (status samples)
native fsync totals are taken from native_sync.tsv for calls that start inside [start, capture_end].
Outside capture: fsync_before_start (job_verify_start -> start: RF_RESERVATIONS.tsv, directory preparation) and
fsync_after_capture (BURST.tmp and the burst directory, after capture_end).
Disk activity: SYSTEM.jsonl 1-s samples of /proc/diskstats for nvme0n1 (whole device, all users).
Outputs are written with mode 'x'."""
import json, os, statistics, sys
from pathlib import Path

PHASES = ('pre_tx', 'trigger', 'first_data', 'receive', 'receive_timeout', 'write_gaps', 'terminal', 'raw_sync',
          'post_unsplit', 'stamps_verify', 'census_fsync', 'index_persist', 'tail')
COLUMNS = ('session', 'burst', 'role', 'status', 'windows', 't_s', 'capture_ms') + tuple(p + '_ms' for p in PHASES) + (
    'native_fsync_ms', 'native_fsync_n', 'fsync_iq_ms', 'fsync_rawdir_ms', 'fsync_windows_ms', 'fsync_index_ms',
    'fsync_burstdir_ms', 'nonfsync_ms', 'check_ms', 'job_verify_to_start_ms', 'fsync_before_start_ms',
    'fsync_after_capture_ms', 'disk_write_mb_s', 'disk_write_await_ms', 'disk_flush_n', 'disk_flush_ms',
    'disk_util_pct')


def load(p):
    with open(p) as f:
        return json.load(f)


def native_syncs(root):
    rows = []
    with open(root / 'native_sync.tsv') as f:
        for line in f:
            a, b, rc, path = line.rstrip('\n').split('\t', 3)
            rows.append((int(a), int(b), int(rc), path))
    rows.sort()
    return rows


def system(root):
    out = []
    p = root / 'SYSTEM.jsonl'
    if not p.exists():
        return out
    with open(p) as f:
        for line in f:
            d = json.loads(line)
            ds = d.get('diskstats', {}).get('nvme0n1')
            if ds and len(ds) >= 17:
                out.append((d['monotonic_ns'], ds))
    return out


def disk_window(samples, t0, t1):
    """Deltas between the last sample at or before t0 and the first at or after t1."""
    lo = hi = None
    for t, ds in samples:
        if t <= t0:
            lo = (t, ds)
        if t >= t1 and hi is None:
            hi = (t, ds)
    if lo is None or hi is None:
        return {}
    dt = (hi[0] - lo[0]) / 1e9
    d = [b - a for a, b in zip(lo[1], hi[1])]
    writes, wsect, wms, io_ms, fl, flms = d[4], d[6], d[7], d[9], d[15], d[16]
    return dict(disk_write_mb_s=wsect * 512 / 1e6 / dt, disk_write_await_ms=(wms / writes) if writes else 0.0,
                disk_flush_n=fl, disk_flush_ms=flms, disk_util_pct=100.0 * io_ms / (dt * 1000))


def classify(path, burst_dir):
    if path == str(burst_dir / 'raw' / 'iq.bin'):
        return 'fsync_iq_ms'
    if path == str(burst_dir / 'raw'):
        return 'fsync_rawdir_ms'
    if path == str(burst_dir / 'WINDOWS.json'):
        return 'fsync_windows_ms'
    if path == str(burst_dir / 'Grid.index.json'):
        return 'fsync_index_ms'
    if path == str(burst_dir):
        return 'fsync_burstdir_ms'
    return None


def session_rows(label, root):
    root = Path(os.path.abspath(root))  # native_sync.tsv holds absolute paths
    syncs = native_syncs(root)
    samples = system(root)
    run = root / 'p3_run'
    bursts = sorted((int(p.name.split('_')[1]), p) for p in run.glob('Burst_*') if (p / 'BURST.json').exists())
    t_first = None
    rows = []
    for n, bdir in bursts:
        b = load(bdir / 'BURST.json')
        if int(b.get('replay_copies', 0)) != 64 or b.get('status') not in ('COMPLETE', 'PARTIAL'):
            continue
        received = int(b['drain_received'])
        n_obs = len(list((bdir / 'transport').glob('Packet_*_transport.json')))
        assert n_obs in (received, received + 1) and (n_obs == received) == (b['status'] == 'COMPLETE')
        start, end = int(b['start_ns']), int(b['capture_end_ns'])
        t_first = start if t_first is None else t_first
        win = []
        for k in range(n_obs):
            tl = load(bdir / 'transport' / f'Packet_{k}_transport.json')['control_timeline']
            win.append(tl)
        tx_start, tx_complete = int(win[0]['tx_start_ns']), int(win[0]['tx_complete_ns'])
        assert all(int(w['tx_start_ns']) == tx_start for w in win)
        first = int(win[0]['first_datagram_ns'])
        rs = [int(w['receive_start_ns']) for w in win]
        rc = [int(w['receive_complete_ns']) for w in win]
        timeout = (rc[-1] - rs[-1]) if n_obs > received else 0
        in_call = sum(c - s for s, c in zip(rs, rc)) - timeout
        gaps = sum(rs[i + 1] - rc[i] for i in range(n_obs - 1))
        terminal_end = tx_complete + float(b['drain_receive_save_terminal_ms']) * 1e6
        raw_sync_ms = float(b['raw_group_sync_ms'])
        raw_sync_end = terminal_end + raw_sync_ms * 1e6
        idx0, idx1 = int(b['index_persist_start_ns']), int(b['index_persist_end_ns'])
        stamps = float(b['stamps_and_raw_verify_ms'])
        inside = [s for s in syncs if start <= s[0] <= end]
        r = dict(session=label, burst=n, role=b['role'], status=b['status'], windows=received, t_s=(start - t_first) / 1e9, capture_ms=(end - start) / 1e6)
        for k in ('fsync_iq_ms', 'fsync_rawdir_ms', 'fsync_windows_ms', 'fsync_index_ms', 'fsync_burstdir_ms'):
            r[k] = 0.0
        census = 0.0
        for a, z, _, path in inside:
            key = classify(path, bdir)
            if key:
                r[key] += (z - a) / 1e6
            if key in ('fsync_windows_ms', 'fsync_burstdir_ms') and raw_sync_end <= a < idx0:
                census += (z - a) / 1e6
        r['native_fsync_ms'] = sum(z - a for a, z, _, _ in inside) / 1e6
        jv = int(b['job_verify_start_ns'])
        r['job_verify_to_start_ms'] = (start - jv) / 1e6
        # outside capture: RF_RESERVATIONS.tsv / directory preparation before start; BURST.tmp + dir after capture_end
        r['fsync_before_start_ms'] = sum(z - a for a, z, _, _ in syncs if jv <= a < start) / 1e6
        r['fsync_after_capture_ms'] = sum(z - a for a, z, _, path in syncs if end < a < end + 5e9 and
                                          path in (str(bdir / 'BURST.tmp'), str(bdir))) / 1e6
        r['native_fsync_n'] = len(inside)
        r.update(pre_tx_ms=(tx_start - start) / 1e6, trigger_ms=(tx_complete - tx_start) / 1e6,
                 first_data_ms=(first - tx_complete) / 1e6, receive_ms=(in_call - (first - rs[0])) / 1e6,
                 receive_timeout_ms=timeout / 1e6,
                 write_gaps_ms=gaps / 1e6, terminal_ms=(terminal_end - rc[-1]) / 1e6, raw_sync_ms=raw_sync_ms,
                 stamps_verify_ms=stamps, census_fsync_ms=census,
                 post_unsplit_ms=(idx0 - raw_sync_end) / 1e6 - stamps - census,
                 index_persist_ms=(idx1 - idx0) / 1e6, tail_ms=(end - idx1) / 1e6)
        # tiling check: the phases must add up to capture_ms (post_unsplit is the residual of its own span)
        r['check_ms'] = sum(r[p + '_ms'] for p in PHASES) - r['capture_ms']
        r.update(disk_window(samples, start, end))
        rows.append(r)
    return rows


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 3) if xs else None


def p95(xs):
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))], 3) if xs else None


def pearson(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sx = sum((a - mx) ** 2 for a in x) ** 0.5
    sy = sum((b - my) ** 2 for b in y) ** 0.5
    return round(sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy), 3) if sx and sy else None


def summarize(rows):
    for r in rows:
        r['nonfsync_ms'] = r['capture_ms'] - r['native_fsync_ms']
    keys = ['capture_ms', 'nonfsync_ms'] + [p + '_ms' for p in PHASES] + ['native_fsync_ms', 'fsync_iq_ms', 'fsync_rawdir_ms',
            'fsync_windows_ms', 'fsync_index_ms', 'fsync_burstdir_ms', 'native_fsync_n', 'job_verify_to_start_ms',
            'fsync_before_start_ms', 'fsync_after_capture_ms', 'disk_write_mb_s', 'disk_write_await_ms',
            'disk_util_pct']
    out = dict(n=len(rows), median={k: med([r.get(k) for r in rows]) for k in keys},
               p95={k: p95([r.get(k) for r in rows]) for k in keys})
    cap = [r['capture_ms'] for r in rows]
    out['fsync_share_of_capture_median'] = round(med([r['native_fsync_ms'] / r['capture_ms'] for r in rows]), 3)
    out['pearson_capture_vs'] = {k: pearson(cap, [r[k] for r in rows]) for k in ('native_fsync_ms', 'stamps_verify_ms',
                                 'post_unsplit_ms', 'pre_tx_ms', 'receive_ms', 'write_gaps_ms')}
    with_disk = [r for r in rows if 'disk_write_mb_s' in r]
    if len(with_disk) > 2:
        f = [r['native_fsync_ms'] for r in with_disk]
        out['pearson_native_fsync_vs'] = {k: pearson(f, [r[k] for r in with_disk]) for k in
                                          ('disk_write_mb_s', 'disk_write_await_ms', 'disk_util_pct')}
    return out


def bins(rows, width=60):
    out = {}
    for r in rows:
        out.setdefault(int(r['t_s'] // width), []).append(r)
    return [dict(t0_s=k * width, n=len(v), capture_ms=med([r['capture_ms'] for r in v]),
                 native_fsync_ms=med([r['native_fsync_ms'] for r in v]),
                 nonfsync_ms=med([r['capture_ms'] - r['native_fsync_ms'] for r in v]),
                 stamps_verify_ms=med([r['stamps_verify_ms'] for r in v]),
                 post_unsplit_ms=med([r['post_unsplit_ms'] for r in v]),
                 disk_write_mb_s=med([r.get('disk_write_mb_s') for r in v]),
                 disk_write_await_ms=med([r.get('disk_write_await_ms') for r in v]))
            for k, v in sorted(out.items())]


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    allrows, summary = [], {}
    for arg in sys.argv[2:]:
        label, root = arg.split('=', 1)
        rows = session_rows(label, root)
        allrows += rows
        summary[label] = dict(root=os.path.basename(root), all=summarize(rows),
                              complete_only=summarize([r for r in rows if r['status'] == 'COMPLETE']),
                              partial=sum(r['status'] == 'PARTIAL' for r in rows), bins_60s=bins(rows))
        roles = sorted({r['role'] for r in rows})
        if len(roles) > 1:
            summary[label]['by_role'] = {k: summarize([r for r in rows if r['role'] == k]) for k in roles}
    with open(out / 'bursts.tsv', 'x') as f:
        f.write('\t'.join(COLUMNS) + '\n')
        for r in allrows:
            f.write('\t'.join('' if r.get(c) is None else (f'{r[c]:.3f}' if isinstance(r[c], float) else str(r[c]))
                              for c in COLUMNS) + '\n')
    with open(out / 'SUMMARY.json', 'x') as f:
        json.dump(dict(schema='CAPTURE_SPLIT_V1', phases=PHASES, sessions=summary,
                       max_abs_check_ms=round(max(abs(r['check_ms']) for r in allrows), 3)), f, indent=1)
    for label, s in summary.items():
        m = s['all']['median']
        print(label, s['all']['n'], 'cap', m['capture_ms'], 'nonfs', m['nonfsync_ms'], 'fsync', m['native_fsync_ms'], 'raw', m['fsync_rawdir_ms'], 'win', m['fsync_windows_ms'], 'bdir', m['fsync_burstdir_ms'], 'iq', m['fsync_iq_ms'],
              'idx', m['index_persist_ms'], 'stamps', m['stamps_verify_ms'], 'post', m['post_unsplit_ms'],
              'pre', m['pre_tx_ms'], 'recv', m['receive_ms'], 'gaps', m['write_gaps_ms'], 'disk', m['disk_write_mb_s'],
              m['disk_write_await_ms'])


if __name__ == '__main__':
    main()
