"""Authorized full RTL rebuild for the CDC/reset closure (docs/CDC_RESET_CLOSURE_ATTEMPTS_001.md plan).

Stages (each its own Vivado process, all under ROOT, which must not exist):
  ip      OOC HPM1 IP: control (archived fabric) + candidate (src fabric), same settings as Codex.
  opt     copy of Codex board_opt_001/work with only the HPM1 sub-DCP replaced; link + clean_opt.
  match   Codex placed_001 match_read.tcl (BRAM write-enable copy), minus its incremental read.
  impl    incremental place/route vs routed 20656f34 (read only) + closure tail (eco.tcl items 1-8).
  measure Codex tx_pair_readback guards.tcl on the result (fixed cohorts, 692 rows).
No bitstream, no BOOT, no board, no RF. Reference trees are SHA-256 checked before and after.
A Vivado crash (rc 139 / abnormal termination) of a stage is retried once unchanged; anything
else stops the run.
"""
import json
import re
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cdc_reset_closure'))
from common import RESULTS, SUB, VIVADO_BIN, Blocked, desc, now, run_step, sha256, write_json
import importlib.util
_spec = importlib.util.spec_from_file_location('closure_run', Path(__file__).resolve().parents[1] / 'cdc_reset_closure/run.py')
closure = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(closure)  # prechecks / xdc helpers

HERE = Path(__file__).resolve().parent
CLOSURE = HERE.parent / 'cdc_reset_closure'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004'
FAILED_003 = RESULTS / 'ps_board_113_integrated_rtl_rebuild_003'  # ADC fixed route already inherited (preserve guard); kept
FAILED_002 = RESULTS / 'ps_board_113_integrated_rtl_rebuild_002'  # pre-place census cap in my script; kept
FAILED_001 = RESULTS / 'ps_board_113_integrated_rtl_rebuild_001'  # non-project IP synth gave 575 FF vs Codex 573; kept
REFDIR = closure.REFDIR
REF = closure.REF
OPT = RESULTS / 'ps_board_113_control_integration_board_opt_001/work'
PLACED = RESULTS / 'ps_board_113_control_integration_placed_001/work'
ROUTED = RESULTS / 'ps_board_113_control_integration_routed_001/work'
IPGEN = RESULTS / 'ps_generated_board_synth_026'
HPM1_REL = 'board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_hpm1_control_0_0/design_1_helix_hpm1_control_0_0.dcp'
HPM1_ORIG_SHA = '577aea17865b5c4a3d4ff23453e2aad2880e44354c863983b2f80e392f9ecf20'
BASE = [str(VIVADO_BIN / 'vivado'), '-mode', 'batch', '-nojournal', '-nolog', '-source']
CRASH = re.compile(r'Abnormal program termination|segfault in')


def tree_sha(d):
    return {str(p.relative_to(d)): sha256(p) for p in sorted(d.rglob('*')) if p.is_file()}


def util(p):
    rows = {}
    for l in Path(p).read_text().splitlines():
        m = re.match(r'\|\s*(CLB LUTs|CLB Registers|LUT as Logic|Register as Flip Flop|CARRY8|F7 Muxes|Block RAM Tile)\*?\s*\|\s*(\d+)', l)
        if m and m.group(1) not in rows:
            rows[m.group(1)] = int(m.group(2))
    return rows


def vivado(root, name, script, cwd, timeout, args=(), marker=None, receipt=None):
    for attempt in (1, 2):
        step = name if attempt == 1 else f'{name}_retry'
        r = run_step(root, step, BASE + [script, *(['-tclargs', *args] if args else [])], cwd, timeout)
        receipt['steps'].append(r); write_json(ROOT / 'RECEIPT.json', receipt)
        out = (root / step / 'stdout').read_text(errors='replace') + (root / step / 'stderr').read_text(errors='replace')
        if r['returncode'] == 0 and (marker is None or marker in out):
            return
        if attempt == 1 and (r['returncode'] == 139 or CRASH.search(out)):
            receipt.setdefault('tool_crash_retries', []).append(step)
            for p in cwd.glob('hs_err_pid*.log'):
                p.rename(root / step / p.name)
            continue
        raise RuntimeError(f'{step} failed rc={r["returncode"]}')
    raise RuntimeError(f'{name} crashed twice')


def main():
    _, checks = closure.prechecks()
    checks.pop('root_exists', None); checks['rebuild_root_exists'] = ROOT.exists()
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == closure.REF_SHA and checks['resume_check'] == 'CONSISTENT')
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = {'ref': tree_sha(REFDIR), 'opt': tree_sha(OPT)}
    ROOT.mkdir()
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, reference=desc(REF), steps=[], bitstream=False,
                   boot=False, hardware_accessed=False, rf_operations=0,
                   note='Full rebuild from RTL; result is not adopted as reference until the user confirms.')
    receipt['previous_attempts'] = [desc(FAILED_001 / 'RECEIPT.json'), desc(FAILED_002 / 'RECEIPT.json'), desc(FAILED_003 / 'RECEIPT.json')]
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        # ---- ip ----
        ip = ROOT / 'ip' / 'work'; ip.mkdir(parents=True)
        shutil.copyfile(HERE / 'synth_ip.tcl', ip / 'synth_ip.tcl')
        rel = SUB / 'src/helix_isac/transport/rtl/legacy_domain_reset_release.sv'
        mount, wrapper = closure.MOUNT, closure.WRAPPER
        fabrics = dict(control=IPGEN / 'RTL/ps_control_fabric_three_pages.sv',
                       candidate=SUB / 'src/helix_isac/transport/rtl/ps_control_fabric_three_pages.sv')
        receipt['rtl'] = {k: desc(v) for k, v in dict(release=rel, mount=mount, wrapper=wrapper, **fabrics).items()}
        for variant, fab in fabrics.items():
            vivado(ROOT / 'ip', f'synth_{variant}', str(ip / 'synth_ip.tcl'), ip, 1800,
                   (str(fab), str(rel), str(mount), str(wrapper), variant), f'PASS_HPM1_IP_SYNTH_{variant}', receipt)
        codex_util = IPGEN / 'INPUT/HELIX/HELIX.runs/design_1_helix_hpm1_control_0_0_synth_1/design_1_helix_hpm1_control_0_0_utilization_synth.rpt'
        u0, u1 = util(codex_util), util(ip / 'control_UTIL.rpt')
        receipt['ip_equivalence'] = dict(codex=u0, control=u1, candidate=util(ip / 'candidate_UTIL.rpt'))
        if u0 != u1:
            raise RuntimeError(f'control synthesis differs from Codex IP run: {u0} vs {u1}')
        # ---- opt ----
        ow = ROOT / 'opt' / 'work'
        shutil.copytree(OPT, ow, symlinks=False)
        for stale in ('CANDIDATE.dcp', 'raw_opt.dcp', 'PROFILE_BASE.dcp'):
            (ow / stale).unlink()
        assert sha256(ow / HPM1_REL) == HPM1_ORIG_SHA
        (ow / HPM1_REL).unlink(); shutil.copyfile(ip / 'candidate_hpm1.dcp', ow / HPM1_REL)
        link = (ow / 'link.tcl').read_text().replace(str(OPT), str(ow))
        assert str(OPT.parent) not in link
        head = link[:link.index('source clean_opt.tcl')] + 'source clean_opt.tcl\nputs PASS_RTL_REBUILD_LINK_OPT\n'
        (ow / 'link_rebuild.tcl').write_text(head)
        receipt['opt'] = dict(hpm1_subdcp=desc(ow / HPM1_REL), link_rebuild=desc(ow / 'link_rebuild.tcl'))
        vivado(ROOT / 'opt', 'link_opt', 'link_rebuild.tcl', ow, 2 * 3600, marker='PASS_RTL_REBUILD_LINK_OPT', receipt=receipt)
        # ---- match ----
        mw = ROOT / 'match' / 'work'; mw.mkdir(parents=True)
        for n in ('EXPECTED.tsv', 'DRIVERS.txt', 'ROUTED_LOADS.tsv', 'ROUTED_DONOR_EQUATION.txt', 'ROUTED_COPY_EQUATION.txt'):
            shutil.copyfile(PLACED / n, mw / n)
        shutil.copyfile(ow / 'CANDIDATE.dcp', mw / 'CANDIDATE.dcp')
        t = (PLACED / 'match_read.tcl').read_text()
        t = t.replace('{ps_board_113_control_integration_placed_001}', '{match}')
        cut = ('    read_checkpoint -incremental -force_incr -directive TimingClosure REFERENCE.dcp\n'
               '    report_incremental_reuse -file REUSE.rpt\n    write_checkpoint REUSE_READY.dcp\n')
        assert t.count(cut) == 1 and t.count('{match}') == 1
        (mw / 'match_rebuild.tcl').write_text(t.replace(cut, ''))
        vivado(ROOT / 'match', 'match', 'match_rebuild.tcl', mw, 3600, marker='UDP_INCREMENTAL_REFERENCE_PREFLIGHT_COMPLETE', receipt=receipt)
        # ---- impl ----
        iw = ROOT / 'impl' / 'work'; iw.mkdir(parents=True)
        for n in ('shared_scope.tcl', 'sid1_setup.tcl', 'receipt_adc_route.tcl', 'ADC_VALID_EXPECTED_MEMBERS.tsv',
                  'ADC_VALID_EXPECTED_PIPS.tsv', 'EXPECTED66.tsv'):
            shutil.copyfile(REFDIR / n, iw / n)
        shutil.copyfile(ROUTED / 'ADC_VALID_EXPECTED_ROUTE.txt', iw / 'ADC_VALID_EXPECTED_ROUTE.txt')
        shutil.copyfile(closure.PAIR / 'CDC_INPUT.tsv', iw / 'CDC_INPUT.tsv')
        shutil.copyfile(CLOSURE / 'veto.tcl', iw / 'veto.tcl')
        closure.closure_xdc(iw)
        eco = (CLOSURE / 'eco.tcl').read_text()
        tail = eco[eco.index('# Item 1/A: re-route only'):]
        (iw / 'impl.tcl').write_text((HERE / 'impl_head.tcl').read_text() + '\n' + tail)
        receipt['impl_inputs'] = {p.name: desc(p) for p in sorted(iw.iterdir())}
        vivado(ROOT / 'impl', 'impl', 'impl.tcl', iw, 6 * 3600,
               (str(mw / 'BRAM_MATCHED.dcp'), str(REF), str(REFDIR / 'qualified.xdc'), str(iw / 'closure.xdc')),
               'PASS_CDC_RESET_CLOSURE_ECO', receipt)
        # ---- veto upper-bound gate (option B, 2026-11-25): Slow max > 3922 ps fails the build ----
        import veto_gate
        receipt['veto_gate'] = veto_gate.check(iw / 'VETO_RAM.tsv'); write_json(ROOT / 'RECEIPT.json', receipt)
        if receipt['veto_gate']['status'] != 'PASS':
            raise RuntimeError(f"veto gate failed: {receipt['veto_gate']['reasons']}")
        # ---- measure ----
        ms = ROOT / 'measure' / 'work'; ms.mkdir(parents=True)
        for n in closure.PAIR_INPUTS:
            shutil.copyfile(closure.PAIR / n, ms / n)
        shutil.copyfile(iw / 'final.dcp', ms / 'candidate.dcp')
        vivado(ROOT / 'measure', 'guards', 'guards.tcl', ms, 3 * 3600, marker='PASS_FINAL_FIXED_GUARD_MEASUREMENT', receipt=receipt)
        receipt.update(status='COMPLETED_RTL_REBUILD_IMPLEMENTATION_AND_REPORTS', final_dcp=desc(iw / 'final.dcp'))
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = {'ref': tree_sha(REFDIR), 'opt': tree_sha(OPT)}
    receipt['reference_unchanged'] = {k: dict(files=len(pre[k]), identical=pre[k] == post[k]) for k in pre}
    receipt['reference_sha256_after'] = sha256(REF)
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now(); write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['reference_unchanged'])


if __name__ == '__main__':
    main()
