#!/usr/bin/env python3
"""Rebuild B gate 1a (2026-12-01): differential RTL XSim of the CDC row 7 change in stream_manager_rx_owner.

  python3 -I run_row7.py <new results dir>
orig = board/ip_repo/stream_manager_sid1_1_1/hdl/stream_manager_rx_owner.sv (module renamed in a copy),
cand = board/rebuild_b/rtl/stream_manager_rx_owner.sv. Both use the same side_info_transfer_issue.sv.
Runs under nice 10, single-threaded xelab. Writes RESULTS.tsv, logs and RECEIPT.json; no retry.
"""
import hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
HDL = SUB / 'board/ip_repo/stream_manager_sid1_1_1/hdl'
CAND = SUB / 'board/rebuild_b/rtl/stream_manager_rx_owner.sv'
V = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()


def main(root):
    root = Path(root).resolve(); root.mkdir(parents=True, exist_ok=False)
    orig_txt = (HDL / 'stream_manager_rx_owner.sv').read_text()
    assert orig_txt.count('module stream_manager_rx_owner (') == 1
    (root / 'stream_manager_rx_owner_orig.sv').write_text(
        orig_txt.replace('module stream_manager_rx_owner (', 'module stream_manager_rx_owner_orig ('))
    srcs = [HDL / 'side_info_transfer_issue.sv', root / 'stream_manager_rx_owner_orig.sv', CAND, HERE / 'row7_tb.sv']
    rec = dict(started=now(), hardware_accessed=False, rf_operations=0,
               other_xilinx=subprocess.run(['bash', '-c', "ps -eo user,pid,pcpu,etime,args | grep -E 'vivado|xsim' | grep -v grep || true"],
                                           capture_output=True, text=True).stdout,
               sources=[dict(path=str(p), sha256=sha(p)) for p in srcs + [HDL / 'stream_manager_rx_owner.sv']], steps=[])
    nice = ['nice', '-n', '10']
    steps = [('xvlog', nice + [str(V / 'xvlog'), '-sv'] + [str(p) for p in srcs]),
             ('xelab', nice + [str(V / 'xelab'), 'tb', '-s', 'snap', '-debug', 'off', '-mt', 'off', '-timescale', '1ps/1fs']),
             ('xsim', nice + [str(V / 'xsim'), 'snap', '-R', '-testplusarg', f'OUT={root / "RESULTS.tsv"}'])]
    status = None
    for name, argv in steps:
        t0 = time.monotonic()
        with open(root / f'{name}.log', 'w') as f:
            rc = subprocess.run(argv, cwd=root, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=3600).returncode
        rec['steps'].append(dict(name=name, rc=rc, wall_s=round(time.monotonic() - t0, 2)))
        if rc != 0:
            status = 'FAILED_BUILD' if name != 'xsim' else 'FAILED_SIM'; break
    if status is None:
        res = (root / 'RESULTS.tsv').read_text()
        status = 'PASS_REBUILD_B_ROW7_DIFF_XSIM' if 'DONE\tPASS' in res else 'FAIL_REBUILD_B_ROW7_DIFF_XSIM'
        rec['results'] = dict(path=str(root / 'RESULTS.tsv'), sha256=sha(root / 'RESULTS.tsv'))
    rec.update(status=status, finished=now())
    (root / 'RECEIPT.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(status)


if __name__ == '__main__':
    main(sys.argv[1])
