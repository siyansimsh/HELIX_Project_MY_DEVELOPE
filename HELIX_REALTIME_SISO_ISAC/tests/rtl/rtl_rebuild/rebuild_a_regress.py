"""Rebuild A XSim regressions on the formal overlay (board/rebuild_a), reusing the firmware
conversation's ported benches (results/pfs1_f2_candidate_001, HANDOFF_F2.md section 8).

Re-runs every F2 run recorded in PORT_RECEIPT.json (startup / raw lifetime / arm_drop, shared_s02),
PORT_UDP_RECEIPT.json (udp terminal, contains the FPD ATB fence cases) and REGRESS_RECEIPT.json
(HPM1 startup5 / three_page, arm_drop). Each argv is replayed unchanged except:
  results/pfs1_f2_candidate_001/rtl/<f>, wrapper/<f>  -> the board/rebuild_a overlay file (same SHA)
  results/pfs1_f2_candidate_001/regress/rtl_q2/<f>    -> a Q2 copy made here from the overlay file by
                                                         the same one-line default change (SHA must equal
                                                         the firmware's Q2 copy)
PASS needs rc 0 and case lines identical to the firmware's recorded F2 case lines.
mailbox_pfs_hold (816) compiles no overlay file; it is run after the rebuild with the new flight times.

  python3 rebuild_a_regress.py --root <results dir that must not exist> [--dry-run]
"""
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
F2 = SUB / 'results/pfs1_f2_candidate_001'
OV = SUB / 'board/rebuild_a'
Q2_EDITS = {'ps_control_fabric_three_pages.sv': ('parameter integer STARTUP_QUAL_CYCLES=262144', 'parameter integer STARTUP_QUAL_CYCLES=2'),
            'ps_sideband_watchdog_emio_candidate_002.sv': ("parameter [31:0] QUAL_CYCLES=32'd262144", "parameter [31:0] QUAL_CYCLES=32'd2")}
REGEX = {'PORT': r'(PASS|FAIL|ARM_|Fatal|ERROR)', 'PORT_UDP': r'(PASS|FAIL|UDP_TERMINAL|Fatal|ERROR)',
         'REGRESS': r'(PASS|FAIL|RESULT|CASE|HPM1|ERROR|Fatal|ARM_|WATCHDOG|VERIFIED)'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def overlay_by_name():
    m = {}
    for l in (OV / 'OVERLAY.tsv').read_text().splitlines()[1:]:
        f = l.split('\t')
        m[Path(f[3]).name] = SUB / f[3]
    return m


def runs():
    out = []
    for tag, rec in (('PORT', 'PORT_RECEIPT.json'), ('PORT_UDP', 'PORT_UDP_RECEIPT.json')):
        for r in json.loads((F2 / rec).read_text())['runs']:
            if r['variant'] == 'f2':
                out.append(dict(tag=tag, name=f"{tag.lower()}_{r.get('bench', 'udp_terminal')}", steps=r['steps'], expect=r['case_lines']))
    for name, b in json.loads((F2 / 'REGRESS_RECEIPT.json').read_text())['benches'].items():
        out.append(dict(tag='REGRESS', name=f'regress_{name}', steps=b['steps'], expect=b['case_lines']))
    # The firmware udp-terminal F2 run used the original wrapper (WATCHDOG_TIMEOUT_CYCLES=96). Also run it
    # with the W-a overlay wrapper; informational (not gating): differences are reported, not hidden.
    udp = [r for r in out if r['tag'] == 'PORT_UDP'][0]
    out.append(dict(udp, name='port_udp_udp_terminal_wa_wrapper', gating=False, wrapper_swap=True))
    return out


def main():
    root = Path(sys.argv[sys.argv.index('--root') + 1]).resolve()
    ov = overlay_by_name()
    q2dir = root / 'rtl_q2'
    plan, subs = runs(), {}
    for r in plan:
        for s in r['steps']:
            for a in s['argv']:
                p = Path(a)
                if str(p).startswith(str(F2 / 'rtl')) or str(p).startswith(str(F2 / 'wrapper')):
                    tgt = ov[p.name]
                    if sha(tgt) != sha(p):
                        raise SystemExit(f'overlay {tgt} differs from delivered {p}')
                    subs[a] = str(tgt)
                elif str(p).startswith(str(F2 / 'regress/rtl_q2')):
                    subs[a] = str(q2dir / p.name)
    print(json.dumps(dict(runs=[r['name'] for r in plan], substitutions=subs), indent=1))
    if '--dry-run' in sys.argv:
        return
    if root.exists():
        raise SystemExit(f'{root} exists')
    q2dir.mkdir(parents=True)
    q2 = {}
    for name, (old, new) in Q2_EDITS.items():
        t = ov[name].read_text()
        if t.count(old) != 1:
            raise SystemExit(f'{name}: default line not found once')
        (q2dir / name).write_text(t.replace(old, new))
        q2[name] = dict(made=sha(q2dir / name), firmware=sha(F2 / 'regress/rtl_q2' / name))
        if q2[name]['made'] != q2[name]['firmware']:
            raise SystemExit(f'{name}: Q2 copy from the overlay differs from the firmware Q2 copy')
    rec = dict(started=time.strftime('%Y-%m-%dT%H:%M:%S%z'), overlay=str(OV / 'OVERLAY.tsv'), overlay_sha256=sha(OV / 'OVERLAY.tsv'),
               q2_copies=q2, runs={}, hardware_accessed=False, rf_operations=0)
    ok = True
    for r in plan:
        wd = root / r['name']; wd.mkdir()
        steps = []
        for i, s in enumerate(r['steps']):
            argv = [subs.get(a, a) for a in s['argv']]
            if r.get('wrapper_swap'):
                argv = [str(ov['design_1_helix_pfs1_0_1.v']) if a.endswith('/design_1_helix_pfs1_0_1.v') else a for a in argv]
            log = wd / f"{i:02d}_{s['step']}.log"
            t0 = time.time()
            with open(log, 'w') as f:
                rc = subprocess.run(argv, cwd=wd, stdout=f, stderr=subprocess.STDOUT, timeout=4 * 3600).returncode
            steps.append(dict(step=s['step'], argv=argv, rc=rc, wall_s=round(time.time() - t0, 1)))
            if rc != 0:
                break
        text = '\n'.join(p.read_text(errors='replace') for p in sorted(wd.glob('[0-9][0-9]_*.log')))   # own step logs only (xsim.log repeats them)
        got = [l for l in text.splitlines() if re.match(REGEX[r['tag']], l)]
        same = got == r['expect']
        passed = all(st['rc'] == 0 for st in steps) and len(steps) == len(r['steps']) and same
        if r.get('gating', True):
            ok &= passed
        rec['runs'][r['name']] = dict(steps=steps, case_lines=got, firmware_case_lines=r['expect'], identical=same, passed=passed,
                                      gating=r.get('gating', True))
        print(r['name'], 'PASS' if passed else 'FAIL', len(got), flush=True)
    rec['status'] = 'PASS_REBUILD_A_REGRESSIONS' if ok else 'FAILED'
    rec['finished'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    (root / 'RECEIPT.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(rec['status'])


if __name__ == '__main__':
    main()
