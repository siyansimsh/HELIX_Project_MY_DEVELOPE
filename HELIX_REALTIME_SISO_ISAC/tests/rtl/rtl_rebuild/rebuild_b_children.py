"""Rebuild B gate 2 (docs/VIVADO_REBUILD_B_PLAN_001.md, final section): resynthesize the stream manager child
(design_1_i/stream_manager_0 = design_1_sid1_replacement_0) with the CDC row 7 overlay.

Reuses rebuild_a_children.child() unchanged (same mirror-tree replay as board_equiv.py, cut after the
child DCP is written, as in the EQUIVALENT board_equiv replay), with:
  * overlay board/rebuild_b/OVERLAY.tsv (both MANIFEST copies of stream_manager_rx_owner.sv, SHA checked);
  * expected FF = 1,355 (board_equiv_001 orig/new) + 1 = 1,356;
  * every Vivado process under nice 10 (the recipe native.tcl sets general.maxThreads 2).
A funcsim netlist (write_verilog -mode funcsim, as graph.tcl wrote manager_functional.v) is kept for the
027 regression (gate 3). Nothing else is rebuilt; the other 28 children are reused from A.

  python3 -I rebuild_b_children.py --root <results dir that must not exist> [--dry-run]
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_equiv as be  # noqa: E402
import rebuild_a_children as rac  # noqa: E402

INST = 'design_1_i/stream_manager_0'
rac.EXPECT_FF = {INST: 1356}
_run_step = be.run_step
be.run_step = lambda root, name, argv, cwd, timeout: _run_step(root, name, ['nice', '-n', '10'] + list(argv), cwd, timeout)


def overlay():
    m = {}
    for l in (be.BOARD / 'rebuild_b/OVERLAY.tsv').read_text().splitlines()[1:]:
        orig, bref, rsha, opath, osha, reason = l.split('\t')
        if be.sha256(be.SUB / opath) != osha:
            raise SystemExit(f'overlay SHA mismatch {opath}')
        if be.sha256(be.SUB / bref) != rsha:
            raise SystemExit(f'reference SHA mismatch {bref}')
        m[orig] = dict(board=opath, sha256=osha, reference=bref, reference_sha256=rsha, reason=reason)
    return m


def main():
    root = Path(sys.argv[sys.argv.index('--root') + 1]).resolve()
    recipes = json.loads((be.BOARD / 'RECIPES.json').read_text())
    rows = be.child_rows()
    ov = overlay()
    hits = [r['orig'] for r in rows[INST] if r['orig'] in ov]
    print(json.dumps(dict(overlay_hits=hits, recipe=recipes[INST]['script']), indent=1))
    if len(hits) != 2:
        raise SystemExit('expected both stream_manager_rx_owner.sv copies to be overlaid')
    if '--dry-run' in sys.argv:
        return
    if root.exists():
        raise SystemExit(f'{root} exists')
    root.mkdir(parents=True)
    try:
        res = rac.child(root, INST, recipes[INST], rows[INST], ov)
    except Exception as e:  # noqa: BLE001
        res = dict(instance=INST, status='FAILED', reason=f'{type(e).__name__}: {e}')
    be.write_json(root / 'stream_manager_0_RESULT.json', res)
    status = 'PASS_REBUILD_B_CHILDREN' if res['status'] == 'PASS' else 'STOPPED'
    be.write_json(root / 'RECEIPT.json', dict(status=status, children={INST: res}, generated=be.now(),
                                              overlay=be.desc(be.BOARD / 'rebuild_b/OVERLAY.tsv'),
                                              hardware_accessed=False, rf_operations=0))
    print(status, res.get('ff'), res.get('reason', ''))


if __name__ == '__main__':
    main()
