"""Authorized follow-up on rtl_rebuild_004/final.dcp (read only; implementation is not re-run).

  probe   every Tcl command form of veto.tcl tried once in its own catch; any ERR stops here.
  extras  veto.tcl (items 5, 6, 8 helpers) on the opened final.dcp, nothing written back.
  measure Codex guards.tcl readback (10 fixed tables, BRAM66, 692 bank rows) on a copy.
Outputs go below ROOT (must not exist). final.dcp, rtl_rebuild_004/impl/work and the 20656f34
reference tree are SHA-256 checked before and after. A Vivado crash is retried once unchanged.
"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('rebuild_run', HERE / 'run.py')
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)
from common import RESULTS, Blocked, desc, now, sha256, write_json  # noqa: E402  (path set by run.py)

SRC_ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004'
IMPL = SRC_ROOT / 'impl/work'
FINAL = IMPL / 'final.dcp'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_review_002'
FAILED_001 = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_review_001'  # sid1_setup.tcl not copied; kept
CLOSURE = HERE.parent / 'cdc_reset_closure'


def main():
    _, checks = rb.closure.prechecks()
    checks.pop('root_exists', None); checks['review_root_exists'] = ROOT.exists()
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == rb.closure.REF_SHA and checks['resume_check'] == 'CONSISTENT')
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'impl': rb.tree_sha(IMPL)}
    ROOT.mkdir()
    rb.ROOT = ROOT  # vivado() writes its receipt under rb.ROOT
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, final_dcp=desc(FINAL), steps=[], bitstream=False,
                   boot=False, hardware_accessed=False, rf_operations=0, implementation_rerun=False)
    receipt['previous_attempt'] = desc(FAILED_001 / 'RECEIPT.json')
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        pw = ROOT / 'probe' / 'work'; pw.mkdir(parents=True)
        for n in ('shared_scope.tcl', 'sid1_setup.tcl'):  # shared_scope sources sid1_setup
            shutil.copyfile(rb.REFDIR / n, pw / n)
        shutil.copyfile(IMPL / 'CDC.rpt', pw / 'CDC.rpt')
        shutil.copyfile(HERE / 'probe.tcl', pw / 'probe.tcl')
        rb.vivado(ROOT / 'probe', 'probe', 'probe.tcl', pw, 3600, (str(FINAL),), 'PASS_PROBE_COMPLETE', receipt)
        lines = (pw / 'PROBE.tsv').read_text().splitlines()[1:]
        bad = [l for l in lines if l.split('\t')[1] != 'OK']
        receipt['probe'] = dict(commands=len(lines), errors=bad)
        if bad or len(lines) != 27:
            raise RuntimeError(f'probe found unsupported commands: {bad}')
        ew = ROOT / 'extras' / 'work'; ew.mkdir(parents=True)
        for n in ('shared_scope.tcl', 'sid1_setup.tcl'):  # shared_scope sources sid1_setup
            shutil.copyfile(rb.REFDIR / n, ew / n)
        shutil.copyfile(IMPL / 'CDC.rpt', ew / 'CDC.rpt')
        shutil.copyfile(CLOSURE / 'veto.tcl', ew / 'veto.tcl')
        (ew / 'extras.tcl').write_text('lassign $argv dcp\nsource shared_scope.tcl\nset_param general.maxThreads 4\n'
                                       'open_checkpoint $dcp\nsource veto.tcl\nclose_design\nputs PASS_REVIEW_EXTRAS\n')
        rb.vivado(ROOT / 'extras', 'extras', 'extras.tcl', ew, 3600, (str(FINAL),), 'PASS_REVIEW_EXTRAS', receipt)
        ms = ROOT / 'measure' / 'work'; ms.mkdir(parents=True)
        for n in rb.closure.PAIR_INPUTS:
            shutil.copyfile(rb.closure.PAIR / n, ms / n)
        shutil.copyfile(FINAL, ms / 'candidate.dcp')
        rb.vivado(ROOT / 'measure', 'guards', 'guards.tcl', ms, 3 * 3600, marker='PASS_FINAL_FIXED_GUARD_MEASUREMENT', receipt=receipt)
        receipt['status'] = 'COMPLETED_REVIEW_MEASUREMENTS'
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = {'ref': rb.tree_sha(rb.REFDIR), 'impl': rb.tree_sha(IMPL)}
    receipt['unchanged'] = {k: dict(files=len(pre[k]), identical=pre[k] == post[k]) for k in pre}
    receipt['final_dcp_sha256_after'] = sha256(FINAL)
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now(); write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['unchanged'])


if __name__ == '__main__':
    main()
