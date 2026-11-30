#!/usr/bin/env python3
"""Network control path XSim (2026-12-01). Build once in a scratch work dir, run each MODE once.
usage: run_net.py <scratch_work_dir> <mode,...>
Writes RESULTS.tsv, logs/ and XSIM_RECEIPT.json next to this script's parent directory. No retry."""
import hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT.parents[1]                     # HELIX_REALTIME_SISO_ISAC
B = SUB / 'board'
V = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
UDP = B / 'bd/cwd/udp_stack_0'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()

def sources():
    seen, out = set(), []
    def add(p):
        p = Path(p)
        if p.name in seen: return
        seen.add(p.name); out.append(p)
    for p in sorted((UDP / 'overlay').glob('*.v')): add(p)          # overlay top + S00 first
    for p in sorted((UDP / 'seed_package/hdl').glob('*.v')): add(p)
    add(UDP / 'seed_package/src/lfsr.v')
    for d in ('design_1_helix_ethernet_axis_0_0', 'design_1_helix_network_control_0_1', 'design_1_helix_pbm1_dma_0_0'):
        for p in sorted((B / 'rtl' / d).glob('*.sv')) + sorted((B / 'rtl' / d).glob('*.v')): add(p)
    add(B / 'rebuild_a/rtl/helix_hpm1_control_0/ps_control_fabric_three_pages.sv')   # F2 version (rebuild A)
    for n in ('legacy_domain_reset_release.sv', 'ps_hpm1_control_bd_mount.v', 'design_1_helix_hpm1_control_0_0.v'):
        add(B / 'rtl/helix_hpm1_control_0' / n)
    wrappers = [
        B / 'gen/ps_generated_board_synth_022/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_ethernet_axis_0_0/synth/design_1_helix_ethernet_axis_0_0.v',
        B / 'gen/ps_generated_board_synth_026/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_network_control_0_1/synth/design_1_helix_network_control_0_1.v',
        B / 'gen/ps_generated_board_synth_022/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_pbm1_dma_0_0/synth/design_1_helix_pbm1_dma_0_0.v']
    for p in wrappers: add(p)
    add(ROOT / 'tb/eth_10g_0_stub.v')
    add(ROOT / 'tb/tb_net.sv')
    return out

def run(argv, cwd, log, timeout):
    t0 = time.monotonic()
    with open(log, 'w') as f:
        try:
            rc = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                                stdin=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:
            rc = 'TIMEOUT'
    return rc, round(time.monotonic() - t0, 2)

def main(work, modes, tag='net'):
    work = Path(work); work.mkdir(parents=True, exist_ok=False)
    logs = ROOT / 'logs'; logs.mkdir(exist_ok=True)
    nice = ['nice', '-n', '10']
    srcs = sources()
    receipt = {'started': now(), 'work_dir': str(work), 'hardware_accessed': False, 'rf_operations': 0,
               'other_vivado_before': subprocess.run(['bash', '-c', "ps -eo user,pid,etime,cmd | grep -i -E 'vivado|xsim|xelab|xvlog|hw_server' | grep -v grep || true"],
                                                     capture_output=True, text=True).stdout,
               'hwh': {'path': str(ROOT / 'gen/design_1_B.hwh'), 'sha256': sha(ROOT / 'gen/design_1_B.hwh')},
               'sources': [{'path': str(p), 'sha256': sha(p)} for p in srcs] +
                          [{'path': str(ROOT / 'gen' / n), 'sha256': sha(ROOT / 'gen' / n)} for n in ('nets.svh', 'insts.svh')],
               'steps': [], 'runs': []}
    # tb_net.sv includes ../gen/*.svh relative to tb/; frames are read from the run dir
    for n in ('frame_readreg.hex', 'frame_arp_req.hex'):
        (work / n).write_bytes((ROOT / 'tb' / n).read_bytes())
    steps = [('xvlog', nice + [str(V / 'xvlog'), '-sv', '-L', 'xpm', '-i', str(ROOT / 'tb'), '-i', str(ROOT / 'gen')] +
                     [str(p) for p in srcs] + ['/home/lab609/Xilinx/Vivado/2022.2/data/verilog/src/glbl.v']),
             ('xvhdl', nice + [str(V / 'xvhdl'), str(UDP / 'seed_package/src/vt_single_sync.vhd')]),
             ('xelab', nice + [str(V / 'xelab'), 'tb', 'glbl', '-s', 'snap', '-debug', 'off', '-timescale', '1ps/1ps',
                               '-L', 'xpm', '-L', 'unisims_ver', '-L', 'unisim'])]
    for name, argv in steps:
        rc, wall = run(argv, work, logs / f'{tag}_{name}.log', 3600)
        receipt['steps'].append({'name': name, 'rc': rc, 'wall_s': wall})
        if rc != 0:
            receipt['status'] = 'FAILED_BUILD'
            (ROOT / f'XSIM_RECEIPT_{tag}.json').write_text(json.dumps(receipt, indent=1) + '\n')
            raise SystemExit(f'{name} rc={rc}')
    results = ROOT / f'RESULTS_{tag}.tsv'
    if not results.exists(): results.write_text('mode\tcheck\tresult\tsim_time_ps\n')
    for mode in modes:
        rc, wall = run(nice + [str(V / 'xsim'), 'snap', '-R', '-testplusarg', f'MODE={mode}',
                               '-testplusarg', f'OUT={results}'], work, logs / f'{tag}_run_{mode}.log', 7200)
        text = (logs / f'{tag}_run_{mode}.log').read_text(errors='replace')
        done = [l for l in text.splitlines() if l.startswith('RESULT DONE')]
        receipt['runs'].append({'mode': mode, 'rc': rc, 'wall_s': wall, 'done': done[-1] if done else None})
        print(mode, rc, wall, done[-1] if done else 'NO_DONE', flush=True)
    ok = all(r['rc'] == 0 and r['done'] and r['done'].endswith('PASS') for r in receipt['runs'])
    receipt['status'] = 'PASS_NET_CONTRACT_XSIM' if ok else 'HAS_FAIL'
    receipt['results'] = {'path': str(results), 'sha256': sha(results)}
    receipt['finished'] = now()
    (ROOT / f'XSIM_RECEIPT_{tag}.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(receipt['status'])

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2].split(','), sys.argv[3] if len(sys.argv) > 3 else 'net')
