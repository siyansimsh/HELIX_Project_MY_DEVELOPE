"""Shim verification of the OTA demo CRC policy (see ../REPORT.md). Writes VERIFIED.json."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

R = Path(__file__).resolve().parents[2]
CHILD = Path(__file__).with_name('shim_child.py')
TONIGHT = R/'tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403'
OTA = ['--ota', '--ota-demo', '--ota-geometry', 'shim：雙 VERT2450 約 13 cm（離線）', '--windows', '64']
CASES = dict(
    single=(OTA, '1,4', 60),
    consecutive=(OTA, '2,3,4,5,7,8,9,10,11,12', 120),
    conducted=([], '2', 60),
    ota_run=(['--ota', '--windows', '64'], '2', 60))


def read(p):
    return json.loads(p.read_bytes())


def run(folder, name):
    extra, fail, seconds = CASES[name]
    root = folder/name
    jpegs = sorted((TONIGHT/'ingress/camera').glob('*/*/*.jp*g'))
    if not jpegs:
        raise ValueError('recorded JPEG missing')
    argv = [sys.executable, '-B', CHILD, root, '--port', '0', '--seconds', str(seconds), *extra]
    for p in jpegs:
        argv += ['--producer-jpeg', p]
    with (folder/(name+'.log')).open('x') as log:
        rc = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=400,
                            env=dict(os.environ, OPENBLAS_NUM_THREADS='1', CRC_FAIL_COMM=fail)).returncode
    top, native = read(root/'TDM_RECEIPT.json'), read(root/'p3_run/P3_SESSION_RECEIPT.json')
    events = [read(p) for p in sorted((root/'events').glob('*.json'))]
    comm = [e for e in events if e['role'] == 'COMM']
    injected = read(root/'CRC_INJECTION.json')
    want = {int(v) for v in fail.split(',')}
    failed = [i for i, e in enumerate(comm, 1) if e['crc'] is False]
    held = True
    last = None
    for e in comm:
        if e['crc']:
            last = e['frame']['sha256']
        else:
            held &= (e['frame'] or {}).get('sha256') == last and e['rx_tb_sha'] is None and e['delivery'] == 'CRC_GAP_HOLD'
    checks = dict(
        failures_are_the_injected_ones=failed == sorted(i for i in want if i <= len(comm)),
        each_replaced_burst_sent_both_windows=all([r['window'] for r in injected['replaced'] if r['comm'] == i] == [0, 1] for i in failed),
        failed_tb_never_published=held,
        jpeg_count_is_the_passes=top['jpeg_frames'] == sum(e['delivery'] == 'FRAME_COMPLETE' and e['crc'] for e in comm) == len(comm)-len(failed),
        no_hardware=not read(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed'],
        rx_off=str(native['rx_enabled_after']).lower() == 'false' and not native['cleanup_error'] and native['status'] != 'FAULT')
    stream = read(root/'decoder/STREAM_RECEIPT.json')
    checks['decoder_counts'] = (stream['crc_gaps'], stream['crc_pass']) == (len(failed), len(comm)-len(failed))
    if name in ('single', 'consecutive'):
        crc = top['ota_demo']['crc']
        run_, best, rows = 0, 0, True
        for n, e in enumerate(comm, 1):
            run_ = 0 if e['crc'] else run_+1
            best = max(best, run_)
            p = e['crc_policy']
            rows &= (p['limit'], p['decoded'], p['failures'], p['consecutive'], p['max_consecutive']) == \
                (5, n, sum(i <= n for i in failed), run_, best) and abs(p['failure_ratio']-p['failures']/n) < 1e-12
        checks.update(
            failures_degraded=all(e['state'] == 'DEGRADED' for e in comm if not e['crc']),
            event_counters=rows,
            receipt_counters=(crc['decoded'], crc['failures'], crc['max_consecutive']) == (len(comm), len(failed), best)
            and [f['burst'] for f in crc['failed']] == [e['polarity']['burst'] for e in comm if not e['crc']],
            decoder_finished=stream['status'] == 'COMPLETE_WITH_CRC_GAPS', exit_0=rc == 0 and top['status'] == 'STOPPED',
            native_config_unchanged='crc_policy' not in read(root/'P3_SESSION_CONFIG.json'))
    if name == 'single':
        checks.update(continued_to_time_limit=top['end_reason'] == 'SECONDS_LIMIT' and len(comm) > 8,
                      max_consecutive_1=top['ota_demo']['crc']['max_consecutive'] == 1)
    if name == 'consecutive':
        checks.update(stopped_at_the_fifth=top['end_reason'] == 'CONSECUTIVE_CRC_FAILURES' and len(comm) == 11
                      and failed == [2, 3, 4, 5, 7, 8, 9, 10, 11], four_in_a_row_did_not_stop=comm[5]['crc'] is True,
                      marker=read(root/'STOP_REQUEST.json')['reason'] == 'CONSECUTIVE_CRC_FAILURES')
    if name in ('conducted', 'ota_run'):
        checks.update(stopped_at_the_first=top['status'] == 'FAULT' and top['end_reason'] == 'ValueError: CRC_FAILURE'
                      and failed == [2] and len(comm) == 2 and rc == 1,
                      event_fault=comm[-1]['state'] == 'FAULT' and events[-1] is comm[-1],
                      no_policy_fields=not any('crc_policy' in e for e in events) and 'ota_demo' not in top
                      and 'crc_policy' not in read(root/'TDM_CONFIG.json'))
    return dict(case=name, status='PASS' if all(checks.values()) else 'FAIL', injected_comm=sorted(want), comm=len(comm),
                failed_comm=failed, end=[top['status'], top['end_reason']], jpeg=top['jpeg_frames'], checks=checks)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('folder', type=Path)
    p.add_argument('cases', nargs='*', default=list(CASES))
    a = p.parse_args()
    a.folder.mkdir()
    rows = []
    for name in a.cases:
        try:
            rows.append(run(a.folder.resolve(), name))
        except Exception as exc:
            rows.append(dict(case=name, status='ERROR', error=f'{type(exc).__name__}: {exc}'))
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
        (a.folder/'VERIFIED.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False)+'\n')
    sys.exit(any(r['status'] != 'PASS' for r in rows))
