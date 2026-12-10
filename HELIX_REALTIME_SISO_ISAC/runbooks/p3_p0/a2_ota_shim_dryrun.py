"""Zero-RF rehearsal of the A2 OTA order in A2_ONBOARD.md section 「A2 OTA」.

  1 card: card_offline.py's put/restore chain started from the card as tonight's P3PDUA session left
    it (results/p3_card_p3pdua_20261210_001), on a scratch copy; no card, no sudo
  2 conducted gate: boot_gate.py score of the archived A2 S4 (results/p3_lab_20261210_P3PDUA_A2_boot1),
    written as a shim boot dir with the K1 fixture
  3 a2_track read OFF / set ON while nothing listens on UDP 10000 and no native runs
    (loopback TRACK_CFG model test_a2_track.A2Model, not the board)
  4 antenna swap: not testable offline; the gate acceptance of demo.py --ota --image P3PDUA_A2
    --boot-dir is exercised up to the point where it would ask the wiring questions
  5 three demo.py --ota --image P3PDUA_A2 --windows 64 shim sessions (OFF, WALK, OFF)
  6 a2_track read --expect on
  7 card restore: covered by step 1's restore/put checks

Only localhost: the shim's P3 emulator binds ephemeral ports on 127.0.0.1, never 10000-10002.
"""
import argparse
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
sys.path.insert(0, str(HERE))
from test_a2_track import A2Model

PY = '/home/lab609/.venv/bin/python3'
FIXTURE = SUB / 'tests/fixtures/a2_offline_K1.json'
A2_BOOT = SUB / 'results/p3_lab_20261210_P3PDUA_A2_boot1'
CARD_START = 'p3_card_p3pdua_20261210_001'
DEMO = SUB / 'results/demo_prep_003/demo.py'
A2_OTA = SUB / 'results/a2_host_001/ota/BUILD_RECEIPT.json'
GEOMETRY = '雙 VERT2450 直接接板約 13 cm（乾跑）'

PROBE = r'''
import importlib.machinery, importlib.util, json, sys
from pathlib import Path
from unittest.mock import patch
demo_dir = Path(sys.argv[1]); sys.path.insert(0, str(demo_dir))
loader = importlib.machinery.SourceFileLoader('demo_probe', str(demo_dir / 'demo.py'))
spec = importlib.util.spec_from_loader('demo_probe', loader); m = importlib.util.module_from_spec(spec); loader.exec_module(m)
class Accepted(Exception): pass
def stop(path): raise Accepted(str(path))
out = {}
with patch.object(m, 'checked', stop), patch.object(sys.stdin, 'isatty', lambda: True):
    try:
        m.run(m.parser().parse_args(sys.argv[3:]))
        out = dict(result='RAN')
    except Accepted:
        out = dict(result='GATE_ACCEPTED')
    except ValueError as exc:
        out = dict(result='REFUSED', error=str(exc))
out['root_created'] = Path(sys.argv[2]).exists()
print(json.dumps(out))
'''


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def udp_10000():
    rows = subprocess.run(['ss', '-uanp'], capture_output=True, text=True).stdout.splitlines()
    return [r for r in rows if any(f':{p} ' in r for p in (10000, 10001, 10002))]


def natives():
    rows = subprocess.run(['ps', '-eo', 'pid,args'], capture_output=True, text=True).stdout.splitlines()
    return [r.strip() for r in rows if 'p3_continuous_session' in r]


def track(model, out, *args):
    p = subprocess.run([PY, '-B', str(HERE / 'a2_track.py'), *args, '--output', str(out), '--host', '127.0.0.2',
                        '--board', '127.0.0.1', '--port', str(model.port), '--timeout', '1'],
                       capture_output=True, text=True)
    return dict(argv=list(args), returncode=p.returncode, stdout=p.stdout.strip(), receipt=str(out),
                verdict=read(out)['verdict'] if out.exists() else None)


def card_chain(out, work):
    """card_offline.py main() with its start session switched to tonight's P3PDUA card session."""
    cm = module('card_offline_ota', SUB / 'results/a2_onboard_prep_001/card_offline.py')
    cm.L7 = CARD_START
    argv = sys.argv
    sys.argv = ['card_offline.py', '--work', str(work), '--output', str(out)]
    try:
        rc = cm.main()
    finally:
        sys.argv = argv
    return rc


def probe(out_dir, boot, image_gate, label):
    """demo.py run() with --boot-dir: stop at the first step after the gate identity check."""
    root = out_dir / f'probe_{label}'
    p = subprocess.run([PY, '-B', '-c', PROBE, str(DEMO.parent), str(root), str(root), '--ota', '--boot-dir', str(boot),
                        '--image', image_gate, '--windows', '64', '--seconds', '120', '--ota-geometry', GEOMETRY],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd=SUB)
    try:
        res = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        res = dict(result='ERROR', stderr=p.stderr[-800:])
    return res


def session(out_dir, label, seconds):
    root = out_dir / label
    with (out_dir / f'{label}.stdout').open('x') as log:
        p = subprocess.run([PY, '-B', str(DEMO), str(root), '--ota', '--image', 'P3PDUA_A2', '--windows', '64',
                            '--seconds', str(seconds), '--sense-every', '1', '--keep', '1', '--port', '0',
                            '--ota-geometry', GEOMETRY],
                           stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=SUB,
                           env=dict(os.environ, OPENBLAS_NUM_THREADS='1'), timeout=seconds + 300)
    cfg, tdm = read(root / 'TDM_CONFIG.json'), read(root / 'TDM_RECEIPT.json')
    return dict(label=label, returncode=p.returncode, root=str(root), mode=cfg['mode'], image=cfg.get('image'),
                rf_setup=cfg.get('rf_setup'), ota_geometry=cfg.get('ota_geometry'), build=cfg['build'],
                windows=cfg['limits'], end_reason=tdm['end_reason'], rx_enabled_after=tdm['rx_enabled_after'],
                sense=tdm.get('rd_maps'))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output-dir', type=Path, required=True, help='new or existing results directory')
    p.add_argument('--work', type=Path, required=True, help='scratch directory outside the repo')
    p.add_argument('--seconds', type=int, default=15)
    a = p.parse_args()
    out_dir = a.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / 'A2_OTA_SHIM_DRYRUN.json'
    if out.exists():
        raise SystemExit('output exists')
    checks, order = {}, []

    # 1 card chain on a scratch copy of tonight's card session.
    card_json = out_dir / 'CARD_CHAIN_OFFLINE.json'
    checks['card_chain'] = card_chain(card_json, a.work.resolve(strict=True)) == 0
    order.append('card')

    # 2 conducted gate: archived A2 S4 scored into a shim boot dir.
    boot = out_dir / 'boot_shim'
    (boot / 'BOOT_GATE').mkdir(parents=True)
    shutil.copyfile(FIXTURE, boot / 'put_K1.json')
    g = subprocess.run([PY, '-B', str(HERE / 'boot_gate.py'), 'score', str(A2_BOOT / 'BOOT_GATE/S4'),
                        '--output', str(boot / 'BOOT_GATE/S4_SCORE.json')], capture_output=True, text=True)
    score = read(boot / 'BOOT_GATE/S4_SCORE.json')
    archived = read(A2_BOOT / 'BOOT_GATE/BOOT_GATE.json')
    gate = dict(mode='OFFLINE_SHIM', session=archived['session'], verdict=score['verdict'], image=archived['image'],
                boot_sha256=read(FIXTURE)['boot_sha256'], receipt=archived['receipt'],
                source='archived A2 S4 offline score', rf_operations=0)
    (boot / 'BOOT_GATE/BOOT_GATE.json').write_text(json.dumps(gate, indent=2) + '\n')
    checks['gate_score_pass'] = g.returncode == 0 and score['verdict'] == 'PASS'
    checks['gate_identity_a2'] = archived['image'] == 'P3PDUA_A2' and archived['boot_sha256'] == gate['boot_sha256']
    order.append('gate')

    # 3 a2_track while nothing holds UDP 10000-10002 and no native runs.
    before = dict(udp=udp_10000(), natives=natives())
    model = A2Model()
    model.r0, model.r1 = 10392, 30945
    tracks = dict(pre=track(model, boot / 'A2_TRACK_OFF_pre.json', 'read', '--expect', 'off', '--k', '2'),
                  set=track(model, boot / 'A2_TRACK_ON_set.json', 'set', '--mode', 'on', '--k', '2'))
    checks['no_udp_1000x_before_track'] = not before['udp']
    checks['no_native_before_track'] = not before['natives']
    checks['track_pre_off'] = tracks['pre']['verdict'] == 'PASS'
    checks['track_set_on'] = tracks['set']['verdict'] == 'PASS'
    order.append('a2_track_on')

    # 4 demo.py --ota --image P3PDUA_A2 --boot-dir accepts the A2 gate and refuses a P3PDUA one.
    probes = dict(a2=probe(out_dir, boot, 'P3PDUA_A2', 'a2_gate'))
    wrong = out_dir / 'boot_shim_wrong_image'
    shutil.copytree(boot, wrong)
    (wrong / 'BOOT_GATE/BOOT_GATE.json').write_text(json.dumps({**gate, 'image': 'P3PDUA'}, indent=2) + '\n')
    probes['p3pdua_gate'] = probe(out_dir, wrong, 'P3PDUA_A2', 'wrong_gate')
    checks['physical_gate_accepted_for_a2'] = probes['a2']['result'] == 'GATE_ACCEPTED' and not probes['a2']['root_created']
    checks['physical_gate_p3pdua_refused'] = (probes['p3pdua_gate']['result'] == 'REFUSED'
                                              and probes['p3pdua_gate']['error'] == 'current boot gate/K1 mismatch'
                                              and not probes['p3pdua_gate']['root_created'])
    order.append('gate_probe')

    # 5 OFF, WALK, OFF shim sessions on the A2 OTA native.
    a2_sha = sha(A2_OTA)
    runs = [session(out_dir, label, a.seconds) for label in ('a2_off_w64', 'a2_walk_w64', 'a2_off_w64_r2')]
    for r in runs:
        lb = r['label']
        checks[f'{lb}_exit_0'] = r['returncode'] == 0
        checks[f'{lb}_shim'] = r['mode'] == 'OFFLINE_SHIM'
        checks[f'{lb}_a2_ota_native'] = r['build']['path'] == str(A2_OTA) and r['build']['sha256'] == a2_sha
        checks[f'{lb}_ota_setup'] = r['rf_setup'] == 'VERT2450_OTA' and r['image'] == 'P3PDUA_A2' and r['ota_geometry'] == GEOMETRY
        checks[f'{lb}_stopped'] = r['end_reason'] == 'SECONDS_LIMIT' and str(r['rx_enabled_after']).lower() == 'false'
        checks[f'{lb}_sense'] = bool(r['sense'])
    order.append('ota_sessions')

    # 6 readback.
    tracks['post'] = track(model, boot / 'A2_TRACK_ON_post.json', 'read', '--expect', 'on', '--k', '2')
    model.close()
    checks['track_post_on'] = tracks['post']['verdict'] == 'PASS'
    after = dict(udp=udp_10000(), natives=natives())
    checks['no_udp_1000x_after'] = not after['udp']
    order.append('a2_track_read')

    ota = read(A2_OTA)
    checks['a2_ota_build_physical_ota'] = ota['physical_mode'] == 'PHYSICAL_OTA' and ota['status'] == 'PASS'
    result = dict(schema='A2_OTA_SHIM_DRYRUN_V1', status='PASS' if all(checks.values()) else 'FAIL', checks=checks,
                  scope='OFFLINE_SHIM demo.py, archived A2 S4 offline score, loopback TRACK_CFG model and a scratch '
                        'card copy; no board, no SD card, no RF, no UDP 10000-10002.',
                  not_covered='step 4 (antenna swap with the board powered) and real a2_track on the board',
                  order=order, card_chain=str(card_json), boot=str(boot), gate=gate, gate_probes=probes,
                  a2_track=tracks, sessions=runs, a2_ota_build=dict(receipt=str(A2_OTA), sha256=a2_sha,
                  binary=ota['binary'], physical_mode=ota['physical_mode']),
                  udp_before=before, udp_after=after)
    with out.open('x') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(result['status'], json.dumps({k: v for k, v in checks.items() if not v}) or '{}', flush=True)
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
