"""Collect candidate Rebuild B gate measurements in fresh directories, at nice 10 (read-only DCP).

The final group adds a measurement-only data-plus-control skew constraint AFTER native reports.
Coverage uses the same survey Tcl as A in a separate process. Both DCP and effective file stay unchanged.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dcp_survey_a_run as survey
from common import Blocked, RESULTS, VIVADO_BIN, desc, now, run_step, sha256, write_json


def run_one(root, name, script, cwd, args, marker):
    cmd = ['nice', '-n', '10', str(VIVADO_BIN / 'vivado'), '-mode', 'batch', '-nojournal', '-nolog',
           '-source', script, '-tclargs', *map(str, args)]
    run = run_step(root, name, cmd, cwd, 3 * 3600)
    log = (root / name / 'stdout').read_text(errors='replace')
    if run['returncode'] != 0 or marker not in log:
        raise RuntimeError(f'{name} failed, rc={run["returncode"]}: see {root / name}')
    return run


def collect(build, root):
    if root.exists():
        raise FileExistsError(root)
    receipt = json.loads((build / 'RECEIPT.json').read_text())
    dcp = build / 'impl/work/final.dcp'
    if receipt['status'] != 'COMPLETED_REBUILD_B_IMPLEMENTATION' or desc(dcp) != receipt['final_dcp']:
        raise ValueError('require completed and SHA-matching B build')
    foreign = survey.xilinx_processes()
    if any(p['own'] for p in foreign):
        raise SystemExit(f'another Xilinx job of this user is running: {foreign}')
    root.mkdir()
    w = root / 'work'
    w.mkdir()
    sw = root / 'survey'
    sw.mkdir()
    reference = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003_gates_002/work'
    for name in ('rf_owner_cone.tcl', 'session_scope.tcl', 'rebuild_a_cdc_waivers.xdc'):
        shutil.copyfile(reference / name, w / name)
    for name in ('rebuild_b_gate_probe.tcl', 'rebuild_b_xdc_check.tcl'):
        shutil.copyfile(HERE / name, w / name)
    old = (reference / 'rebuild_a_gates.tcl').read_text()
    needle = 'incr bad [step probe p02'
    assert old.count(needle) == 1 and old.count('close $log\nclose_design') == 1
    raw = ('set f [open EMBEDDED_WAIVERS.txt w]; puts $f [llength [get_waivers -quiet]]; close $f\n'
           'report_cdc -details -file CDC_RAW.rpt\nreport_cdc -details -no_waiver -file CDC_NO_WAIVER.rpt\n')
    gate = old.replace(needle, raw + needle).replace('close $log\nclose_design',
                'source rebuild_b_gate_probe.tcl\nclose $log\nclose_design')
    (w / 'gates.tcl').write_text(gate)
    # Run exactly the A survey on B, then obtain an identically unwaived baseline from A.
    survey_text=survey.TCL.read_text()
    assert survey_text.endswith('puts PASS_DCP_SURVEY\n')
    (sw / 'survey.tcl').write_text(survey_text + (HERE/'rebuild_b_baseline.tcl').read_text())
    reference_dcp = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003/impl/work/final.dcp'
    if sha256(reference_dcp) != survey.A_SHA:
        raise ValueError('baseline A DCP identity changed')
    effective = build / 'impl/work/EFFECTIVE.xdc'
    shas = {str(p): desc(p) for p in (dcp, reference_dcp, effective, survey.WAIVER, survey.WAIVERS20, survey.WAIVERS_A,
                                        w / 'gates.tcl', w / 'rebuild_b_gate_probe.tcl', sw / 'survey.tcl')}
    data = dict(status='RUNNING', started=now(), before=shas, processes_before=foreign, steps=[],
                no_bitstream=True, no_hardware=True, dcp_written=False)
    write_json(root / 'RECEIPT.json', data)
    try:
        data['steps'].append(run_one(root, 'gates', 'gates.tcl', w, [dcp, survey.WAIVER, survey.WAIVERS20],
                                     'PASS_REBUILD_A_GATES'))
        write_json(root / 'RECEIPT.json', data)
        data['steps'].append(run_one(root, 'survey_run', 'survey.tcl', sw,
                                     [dcp, survey.WAIVER, survey.WAIVERS20, survey.WAIVERS_A, effective, '', 4, reference_dcp],
                                     'PASS_A_BASELINE_MEASUREMENTS'))
        data['status'] = 'COLLECTED'
        for report in (w / 'STEPS.tsv', sw / 'STEPS.tsv'):
            for line in report.read_text().splitlines()[1:]:
                phase, ident, status, *_ = line.split('\t')
                if status != 'OK' and not (phase == 'probe' and ident.startswith('o')):
                    data['status'] = 'INCOMPLETE'
    except Blocked as err:
        data.update(status='BLOCKED', reason=str(err))
    except Exception as err:
        data.update(status='FAILED', reason=repr(err))
    data.update(finished=now(), inputs_unchanged=all(sha256(Path(p)) == info['sha256'] for p, info in shas.items()))
    write_json(root / 'RECEIPT.json', data)
    print(data['status'], 'DCP:', shas[str(dcp)]['sha256'], flush=True)
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--build', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    args = p.parse_args()
    out = collect(args.build.resolve(), args.out.resolve())
    sys.exit(0 if out['status'] == 'COLLECTED' and out['inputs_unchanged'] else 1)
