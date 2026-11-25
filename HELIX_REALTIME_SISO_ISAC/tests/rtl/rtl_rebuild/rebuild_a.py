"""Rebuild A (docs/VIVADO_REBUILD_A_PLAN_001.md): W-a + S0-1 F2 + veto B gate.

Same stages as run.py (rtl_rebuild_004), with two child DCPs replaced instead of one:
  opt     copy of Codex board_opt_001/work; HPM1 (577aea17...) and PFS1 (a2fcfb40...) child DCPs
          replaced by the rebuild_a_children.py results; link + clean_opt
  match   Codex placed_001 match_read.tcl (BRAM write-enable copy) minus its incremental read
  impl    incremental place/route against the current reference final.dcp (5f290515, read only)
          + closure tail (eco.tcl); XDC = qualified.xdc + closure.xdc (A-E, E2, CDC-7 + 20 waivers)
  veto    veto_gate.py (option B): Slow max > 3922 ps or incomplete measurement fails the build
  measure Codex guards.tcl on the result (fixed cohorts, 692 rows)
Conditional pre-authorization (user, 2026-11-25): runs only when the children, netlist-constant and
regression receipts given in --ready all carry their PASS status and the prechecks hold (no other
Vivado/XSim, > 20 GiB available, ROOT absent, resume-check CONSISTENT). No bitstream, no BOOT, no
board. Not promoted automatically. A Vivado crash is retried once unchanged; anything else stops.

  python3 rebuild_a.py --ready <READY.json> [--dry-run]
READY.json: {"children": <dir>, "netcheck": <dir>, "regressions": [{"receipt": <path>, "status": <expected>}, ...]}
"""
import json
import shutil
import sys
from pathlib import Path
import importlib.util
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('rebuild_run', HERE / 'run.py')
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)
from common import RESULTS, Blocked, desc, now, sha256, write_json  # noqa: E402
import veto_gate  # noqa: E402

NN = sys.argv[sys.argv.index('--nn') + 1] if '--nn' in sys.argv else '001'
ROOT = RESULTS / f'ps_board_113_integrated_rtl_rebuild_a_{NN}'
FINAL = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004/impl/work/final.dcp'
FINAL_SHA = '5f29051512e6e29a0d17547aa63e28c9cd8212d36c8aeba7322e6811e1e5a4fb'
IPDIR = 'board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip'
SWAP = {   # instance: (path in the opt tree, SHA of the file there, children result file)
    'design_1_i/helix_hpm1_control_0': (f'{IPDIR}/design_1_helix_hpm1_control_0_0/design_1_helix_hpm1_control_0_0.dcp',
                                        rb.HPM1_ORIG_SHA, 'helix_hpm1_control_0_RESULT.json'),
    'design_1_i/helix_pfs1_0': (f'{IPDIR}/design_1_helix_pfs1_0_1/design_1_helix_pfs1_0_1.dcp',
                                'a2fcfb409f37fc65a0205685ceaf82d9d47ee9d56a686dcabf166824353081e7', 'helix_pfs1_0_RESULT.json'),
}


def ready_check(ready):
    r = json.loads(Path(ready).read_text())
    out = dict(ready=desc(Path(ready)), items=[])
    ch = json.loads((Path(r['children']) / 'RECEIPT.json').read_text())
    out['items'].append(dict(kind='children', status=ch['status'], ok=ch['status'] == 'PASS_REBUILD_A_CHILDREN'))
    nc = json.loads((Path(r['netcheck']) / 'RECEIPT.json').read_text())
    out['items'].append(dict(kind='netcheck', status=nc['status'], ok=nc['status'] == 'PASS_REBUILD_A_NETLIST_CONSTANTS'))
    for g in r['regressions']:
        st = json.loads(Path(g['receipt']).read_text()).get('status')
        out['items'].append(dict(kind='regression', receipt=g['receipt'], status=st, expected=g['status'], ok=st == g['status']))
    out['ok'] = all(i['ok'] for i in out['items']) and len(r['regressions']) > 0
    return out, r, ch


def main():
    ready_path = sys.argv[sys.argv.index('--ready') + 1]
    rdy, r, ch = ready_check(ready_path)
    _, checks = rb.closure.prechecks()
    checks.pop('root_exists', None); checks['rebuild_root_exists'] = ROOT.exists()
    checks['final_sha256'] = sha256(FINAL)
    ok = (not checks['other_tool_processes'] and checks['mem_available_gib'] > 20 and not ROOT.exists()
          and checks['reference_sha256'] == rb.closure.REF_SHA and checks['resume_check'] == 'CONSISTENT'
          and checks['final_sha256'] == FINAL_SHA and rdy['ok'])
    print(json.dumps(dict(checks=checks, ready=rdy), indent=1, default=str))
    if '--dry-run' in sys.argv or not ok:
        if not ok:
            raise SystemExit('PRECHECK_FAILED: not starting Vivado')
        return
    rb.ROOT = ROOT
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'opt': rb.tree_sha(rb.OPT), 'final': sha256(FINAL)}
    ROOT.mkdir()
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, ready=rdy, reference=desc(FINAL), steps=[],
                   bitstream=False, boot=False, hardware_accessed=False, rf_operations=0,
                   note='Rebuild A; not adopted as reference until the user confirms.')
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        # ---- opt: replace HPM1 and PFS1 ----
        ow = ROOT / 'opt' / 'work'
        shutil.copytree(rb.OPT, ow, symlinks=False)
        for stale in ('CANDIDATE.dcp', 'raw_opt.dcp', 'PROFILE_BASE.dcp'):
            (ow / stale).unlink()
        swaps = {}
        for inst, (rel, want, resf) in SWAP.items():
            new = Path(json.loads((Path(r['children']) / resf).read_text())['child_dcp']['path'])
            have = sha256(ow / rel)
            if have != want:
                raise RuntimeError(f'unexpected {inst} child in opt copy: {have}')
            (ow / rel).unlink(); shutil.copyfile(new, ow / rel)
            swaps[inst] = dict(replaced_sha256=have, new=desc(ow / rel), source=str(new))
        receipt['swaps'] = swaps
        link = (ow / 'link.tcl').read_text().replace(str(rb.OPT), str(ow))
        assert str(rb.OPT.parent) not in link
        head = link[:link.index('source clean_opt.tcl')] + 'source clean_opt.tcl\nputs PASS_RTL_REBUILD_LINK_OPT\n'
        (ow / 'link_rebuild.tcl').write_text(head)
        rb.vivado(ROOT / 'opt', 'link_opt', 'link_rebuild.tcl', ow, 2 * 3600, marker='PASS_RTL_REBUILD_LINK_OPT', receipt=receipt)
        # ---- match ----
        mw = ROOT / 'match' / 'work'; mw.mkdir(parents=True)
        for n in ('EXPECTED.tsv', 'DRIVERS.txt', 'ROUTED_LOADS.tsv', 'ROUTED_DONOR_EQUATION.txt', 'ROUTED_COPY_EQUATION.txt'):
            shutil.copyfile(rb.PLACED / n, mw / n)
        shutil.copyfile(ow / 'CANDIDATE.dcp', mw / 'CANDIDATE.dcp')
        t = (rb.PLACED / 'match_read.tcl').read_text().replace('{ps_board_113_control_integration_placed_001}', '{match}')
        cut = ('    read_checkpoint -incremental -force_incr -directive TimingClosure REFERENCE.dcp\n'
               '    report_incremental_reuse -file REUSE.rpt\n    write_checkpoint REUSE_READY.dcp\n')   # as run.py (rebuild_a_001 had REUSE_READ.rpt: assertion failed)
        assert t.count(cut) == 1
        (mw / 'match_rebuild.tcl').write_text(t.replace(cut, ''))
        rb.vivado(ROOT / 'match', 'match', 'match_rebuild.tcl', mw, 3600, marker='UDP_INCREMENTAL_REFERENCE_PREFLIGHT_COMPLETE', receipt=receipt)
        # ---- impl (incremental reference = current final.dcp) ----
        iw = ROOT / 'impl' / 'work'; iw.mkdir(parents=True)
        for n in ('shared_scope.tcl', 'sid1_setup.tcl', 'receipt_adc_route.tcl', 'ADC_VALID_EXPECTED_MEMBERS.tsv',
                  'ADC_VALID_EXPECTED_PIPS.tsv', 'EXPECTED66.tsv'):
            shutil.copyfile(rb.REFDIR / n, iw / n)
        shutil.copyfile(rb.ROUTED / 'ADC_VALID_EXPECTED_ROUTE.txt', iw / 'ADC_VALID_EXPECTED_ROUTE.txt')
        shutil.copyfile(rb.closure.PAIR / 'CDC_INPUT.tsv', iw / 'CDC_INPUT.tsv')
        shutil.copyfile(rb.CLOSURE / 'veto.tcl', iw / 'veto.tcl')
        rb.closure.closure_xdc(iw)
        # F2 synchronizer constraints (rebuild A only; cells absent from 5f290515), user 2026-11-25
        f2x = (HERE / 'rebuild_a_f2_sync.xdc').read_text()
        with open(iw / 'closure.xdc', 'a') as fx:
            fx.write('\n############ F2 (rebuild A): rebuild_a_f2_sync.xdc\n' + f2x)
        receipt['f2_sync_xdc'] = desc(HERE / 'rebuild_a_f2_sync.xdc')
        eco = (rb.CLOSURE / 'eco.tcl').read_text()
        (iw / 'impl.tcl').write_text((HERE / 'impl_head.tcl').read_text() + '\n' + eco[eco.index('# Item 1/A:'):])   # current eco.tcl: re-route only first stages still negative
        receipt['impl_inputs'] = {p.name: desc(p) for p in sorted(iw.iterdir())}
        rb.vivado(ROOT / 'impl', 'impl', 'impl.tcl', iw, 6 * 3600,
                  (str(mw / 'BRAM_MATCHED.dcp'), str(FINAL), str(rb.REFDIR / 'qualified.xdc'), str(iw / 'closure.xdc')),
                  'PASS_CDC_RESET_CLOSURE_ECO', receipt)
        # ---- veto B gate ----
        receipt['veto_gate'] = veto_gate.check(iw / 'VETO_RAM.tsv'); write_json(ROOT / 'RECEIPT.json', receipt)
        if receipt['veto_gate']['status'] == 'FAIL':
            raise RuntimeError(f"veto gate failed: {receipt['veto_gate']['reasons']}")
        # NEEDS_XSIM_COVERAGE: continue (guards measurement gives the PEER/FLIGHT corners for the 816-case re-run);
        # the gates step passes veto only with a passing mailbox_pfs_hold receipt at the measured worst.
        # ---- measure ----
        ms = ROOT / 'measure' / 'work'; ms.mkdir(parents=True)
        for n in rb.closure.PAIR_INPUTS:
            shutil.copyfile(rb.closure.PAIR / n, ms / n)
        shutil.copyfile(iw / 'final.dcp', ms / 'candidate.dcp')
        rb.vivado(ROOT / 'measure', 'guards', 'guards.tcl', ms, 3 * 3600, marker='PASS_FINAL_FIXED_GUARD_MEASUREMENT', receipt=receipt)
        receipt.update(status='COMPLETED_REBUILD_A_IMPLEMENTATION', final_dcp=desc(iw / 'final.dcp'),
                       veto_pending_xsim=receipt['veto_gate']['status'] == 'NEEDS_XSIM_COVERAGE')
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = {'ref': rb.tree_sha(rb.REFDIR), 'opt': rb.tree_sha(rb.OPT), 'final': sha256(FINAL)}
    receipt['reference_unchanged'] = {k: (pre[k] == post[k]) for k in pre}
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now(); write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['reference_unchanged'])


if __name__ == '__main__':
    main()
