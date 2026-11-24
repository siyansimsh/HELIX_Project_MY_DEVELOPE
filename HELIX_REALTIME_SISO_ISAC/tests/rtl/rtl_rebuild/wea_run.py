"""Read-only check on rtl_rebuild_004 final.dcp: 28 WEA pins without a veto path + CDC-7 waiver.

ROOT must not exist; final.dcp, rtl_rebuild_004/impl/work and the 20656f34 tree are SHA-256
checked before and after. Required steps w01-w07 must all be OK; w08-w10 (waiver listing
variants) are informational. A Vivado crash is retried once unchanged.
"""
import importlib.util
import json
import shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('rebuild_run', HERE / 'run.py')
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)
from common import RESULTS, Blocked, desc, now, sha256, write_json  # noqa: E402

IMPL = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004/impl/work'
FINAL = IMPL / 'final.dcp'
VETO = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_review_002/extras/work/VETO_RAM.tsv'
WAIVER = HERE.parent / 'cdc_reset_closure/cdc7_waiver.xdc'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_wea_waiver_001'


def main():
    _, checks = rb.closure.prechecks()
    checks.pop('root_exists', None); checks['root_exists'] = ROOT.exists()
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == rb.closure.REF_SHA and checks['resume_check'] == 'CONSISTENT')
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'impl': rb.tree_sha(IMPL)}
    ROOT.mkdir(); rb.ROOT = ROOT
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, final_dcp=desc(FINAL), waiver=desc(WAIVER), steps=[],
                   bitstream=False, boot=False, hardware_accessed=False, rf_operations=0, dcp_written=False)
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        w = ROOT / 'work'; w.mkdir()
        for n in ('shared_scope.tcl', 'sid1_setup.tcl'):
            shutil.copyfile(rb.REFDIR / n, w / n)
        shutil.copyfile(HERE / 'wea.tcl', w / 'wea.tcl')
        lines = VETO.read_text().splitlines()
        head = lines[0].split('\t')
        rows = [dict(zip(head, l.split('\t'))) for l in lines[1:]]
        targets = sorted({r['target'] for r in rows if r['corner'] == 'Slow' and r['mode'] == 'max'
                          and r['group'] == 'ram' and r['timed_paths'] == '0'})
        assert len(targets) == 28, len(targets)
        (w / 'TARGETS.txt').write_text('\n'.join(targets) + '\n')
        rb.vivado(ROOT, 'wea', 'wea.tcl', w, 3600, (str(FINAL), str(WAIVER)), 'PASS_WEA_WAIVER_REVIEW', receipt)
        steps = [l.split('\t') for l in (w / 'STEPS.tsv').read_text().splitlines()[1:]]
        receipt['tcl_steps'] = [dict(id=s[0], status=s[1], detail=s[2] if len(s) > 2 else '') for s in steps]
        bad = [s for s in steps if s[1] != 'OK' and s[0] <= 'w07']
        if bad or len(steps) != 10:
            raise RuntimeError(f'required read-only steps failed: {bad}')
        receipt['status'] = 'COMPLETED_WEA_AND_WAIVER_REVIEW'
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
