"""Rebuild B (docs/VIVADO_REBUILD_B_PLAN_001.md, final section 2026-12-01): CDC row 7 + TIMING-7/row 15 + GPIO.

Same stages as rebuild_a.py, starting from A:
  opt     copy of Codex board_opt_001/work; three child DCPs replaced:
          HPM1 and PFS1 by A's children (byte-identical to rebuild_a_003's swaps), stream manager
          (design_1_sid1_replacement_0, 3568cdfe) by the rebuild_b_children result (CDC row 7); link + clean_opt
  match   Codex placed_001 match_read.tcl minus its incremental read (as A)
  impl    incremental place/route against A's final.dcp (c213540a, read only) + closure tail (eco.tcl);
          XDC = qualified.xdc + closure.xdc (A: A-E, E2, CDC-7 + 20 waivers, F2 sync) + rebuild_b_closure.xdc,
          whose objects are asserted by rebuild_b_xdc_check.tcl before placement
  veto    veto_gate.py (option B), as A
  measure Codex guards.tcl on the result (fixed cohorts, 692 rows), as A
User authorization 2026-12-01 (implementation of the final plan). Shared host: other users' Xilinx processes
are recorded, not refused; every Vivado runs under nice 10 and general.maxThreads <= 4 (A's impl raised
place_design to 6; here it stays 4). Runs only when gates 1-3 receipts carry their PASS status. No bitstream,
no BOOT, no board. Not promoted. A Vivado crash is retried once unchanged; anything else stops.

  python3 -I rebuild_b.py --nn NNN [--dry-run]
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
import importlib.util
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location('rebuild_run', HERE / 'run.py')
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)
from common import RESULTS, SUB, Blocked, desc, now, sha256, write_json  # noqa: E402
import veto_gate  # noqa: E402

NN = sys.argv[sys.argv.index('--nn') + 1] if '--nn' in sys.argv else '001'
ROOT = RESULTS / f'ps_board_113_integrated_rtl_rebuild_b_{NN}'
A = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003'
FINAL = A / 'impl/work/final.dcp'
FINAL_SHA = 'c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc'
IPDIR = 'board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip'
GATES = [   # (receipt, expected status)
    (RESULTS / 'rebuild_b_row7_xsim_003/RECEIPT.json', 'PASS_REBUILD_B_ROW7_DIFF_XSIM'),
    (RESULTS / 'rebuild_b_row7_phase_001/RECEIPT.json', 'PASS_ROW7_PHASE32'),
    (RESULTS / 'ps_board_113_integrated_rebuild_b_children_001/RECEIPT.json', 'PASS_REBUILD_B_CHILDREN'),
    (RESULTS / 'rebuild_b_027_regress_001/RECEIPT.json', 'PASS_REBUILD_B_027_REGRESSION'),
]
NEW_SM = json.loads((RESULTS / 'ps_board_113_integrated_rebuild_b_children_001/stream_manager_0_RESULT.json').read_text())['child_dcp']
SWAP = {   # instance: (path in the opt tree, SHA there, source DCP, source SHA)
    'design_1_i/helix_hpm1_control_0': (f'{IPDIR}/design_1_helix_hpm1_control_0_0/design_1_helix_hpm1_control_0_0.dcp', rb.HPM1_ORIG_SHA,
                                        A / f'opt/work/{IPDIR}/design_1_helix_hpm1_control_0_0/design_1_helix_hpm1_control_0_0.dcp',
                                        'e6c2fea49239717cbd20879cf7e18dfdae7c32893739e3853758048ead4ac809'),
    'design_1_i/helix_pfs1_0': (f'{IPDIR}/design_1_helix_pfs1_0_1/design_1_helix_pfs1_0_1.dcp',
                                'a2fcfb409f37fc65a0205685ceaf82d9d47ee9d56a686dcabf166824353081e7',
                                A / f'opt/work/{IPDIR}/design_1_helix_pfs1_0_1/design_1_helix_pfs1_0_1.dcp', None),
    'design_1_i/stream_manager_0': (f'{IPDIR}/design_1_sid1_replacement_0/design_1_sid1_replacement_0.dcp',
                                    '3568cdfe0f0cf6c808e62376b3a8af2c5864b783325bd3321ee2a32b4ea76cc2',
                                    Path(NEW_SM['path']), NEW_SM['sha256']),
}
THREADS_TCL = 'set_param general.maxThreads 4\n'


def xilinx_processes():
    me = os.getuid()
    rows = subprocess.run(['ps', '-eo', 'uid=,user:32=,pid=,pcpu=,rss=,etime=,args='], capture_output=True, text=True).stdout.splitlines()
    out = []
    for l in rows:
        f = l.split(None, 6)
        if len(f) == 7 and (re.search(r'Xilinx/Vivado/.*/(bin|lib)/', f[6]) or re.match(r'xsim\.dir/', f[6])
                            or re.search(r'(^|/)(vivado|xsimk|xelab|xvlog|hw_server)(\s|$)', f[6].split()[0])):
            out.append(dict(uid=int(f[0]), user=f[1], pid=int(f[2]), pcpu=float(f[3]), rss_kib=int(f[4]), etime=f[5],
                            args=f[6][:160], own=int(f[0]) == me))
    return out


def prechecks():
    procs = xilinx_processes()
    mem = int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text()).group(1)) // (1024 * 1024)
    rc = subprocess.run(['/home/lab609/.venv/bin/python3', str(SUB / 'scripts/helix-isac'), 'resume-check'], cwd=SUB.parent,
                        capture_output=True, text=True)
    status = json.loads(rc.stdout).get('status') if rc.stdout.strip().startswith('{') else None
    gates = [dict(receipt=str(p), status=json.loads(p.read_text()).get('status'), expected=e) for p, e in GATES]
    for g in gates:
        g['ok'] = g['status'] == g['expected']
    checks = dict(own_xilinx_processes=[p for p in procs if p['own']], other_users_xilinx=[p for p in procs if not p['own']],
                  load_avg=os.getloadavg(), mem_available_gib=mem, root_exists=ROOT.exists(), final_sha256=sha256(FINAL),
                  reference_sha256=sha256(rb.REF), resume_check=status, gates=gates)
    ok = (not checks['own_xilinx_processes'] and mem > 20 and not ROOT.exists() and checks['final_sha256'] == FINAL_SHA
          and checks['reference_sha256'] == rb.closure.REF_SHA and status == 'CONSISTENT' and all(g['ok'] for g in gates))
    return ok, checks


def main():
    ok, checks = prechecks()
    print(json.dumps(checks, indent=1, default=str))
    if '--dry-run' in sys.argv or not ok:
        if not ok:
            raise SystemExit('PRECHECK_FAILED: not starting Vivado')
        return
    rb.ROOT = ROOT
    rb.BASE = ['nice', '-n', '10'] + rb.BASE
    pre = {'ref': rb.tree_sha(rb.REFDIR), 'opt': rb.tree_sha(rb.OPT), 'a_impl': rb.tree_sha(A / 'impl/work')}
    ROOT.mkdir()
    receipt = dict(status='RUNNING', started=now(), prechecks=checks, reference=desc(FINAL), steps=[],
                   bitstream=False, boot=False, hardware_accessed=False, rf_operations=0,
                   note='Rebuild B; not adopted as reference until the user confirms.')
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        # ---- opt: replace HPM1, PFS1 (A) and the stream manager (row 7) ----
        ow = ROOT / 'opt' / 'work'
        shutil.copytree(rb.OPT, ow, symlinks=False)
        for stale in ('CANDIDATE.dcp', 'raw_opt.dcp', 'PROFILE_BASE.dcp'):
            (ow / stale).unlink()
        a_swaps = json.loads((A / 'RECEIPT.json').read_text())['swaps']
        swaps = {}
        for inst, (rel, want, src, src_sha) in SWAP.items():
            if src_sha is None:
                src_sha = a_swaps[inst]['new']['sha256']
            if sha256(src) != src_sha:
                raise RuntimeError(f'source child for {inst} is not {src_sha}')
            have = sha256(ow / rel)
            if have != want:
                raise RuntimeError(f'unexpected {inst} child in opt copy: {have}')
            (ow / rel).unlink(); shutil.copyfile(src, ow / rel)
            swaps[inst] = dict(replaced_sha256=have, new=desc(ow / rel), source=str(src))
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
               '    report_incremental_reuse -file REUSE.rpt\n    write_checkpoint REUSE_READY.dcp\n')
        assert t.count(cut) == 1
        (mw / 'match_rebuild.tcl').write_text(t.replace(cut, ''))
        rb.vivado(ROOT / 'match', 'match', 'match_rebuild.tcl', mw, 3600, marker='UDP_INCREMENTAL_REFERENCE_PREFLIGHT_COMPLETE', receipt=receipt)
        # ---- impl (incremental reference = A's final.dcp) ----
        iw = ROOT / 'impl' / 'work'; iw.mkdir(parents=True)
        for n in ('shared_scope.tcl', 'sid1_setup.tcl', 'receipt_adc_route.tcl', 'ADC_VALID_EXPECTED_MEMBERS.tsv',
                  'ADC_VALID_EXPECTED_PIPS.tsv', 'EXPECTED66.tsv'):
            shutil.copyfile(rb.REFDIR / n, iw / n)
        shutil.copyfile(rb.ROUTED / 'ADC_VALID_EXPECTED_ROUTE.txt', iw / 'ADC_VALID_EXPECTED_ROUTE.txt')
        shutil.copyfile(rb.closure.PAIR / 'CDC_INPUT.tsv', iw / 'CDC_INPUT.tsv')
        shutil.copyfile(rb.CLOSURE / 'veto.tcl', iw / 'veto.tcl')
        rb.closure.closure_xdc(iw)
        with open(iw / 'closure.xdc', 'a') as fx:
            fx.write('\n############ F2 (rebuild A): rebuild_a_f2_sync.xdc\n' + (HERE / 'rebuild_a_f2_sync.xdc').read_text())
            fx.write('\n' + (HERE / 'rebuild_b_closure.xdc').read_text())
        # closure.xdc must equal A's plus the rebuild B block
        a_xdc = (A / 'impl/work/closure.xdc').read_text()
        b_xdc = (iw / 'closure.xdc').read_text()
        if not b_xdc.startswith(a_xdc) or b_xdc[len(a_xdc):] != '\n' + (HERE / 'rebuild_b_closure.xdc').read_text():
            raise RuntimeError('closure.xdc is not A + rebuild_b_closure.xdc')
        shutil.copyfile(HERE / 'rebuild_b_xdc_check.tcl', iw / 'rebuild_b_xdc_check.tcl')
        receipt['xdc'] = dict(a_closure=desc(A / 'impl/work/closure.xdc'), rebuild_b=desc(HERE / 'rebuild_b_closure.xdc'),
                              check=desc(HERE / 'rebuild_b_xdc_check.tcl'), f2=desc(HERE / 'rebuild_a_f2_sync.xdc'))
        eco = (rb.CLOSURE / 'eco.tcl').read_text()
        text = (HERE / 'impl_head.tcl').read_text() + '\n' + eco[eco.index('# Item 1/A:'):]
        for old, new in (('read_xdc $closure_xdc\n', 'read_xdc $closure_xdc\nsource rebuild_b_xdc_check.tcl\n'),
                         ('set_param general.maxThreads 6\n', THREADS_TCL)):
            if text.count(old) != 1:
                raise RuntimeError(f'impl.tcl edit point not unique: {old!r}')
            text = text.replace(old, new)
        if re.search(r'maxThreads\s+([5-9]|\d\d)', text):
            raise RuntimeError('impl.tcl still raises maxThreads above 4')
        (iw / 'impl.tcl').write_text(text)
        receipt['impl_inputs'] = {p.name: desc(p) for p in sorted(iw.iterdir())}
        rb.vivado(ROOT / 'impl', 'impl', 'impl.tcl', iw, 6 * 3600,
                  (str(mw / 'BRAM_MATCHED.dcp'), str(FINAL), str(rb.REFDIR / 'qualified.xdc'), str(iw / 'closure.xdc')),
                  'PASS_CDC_RESET_CLOSURE_ECO', receipt)
        # ---- veto B gate ----
        receipt['veto_gate'] = veto_gate.check(iw / 'VETO_RAM.tsv'); write_json(ROOT / 'RECEIPT.json', receipt)
        if receipt['veto_gate']['status'] == 'FAIL':
            raise RuntimeError(f"veto gate failed: {receipt['veto_gate']['reasons']}")
        # ---- measure ----
        ms = ROOT / 'measure' / 'work'; ms.mkdir(parents=True)
        for n in rb.closure.PAIR_INPUTS:
            shutil.copyfile(rb.closure.PAIR / n, ms / n)
        shutil.copyfile(iw / 'final.dcp', ms / 'candidate.dcp')
        rb.vivado(ROOT / 'measure', 'guards', 'guards.tcl', ms, 3 * 3600, marker='PASS_FINAL_FIXED_GUARD_MEASUREMENT', receipt=receipt)
        receipt.update(status='COMPLETED_REBUILD_B_IMPLEMENTATION', final_dcp=desc(iw / 'final.dcp'),
                       veto_pending_xsim=receipt['veto_gate']['status'] == 'NEEDS_XSIM_COVERAGE')
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = {'ref': rb.tree_sha(rb.REFDIR), 'opt': rb.tree_sha(rb.OPT), 'a_impl': rb.tree_sha(A / 'impl/work')}
    receipt['reference_unchanged'] = {k: (pre[k] == post[k]) for k in pre}
    receipt['other_users_xilinx_after'] = [p for p in xilinx_processes() if not p['own']]
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now(); write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['reference_unchanged'])


if __name__ == '__main__':
    main()
