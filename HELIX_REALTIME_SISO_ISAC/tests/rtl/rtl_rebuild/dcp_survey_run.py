"""One read-only open of reference final.dcp for the combined-rebuild plan (TIMING-7 crossings, large
exceptions, TIMING-2/4 MTS clock). Run only after board_equiv is complete (user order 2026-11-25).

ROOT must not exist; final.dcp, rtl_rebuild_004/impl/work and the 20656f34 tree are SHA-256 checked
before and after. dcp_survey.tcl probes every required command form first and stops before the batch
on any ERR (optional probes o* are only logged). Nothing is written back to any DCP.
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
EFFECTIVE = IMPL / 'EFFECTIVE.xdc'
WAIVER = HERE.parent / 'cdc_reset_closure/cdc7_waiver.xdc'
WAIVERS20 = HERE.parent / 'cdc_reset_closure/cdc_critical_waivers.xdc'
import sys
NN = sys.argv[sys.argv.index('--nn') + 1] if '--nn' in sys.argv else '001'
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
ROOT = RESULTS / f'ps_board_113_integrated_rtl_rebuild_004_dcp_survey_{NN}'
EQUIV = RESULTS / 'ps_board_113_integrated_board_equiv_001/SUMMARY.json'


def main():
    _, checks = rb.closure.prechecks()
    checks.pop('root_exists', None); checks['root_exists'] = ROOT.exists()
    eq = json.loads(EQUIV.read_text())
    checks['board_equiv_counts'] = eq['counts']
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == rb.closure.REF_SHA and checks['resume_check'] == 'CONSISTENT'
          and set(eq['counts']) <= {'EQUIVALENT', 'ACCEPTED_EQUIVALENT'} and sum(eq['counts'].values()) == 29)
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'impl': rb.tree_sha(IMPL)}
    ROOT.mkdir(); rb.ROOT = ROOT
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, final_dcp=desc(FINAL), steps=[],
                   bitstream=False, boot=False, hardware_accessed=False, rf_operations=0, dcp_written=False)
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        w = ROOT / 'work'; w.mkdir()
        shutil.copyfile(HERE / 'dcp_survey.tcl', w / 'dcp_survey.tcl')
        shutil.copyfile(EFFECTIVE, w / 'EFFECTIVE.xdc')
        receipt['inputs'] = dict(cdc7=desc(WAIVER), critical20=desc(WAIVERS20), effective=desc(w / 'EFFECTIVE.xdc'),
                                 script=desc(w / 'dcp_survey.tcl'), board_equiv=desc(EQUIV))
        rb.vivado(ROOT, 'dcp_survey', 'dcp_survey.tcl', w, 4 * 3600,
                  (str(FINAL), str(WAIVER), str(WAIVERS20), str(w / 'EFFECTIVE.xdc'), ONLY), 'PASS_DCP_SURVEY', receipt)
        steps = [l.split('\t') for l in (w / 'STEPS.tsv').read_text().splitlines()[1:]]
        receipt['tcl_steps'] = [dict(phase=s[0], id=s[1], status=s[2], detail=s[3] if len(s) > 3 else '') for s in steps]
        bad = [s for s in steps if s[2] != 'OK' and not (s[0] == 'probe' and s[1].startswith('o'))]
        if bad:
            raise RuntimeError(f'read-only steps failed: {bad}')
        receipt['status'] = 'COMPLETED_DCP_SURVEY'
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
