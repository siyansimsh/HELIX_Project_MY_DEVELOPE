"""Rebuild A: resynthesize the PFS1 and HPM1 children from board/ + the board/rebuild_a overlay.

Same mirror-tree replay as board_equiv.py, with three differences:
  * files listed in board/rebuild_a/OVERLAY.tsv replace their original paths (SHA checked both sides);
  * PFS1 runs native.tcl to the end, so its old-netlist assertions (rf_owner_cone.tcl / truth.tcl) and
    UDP local timing checks execute; any failure stops here (HANDOFF_F2.md section 6);
  * the result is not compared with the reference child; instead utilization is checked against the
    expected FF counts (PFS1 2,941 = 2,869 + 72, HPM1 594 = 575 + 19) and a funcsim netlist is written
    for rebuild_a_netcheck.py.

  python3 rebuild_a_children.py --root <results dir that must not exist> [--dry-run]
"""
import json
import re
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_equiv as be  # noqa: E402

EXPECT_FF = {'design_1_i/helix_pfs1_0': 2941, 'design_1_i/helix_hpm1_control_0': 594}
DUMP_TCL = r'''
lassign $argv dcp tag
open_checkpoint $dcp
report_utilization -file ${tag}_UTIL.rpt
write_verilog -force -mode funcsim ${tag}_FUNCSIM.v
close_design
puts PASS_REBUILD_A_DUMP
'''


def overlay():
    m = {}
    for l in (be.BOARD / 'rebuild_a/OVERLAY.tsv').read_text().splitlines()[1:]:
        orig, bref, rsha, opath, osha, reason = l.split('\t')
        if be.sha256(be.SUB / opath) != osha:
            raise SystemExit(f'overlay SHA mismatch {opath}')
        m[orig] = dict(board=opath, sha256=osha, reference=bref, reference_sha256=rsha, reason=reason)
    return m


def ff(util_rpt):
    for l in Path(util_rpt).read_text().splitlines():
        m = re.match(r'\|\s*(CLB Registers|Register as Flip Flop)\s*\|\s*(\d+)', l)
        if m:
            return int(m.group(2))
    return None


def child(root, inst, rc, rows, ov):
    name = re.sub(r'[^A-Za-z0-9_]+', '_', inst.replace('design_1_i/', ''))
    croot = root / name; mroot = croot / 'mirror'
    rec = dict(instance=inst, script=rc['script'], overlay_applied=[])
    for r in rows:
        dst = be.mirror_path(mroot, r['orig']); dst.parent.mkdir(parents=True, exist_ok=True)
        if r['orig'] in ov:
            o = ov[r['orig']]
            if r['sha256'] != o['reference_sha256']:
                raise RuntimeError(f"overlay reference SHA differs from MANIFEST for {r['orig']}")
            shutil.copyfile(be.SUB / o['board'], dst)
            if be.sha256(dst) != o['sha256']:
                raise RuntimeError(f'overlay copy mismatch {dst}')
            rec['overlay_applied'].append(dict(original=r['orig'], overlay=o['board'], sha256=o['sha256'], reason=o['reason']))
        elif r['role'] == 'vivado_lib':
            shutil.copyfile(r['vivado_source'], dst)
        else:
            shutil.copyfile(be.SUB / r['board'], dst)
        if r['orig'] not in ov and be.sha256(dst) != r['sha256']:
            raise RuntimeError(f'mirror copy mismatch {dst}')
    cwd = be.mirror_path(mroot, rc['cwd']); cwd.mkdir(parents=True, exist_ok=True)
    stext = Path(rc['script']).read_text(errors='replace')
    for blk in re.findall(r'ip_repo_paths\s+\{([^}]*)\}|ip_repo_paths\s+(\S+)', stext):
        for d in ' '.join(blk).split():
            if d.startswith(str(be.REPO)):
                be.mirror_path(mroot, d).mkdir(parents=True, exist_ok=True)
    full = inst == 'design_1_i/helix_pfs1_0'
    text = be.rewrite(stext, mroot, rc['out'], rc['kind'], cut=not full)
    (croot / 'replay.tcl').write_text(text)
    argv = [a.replace(str(be.REPO), str(mroot)) for a in rc['argv']]
    r = be.run_step(croot, 'replay', [be.VIVADO, '-mode', 'batch', '-nojournal', '-nolog', '-source', str(croot / 'replay.tcl')]
                    + (['-tclargs'] + argv if argv else []), cwd, 3 * 3600)
    out = cwd / rc['out']
    stdout = (croot / 'replay/stdout').read_text(errors='replace')
    rec['full_script'] = full
    if r['returncode'] != 0 or 'PASS_BOARD_REPLAY_SYNTH' not in stdout or not out.exists():
        rec.update(status='FAILED', reason=f"replay rc={r['returncode']} (full_script={full}); see replay/stdout")
        return rec
    rec['child_dcp'] = be.desc(out)
    d = croot / 'dump_work'; d.mkdir(); (d / 'dump.tcl').write_text(DUMP_TCL)   # step dir 'dump' is created by run_step
    r = be.run_step(croot, 'dump', [be.VIVADO, '-mode', 'batch', '-nojournal', '-nolog', '-source', 'dump.tcl', '-tclargs', str(out), 'new'], d, 3600)
    if r['returncode'] != 0 or 'PASS_REBUILD_A_DUMP' not in (croot / 'dump/stdout').read_text(errors='replace'):
        rec.update(status='FAILED', reason='dump failed'); return rec
    rec['ff'] = ff(d / 'new_UTIL.rpt'); rec['ff_expected'] = EXPECT_FF[inst]
    rec['funcsim'] = be.desc(d / 'new_FUNCSIM.v')
    rec['status'] = 'PASS' if rec['ff'] == EXPECT_FF[inst] else 'FF_MISMATCH'
    return rec


def main():
    root = Path(sys.argv[sys.argv.index('--root') + 1]).resolve()
    recipes = json.loads((be.BOARD / 'RECIPES.json').read_text())
    rows = be.child_rows()
    ov = overlay()
    plan = {i: [r['orig'] for r in rows[i] if r['orig'] in ov] for i in EXPECT_FF}
    print(json.dumps(dict(overlay_hits=plan), indent=1))
    if '--dry-run' in sys.argv:
        return
    if root.exists():
        raise SystemExit(f'{root} exists')
    root.mkdir(parents=True)
    res = {}
    for inst in EXPECT_FF:   # sequential; stop at the first non-PASS
        try:
            res[inst] = child(root, inst, recipes[inst], rows[inst], ov)
        except Exception as e:  # noqa: BLE001
            res[inst] = dict(instance=inst, status='FAILED', reason=f'{type(e).__name__}: {e}')
        be.write_json(root / f"{inst.split('/')[-1]}_RESULT.json", res[inst])
        print(res[inst]['status'], inst, res[inst].get('ff'), res[inst].get('reason', ''), flush=True)
        if res[inst]['status'] != 'PASS':
            break
    status = 'PASS_REBUILD_A_CHILDREN' if all(r['status'] == 'PASS' for r in res.values()) and len(res) == 2 else 'STOPPED'
    be.write_json(root / 'RECEIPT.json', dict(status=status, children=res, generated=be.now(),
                                              overlay=be.desc(be.BOARD / 'rebuild_a/OVERLAY.tsv')))
    print(status)


if __name__ == '__main__':
    main()
