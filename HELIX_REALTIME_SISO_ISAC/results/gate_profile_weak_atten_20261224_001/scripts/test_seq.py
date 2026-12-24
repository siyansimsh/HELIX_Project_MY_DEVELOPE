"""Checks of the 12/24 change (demo-day-joint --gate-profile and --sequence), read-only over this directory's runs.
Writes TESTS.json. Runs before this: rescore.py (RESCORE.json) and day_seq.py WJ_r WT SJ SEQ3_r SEQ_NO SEQ_FAULT
(SEQ3, WJ are earlier driver versions, kept and reported, not tested here)."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
SUB = R.parent
RUNS = OUT / 'runs'
ENTRY = SUB / 'scripts/demo-day-joint'
WRAPPER = R / 'demo_prep_005/boot_gate_profile.py'
STANDARD = dict(min_median_pilot_snr_db=23, max_evm_pct=10, max_abs_phase_deg=20)
WEAK = dict(min_median_pilot_snr_db=20, max_evm_pct=14, max_abs_phase_deg=20)
POWER_OFF = '停止後續場次並收尾。收尾完成後請斷電，依手冊冷卻後再以新場重開。'
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def load(p):
    return json.loads(Path(p).read_text())


def run_files(label):
    base = RUNS / label
    post = load(base / 'POST.json')
    boot = (base / 'boot').resolve()
    return base, post, boot


@test
def unchanged_files():
    pins = {'runbooks/p3_p0/boot_gate.py': '64926cae383b5bb127a633b8edb629d5546e8c224346aec6cb73f6eab964d0be',
            'scripts/demo-day': '2871c3da0440bbbdf5f0349e9ced955215116f',
            'scripts/p3-session': '2edde8c190cfcc2d5885537dab6ebfb56ad11cf538949bcdd409a25a6a867188',
            'results/demo_prep_003/demo.py': '8323b8b934d0841bcbf0ec00508f8fa4564a74f33f0a47561f73bb92d94f4122',
            'results/demo_prep_005/demo.py': None, 'results/demo_prep_005/native_joint2/p3_continuous_session':
            'aaa79f1e4bafc23b39b932923ded63a9e42a085e7f39aaeb2bdd49bce062bb36'}
    out = {}
    for rel, pin in pins.items():
        h = hashlib.sha256((SUB / rel).read_bytes()).hexdigest()
        out[rel] = h
        if pin:
            assert h.startswith(pin), (rel, h)
    # demo_prep_005/demo.py: as committed in c67f4faa0a
    head = subprocess.run(['git', 'show', 'c67f4faa0a:HELIX_REALTIME_SISO_ISAC/results/demo_prep_005/demo.py'],
                          cwd=SUB, capture_output=True, check=True).stdout
    assert hashlib.sha256(head).hexdigest() == out['results/demo_prep_005/demo.py']
    status = subprocess.run(['git', 'status', '--porcelain', '--', 'runbooks', 'scripts/demo-day', 'scripts/p3-session',
                             'results/demo_prep_003', 'results/demo_prep_004'], cwd=SUB, capture_output=True, text=True).stdout
    assert status.strip() == '', status
    return out


@test
def wrapper_profiles():
    spec = importlib.util.spec_from_file_location('gp', WRAPPER)
    gp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gp)
    s, w = gp.load_gate('standard'), gp.load_gate('weak-atten')
    assert s.LIMITS == STANDARD and w.LIMITS == WEAK and s.N == w.N == 16
    try:
        gp.load_gate('direct0')
        raise AssertionError('unknown profile accepted')
    except ValueError:
        pass
    return dict(standard=s.LIMITS, weak_atten=w.LIMITS)


@test
def rescore():
    r = load(OUT / 'RESCORE.json')
    assert r['verdict'] == 'PASS' and not r['mismatches'] and r['boots'] == 30
    assert r['standard_equal_to_original'] and r['rescore_equal_to_stored_within_1e_9']
    for boot, want in r['expected_weak'].items():
        assert r['rows'][boot]['weak_atten'] == want and r['rows'][boot]['stored'] == r['rows'][boot]['standard']
    assert all(row['standard'] == row['stored'] for row in r['rows'].values())
    flips = sorted(b for b, row in r['rows'].items() if row['standard'] != row['weak_atten'])
    return dict(boots=r['boots'], standard_flips_to_weak_pass=flips,
                named={b: r['rows'][b]['weak_atten'] for b in r['expected_weak']})


@test
def cli_guards():
    cases = {
        'sequence_conducted': (['--sequence', 'joint,tdm', '--mode', 'conducted'], '--sequence is only for --mode ota / ota-offline'),
        'sequence_offline': (['--sequence', 'joint', '--mode', 'offline'], '--sequence is only for --mode ota / ota-offline'),
        'sequence_and_schedule': (['--sequence', 'joint', '--schedule', 'tdm', '--mode', 'ota'], 'not both'),
        'sequence_item': (['--sequence', 'joint,bogus', '--mode', 'ota'], 'comma-separated joint|tdm'),
        'sequence_long': (['--sequence', ','.join(['joint'] * 11), '--mode', 'ota'], 'comma-separated joint|tdm'),
        'profile': (['--schedule', 'joint', '--mode', 'ota', '--gate-profile', 'direct0'], '--gate-profile standard|weak-atten'),
        'fault_real': (['--sequence', 'joint,tdm', '--mode', 'ota', '--shim-fault-run', '2'], 'loopback test option'),
        'fault_single': (['--schedule', 'joint', '--mode', 'ota-offline', '--shim-fault-run', '1'], 'loopback test option'),
        'bogus_mode': (['--schedule', 'joint', '--mode', 'bogus'], '--mode conducted|ota|offline|ota-offline'),
        'no_schedule': (['--mode', 'offline'], '--schedule joint|tdm is required'),
    }
    out = {}
    for name, (args, text) in cases.items():
        p = subprocess.run([sys.executable, '-B', str(ENTRY), *args, '--image', 'P3PDUA_A2'], capture_output=True,
                           text=True, timeout=60, stdin=subprocess.DEVNULL)
        assert p.returncode == 2 and text in p.stderr, (name, p.returncode, p.stderr[-300:])
        out[name] = p.returncode
    return out


def single(label, schedule, profile):
    base, post, boot = run_files(label)
    root = Path(post['roots'][0])
    gate = load(boot / 'BOOT_GATE/BOOT_GATE.json')
    score = load(boot / 'BOOT_GATE/S4_SCORE.json')
    summary = (boot / 'SUMMARY.md').read_text()
    r = load(root / 'TDM_RECEIPT.json')
    cfg = load(root / 'TDM_CONFIG.json')
    limits = WEAK if profile == 'weak-atten' else STANDARD
    stats = 'SEPARATE_NOT_IN_STANDARD_BOOT_STATISTICS' if profile == 'weak-atten' else 'STANDARD'
    assert post['rc'] == 0 and (base / 'SHA256SUMS_CHECK.txt').read_text().startswith('rc=0')
    assert gate['verdict'] == 'PASS' and gate['gate_profile'] == profile and gate['gate_limits'] == limits
    assert gate['gate_statistics'] == stats and score['gate_profile'] == profile and score['limits'] == limits
    assert f'開機門檻 {profile}（' in summary and 'RX enabled after False' in summary and 'Serve RESTORED' in summary
    assert r['end_reason'] == 'SECONDS_LIMIT' and r['status'] != 'FAULT' and cfg['schedule'] == schedule
    assert not (boot / 'SEQUENCE.json').exists()
    p = post['phone'][0]
    assert p['pair'] == 200 and p['camera'][0] == 200
    return dict(end=r['end_reason'], jpeg=r['jpeg_frames'], rd=r['rd_maps'], gate=gate['verdict'], profile=profile)


@test
def weak_atten_joint():
    return single('WJ2', 'joint', 'weak-atten')


@test
def weak_atten_tdm():
    return single('WT', 'tdm', 'weak-atten')


@test
def standard_default():
    return single('SJ', 'joint', 'standard')


@test
def sequence_three():
    base, post, boot = run_files('SEQ3_r')
    seq = load(boot / 'SEQUENCE.json')
    summary = (boot / 'SUMMARY.md').read_text()
    assert post['rc'] == 0 and (base / 'SHA256SUMS_CHECK.txt').read_text().startswith('rc=0')
    assert seq['sequence'] == ['joint', 'tdm', 'joint'] and seq['end'] == 'ALL_RUNS_ENDED' and len(post['roots']) == 3
    assert seq['total_disk_mib'] == 3 * seq['per_session_disk_mib']
    assert [q['answer'] for q in seq['questions']] == ['yes', 'yes']
    runs = seq['runs']
    for r, schedule in zip(runs, ('joint', 'tdm', 'joint')):
        assert r['schedule'] == schedule and r['outcome'] == 'ENDED' and r['end_reason'] == 'SECONDS_LIMIT'
        assert 0 < r['started_s_since_boot'] < r['rf_authorized_start_s_since_boot'] < r['ended_s_since_boot']
        cfg = load(Path(r['root']) / 'TDM_CONFIG.json')
        assert cfg['schedule'] == schedule and bool(cfg.get('joint')) == (schedule == 'joint')
        assert str(load(Path(r['root']) / 'p3_run/P3_SESSION_RECEIPT.json')['rx_enabled_after']).lower() == 'false'
    assert runs[0]['ended_s_since_boot'] <= runs[1]['started_s_since_boot'] and runs[1]['ended_s_since_boot'] <= runs[2]['started_s_since_boot']
    for n in (1, 2):
        assert runs[n - 1]['between'] == 'RX_OFF_TRACK_ON'
        t = load(boot / f'A2_TRACK_ON_after_run{n:02}.json')
        assert t['verdict'] == 'PASS' and t['after']['applied'] == dict(enable=True, k=2)
    # once per boot: recorders, gate, TRACK ON, swap
    rec = load(boot / 'RECORDERS.json')
    assert rec['uart']['exit'] in (0, -2, 130) and rec['pcap']['exit'] in (0, -2, 130)
    assert load(boot / 'SWAP.json')['answer'] == 'yes' and load(boot / 'A2_TRACK_AUTH.json')['answer'] == 'yes'
    log = (base / 'demo.log').read_text(errors='replace')
    assert log.count('A2 TRACK 將設為 ON') == 1 and log.count('換好後輸入 yes') == 1 and log.count('UART、tcpdump 已就緒') == 1
    # Serve 8443 kept through sessions 2, 3 (the single added entry), removed once at the end
    setup = boot / 'phone_serve'
    added = load(setup / 'added.json')
    for n in (2, 3):
        assert load(setup / f'run{n:02}_pre.json') == added == load(setup / f'run{n:02}_added.json')
    assert load(setup / 'restored.json') == load(setup / 'before.json')
    # V3 of session 3 (built by v3_command) equals session 1 (built by demo-day's v3) except the run id
    a, b = (load(Path(runs[i]['root']) / 'TDM_CONFIG.json') for i in (0, 2))
    assert sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) == ['run_id']
    # SUMMARY: one section per session, each with its own reason line and profile
    assert summary.count('## 第 ') == 3 and summary.count('開機門檻 standard（') == 4 and summary.count('RX enabled after False') == 3
    # phone: re-paired through 8443 in each session; the previous session's token is refused
    phone = post['phone']
    assert [p['pair'] for p in phone] == [200] * 3 and all(p['camera'][0] == 200 for p in phone)
    assert [p.get('previous_token', [None])[0] for p in phone] == [None, 401, 401]
    assert all(p['stream'].get('200', 0) > 30 for p in phone)
    jpeg = [load(Path(r['root']) / 'TDM_RECEIPT.json')['jpeg_frames'] for r in runs]
    return dict(times=[(r['started_s_since_boot'], r['ended_s_since_boot']) for r in runs], jpeg=jpeg,
                disk=[seq['per_session_disk_mib'], seq['total_disk_mib']], phone=[p['stream'] for p in phone])


@test
def sequence_no_before_second():
    base, post, boot = run_files('SEQ_NO')
    seq = load(boot / 'SEQUENCE.json')
    assert post['rc'] == 0 and (base / 'SHA256SUMS_CHECK.txt').read_text().startswith('rc=0')
    assert seq['end'] == 'OPERATOR_NO_BEFORE_RUN_2' and len(seq['runs']) == 1 and len(post['roots']) == 1
    assert [q['answer'] for q in seq['questions']] == ['no'] and seq['runs'][0]['outcome'] == 'ENDED'
    summary = (boot / 'SUMMARY.md').read_text()
    assert POWER_OFF not in summary and 'Serve RESTORED' in summary and 'RX enabled after False' in summary
    return dict(end=seq['end'], runs=len(seq['runs']))


@test
def sequence_fault_stops():
    base, post, boot = run_files('SEQ_FAULT')
    seq = load(boot / 'SEQUENCE.json')
    log = (base / 'demo.log').read_text(errors='replace')
    summary = (boot / 'SUMMARY.md').read_text()
    assert post['rc'] != 0 and (base / 'SHA256SUMS_CHECK.txt').read_text().startswith('rc=0')
    assert seq['end'] == 'STOPPED_IN_RUN_2' and len(seq['runs']) == 2 and len(post['roots']) == 2
    assert seq['runs'][1]['status'] == 'FAULT' and seq['runs'][1]['outcome'] == 'STOPPED'
    assert log.count('準備第') == 1 and '準備第 3 場' not in log and post['unused_plan'] == ['yes']
    assert POWER_OFF in summary and POWER_OFF in log and 'Serve RESTORED' in summary
    assert not post['natives_after']
    term = load(Path(seq['runs'][1]['root']) / 'p3_run/P3_SESSION_RECEIPT.json')
    assert str(term['rx_enabled_after']).lower() == 'false'
    return dict(end=seq['end'], run2=seq['runs'][1]['end_reason'])


def main():
    results = []
    for fn in TESTS:
        try:
            results.append(dict(test=fn.__name__, verdict='PASS', detail=fn()))
        except Exception as exc:
            results.append(dict(test=fn.__name__, verdict='FAIL', detail=f'{type(exc).__name__}: {exc}',
                                traceback=traceback.format_exc()))
        print(results[-1]['verdict'], fn.__name__, flush=True)
    passed = sum(r['verdict'] == 'PASS' for r in results)
    (OUT / 'TESTS.json').write_text(json.dumps(dict(passed=passed, failed=len(results) - passed, tests=results),
                                               indent=2, ensure_ascii=False) + '\n')
    print(passed, 'passed', len(results) - passed, 'failed')
    return int(passed != len(results))


if __name__ == '__main__':
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    sys.exit(main())
