"""Re-run Codex's ps_context_combined_tb (prep 007 plan) with the HPM1 fix.

Codex's run_combined_007.py is bound to results/rx_context_combined_007 and to
the 2026-11-16 source identity, so it cannot be re-used verbatim. This driver
keeps its COMMAND_PLAN, tcl template, archived actor and analysis, and changes
only (a) the result root and (b) the HPM1 fabric source in the RTL compile,
which now points at src/.../ps_control_fabric.sv (startup_armed fix). It does
not register processes in state/runtime and never touches hardware.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, desc, now, sha256, write_json

STAGE = RESULTS / 'rx_context_combined_execution_preparation_007'
ARCHIVE = RESULTS / 'rx_context_combined_execution_preparation_003/source_archive'
OLD_FABRIC = ARCHIVE / 'src/helix_isac/transport/rtl/ps_control_fabric.sv'
NEW_FABRIC = SUB / 'src/helix_isac/transport/rtl/ps_control_fabric.sv'
ROOT = RESULTS / 'ps_hpm1_init0_combined_001'
REFERENCE = RESULTS / 'rx_context_combined_007'
PY = '/usr/bin/python3.10'   # runtime pinned by the prep-007 driver
WALL = 21600


def pinned(d):
    p = Path(d['path']); assert sha256(p) == d['sha256'], f'pin changed: {p}'; return p


def step(name, argv, env=None):
    folder = ROOT / name; folder.mkdir()
    write_json(folder / 'COMMAND.json', dict(argv=argv, cwd=str(ROOT / 'work')))
    t0 = time.monotonic()
    with open(folder / 'stdout', 'wb') as o, open(folder / 'stderr', 'wb') as e:
        rc = subprocess.run(argv, cwd=ROOT / 'work', stdout=o, stderr=e, stdin=subprocess.DEVNULL, env=env).returncode
    text = (folder / 'stdout').read_text(errors='replace') + (folder / 'stderr').read_text(errors='replace')
    row = dict(name=name, returncode=rc, wall_s=round(time.monotonic() - t0, 1), stdout=desc(folder / 'stdout'), stderr=desc(folder / 'stderr'))
    if rc or 'ERROR:' in text or '\nFatal:' in text:
        raise RuntimeError(f'{name} failed rc={rc}: {text[-1500:]}')
    return row


def main():
    prep = json.loads(pinned(dict(path=str(STAGE / 'PREPARATION.json'), sha256=sha256(STAGE / 'PREPARATION.json'))).read_text())
    plan = json.loads(pinned(prep['command_plan']).read_text())
    assert sha256(OLD_FABRIC) == 'de7a8d9c984601a8f0aa0b132214fcc0f42a8ce9befb4a1395629d500aa7080c'  # = git HEAD before the fix
    ROOT.mkdir(exist_ok=False); (ROOT / 'work').mkdir()
    receipt = dict(status='RUNNING', started=now(), preparation=desc(STAGE / 'PREPARATION.json'), command_plan=prep['command_plan'],
                   replaced=dict(old=desc(OLD_FABRIC), new=desc(NEW_FABRIC)), steps=[], reference_root=str(REFERENCE),
                   hardware_accessed=False, rf_operations=0)
    write_json(ROOT / 'RECEIPT.json', receipt)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH=os.pathsep.join([str(ARCHIVE / 'src'), str(ARCHIVE / 'tests'), str(SUB.parent)]))
    try:
        for item in prep['runtime_files']:
            target = ROOT / item['name']; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(pinned(item['pin']).read_bytes())
        swapped = 0
        for c in plan['commands']:
            argv = [str(NEW_FABRIC) if a == str(OLD_FABRIC) else a for a in c['argv']]
            swapped += sum(a == str(NEW_FABRIC) for a in argv)
            receipt['steps'].append(step(c['name'], argv))
        assert swapped == 1, swapped
        epoch = time.monotonic_ns()
        tcl = ROOT / 'native.tcl'
        tcl.write_text((STAGE / 'native_runall_007.tcl.in').read_text().replace('@ROOT@', str(ROOT))
                       .replace('@PROJECT@', str(SUB)).replace('@EPOCH@', str(epoch)))
        peers = {}
        for name, argv in (('native_simulate', [prep['tools']['xsim']['launcher']['path'], 'ps_context_combined_sim', '--tclbatch', str(tcl)]),
                           ('c_actor', [PY, prep['actor']['path'], str(ROOT)])):
            folder = ROOT / name; folder.mkdir()
            write_json(folder / 'COMMAND.json', dict(argv=argv, cwd=str(ROOT / 'work')))
            peers[name] = (subprocess.Popen(argv, cwd=ROOT / 'work', stdout=open(folder / 'stdout', 'wb'), stderr=open(folder / 'stderr', 'wb'),
                                            stdin=subprocess.DEVNULL, env=env, start_new_session=True), time.monotonic())
        deadline = time.monotonic() + WALL; reason = None
        while any(p.poll() is None for p, _ in peers.values()):
            failed = (ROOT / 'work/MODEL_FAILED').exists() or any(p.poll() not in (None, 0) for p, _ in peers.values())
            if reason is None and (failed or time.monotonic() > deadline):
                reason = 'peer_failure' if failed else 'wall_deadline'
                write_json(ROOT / 'STOP_REQUEST.json', dict(reason=reason)); (ROOT / 'work/BRIDGE_EXIT').write_bytes(b'cooperative stop\n')
            time.sleep(1)
        for name, (p, t0) in peers.items():
            receipt['steps'].append(dict(name=name, returncode=p.returncode, wall_s=round(time.monotonic() - t0, 1),
                                         stdout=desc(ROOT / name / 'stdout'), stderr=desc(ROOT / name / 'stderr')))
        if reason:
            raise RuntimeError('peers stopped: ' + reason)
        out = (ROOT / 'native_simulate/stdout').read_text(errors='replace')
        assert 'RESULT PASS ps_context_combined_tb' in out, 'native model ended without final PASS'
        assert (ROOT / 'work/MODEL_DONE').read_bytes() == b'CLEAN_FINAL\n' and not (ROOT / 'work/MODEL_FAILED').exists()
        receipt['steps'].append(step('analyze_native', [PY, prep['analysis']['path'], str(ROOT)], env=env))
        qa = json.loads((ROOT / 'QA.json').read_text())
        assert qa['status'] == 'PASS_SAME_HSC_HFS_HMS_FULL_SDK_TX_GUARDED_CONTEXT_RX_COEXISTENCE_MODEL'
        ref = json.loads((REFERENCE / 'QA.json').read_text())
        receipt['comparison'] = dict(counts_identical=qa.get('counts') == ref.get('counts'),
                                     counts_diff={k: (ref['counts'].get(k), v) for k, v in qa['counts'].items() if ref['counts'].get(k) != v},
                                     received_grid_identical=sha256(ROOT / 'RECEIVED_GRID.bin') == sha256(REFERENCE / 'RECEIVED_GRID.bin'),
                                     rx_banks_identical=[sha256(ROOT / f'RX_BANK_{i}.bin') == sha256(REFERENCE / f'RX_BANK_{i}.bin') for i in (1, 2, 3)])
        receipt.update(status=qa['status'], qa=desc(ROOT / 'QA.json'), finished=now())
    except BaseException as e:  # noqa: BLE001
        receipt.update(status='FAILED', failure=f'{type(e).__name__}: {e}', finished=now())
        write_json(ROOT / 'RECEIPT.json', receipt); raise
    write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['comparison'])


if __name__ == '__main__':
    main()
