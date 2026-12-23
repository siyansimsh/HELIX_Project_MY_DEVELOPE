"""Joint V1 checks on the loopback sessions under runs/ (no board, no RF, no MATLAB). Plain runner (no pytest here).

Usage: test_joint.py   ->  prints PASS/FAIL per test, writes TESTS.json (one row per test, with its detail).
Sessions used: runs/INJ (injections), runs/J1, J2 (joint A/B), runs/T1, T2 (tdm A/B), runs/RENEW, runs/CRC5.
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
}
UNCHANGED_DIRS = ['results/demo_prep_003', 'results/demo_prep_004', 'results/ota_demo_001/native_a2', 'results/demo_prep_002',
                  'results/demo_prep_002b', 'results/demo_prep_002c', 'results/demo_prep_002d', 'results/demo_prep_001',
                  'results/demo_prep_001/web']
TRACKED = ['scripts/demo-day', 'scripts/demo-day-deferred', 'src/helix_isac']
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


if __name__ == '__main__':
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    path = OUT / 'TESTS.json'
    summary = dict(passed=sum(r['verdict'] == 'PASS' for r in RESULTS), failed=sum(r['verdict'] == 'FAIL' for r in RESULTS),
                   tests=RESULTS)
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(summary['passed'], 'passed', summary['failed'], 'failed', flush=True)
    sys.exit(1 if summary['failed'] else 0)
