"""Joint V1 board-entry checks on the loopback sessions under runs/ (native_joint2; no board, no RF, no MATLAB).
Copied from joint_v1_impl_20261223_001/scripts/test_joint.py (its 12 tests, rerun on the native_joint2 sessions;
unchanged_files extended) plus the tests of this phase (native_build_diff ... segment_analysis).

Usage: test_joint2.py   ->  prints PASS/FAIL per test, writes TESTS.json (one row per test, with its detail).
Sessions used: runs/INJ, J1, J2, T1, T2, RENEW, CRC5, A_*, Q_*, DJ1, DT1, DC1, DC2; runs/AUTH; SEGMENT_VALIDATE.json.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
SUB = R.parent
sys.path.insert(0, str(R / 'demo_prep_005'))
sys.path.insert(0, str(HERE))
import joint  # noqa: E402
import ota_live  # noqa: E402
import viewer  # noqa: E402
from helix_isac.storage import load  # noqa: E402

RUNS = OUT / 'runs'
FIXTURES = sorted((R / 'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))
TODAY = time.mktime(time.strptime('2026-12-23', '%Y-%m-%d'))
# Files this work must not change: SHA-256 known before 12/23 (12/21 prep and earlier receipts) and mtime before 12/23.
PINNED = {
    'results/demo_prep_003/demo.py': '8323b8b934d0841b',
    'results/ota_demo_001/native_a2/p3_continuous_session': '0d2d949920e7fffe',
    'results/demo_prep_003/ota.js': 'b26d37b6ab5779d1',
    'results/demo_prep_001/web/app.js': '6c0211a14326a84b',
    'results/demo_prep_003/viewer.py': 'd563272e8ea39244',
    'results/demo_prep_003/ota_live.py': '5da2e43170ac1222',
    'results/demo_prep_003/lease.js': 'db479b1098a4eaa1',
    'scripts/p3-session': '2edde8c190cfcc2d',
    'scripts/demo-day': '2871c3da0440bbbd',
    'results/a2_host_001/tdm/p3_session_main.cpp': 'd3ec15ebc951b312',
    # Joint V1 of this morning (bbfd07aeb8), kept as built: the board entry uses native_joint2.
    'results/demo_prep_005/native_joint/p3_continuous_session': 'ed0f0b9a82fcf252',
}
UNCHANGED_DIRS = ['results/demo_prep_003', 'results/demo_prep_004', 'results/ota_demo_001/native_a2', 'results/a2_host_001/tdm',
                  'results/demo_prep_002',
                  'results/demo_prep_002b', 'results/demo_prep_002c', 'results/demo_prep_002d', 'results/demo_prep_001',
                  'results/demo_prep_001/web']
TRACKED = ['scripts/demo-day', 'scripts/demo-day-deferred', 'scripts/p3-session', 'src/helix_isac']
RESULTS = []


def test(fn):
    began = time.monotonic()
    try:
        detail = fn()
        RESULTS.append(dict(test=fn.__name__, verdict='PASS', detail=detail, seconds=round(time.monotonic() - began, 3)))
        print('PASS', fn.__name__, flush=True)
    except Exception as exc:
        RESULTS.append(dict(test=fn.__name__, verdict='FAIL', detail=f'{type(exc).__name__}: {exc}',
                            traceback=traceback.format_exc(), seconds=round(time.monotonic() - began, 3)))
        print('FAIL', fn.__name__, exc, flush=True)
    return fn


def events(root):
    return [load(p) for p in sorted((root / 'events').glob('*.json'))]


def session(label):
    root = RUNS / label / 'session'
    if not (root / 'TDM_RECEIPT.json').is_file():
        raise FileNotFoundError(f'{label} session not run')
    return root


@test
def unchanged_files():
    out = {}
    for rel, prefix in PINNED.items():
        h = hashlib.sha256((SUB / rel).read_bytes()).hexdigest()
        assert h.startswith(prefix), rel
        out[rel] = h
    newer = []
    for d in UNCHANGED_DIRS:
        for p in (SUB / d).iterdir():
            if p.is_file() and p.stat().st_mtime >= TODAY:
                newer.append(str(p))
    assert not newer, newer
    diff = subprocess.run(['git', 'diff', '--name-only', '--', *TRACKED], cwd=SUB, capture_output=True, text=True,
                          check=True).stdout.split()
    # Pre-existing working-tree change (12/03, not this work), listed in CLAUDE.md: rd_loop.py.
    assert diff in ([], ['HELIX_REALTIME_SISO_ISAC/src/helix_isac/capture/p3/rd_loop.py']), diff
    return dict(sha256=out, newer_than_12_23=newer, tracked_diff=diff)


@test
def joint_reference_identity():
    root = session('INJ')
    rows, rejected = [], 0
    prev = None
    for e in events(root):
        if e['role'] != 'JOINT':
            continue
        folder = Path(e['receipt']['path']).parent
        ref = joint.joint_reference(root, folder, candidate=e['joint']['waveform'])
        assert ref['waveform_sha256'] == e['joint']['waveform_sha256']
        if prev is not None:
            for wrong in (prev, load(root / 'TDM_CONFIG.json')['waveform']):
                try:
                    joint.joint_reference(root, folder, candidate=wrong)
                except ValueError as exc:
                    assert 'RD reference identity' in str(exc)
                    rejected += 1
                else:
                    raise AssertionError('previous/frame101 reference accepted')
        prev = e['joint']['waveform']
        rows.append(e['number'])
    assert rows and rejected == 2 * (len(rows) - 1)
    return dict(joint_events=len(rows), rejected_wrong_references=rejected)


@test
def bind_joint_matches_decoded_source():
    root = session('INJ')
    config = root / 'TDM_CONFIG.json'
    n = 0
    for p in sorted((root / 'decode_inputs').glob('*.json')):
        index = int(p.stem)
        src, pins = joint.bind_joint(config, index)
        entry = load(p)
        rows = load(root / 'p3_run' / f"Burst_{entry['burst']}" / 'Grid.index.json')['rows']
        assert src.capture_id.endswith(f"_B{entry['burst']}_G1") and src.raw['sha256'] == rows[1]['raw']['sha256']
        assert set(pins) == {'tdm_decode_index', 'tdm_input', 'upstream_grid_receipt', 'grid_ordinal'}
        n += 1
    assert n
    return dict(decoded_sources=n)


@test
def budget_joint_counts():
    with tempfile.TemporaryDirectory(dir='/tmp/claude-1000/s/993947541101/scratchpad') as t:
        root = Path(t)
        limits = dict(seconds=10, sensing_bursts=10, communication_tbs=10, sensing_copies=64, communication_copies=2,
                      total_grids=660)
        deadline = time.monotonic_ns() + 60 * 10**9
        (root / 'LEASE.json').write_text(json.dumps(dict(authorized_seconds=10, deadline_ns=deadline, number=0)))
        b = joint.JointBudget(root, limits)
        b.issued.update(SENSE=3, COMM=3); b.joints = 3
        s = b.read()
        assert s['grids'] == 660 - 3 * 64, s['grids']
        assert b.reason(s, 'JOINT') is None
        b.issued.update(SENSE=3, COMM=10)
        assert b.reason(b.read(), 'JOINT') == 'COMM_QUOTA_EXHAUSTED'
        b.issued.update(SENSE=10, COMM=3)
        assert b.reason(b.read(), 'JOINT') == 'SENSE_QUOTA_EXHAUSTED'
        assert b.native_wait(s, 4, 'JOINT') is None
    return 'grids per JOINT 64; COMM or SENSE exhausted refuses JOINT'


@test
def injection_states():
    root = session('INJ')
    e = {x['name']: x for x in events(root)}
    want = {'JOINT_0003': ('COMPLETE', 'CRC_FAIL', 2, 3), 'JOINT_0004': ('COMPLETE', 'CRC_FAIL', 2, 4),
            'JOINT_0006': ('DEGRADED', 'CRC_PASS', 6, 5), 'JOINT_0008': ('EMPTY', 'EMPTY', 7, 7),
            'JOINT_0010': ('DEGRADED', 'NO_W1', 9, 9), 'JOINT_0012': ('COMPLETE', 'CRC_FAIL', 11, 12)}
    got = {}
    for name, (rd, comm, image, rdb) in want.items():
        x = e[name]
        got[name] = (x['rd_state'], x['comm_state'], x['image_source']['burst'], x['rd_source']['burst'])
        assert got[name] == (rd, comm, image, rdb), (name, got[name])
    consec = [(n, e[n]['crc_policy']['consecutive']) for n in ('JOINT_0003', 'JOINT_0004', 'JOINT_0005', 'JOINT_0006')]
    assert consec == [('JOINT_0003', 1), ('JOINT_0004', 2), ('JOINT_0005', 0), ('JOINT_0006', 0)], consec
    assert 'crc_policy' not in e['JOINT_0008'] and 'crc_policy' not in e['JOINT_0010']
    c5 = load(session('CRC5') / 'TDM_RECEIPT.json')
    assert c5['end_reason'] == 'CONSECUTIVE_CRC_FAILURES' and c5['ota_demo']['crc']['max_consecutive'] == 5
    return dict(states=got, consecutive=consec, crc5=c5['end_reason'])


@test
def renewal_and_stop():
    root = session('RENEW')
    r = load(root / 'TDM_RECEIPT.json')
    names = sorted(p.name for p in (root / 'authorizations').iterdir())
    assert names == ['accepted_1.json', 'declined_2.json', 'initial.json', 'renew_1.json'], names
    assert load(root / 'authorizations/declined_2.json')['decision'] == 'no'
    assert r['status'] == 'STOPPED' and r['end_reason'] == 'CTRL_C'
    assert str(r['rx_enabled_after']).lower() == 'false'
    assert int(r['usage']['limits']['sensing_bursts']) == 100
    return dict(authorizations=names, usage=r['usage']['used'])


def joint_sessions():
    return [l for l in ('J1', 'J2', 'INJ', 'RENEW') if (RUNS / l / 'session/TDM_RECEIPT.json').is_file()]


@test
def adjacent_waveforms_and_jpegs():
    fx = {hashlib.sha256(p.read_bytes()).hexdigest() for p in FIXTURES}
    out = {}
    for label in joint_sessions():
        root = session(label)
        js = [x for x in events(root) if x['role'] == 'JOINT']
        waves = [x['joint']['waveform_sha256'] for x in js]
        assert all(a != b for a, b in zip(waves, waves[1:])), label
        sent = [x['joint']['jpeg_sha256'] for x in js]
        assert set(sent) <= fx, label
        got = [x['frame']['sha256'] for x in js if x.get('delivery') == 'FRAME_COMPLETE']
        for x in js:
            if x.get('delivery') == 'FRAME_COMPLETE':
                assert x['frame']['sha256'] == x['joint']['jpeg_sha256']
                # Same burst for image and RD whenever this burst also produced its RD map (INJ burst 6 did not).
                assert x['same_burst'] == (x.get('rd_delivery') == 'RD_MAP'), (label, x['number'])
        out[label] = dict(joint=len(js), distinct_waveforms=len(set(waves)), distinct_jpegs=len(set(sent)), frames=len(got))
        assert len(set(sent)) >= 3, label
    assert out
    return out


@test
def counting_one_joint_one_tb():
    out = {}
    for label in joint_sessions():
        root = session(label)
        r = load(root / 'TDM_RECEIPT.json')
        evs = events(root)
        nj = sum(x['role'] == 'JOINT' for x in evs)
        ns = sum(x['role'] == 'SENSE' for x in evs)
        used = r['usage']['used']
        native = load(root / 'p3_run/P3_SESSION_RECEIPT.json')['joint']
        import csv
        with (root / 'RF_RESERVATIONS.tsv').open() as s:
            res = list(csv.DictReader(s, delimiter='\t'))
        jr = [x for x in res if x['role'] == 'JOINT']
        assert int(used['joint_bursts']) == int(native['bursts']) == len(jr) == nj, label
        assert int(used['communication_tbs']) == nj and int(used['sensing_bursts']) == nj + ns, label
        assert int(used['total_grids']) == 64 * (nj + ns) and all(x['copies'] == '64' for x in jr), label
        out[label] = dict(joint=nj, fallback_sense=ns, used=used)
    return out


@test
def ota_panel_joint_and_axis():
    root = session('INJ')
    live = ota_live.Live(root)
    evs = events(root)
    v = live.view(len(evs), 'mti_amp', True)
    assert v['range_axis']['label'] == joint.AXIS_LABEL == '相對直達路徑，cΔτ/2，每格 2.87 m，未做絕對校準'
    assert v['rd']['role'] == 'JOINT'
    e = load(root / 'events' / f"{v['rd']['event']:04d}.json")
    assert v['rd']['direct_raw_bin'] == e['direct_path']['raw_bin'] and v['rd']['waveform_sha256'] == e['joint']['waveform_sha256']
    gaps = {row['burst']: row['gap'] for row in v['waterfall']['rows'] if 'gap' in row}
    assert gaps.get(6, '').startswith('INCOMPLETE_APERTURE') and gaps.get(8) == 'EMPTY_BURST' and gaps.get(10, '').startswith('INCOMPLETE')
    taps = {}
    for x in evs:
        if x['role'] == 'JOINT' and x.get('direct_path', {}).get('raw_bin') is not None:
            entry = live.burst(x)
            assert entry['product']['tap'] == x['direct_path']['raw_bin']
            taps[x['number']] = entry['product']['tap']
    return dict(rd_event=v['rd']['event'], gaps=gaps, taps_checked=len(taps))


@test
def tdm_sense_direct_path():
    out = {}
    for label in ('T1', 'T2'):
        if not (RUNS / label / 'session/TDM_RECEIPT.json').is_file():
            continue
        root = session(label)
        live = ota_live.Live(root)
        n = 0
        for x in events(root)[:40]:
            if x['role'] == 'SENSE' and x.get('direct_path', {}).get('raw_bin') is not None:
                assert live.burst(x)['product']['tap'] == x['direct_path']['raw_bin']
                assert x['direct_path']['axis'] == joint.AXIS_LABEL
                n += 1
        assert n
        out[label] = n
    assert out
    return out


@test
def dashboard_http():
    root = session('INJ')
    http = viewer.serve(root, 0)
    t = threading.Thread(target=http.serve_forever, daemon=True); t.start()
    base = f'http://127.0.0.1:{http.server_port}'
    try:
        page = urlopen(base + '/').read().decode()
        assert 'joint-strip' in page and '/joint.js' in page and '直達路徑 ±8 格' in page
        ota = urlopen(base + '/ota.js').read().decode()
        assert 'v.range_axis.label' in ota and "'tap '+m.tap" not in ota
        app = urlopen(base + '/app.js').read().decode()
        assert 'JOINT_RANGE_LABEL=' in app and "'+36 bin'" not in app
        assert urlopen(base + '/joint.js').status == 200
        j3 = json.load(urlopen(base + '/api/joint?event=3'))
        assert j3['same_burst'] is False and j3['image_source']['burst'] == 2 and j3['rd_source']['burst'] == 3
        j5 = json.load(urlopen(base + '/api/joint?event=5'))
        assert j5['same_burst'] is True and j5['image_source']['waveform_sha256'] == j5['rd_source']['waveform_sha256']
        o = json.load(urlopen(base + '/api/ota?event=12'))
        assert o['rd']['role'] == 'JOINT' and o['range_axis']['bin_m'] > 2.87
        s = json.load(urlopen(base + '/api/state?event=5'))
        assert s['frame'] and s['rd']
    finally:
        http.shutdown(); http.server_close()
    return dict(api_joint_3=dict(image=j3['image_source']['burst'], rd=j3['rd_source']['burst']), counts=j5['counts'])


@test
def stages_recorded():
    out = {}
    for label in ('J1', 'T1'):
        if not (RUNS / label / 'session/STAGES.jsonl').is_file():
            continue
        rows = [json.loads(l) for l in (session(label) / 'STAGES.jsonl').open()]
        need = {'JOINT': ('encode_ms', 'upload_ms', 'capture_ms', 'rd_ms', 'decode_ms', 'publish_ms'),
                'SENSE': ('upload_ms', 'capture_ms', 'rd_ms', 'publish_ms'),
                'COMM': ('encode_ms', 'upload_ms', 'capture_ms', 'decode_ms', 'publish_ms')}
        seen = {}
        for r in rows:
            if r['role'] in need and r.get('state') == 'COMPLETE':
                miss = [k for k in need[r['role']] if r.get(k) is None]
                assert not miss, (label, r['event'], miss)
                seen[r['role']] = seen.get(r['role'], 0) + 1
        out[label] = seen
    assert out
    return out


# ---- this phase: authorization binding, conducted entry, quotas, demo-day-joint, wording, segments ----
import csv  # noqa: E402
import re  # noqa: E402
import build_native_joint2 as b2  # noqa: E402
NJ1 = R / 'demo_prep_005/native_joint'
NJ2 = R / 'demo_prep_005/native_joint2'


def reservations(root):
    path = root / 'RF_RESERVATIONS.tsv'
    if not path.is_file():
        return []
    with path.open() as f:
        return list(csv.DictReader(f, delimiter='\t'))


@test
def native_build_diff():
    rec = load(NJ2 / 'BUILD_RECEIPT.json')
    assert rec['variant'] == joint.VARIANT == 'JOINT_V1_A2_AUTH' and rec['physical_modes'] == ['PHYSICAL_OTA', 'PHYSICAL_CONDUCTED']
    assert hashlib.sha256((NJ2 / 'p3_continuous_session').read_bytes()).hexdigest() == rec['binary']['sha256']
    names = sorted(p.name for p in NJ1.iterdir() if p.suffix in ('.cpp', '.hpp', '.inc'))
    assert names == sorted(p.name for p in NJ2.iterdir() if p.suffix in ('.cpp', '.hpp', '.inc'))
    same = [n for n in names if (NJ1 / n).read_bytes() == (NJ2 / n).read_bytes()]
    assert sorted(set(names) - set(same)) == ['p3_session_main.cpp'], same
    text = (NJ1 / 'p3_session_main.cpp').read_text()
    for old, new in b2.AUTH_EDITS:
        text = b2.j1.once(text, old, new)
    assert text == (NJ2 / 'p3_session_main.cpp').read_text()
    conducted = (R / 'a2_host_001/tdm/p3_session_main.cpp').read_text()
    assert b2.CONDUCTED_ENV in conducted and b2.OTA_ENV in (R / 'ota_demo_001/native_a2/p3_session_main.cpp').read_text()
    return dict(binary=rec['binary']['sha256'], edits=len(b2.AUTH_EDITS), identical_files=len(same))


@test
def auth_writer():
    w = load(RUNS / 'AUTH/WRITER_CHECK.json')
    assert w['verdict'] == 'PASS', w['checks']
    import auth_writer
    asked = (RUNS / 'AUTH/W1_joint.prompts.txt').read_text()
    assert all(t in asked for t in auth_writer.draft_texts()) and '重播' not in (RUNS / 'AUTH/W2_tdm.prompts.txt').read_text()
    for name, digest in w['files'].items():
        assert hashlib.sha256((RUNS / 'AUTH' / name).read_bytes()).hexdigest() == digest, name
    return {k: v.get('pass') if isinstance(v, dict) else v for k, v in w['checks'].items()}


@test
def native_auth_binding():
    out = {}
    ok = session('A_OK')
    r = load(ok / 'TDM_RECEIPT.json')
    n = load(ok / 'p3_run/P3_SESSION_RECEIPT.json')
    cfg = load(ok / 'P3_SESSION_CONFIG.json')
    assert r['status'] != 'FAULT' and int(n['joint']['bursts']) > 0 and cfg['authorization']['sha256'] == load(RUNS / 'AUTH/WRITER_CHECK.json')['files']['W1_joint.json']
    out['A_OK'] = dict(status=r['status'], end=r['end_reason'], joint_bursts=n['joint']['bursts'])
    for label in ('A_JT', 'A_TJ', 'A_R16', 'A_V0'):
        root = session(label)
        r = load(root / 'TDM_RECEIPT.json')
        log = (root / 'native.log').read_text()
        auth = Path(load(root / 'P3_SESSION_CONFIG.json')['authorization']['path'])
        assert r['status'] == 'FAULT' and 'P3C_STOP_BEFORE_BOARD: JOINT_AUTH_MISMATCH' in log, (label, r.get('first_error'), log[-300:])
        assert not reservations(root) and not (root / 'p3_run/P3_SESSION_RECEIPT.json').exists()
        assert not (root / 'p3_run/AUTHORIZATION_CLAIM.json').exists() and not Path(str(auth) + '.consumed').exists()
        out[label] = dict(status=r['status'], native=log.strip().splitlines()[-1], reservations=0)
    return out


@test
def quota_end():
    out = {}
    # COMM: V3 bounds are COMM = SENSE = seconds and a loopback COMM TB takes more than 1 s, so the COMM quota
    # does not run out before the deadline. Q_COMM (1 TB per JPEG) and Q_COMM2 (2 TBs per JPEG) are kept as
    # observations (normal SECONDS_LIMIT end, below the quota); Q_COMM3 (COMM quota 12 through comm_quota_shim.py)
    # is refused by native before the board. The Host decision COMM_QUOTA_EXHAUSTED is covered by
    # demo_prep_003/test_role_budget.py (run below) and joint_budget() above (JOINT refused when COMM is used up).
    for label, role in (('Q_SENSE', 'sensing_bursts'), ('Q_COMM', None), ('Q_COMM2', None), ('Q_JOINT', 'sensing_bursts')):
        root = session(label)
        r = load(root / 'TDM_RECEIPT.json')
        used, limits = r['usage']['used'], r['usage']['limits']
        assert r['status'] != 'FAULT' and str(r['rx_enabled_after']).lower() == 'false', (label, r.get('first_error'))
        if role:
            assert int(used[role]) == int(limits[role]), (label, used, limits)
        n = load(root / 'p3_run/P3_SESSION_RECEIPT.json')
        last = max(int(x['burst']) for x in reservations(root))
        res = reservations(root)
        assert len(res) == last and int(used['total_grids']) == sum(int(x['copies']) for x in res), label
        row = dict(status=r['status'], end=r['end_reason'], used=used, native_status=n['status'])
        if label == 'Q_JOINT':
            ev = events(root)
            nj = sum(e['role'] == 'JOINT' for e in ev)
            nf = sum(e['role'] == 'SENSE' and bool(e.get('joint_fallback')) for e in ev)
            assert nj + nf == int(used['sensing_bursts']) and int(used['communication_tbs']) == nj < int(limits['communication_tbs'])
            sched = [json.loads(l) for l in (root / 'ROLE_SCHEDULER.jsonl').open()] if (root / 'ROLE_SCHEDULER.jsonl').is_file() else []
            row.update(joint=nj, fallback=nf, joint_refused=sum(x.get('reason') == 'SENSE_QUOTA_EXHAUSTED' and x.get('role') == 'JOINT' for x in sched))
        out[label] = row
    q3 = session('Q_COMM3')
    log = (q3 / 'native.log').read_text().strip().splitlines()[-1]
    assert log == 'P3C_STOP_BEFORE_BOARD: V3_TIME_AND_ROLE_BOUNDS', log
    assert not (q3 / 'p3_run').exists() and not (q3 / 'RF_RESERVATIONS.jsonl').exists()
    out['Q_COMM3'] = dict(native=log, p3_run=False)
    env = dict(os.environ, TMPDIR='/tmp/claude-1000/s/993947541101/scratchpad')
    rb = subprocess.run([sys.executable, '-B', 'test_role_budget.py'], cwd=R / 'demo_prep_003', env=env, capture_output=True, text=True)
    assert rb.returncode == 0, rb.stderr[-400:]
    out['test_role_budget'] = rb.stdout.strip()
    return out


def day(label):
    base = RUNS / label
    post = load(base / 'POST.json')
    check = (base / 'SHA256SUMS_CHECK.txt').read_text()
    summary = (base / 'boot/SUMMARY.md').read_text()
    root = base / 'session'
    r = load(root / 'TDM_RECEIPT.json')
    return base, post, check, summary, root, r


@test
def demo_day_joint_runs():
    out = {}
    want = dict(DJ1=('joint', 'ota-offline'), DT1=('tdm', 'ota-offline'), DC1=('joint', 'offline'), DC2=('tdm', 'offline'))
    for label, (schedule, mode) in want.items():
        base, post, check, summary, root, r = day(label)
        cfg = load(root / 'TDM_CONFIG.json')
        log = (base / 'demo.log').read_text(errors='replace')
        assert post['rc'] == 0 and check.startswith('rc=0') and 'Serve RESTORED' in summary and 'RX enabled after False' in summary, label
        assert cfg['schedule'] == schedule and bool(cfg.get('joint')) == (schedule == 'joint') and cfg['mode'] == 'OFFLINE_SHIM'
        assert cfg['rf_setup'] == ('VERT2450_OTA' if mode == 'ota-offline' else 'CONDUCTED_10DB') and cfg['dashboard'] == 'OTA_PANELS'
        assert cfg['build']['path'].endswith('demo_prep_005/native_joint2/BUILD_RECEIPT.json') and r['status'] != 'FAULT'
        assert int(load(root / 'P3_SESSION_CONFIG.json')['tdm']['sensing_copies']) == 64
        if mode == 'offline':
            # V3's own questionnaire (demo.py shim precheck) carries the schedule's wording.
            if schedule == 'joint':
                assert '同一個 TB 在一個 burst 內重播 64 次' in log and '預演：整場最多' in log, label
            else:
                assert '預演 ' + str(load(root / 'authorizations/initial.json')['seconds']) + ' 秒，SENSE/COMM' in log and '重播' not in log
        out[label] = dict(end=r['end_reason'], jpeg=r['jpeg_frames'], rd=r['rd_maps'], joint=r.get('joint'),
                          sha256sums=check.split()[0], wall_s=round(post['wall_s'], 1))
    return out


@test
def mode_guard():
    entry = SUB / 'scripts/demo-day-joint'
    p = subprocess.run(['/home/lab609/.venv/bin/python3', '-B', str(entry), '--schedule', 'joint', '--mode', 'bogus'],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    q = subprocess.run(['/home/lab609/.venv/bin/python3', '-B', str(entry), '--mode', 'offline'],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    text = entry.read_text()
    m = re.search(r"MODES = \((.*?)\)", text)
    assert p.returncode == 2 and '--mode conducted|ota|offline|ota-offline' in p.stderr
    assert q.returncode == 2 and '--schedule joint|tdm is required' in q.stderr
    assert m and m.group(1) == "'conducted', 'ota', 'offline', 'ota-offline'" and 'only --mode ota-offline' not in text
    return dict(bogus=p.returncode, no_schedule=q.returncode, modes=m.group(1), note='conducted / ota not executed (no board)')


@test
def dashboard_wording():
    out = {}
    for label, joint_schedule in (('DC1', True), ('DC2', False), ('J1', True), ('T1', False)):
        root = session(label)
        http = viewer.serve(root, 0)
        t = threading.Thread(target=http.serve_forever, daemon=True); t.start()
        base = f'http://127.0.0.1:{http.server_port}'
        try:
            page = urlopen(base + '/').read().decode()
            lease = urlopen(base + '/lease.js').read().decode()
            ota = urlopen(base + '/ota.js').read().decode()
        finally:
            http.shutdown(); http.server_close()
        assert 'class="board ota4"' in page and page.count('id="joint-strip"') == 1 and page.count('/ota.js') == 1, label
        assert lease.startswith(f'window.JOINT_SCHEDULE={json.dumps(joint_schedule)};') and ota.startswith(f'window.JOINT_SCHEDULE={json.dumps(joint_schedule)};')
        assert "'同一個 TB 重播 '+window.JOINT_REPLAYS+' 次" in lease and '個 burst（JOINT 與備援 SENSE）' in ota
        assert ('每個 burst（JOINT 與備援 SENSE）直達路徑的 Doppler 剖面' in page) == joint_schedule, label
        assert ('每個 SENSE burst 直達 tap 的 Doppler 剖面' in page) == (not joint_schedule), label
        out[label] = dict(joint=joint_schedule, replays=re.search(r'JOINT_REPLAYS=(\w+)', lease).group(1))
    return out


@test
def segment_analysis():
    v = load(OUT / 'SEGMENT_VALIDATE.json')
    assert v['verdict'] == 'PASS', v
    out = dict(validate=dict(bursts=v['bursts'], max_rel=v['max_relative_difference'], contrast=v['contrast_db']))
    for label in ('T1', 'J1', 'T2', 'J2', 'T3', 'J3'):
        seg = load(OUT / 'segments' / label / 'SEGMENTS.json')
        assert seg['definition_sha256'] == hashlib.sha256((HERE / 'segment_rd.py').read_bytes()).hexdigest()
        assert all(seg['segments'][k]['bursts'] > 0 for k in 'ABC') and set(seg['contrasts']) == {'B_minus_A', 'B_minus_C', 'C_minus_A', 'B_minus_AC'}
        assert 'FALLBACK_SENSE' not in seg['excluded'] or label.startswith('J')
        out[label] = {k: seg['segments'][k]['bursts'] for k in 'ABC'} | dict(excluded=seg['excluded'])
    return out


if __name__ == '__main__':
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    path = OUT / 'TESTS.json'
    summary = dict(passed=sum(r['verdict'] == 'PASS' for r in RESULTS), failed=sum(r['verdict'] == 'FAIL' for r in RESULTS),
                   tests=RESULTS)
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(summary['passed'], 'passed', summary['failed'], 'failed', flush=True)
    sys.exit(1 if summary['failed'] else 0)
