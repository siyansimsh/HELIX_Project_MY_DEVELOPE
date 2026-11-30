#!/usr/bin/env python3
"""Rebuild B gate 3 (2026-12-01): replay the mapped-manager SID1 027 regression with the rebuilt stream
manager funcsim netlist (CDC row 7) and compare with the original two grids.

  python3 -I run_027.py <new results dir> <candidate funcsim .v>
Replays the four tool commands of results/ps_board_113_manager_pre_mask_sid1_027_001 exactly (argv from
its COMMAND.json), twice in separate work dirs:
  control   original manager_functional.v (3568cdfe child) -> must reproduce the original PASS (harness check)
  candidate only manager_functional.v replaced by the given funcsim
Each run must show the six 027 markers once, 24 raw datagrams, and both grids byte-identical to
ps_board_113_tx_commit_receipt_only_027_001/RECOVERED_GRID_{1,2}.raw (same decode as the 027 review()).
nice 10; xelab keeps the original --mt 2. No retry.
"""
import hashlib, json, re, shutil, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
R = SUB / 'results'
SRC = R / 'ps_board_113_manager_pre_mask_sid1_027_001'
ORIG_NET = R / 'ps_board_113_manager_pre_mask_native_001/work/manager_functional.v'
REF = [R / f'ps_board_113_tx_commit_receipt_only_027_001/RECOVERED_GRID_{i}.raw' for i in (1, 2)]
MARKERS = ('SID_RF_OFFER_HELD_THROUGH_PAUSE', 'DESC_QUEUED_AFTER_CREDITS 2 2', 'SID_WRONG_SLOT_ACK_HELD',
           'DESC_STALE_REJECT 1 2 27', 'SID_FAULT_SLOT_HELD_AND_NO_REARM', 'PASS_MAPPED_MANAGER_SID1_027 raw=24360 datagrams=27')


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()


def replay(work, netlist):
    work.mkdir(parents=True)
    old = str(SRC / 'work')
    for n in ('payload.mem', 'run.tcl'):
        shutil.copyfile(SRC / 'work' / n, work / n)
    ini = (SRC / 'work/xsim.ini').read_text()
    assert ini.count(old) == 1
    (work / 'xsim.ini').write_text(ini.replace(old, str(work)))
    steps = []
    for name in ('vhdl_compile', 'rtl_compile', 'elaborate', 'simulate'):
        cmd = json.loads((SRC / name / 'COMMAND.json').read_text())
        argv = [str(netlist) if a == str(ORIG_NET) else a for a in cmd['argv']]
        if name == 'rtl_compile':
            assert argv.count(str(netlist)) == 1
        t0 = time.monotonic()
        with open(work / f'{name}.log', 'w') as f:
            rc = subprocess.run(['nice', '-n', '10'] + argv, cwd=work, stdout=f, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, timeout=4 * 3600).returncode
        steps.append(dict(name=name, rc=rc, wall_s=round(time.monotonic() - t0, 2)))
        if rc != 0:
            return dict(steps=steps, ok=False, reason=f'{name} rc={rc}')
    log = (work / 'simulate.log').read_text(errors='replace')
    out = dict(steps=steps, markers={m: log.count(m) for m in MARKERS})
    rows = re.findall(r'^UDP_WORD 11 (\d+) \d+ [01] ff ([0-9a-f]{16})$', log, re.M)
    raw_packets = sorted({int(pid) for pid, length in re.findall(r'^UDP_IP 11 (\d+) (\d+) ', log, re.M) if int(length) > 2000})
    out['raw_datagrams'] = len(raw_packets)
    grids = []
    if len(raw_packets) == 24:
        for index in (0, 1):
            capture = b''
            for pid in raw_packets[index * 12:(index + 1) * 12]:
                packet = [int(word, 16).to_bytes(8, 'little') for n, word in rows if int(n) == pid]
                capture += b''.join(packet[1:])
            (work / f'GRID_{index + 1}.raw').write_bytes(capture)
            grids.append(dict(bytes=len(capture), sha256=hashlib.sha256(capture).hexdigest(),
                              equal_reference=capture == REF[index].read_bytes()))
    out['grids'] = grids
    out['ok'] = all(v == 1 for v in out['markers'].values()) and len(grids) == 2 and all(g['equal_reference'] for g in grids)
    return out


def main(root, cand):
    root = Path(root).resolve(); cand = Path(cand).resolve()
    root.mkdir(parents=True, exist_ok=False)
    rec = dict(started=now(), hardware_accessed=False, rf_operations=0, source_run=str(SRC),
               reference=[dict(path=str(p), sha256=sha(p)) for p in REF],
               control_netlist=dict(path=str(ORIG_NET), sha256=sha(ORIG_NET)),
               candidate_netlist=dict(path=str(cand), sha256=sha(cand)),
               other_xilinx=subprocess.run(['bash', '-c', "ps -eo user,pid,pcpu,etime,args | grep -E 'vivado|xsim' | grep -v grep || true"],
                                           capture_output=True, text=True).stdout)
    rec['control'] = replay(root / 'control', ORIG_NET)
    rec['candidate'] = replay(root / 'candidate', cand) if rec['control']['ok'] else dict(ok=False, reason='control did not reproduce')
    rec['status'] = 'PASS_REBUILD_B_027_REGRESSION' if rec['control']['ok'] and rec['candidate']['ok'] else 'FAIL_REBUILD_B_027_REGRESSION'
    rec['finished'] = now()
    (root / 'RECEIPT.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(rec['status'], json.dumps({k: rec[k].get('grids') for k in ('control', 'candidate')}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
