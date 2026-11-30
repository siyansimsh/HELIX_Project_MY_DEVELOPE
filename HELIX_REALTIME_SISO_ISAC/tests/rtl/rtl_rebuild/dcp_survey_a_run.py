"""Read-only survey of the rebuild-A reference final.dcp (c213540a) for the rebuild-B plan.

User authorization 2026-12-01: re-run a03 (GT rx<->tx crossings) and b02 (per-exception evaluation) on A,
read-only, runner bound to A's SHA, output in a new directory, thread count limited, shared-host check first.
The whole dcp_survey_a.tcl batch runs in the same single open (a01-a08, b01-b02, c01-c05) so every survey
table is A-based; a07/a08 add the txoutclkpcs_out[0] candidate in both directions (Codex CONSTRAINTS.md).

Differences from dcp_survey_run.py (which stays bound to rtl_rebuild_004 / 5f290515):
  - final.dcp, EFFECTIVE.xdc and the three waiver files are A's and SHA-pinned before start;
  - other users' Xilinx processes are recorded (pid, %CPU, RSS) instead of refusing to start; any Xilinx
    process of this uid still refuses; Vivado runs under nice 10 with general.maxThreads = --threads;
  - A's impl/work tree is SHA-256 checked before and after; nothing is written to any DCP.
No bitstream, no BOOT, no board, no RF. A licence error is BLOCKED (no retry).

  python3 -I dcp_survey_a_run.py --nn 001 [--threads 4] [--only a03,b02]
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, VIVADO_BIN, Blocked, desc, now, run_step, sha256, write_json  # noqa: E402

A_SHA = 'c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc'
IMPL = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003/impl/work'
FINAL = IMPL / 'final.dcp'
EFFECTIVE = IMPL / 'EFFECTIVE.xdc'
WAIVER = HERE.parent / 'cdc_reset_closure/cdc7_waiver.xdc'
WAIVERS20 = HERE.parent / 'cdc_reset_closure/cdc_critical_waivers.xdc'
WAIVERS_A = HERE / 'rebuild_a_cdc_waivers.xdc'
TCL = HERE / 'dcp_survey_a.tcl'
PY = '/home/lab609/.venv/bin/python3'
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
NN = arg('--nn', '001')
THREADS = int(arg('--threads', '4'))
ONLY = arg('--only', '')
ROOT = RESULTS / f'ps_board_113_integrated_rtl_rebuild_a_003_dcp_survey_{NN}'


def tree_sha(d):
    return {str(p.relative_to(d)): sha256(p) for p in sorted(d.rglob('*')) if p.is_file()}


def xilinx_processes():
    me = os.getuid()
    rows = subprocess.run(['ps', '-eo', 'uid=,user:32=,pid=,pcpu=,rss=,etime=,args='], capture_output=True,
                          text=True).stdout.splitlines()
    out = []
    for l in rows:
        f = l.split(None, 6)
        if len(f) < 7:
            continue
        a = f[6]
        if re.search(r'(^|/)(vivado|xsim|xsimk|xelab|xvlog|hw_server|vivado_lab|loader)(\s|$)', a.split()[0]) or \
                re.search(r'Xilinx/Vivado/.*/(bin|lib)/', a) or re.match(r'xsim\.dir/', a):
            out.append(dict(uid=int(f[0]), user=f[1], pid=int(f[2]), pcpu=float(f[3]), rss_kib=int(f[4]),
                            etime=f[5], args=a[:200], own=int(f[0]) == me))
    return out


def prechecks():
    procs = xilinx_processes()
    mem = int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text()).group(1)) // (1024 * 1024)
    rc = subprocess.run([PY, str(SUB / 'scripts/helix-isac'), 'resume-check'], cwd=SUB.parent, capture_output=True, text=True)
    status = json.loads(rc.stdout).get('status') if rc.stdout.strip().startswith('{') else None
    checks = dict(own_xilinx_processes=[p for p in procs if p['own']], other_users_xilinx=[p for p in procs if not p['own']],
                  load_avg=os.getloadavg(), cpus=os.cpu_count(), mem_available_gib=mem, root_exists=ROOT.exists(),
                  final_sha256=sha256(FINAL), resume_check=status, threads=THREADS, only=ONLY)
    ok = (not checks['own_xilinx_processes'] and mem > 20 and not ROOT.exists() and checks['final_sha256'] == A_SHA
          and status == 'CONSISTENT' and 1 <= THREADS <= 4)
    return ok, checks


def main():
    ok, checks = prechecks()
    if not ok:
        print(json.dumps(checks, indent=1)); raise SystemExit('PRECHECK_FAILED: not starting Vivado')
    pre = tree_sha(IMPL)
    ROOT.mkdir()
    receipt = dict(status='RUNNING', started=now(), purpose='rebuild-B plan survey on A (a03/b02 re-run, user 2026-12-01)',
                   prechecks=checks, final_dcp=desc(FINAL), steps=[], bitstream=False, boot=False,
                   hardware_accessed=False, rf_operations=0, dcp_written=False)
    write_json(ROOT / 'PRE_SHA.json', pre); write_json(ROOT / 'RECEIPT.json', receipt)
    try:
        w = ROOT / 'work'; w.mkdir()
        shutil.copyfile(TCL, w / 'dcp_survey_a.tcl')
        shutil.copyfile(EFFECTIVE, w / 'EFFECTIVE.xdc')
        receipt['inputs'] = dict(cdc7=desc(WAIVER), critical20=desc(WAIVERS20), rebuild_a_waivers=desc(WAIVERS_A),
                                 effective=desc(w / 'EFFECTIVE.xdc'), effective_source=desc(EFFECTIVE),
                                 script=desc(w / 'dcp_survey_a.tcl'), runner=desc(Path(__file__)))
        argv = ['nice', '-n', '10', str(VIVADO_BIN / 'vivado'), '-mode', 'batch', '-nojournal', '-nolog',
                '-source', 'dcp_survey_a.tcl', '-tclargs', str(FINAL), str(WAIVER), str(WAIVERS20), str(WAIVERS_A),
                str(w / 'EFFECTIVE.xdc'), ONLY, str(THREADS)]
        r = run_step(ROOT, 'dcp_survey_a', argv, w, 6 * 3600)
        receipt['steps'].append(r); write_json(ROOT / 'RECEIPT.json', receipt)
        out = (ROOT / 'dcp_survey_a/stdout').read_text(errors='replace')
        if r['returncode'] != 0 or 'PASS_DCP_SURVEY' not in out:
            raise RuntimeError(f'dcp_survey_a rc={r["returncode"]} timed_out={r["timed_out"]}')
        steps = [l.split('\t') for l in (w / 'STEPS.tsv').read_text().splitlines()[1:]]
        receipt['tcl_steps'] = [dict(phase=s[0], id=s[1], status=s[2], detail=s[3] if len(s) > 3 else '') for s in steps]
        bad = [s for s in steps if s[2] != 'OK' and not (s[0] == 'probe' and s[1].startswith('o'))]
        if bad:
            raise RuntimeError(f'read-only steps failed: {bad}')
        receipt['status'] = 'COMPLETED_DCP_SURVEY_A'
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e))
    except Exception as e:  # noqa: BLE001
        receipt.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    post = tree_sha(IMPL)
    receipt['unchanged'] = dict(files=len(pre), identical=pre == post)
    receipt['final_dcp_sha256_after'] = sha256(FINAL)
    receipt['other_users_xilinx_after'] = [p for p in xilinx_processes() if not p['own']]
    write_json(ROOT / 'POST_SHA.json', post)
    receipt['finished'] = now(); write_json(ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['unchanged'], receipt['final_dcp_sha256_after'] == A_SHA)


if __name__ == '__main__':
    main()
