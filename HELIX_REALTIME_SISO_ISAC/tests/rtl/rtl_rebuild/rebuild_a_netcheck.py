"""Rebuild A netlist constant check (VIVADO_REBUILD_A_PLAN_001.md; W-a 12,500,000 and F2 262,144).

Elaborates netcheck_tb.sv twice into ROOT (must not exist):
  rtl      PFS1 + HPM1 sources from board/MANIFEST with the board/rebuild_a overlay applied
  netlist  write_verilog -mode funcsim of the rebuilt PFS1 and HPM1 child DCPs
and runs case N1 in both. PASS needs identical port event times / register reads in both, and the
RTL-run W-a interval (last heartbeat edge -> watchdog_faults[5]) within 12,500,000 .. 12,500,010
monitor clocks. Nothing is written outside ROOT; no DCP is opened here.

  python3 rebuild_a_netcheck.py --pfs1-funcsim <v> --hpm1-funcsim <v> --root <results dir> [--dry-run]
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
BOARD = SUB / 'board'
V = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
GLBL = Path('/home/lab609/Xilinx/Vivado/2022.2/data/verilog/src/glbl.v')
GEN = SUB / 'results/ps_board_113_integrated_rtl_rebuild_004/opt/work/board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip'
RESETS = [GEN / f'{n}/synth/{n}.vhd' for n in ('design_1_rst_ps8_0_96M_0', 'design_1_rst_ddr4_0_333M1_0', 'design_1_rst_ps8_0_96M3_0')]
CHILDREN = ('design_1_i/helix_pfs1_0', 'design_1_i/helix_hpm1_control_0')
W_A = 12_500_000
CLK1_NS = 8.000   # netcheck_tb toggles every #(8.00008*500) ps; with 1 ps resolution that is 4000 ps, so 8.000 ns
COLS = ['case', 'udp', 'rf', 'hpm1_arready', 'permit', 'last_hb', 'timeout', 'other_fault',
        'su_pre', 'su_end', 'lf_end', 'watchdog_faults', 'raw_reset_faults', 'udp_rf_permit']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rtl_sources():
    rows = [l.rstrip('\n').split('\t') for l in (BOARD / 'MANIFEST.tsv').read_text().splitlines() if not l.startswith('#')][1:]
    ov = {}
    ovf = BOARD / 'rebuild_a/OVERLAY.tsv'
    for l in ovf.read_text().splitlines()[1:]:
        orig, bref, rsha, opath, osha, _ = l.split('\t')
        if sha(SUB / opath) != osha:
            raise SystemExit(f'overlay SHA mismatch {opath}')
        ov[bref] = SUB / opath
    srcs, seen, names = [], set(), {}
    for r in rows:
        if r[0] in CHILDREN and r[1] == 'rtl' and r[2] not in seen:
            seen.add(r[2])
            if sha(SUB / r[2]) != r[3]:
                raise SystemExit(f'board SHA mismatch {r[2]}')
            src = ov.get(r[2], SUB / r[2])
            name = Path(r[2]).name
            if name in names:   # same file shared by PFS1 and HPM1 (legacy_domain_reset_release.sv)
                if sha(names[name]) != sha(src):
                    raise SystemExit(f'{name}: PFS1 and HPM1 copies differ')
                continue
            names[name] = src
            srcs.append(src)
    return srcs, {k: str(v) for k, v in ov.items()}


def run(argv, cwd, log, timeout):
    t0 = time.time()
    with open(log, 'w') as f:
        rc = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode
    return dict(argv=argv, rc=rc, wall_s=round(time.time() - t0, 1), log=str(log))


def build_and_run(root, name, sv, v, libs):
    d = root / name; d.mkdir()
    steps = []
    plan = [('xvlog_sv', [str(V / 'xvlog'), '-sv'] + (['-L', 'xpm'] if 'xpm' in libs else []) + [str(p) for p in sv]),
            ('xvlog_v', [str(V / 'xvlog')] + [str(p) for p in v]),
            ('xvhdl', [str(V / 'xvhdl')] + [str(p) for p in RESETS]),
            ('xelab', [str(V / 'xelab'), 'netcheck_tb', 'glbl', '-s', 'snap', '-debug', 'off', '-timescale', '1ns/1ps']
             + sum((['-L', l] for l in libs), [])),
            ('xsim', [str(V / 'xsim'), 'snap', '-R', '-testplusarg', 'CASE=N1', '-testplusarg', f'OUT={d / "N1.tsv"}'])]
    for step, argv in plan:
        if not argv[1:] or (step == 'xvlog_sv' and not sv):
            continue
        r = run(argv, d, d / f'{step}.log', 4 * 3600 if step == 'xsim' else 1800)
        r['name'] = step; steps.append(r)
        if r['rc'] != 0:
            return dict(status='FAILED', failed_step=step, steps=steps)
    row = (d / 'N1.tsv').read_text().strip().split('\t')
    return dict(status='RAN', steps=steps, row=dict(zip(COLS, row)))


def main():
    a = sys.argv
    pfs1, hpm1 = Path(a[a.index('--pfs1-funcsim') + 1]).resolve(), Path(a[a.index('--hpm1-funcsim') + 1]).resolve()
    root = Path(a[a.index('--root') + 1]).resolve()
    srcs, overlay = rtl_sources()
    sv = [p for p in srcs if p.suffix == '.sv'] + [HERE / 'netcheck_tb.sv']
    v = [p for p in srcs if p.suffix == '.v'] + [GLBL]
    plan = dict(rtl=dict(sv=[str(p) for p in sv], v=[str(p) for p in v]), overlay=overlay,
                netlist=dict(pfs1=str(pfs1), hpm1=str(hpm1)), resets=[str(p) for p in RESETS])
    if '--dry-run' in a:
        print(json.dumps(plan, indent=1)); return
    if root.exists():
        raise SystemExit(f'{root} exists')
    root.mkdir(parents=True)
    rec = dict(plan=plan, inputs={str(p): sha(p) for p in sv + v + RESETS + [pfs1, hpm1]}, started=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
               hardware_accessed=False, rf_operations=0)
    libs_rtl = ['xpm', 'unisims_ver', 'unisim', 'proc_sys_reset_v5_0_13', 'lib_cdc_v1_0_2']
    rec['rtl'] = build_and_run(root, 'rtl', sv, v, libs_rtl)
    # funcsim netlists carry their own specialized xpm_* modules; -L xpm would bind those instances to the
    # parameterized xpm library (default widths) instead (netcheck_002: 448 vs 1 width warnings, X reads).
    libs_net = [l for l in libs_rtl if l != 'xpm']
    rec['netlist'] = build_and_run(root, 'netlist', [HERE / 'netcheck_tb.sv'], [pfs1, hpm1, GLBL], libs_net)
    rec['netlist']['libs'] = libs_net
    ok = rec['rtl']['status'] == rec['netlist']['status'] == 'RAN'
    if ok:
        r0, r1 = rec['rtl']['row'], rec['netlist']['row']
        diffs = {k: (r0[k], r1[k]) for k in COLS[1:] if r0[k] != r1[k]}
        cycles = None
        if r0['timeout'] != '-' and r0['last_hb'] != '-':
            cycles = (float(r0['timeout']) - float(r0['last_hb'])) / CLK1_NS
        rec['compare'] = dict(identical=not diffs, diffs=diffs, w_a_cycles_rtl=cycles,
                              w_a_in_range=cycles is not None and W_A <= cycles <= W_A + 10,
                              no_other_fault=r0['other_fault'] == '-' and r1['other_fault'] == '-')
        ok = not diffs and rec['compare']['w_a_in_range'] and rec['compare']['no_other_fault']
    rec['status'] = 'PASS_REBUILD_A_NETLIST_CONSTANTS' if ok else 'FAILED'
    (root / 'RECEIPT.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(rec['status'], json.dumps(rec.get('compare'), indent=1))


if __name__ == '__main__':
    main()
