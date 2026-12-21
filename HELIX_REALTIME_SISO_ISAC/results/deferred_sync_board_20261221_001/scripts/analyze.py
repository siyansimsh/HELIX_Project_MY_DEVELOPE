"""12/21 board deferred-sync A/B: read-only on the three sessions; writes only under this result root.

boot1 = scripts/demo-day (strict), boot2 = demo-day-deferred (no phone, DASHBOARD_STOP, not compared),
boot3 = demo-day-deferred --deferred-sync. For boot1 and boot3, runs/<label>/session -> V3 root and
results/fsync_eval_20261217_001/scripts/measure.py <runs/label> (METRICS.json + session SHA256SUMS.txt
next to it). Then per boot: boot-directory sha256sum -c, BOOT_GATE, swap, usage, CRC / DEGRADED with
denominators, renewal timeline (authorizations/, LEASE writes from HOST_TIMES python_fsync rows),
DURABILITY.json. Output: ANALYSIS.json.
Usage: /home/lab609/.venv/bin/python3 -B scripts/analyze.py"""
import glob
import json
import os
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parents[1]
R = OUT.parent
PY = '/home/lab609/.venv/bin/python3'
MEASURE = R / 'fsync_eval_20261217_001/scripts/measure.py'
TZ = timezone(timedelta(hours=8))
BOOTS = {
    'boot1_strict': ('p3_lab_20261221_P3PDUA_A2_boot1', 'tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot1_1797850074145473252'),
    'boot2_deferred_nophone': ('p3_lab_20261221_P3PDUA_A2_boot2', 'tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot2_1797851847051438996'),
    'boot3_deferred': ('p3_lab_20261221_P3PDUA_A2_boot3', 'tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot3_1797852289800172034'),
}
MEASURED = ('boot1_strict', 'boot3_deferred')


def load(p):
    return json.loads(Path(p).read_text())


def lines(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def boot_sums(boot):
    n = len((boot / 'SHA256SUMS.txt').read_text().splitlines())
    rc = subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot).returncode
    return dict(files=n, rc=rc, status='PASS' if rc == 0 else 'FAIL')


def gate(boot):
    g = load(boot / 'BOOT_GATE/BOOT_GATE.json')
    w = [x for x in g['windows'] if x['w'] >= 1]  # w1-w15, as 12/14-12/16
    return dict(verdict=g['verdict'], reasons=g['reasons'], boot_sha256=g['boot_sha256'],
                openings=g['openings']['exact_at_read'], paired=g['paired'], raw=g['raw_count'],
                snr_median_db=g['steady_snr_median_db'], evm_max_pct=max(x['evm_pct'] for x in w),
                phase_max_deg=max(abs(x['tap_phase_vs_w1_deg']) for x in w))


def wall(unix_ns):
    return datetime.fromtimestamp(unix_ns / 1e9, TZ).strftime('%H:%M:%S.%f')[:-3]


def session(root):
    t = load(root / 'TDM_RECEIPT.json')
    events = [load(p) for p in glob.glob(str(root / 'events/*.json'))]
    by = Counter((e['role'], e['state'], e.get('delivery')) for e in events)
    sense = [e for e in events if e['role'] == 'SENSE']
    comm = [e for e in events if e['role'] == 'COMM']
    s_deg = [e for e in sense if e['state'] == 'DEGRADED']
    c_deg = [e for e in comm if e['state'] == 'DEGRADED']
    missing_windows, s_detail = 0, []
    for e in s_deg:
        w = load(e['window_census']['path'])
        lack = int(w['requested']) - int(w['raw_count'])
        missing_windows += lack
        s_detail.append(dict(burst=int(w['burst']), requested=int(w['requested']), raw=int(w['raw_count']),
                             missing_iq=int(w['missing_iq'])))
    crc = (t.get('ota_demo') or {}).get('crc') or {}
    used = {k: int(v) for k, v in t['usage']['used'].items()}
    out = dict(status=t['status'], end_reason=t['end_reason'], rx_enabled_after=t['rx_enabled_after'],
               jpeg=t['jpeg_frames'], rd=t['rd_maps'], degraded=t['degraded'], events=t['events'],
               replaced=t['replaced_before_taken'], used=used, limits=t['usage']['limits'],
               storage_peak_bytes=t['storage_peak_observed'], disk_limit_bytes=t['disk_limit_bytes'],
               retired_payloads=t.get('retired_payloads'),
               event_states={'/'.join(str(x) for x in k): v for k, v in sorted(by.items(), key=str)},
               sense_events=len(sense), sense_degraded=len(s_deg), sense_missing_windows=missing_windows,
               sense_degraded_detail=sorted(s_detail, key=lambda d: d['burst']),
               comm_events=len(comm), comm_degraded=len(c_deg),
               comm_degraded_kinds=dict(Counter(e.get('delivery') for e in c_deg)),
               crc={k: v for k, v in crc.items() if k != 'failed'},
               crc_failed_bursts=[x['burst'] for x in crc.get('failed', [])])
    # Renewal / lease timeline (monotonic clock of the host; wall offset from declined_1 if present).
    init = load(root / 'authorizations/initial.json')
    deadline = int(init['deadline_ns'])
    auth = sorted(p.name for p in (root / 'authorizations').iterdir())
    out['authorizations'] = auth
    dec = root / 'authorizations/declined_1.json'
    lease_writes = sorted(r['start_ns'] for r in lines(root / 'HOST_TIMES.jsonl')
                          if r.get('kind') == 'python_fsync' and os.path.basename(r.get('path') or '').lstrip('.').startswith('LEASE.json'))
    started = int(t['usage']['started_ns'])
    out['lease'] = dict(started_ns=started, deadline_ns=deadline, rf_window_s=(deadline - started) / 1e9,
                        prompt_ns=deadline - 60 * 10**9, final_state=load(root / 'LEASE.json')['state'],
                        lease_fsync_rows=len(lease_writes),
                        lease_fsync_after_prompt=[round((x - deadline) / 1e9, 3) for x in lease_writes if x >= deadline - 61 * 10**9])
    if dec.is_file():
        d = load(dec)
        off = d['confirmed_unix_ns'] - d['confirmed_ns']
        out['declined_1'] = dict(decision=d['decision'], number=d['number'], schema=d['schema'], run_id=d['run_id'],
                                 confirmed_wall=wall(d['confirmed_unix_ns']),
                                 after_prompt_s=(d['confirmed_ns'] - (deadline - 60 * 10**9)) / 1e9,
                                 before_deadline_s=(deadline - d['confirmed_ns']) / 1e9,
                                 previous_deadline_matches=int(d['previous_deadline_ns']) == deadline)
        out['lease'].update(started_wall=wall(started + off), prompt_wall=wall(deadline - 60 * 10**9 + off),
                            deadline_wall=wall(deadline + off))
    du = root / 'DURABILITY.json'
    if du.is_file():
        x = load(du)
        out['durability'] = dict(mode=x['mode'], syncfs=x['syncfs']['status'], syncfs_s=x['syncfs']['seconds'],
                                 syncfs_rc=x['syncfs']['rc'], kept_calls=x['kept_calls'], kept_failed=x['kept_failed'],
                                 skipped_calls=x['skipped_calls'], entry_sha256=x['entry']['sha256'],
                                 base_sha256=x['base']['sha256'],
                                 kept_names=sorted({os.path.basename(k['path'] or '') for k in x['kept']}))
    return out


def main():
    result = {}
    for label, (boot_name, root_name) in BOOTS.items():
        boot, root = R / boot_name, R / root_name
        rec = dict(boot=boot_name, root=root_name, boot_sha256sums=boot_sums(boot), gate=gate(boot),
                   uart_boot=(boot / 'BOOT_NOTES.txt').read_text().split('UART boot observed ')[1].split()[0],
                   swap={k: v for k, v in load(boot / 'SWAP.json').items() if k in ('answer', 'rf_operations')},
                   session=session(root))
        sw = load(boot / 'SWAP.json')
        rec['swap']['wait_s'] = (sw['answer_ns'] - sw['question_ns']) / 1e9
        if label in MEASURED:
            base = OUT / 'runs' / label
            base.mkdir(parents=True, exist_ok=True)
            link = base / 'session'
            if not link.is_symlink():
                link.symlink_to(root)
            p = subprocess.run([PY, '-B', str(MEASURE), str(base)], capture_output=True, text=True, check=True)
            rec['measure_stdout'] = p.stdout.strip()
            rec['metrics'] = load(base / 'METRICS.json')
        result[label] = rec
    (OUT / 'ANALYSIS.json').write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps({k: dict(sha=v['boot_sha256sums']['status'], gate=v['gate']['verdict'],
                              end=v['session']['end_reason']) for k, v in result.items()}))


if __name__ == '__main__':
    main()
