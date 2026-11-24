"""Authorized Vivado run: CDC/reset closure on routed 20656f34 (docs/VIVADO_NEXT_RUN_PLAN_001.md).

Implementation and reports only: no bitstream, no BOOT, no board, no RF.
The reference DCP and three_first_stages_001/work are read only and are
SHA-256 checked before and after.  Every output goes below ROOT, which must
not exist.  A licence error is BLOCKED (no retry).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, VIVADO_BIN, Blocked, desc, now, run_step, sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_008'
FAILED_007 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_007'  # incremental fell back to full place; stopped by me, kept
FAILED_006 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_006'  # partial ECO place failed in clock placer, FAILED, kept
FAILED_005 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_005'  # 15 boundary inputs left floating (guard stop), FAILED, kept
FAILED_004 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_004'  # hierarchical load move failed, FAILED, kept
FAILED_003 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_003'  # stale Tcl object after read_checkpoint (segfault), FAILED, kept
FAILED_002 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_002'  # IP swap blocked by placer BUFG ports, FAILED, kept
FAILED_001 = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_001'  # bridge-only swap, FAILED, kept
REFDIR = RESULTS / 'ps_board_113_integrated_three_first_stages_001/work'
REF = REFDIR / 'qualified.dcp'
REF_SHA = '20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0'
PAIR = RESULTS / 'ps_board_113_integrated_tx_pair_readback_001/work'
DRAFT = RESULTS / 'ps_board_113_integrated_constraint_offline_review_001/CDC_RESET_CONSTRAINTS_DRAFT.xdc'
RTL = SUB / 'src/helix_isac/transport/rtl'
IPGEN = RESULTS / 'ps_generated_board_synth_026'
MOUNT = IPGEN / 'RTL/ps_hpm1_control_bd_mount.v'
WRAPPER = IPGEN / 'INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_hpm1_control_0_0/synth/design_1_helix_hpm1_control_0_0.v'
VIVADO = str(VIVADO_BIN / 'vivado')
PY = '/home/lab609/.venv/bin/python3'
BRIDGE = 'design_1_i/helix_hpm1_control_0/inst/bridge'
PAIR_INPUTS = ['agc_scope.tcl', 'CONSUMERS.tsv', 'grid_read_functions.tcl', 'DAC_ENDPOINTS.tsv', 'channel_scope.tcl',
               'session_scope.tcl', 'word_census.tcl', 'sid1_setup.tcl', 'profile_board_scope.tcl', 'axm_board_scope.tcl',
               'dac_board_scope.tcl', 'PROFILE_TARGETS.tsv', 'AXM_BOARD_TARGETS.tsv', 'DAC_TARGETS.tsv', 'CDC_INPUT.tsv',
               'receipt_adc_route.tcl', 'ADC_VALID_EXPECTED_MEMBERS.tsv', 'ADC_VALID_EXPECTED_PIPS.tsv', 'EXPECTED66.tsv',
               'ADC_INPUT.tsv', 'bank_stop.tcl', 'shared_scope.tcl', 'guards.tcl']


def tree_sha(d):
    return {str(p.relative_to(d)): sha256(p) for p in sorted(d.rglob('*')) if p.is_file()}


def prechecks():
    me = os.getuid()
    ps = subprocess.run(['ps', '-eo', 'user:32,uid,pid,args'], capture_output=True, text=True).stdout.splitlines()[1:]
    tools = [l for l in ps if re.search(r'(^|/)(vivado|xsim|xelab|xvlog|hw_server|vivado_lab)(\s|$)', l.split(None, 3)[3] if len(l.split(None, 3)) > 3 else '')
             or re.search(r'Xilinx/Vivado/.*/(bin|lib)/', l)]
    mem = int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text()).group(1)) // (1024 * 1024)
    rc = subprocess.run([PY, str(SUB / 'scripts/helix-isac'), 'resume-check'], cwd=SUB.parent, capture_output=True, text=True)
    status = json.loads(rc.stdout).get('status') if rc.stdout.strip().startswith('{') else None
    checks = dict(other_tool_processes=tools, mem_available_gib=mem, root_exists=ROOT.exists(),
                  reference_sha256=sha256(REF), resume_check=status, uid=me)
    ok = not tools and mem > 20 and not ROOT.exists() and checks['reference_sha256'] == REF_SHA and status == 'CONSISTENT'
    return ok, checks


def closure_xdc(work):
    text = DRAFT.read_text()
    e = '# set_false_path -setup -to [get_pins design_1_i/helix_hpm1_control_0/inst/bridge/ctrl_reset_event_reg/PRE]'
    assert text.count(e) == 1
    text = text.replace(e, e[2:])
    text += ('\n############ E2. New HPM1 ctrl_startup_release chain (async assert, ps_clk release; same basis as B)\n'
             f'set_false_path -to [get_pins -of_objects [get_cells {{{BRIDGE}/ctrl_startup_release/release_pipe_reg[*]}}] '
             '-filter {REF_PIN_NAME == CLR || REF_PIN_NAME == PRE}]\n')
    # CDC-7 waiver for the E-section endpoint (user decision 2026-11-24).
    text += '\n' + (Path(__file__).resolve().parent / 'cdc7_waiver.xdc').read_text()
    # 18 waivers for the pre-existing CDC Critical rows (user decision 2026-11-24, CDC_CRITICAL_REVIEW_001).
    text += '\n' + (Path(__file__).resolve().parent / 'cdc_critical_waivers.xdc').read_text()
    (work / 'closure.xdc').write_text(text)


def bridge_xpm_xdc(work):
    lines = (REFDIR / 'EFFECTIVE.xdc').read_text().splitlines()
    out, keep = [], False
    for l in lines:
        if l.startswith('current_instance'):
            keep = l.startswith(f'current_instance {BRIDGE}')
            if keep:
                out += ['current_instance -quiet', l]
            continue
        if keep:
            out.append(l)
    out.append('current_instance -quiet')
    blocks = sum(l.startswith(f'current_instance {BRIDGE}') for l in out)
    assert blocks == 8, blocks
    (work / 'bridge_xpm.xdc').write_text('\n'.join(out) + '\n')


def main():
    ok, checks = prechecks()
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = tree_sha(REFDIR)
    work = ROOT / 'work'; work.mkdir(parents=True)
    receipt = dict(status='RUNNING', started=now(), plan=desc(SUB / 'docs/VIVADO_NEXT_RUN_PLAN_001.md'), prechecks=checks,
                   reference=desc(REF), steps=[], bitstream=False, boot=False, hardware_accessed=False, rf_operations=0)
    write_json(ROOT / 'PRE_SHA.json', pre)
    write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        for n in ('shared_scope.tcl', 'sid1_setup.tcl', 'receipt_adc_route.tcl', 'ADC_VALID_EXPECTED_MEMBERS.tsv',
                  'ADC_VALID_EXPECTED_PIPS.tsv', 'EXPECTED66.tsv'):
            shutil.copyfile(REFDIR / n, work / n)
        shutil.copyfile(PAIR / 'CDC_INPUT.tsv', work / 'CDC_INPUT.tsv')
        for n in ('synth_bridge.tcl', 'eco.tcl', 'veto.tcl'):
            shutil.copyfile(HERE / n, work / n)
        closure_xdc(work); bridge_xpm_xdc(work)
        receipt['inputs'] = {p.name: desc(p) for p in sorted(work.iterdir())}
        src, rel = RTL / 'ps_control_fabric_three_pages.sv', RTL / 'legacy_domain_reset_release.sv'
        receipt['rtl'] = dict(bridge=desc(src), release=desc(rel), mount=desc(MOUNT), wrapper=desc(WRAPPER))
        receipt['previous_attempts'] = [desc(FAILED_001 / 'RECEIPT.json'), desc(FAILED_002 / 'RECEIPT.json'), desc(FAILED_003 / 'RECEIPT.json'), desc(FAILED_004 / 'RECEIPT.json'), desc(FAILED_005 / 'RECEIPT.json'), desc(FAILED_006 / 'RECEIPT.json'), desc(FAILED_007 / 'RECEIPT.json')]
        base = [VIVADO, '-mode', 'batch', '-nojournal', '-nolog', '-source']
        r = run_step(ROOT, 'synth_bridge', base + [str(work / 'synth_bridge.tcl'), '-tclargs', str(src), str(rel), str(MOUNT), str(WRAPPER)], work, 1800)
        receipt['steps'].append(r); write_json(ROOT / 'RECEIPT.json', receipt)
        if r['returncode'] != 0 or 'PASS_HPM1_BRIDGE_SYNTH' not in (ROOT / 'synth_bridge/stdout').read_text():
            raise RuntimeError('bridge synthesis failed')
        r = run_step(ROOT, 'eco', base + [str(work / 'eco.tcl'), '-tclargs', str(REF), str(work / 'hpm1_ip.dcp'),
                                          str(work / 'closure.xdc'), str(work / 'bridge_xpm.xdc')], work, 5 * 3600)
        receipt['steps'].append(r); write_json(ROOT / 'RECEIPT.json', receipt)
        if r['returncode'] != 0 or 'PASS_CDC_RESET_CLOSURE_ECO' not in (ROOT / 'eco/stdout').read_text():
            raise RuntimeError('ECO step failed')
        mwork = ROOT / 'measure' / 'work'; mwork.mkdir(parents=True)
        for n in PAIR_INPUTS:
            shutil.copyfile(PAIR / n, mwork / n)
        shutil.copyfile(work / 'final.dcp', mwork / 'candidate.dcp')
        r = run_step(ROOT / 'measure', 'guards', base + ['guards.tcl'], mwork, 3 * 3600)
        receipt['steps'].append(r); write_json(ROOT / 'RECEIPT.json', receipt)
        if r['returncode'] != 0 or 'PASS_FINAL_FIXED_GUARD_MEASUREMENT' not in (ROOT / 'measure/guards/stdout').read_text():
            raise RuntimeError('fixed-cohort readback failed')
        receipt['final_dcp'] = desc(work / 'final.dcp')
        receipt['status'] = 'COMPLETED_IMPLEMENTATION_AND_REPORTS'
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = tree_sha(REFDIR)
    receipt['reference_unchanged'] = dict(files=len(pre), identical=pre == post, reference_sha256_after=sha256(REF),
                                          changed=[k for k in set(pre) | set(post) if pre.get(k) != post.get(k)])
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now()
    write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['reference_unchanged']['identical'])


if __name__ == '__main__':
    main()
