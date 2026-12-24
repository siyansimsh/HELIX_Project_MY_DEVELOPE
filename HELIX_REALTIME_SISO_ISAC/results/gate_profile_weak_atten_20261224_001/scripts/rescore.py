"""Rescore every archived conducted boot gate (results/*/BOOT_GATE/S4) three ways, read-only:
  original    runbooks/p3_p0/boot_gate.py score (unchanged file)
  standard    demo_prep_005/boot_gate_profile.py --gate-profile standard score
  weak-atten  demo_prep_005/boot_gate_profile.py --gate-profile weak-atten score
Old receipts are only read; every output goes to rescore/<boot>/<name>.json in this directory.
Checks: (1) standard == original exactly on every scored field, and both equal the stored BOOT_GATE.json
(discrete fields exactly, floats within a relative 1e-9: the stored receipts were computed with an older numpy);
(2) weak-atten verdicts of the five named boots as expected (12/24 BOOT02, 03, 05 PASS; 12/16 BOOT01 and
12/22 BOOT01 FAIL). A mismatch is reported, never fixed by changing a threshold. Output: RESCORE.json.
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
SUB = R.parent
PY = sys.executable
ORIGINAL = SUB / 'runbooks/p3_p0/boot_gate.py'
WRAPPER = R / 'demo_prep_005/boot_gate_profile.py'
FIELDS = ('verdict', 'reasons', 'steady_snr_median_db', 'snr_denominator', 'tap_bin', 'evm_bad', 'phase_bad',
          'windows', 'openings', 'counts', 'raw_count', 'paired', 'session', 'image', 'boot_sha256', 'run_id')
EXPECTED_WEAK = {'p3_lab_20261224_P3PDUA_A2_boot2': 'PASS', 'p3_lab_20261224_P3PDUA_A2_boot3': 'PASS',
                 'p3_lab_20261224_P3PDUA_A2_boot5': 'PASS', 'p3_lab_20261216_P3PDUA_A2_boot1': 'FAIL',
                 'p3_lab_20261222_P3PDUA_A2_boot1': 'FAIL'}


def load(p):
    return json.loads(Path(p).read_text())


def close(a, b, rel=1e-9):
    """Equal, except floats within rel (the stored receipts were computed with an older numpy/BLAS build)."""
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= rel * max(abs(a), abs(b), 1e-300)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], rel) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, rel) for x, y in zip(a, b))
    return a == b


def score(cmd, out):
    p = subprocess.run([PY, '-B', *map(str, cmd), '--output', str(out)], capture_output=True, text=True,
                       env={'OPENBLAS_NUM_THREADS': '1', 'PATH': '/usr/bin:/bin'})
    if not out.is_file():
        raise RuntimeError(f'{cmd}: rc {p.returncode} {p.stderr[-400:]}')
    return load(out)


def main():
    rows, mismatches = {}, []
    gates = sorted(g for g in R.glob('*/BOOT_GATE/BOOT_GATE.json')
                   if (g.parent / 'S4/p3_run/P3_SESSION_RECEIPT.json').is_file())
    for g in gates:
        boot = g.parent.parent.name
        stage = g.parent / 'S4'
        d = OUT / 'rescore' / boot
        d.mkdir(parents=True, exist_ok=False)
        stored = load(g)
        orig = score([ORIGINAL, 'score', stage], d / 'original.json')
        std = score([WRAPPER, '--gate-profile', 'standard', 'score', stage], d / 'standard.json')
        weak = score([WRAPPER, '--gate-profile', 'weak-atten', 'score', stage], d / 'weak-atten.json')
        exact = {f: std.get(f) == orig.get(f) for f in FIELDS}
        if not all(exact.values()):
            mismatches.append(f'{boot}: standard/original differ in ' + ','.join(f for f, v in exact.items() if not v))
        archived = {f: close(orig.get(f), stored.get(f)) for f in FIELDS}
        if not all(archived.values()):
            mismatches.append(f'{boot}: rescore/stored differ in ' + ','.join(f for f, v in archived.items() if not v))
        if std['gate_profile'] != 'standard' or std['limits'] != orig['limits'] or weak['gate_profile'] != 'weak-atten':
            mismatches.append(f'{boot}: profile fields')
        want = EXPECTED_WEAK.get(boot)
        if want and weak['verdict'] != want:
            mismatches.append(f'{boot}: weak-atten {weak["verdict"]}, expected {want}')
        evm = [w['evm_pct'] for w in weak['windows'] if 1 <= w['w'] < 16]
        ph = [abs(w['tap_phase_vs_w1_deg']) for w in weak['windows'] if 1 <= w['w'] < 16 and w['tap_phase_vs_w1_deg'] is not None]
        rows[boot] = dict(stored=stored['verdict'], original=orig['verdict'], standard=std['verdict'],
                          weak_atten=weak['verdict'], weak_reasons=weak['reasons'], standard_reasons=std['reasons'],
                          snr_median_db=round(weak['steady_snr_median_db'], 3) if weak['steady_snr_median_db'] is not None else None,
                          evm_max_pct=round(max(evm), 3) if evm else None, phase_max_deg=round(max(ph), 3) if ph else None,
                          expected_weak=want)
        print(boot, rows[boot]['stored'], rows[boot]['standard'], rows[boot]['weak_atten'], rows[boot]['snr_median_db'],
              rows[boot]['evm_max_pct'], want or '', flush=True)
    result = dict(verdict='PASS' if not mismatches else 'MISMATCH', mismatches=mismatches, boots=len(rows),
                  standard_equal_to_original=not any('standard/original' in m for m in mismatches),
                  rescore_equal_to_stored_within_1e_9=not any('rescore/stored' in m for m in mismatches),
                  expected_weak=EXPECTED_WEAK, rows=rows,
                  note='old receipts unchanged; weak-atten verdicts are a recomputation only, old FAIL stays FAIL')
    (OUT / 'RESCORE.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(result['verdict'], mismatches, flush=True)
    return 0 if not mismatches else 1


if __name__ == '__main__':
    sys.exit(main())
