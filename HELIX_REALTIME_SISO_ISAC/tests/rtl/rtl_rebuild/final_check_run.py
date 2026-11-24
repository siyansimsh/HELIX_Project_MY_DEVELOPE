"""One read-only open of reference final.dcp for REFERENCE_FREEZE_5f290515 (21 waivers, rows 2/3, MTBF, methodology, check_timing, exception coverage).

ROOT must not exist; final.dcp, rtl_rebuild_004/impl/work and the 20656f34 tree are SHA-256
checked before and after. final_check.tcl probes every command form first and stops before the
batch on any ERR. A Vivado crash is retried once unchanged.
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
WAIVER = HERE.parent / 'cdc_reset_closure/cdc7_waiver.xdc'
WAIVERS18 = HERE.parent / 'cdc_reset_closure/cdc_critical_waivers.xdc'
ROWS = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004/impl/work/CDC.rpt'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_freeze_check_001'


def main():
    _, checks = rb.closure.prechecks()
    checks.pop('root_exists', None); checks['root_exists'] = ROOT.exists()
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == rb.closure.REF_SHA and checks['resume_check'] == 'CONSISTENT')
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'impl': rb.tree_sha(IMPL)}
    ROOT.mkdir(); rb.ROOT = ROOT
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, final_dcp=desc(FINAL), steps=[],
                   bitstream=False, boot=False, hardware_accessed=False, rf_operations=0, dcp_written=False)
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        w = ROOT / 'work'; w.mkdir()
        for n in ('shared_scope.tcl', 'sid1_setup.tcl'):
            shutil.copyfile(rb.REFDIR / n, w / n)
        shutil.copyfile(HERE / 'final_check.tcl', w / 'final_check.tcl')
        receipt['waivers'] = dict(cdc7=desc(WAIVER), critical20=desc(WAIVERS18))
        rb.vivado(ROOT, 'final_check', 'final_check.tcl', w, 5400, (str(FINAL), str(WAIVER), str(WAIVERS18)),
                  'PASS_REFERENCE_FREEZE_CHECK', receipt)
        steps = [l.split('\t') for l in (w / 'STEPS.tsv').read_text().splitlines()[1:]]
        receipt['tcl_steps'] = [dict(phase=s[0], id=s[1], status=s[2], detail=s[3] if len(s) > 3 else '') for s in steps]
        bad = [s for s in steps if s[2] != 'OK']
        if bad or len(steps) != 18:  # 9 probe + 9 batch
            raise RuntimeError(f'read-only steps failed: {bad}')
        receipt['status'] = 'COMPLETED_REFERENCE_FREEZE_CHECK'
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
