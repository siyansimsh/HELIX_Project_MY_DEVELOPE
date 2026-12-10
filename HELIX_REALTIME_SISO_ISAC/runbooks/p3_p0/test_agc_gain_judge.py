"""Offline test of agc_gain_judge.py on scaled copies of a real 12/10 OTA run (scratch copies only).

Fixtures: the first --bursts burst folders of the source run (WINDOWS.json, Grid.index.json,
raw/iq.bin, TDM_RECEIPT.json), copied to a temporary directory; the grid samples of a copy are
multiplied by a factor (x2 stands in for QMC x2 with the AGC at its ceiling, x1 for an AGC that
took the gain back, x0.5 for Vref 400 in range), or one sample is set to 32100 (WRAP_SUSPECT).
The source run is only read.
"""
import argparse
import glob
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
JUDGE = HERE / 'agc_gain_judge.py'


def fixture(src, dst, bursts, scale=1.0, poke=False):
    dst.mkdir()
    shutil.copy(src / 'TDM_RECEIPT.json', dst)
    folders = sorted(glob.glob(str(src / 'p3_run/Burst_*')), key=lambda p: int(Path(p).name[6:]))[:bursts]
    for f in map(Path, folders):
        out = dst / 'p3_run' / f.name
        (out / 'raw').mkdir(parents=True)
        for name in ('WINDOWS.json', 'Grid.index.json'):
            if (f / name).is_file():
                shutil.copy(f / name, out)
        if (f / 'raw/iq.bin').is_file():
            v = np.fromfile(f / 'raw/iq.bin', '<i2').astype(np.float64) * scale
            v = np.clip(np.round(v), -32768, 32767).astype('<i2')
            if poke and v.size:
                v[v.size // 3] = 32100
            v.tofile(out / 'raw/iq.bin')
    return dst


def judge(out, mode, *runs):
    args = [sys.executable, '-B', str(JUDGE), mode, '--output', str(out)]
    for s, d in runs:
        args += ['--run', str(s), str(d)]
    p = subprocess.run(args, capture_output=True, text=True)
    return p.returncode, (json.loads(out.read_text()) if out.exists() else None), p.stdout + p.stderr


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=SUB / 'results/P3PDUA_20261210_BOOT02_off_w64_direct_b')
    ap.add_argument('--bursts', type=int, default=12)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    out = a.output.resolve()
    if out.exists():
        raise SystemExit('output exists')
    cases, failures = [], []
    with tempfile.TemporaryDirectory(prefix='claude-agc-judge-') as tmp:
        tmp = Path(tmp)
        f = {k: fixture(a.source, tmp / k, a.bursts, s, p) for k, s, p in
             (('a', 1.0, False), ('b', 1.0, False), ('x2', 2.0, False), ('half', 0.5, False), ('quarter', 0.25, False),
              ('wrap', 2.0, True))}
        n = iter(range(100))

        def case(name, mode, runs, verdict, check=None):
            rc, r, text = judge(tmp / f'{next(n)}.json', mode, *runs)
            try:
                ok = rc == 0 and r['verdict'] == verdict and (check is None or bool(check(r)))
            except Exception as e:
                ok, text = False, text + repr(e)
            cases.append(dict(case=name, verdict=r and r['verdict'], ok=ok,
                              detail={k: r[k] for k in ('delta_db', 'drift_db', 'steps', 'reasons', 'detection') if r and k in r}))
            if not ok:
                failures.append(name + ': ' + text.strip()[-600:])
            return r

        r = case('QMC 1/2/1 with a x2 grid: CLAMP_CONFIRMED', 'qmc',
                 [(1.0, f['a']), (1.9998, f['x2']), (1.0, f['b'])], 'CLAMP_CONFIRMED',
                 lambda r: abs(r['delta_db'] - 6.02) < 0.05 and r['drift_db'] < 0.01 and r['detection'] == 'SAME')
        case('QMC 1/2/1 with an unchanged grid: AGC_IN_RANGE', 'qmc',
             [(1.0, f['a']), (1.9998, f['b']), (1.0, f['a'])], 'AGC_IN_RANGE')
        case('QMC without a 1.0 run after: INCONCLUSIVE', 'qmc', [(1.0, f['a']), (1.9998, f['x2'])], 'INCONCLUSIVE')
        case('QMC with a drifting reference (x0.5 after): INCONCLUSIVE', 'qmc',
             [(1.0, f['a']), (1.9998, f['x2']), (1.0, f['half'])], 'INCONCLUSIVE',
             lambda r: 'drift' in r['reasons'][0])
        case('QMC run carrying a 32100 sample: WRAP_SUSPECT', 'qmc',
             [(1.0, f['a']), (1.9998, f['wrap']), (1.0, f['b'])], 'WRAP_SUSPECT')
        case('Vref 800/400/200 following the reference: IN_RANGE', 'vref',
             [(800, f['a']), (400, f['half']), (200, f['quarter'])], 'IN_RANGE',
             lambda r: [round(s['delta_db'], 1) for s in r['steps']] == [-6.0, -12.0])
        case('Vref 800/400/200/800 with a repeated reference: IN_RANGE, drift 0', 'vref',
             [(800, f['a']), (400, f['half']), (200, f['quarter']), (800, f['b'])], 'IN_RANGE',
             lambda r: r['drift_db'] == 0 and r['reference_runs'] == 2 and len(r['steps']) == 2)
        case('Vref with a drifting reference (800 again at x2): INCONCLUSIVE', 'vref',
             [(800, f['a']), (400, f['b']), (200, f['b']), (800, f['x2'])], 'INCONCLUSIVE',
             lambda r: 'drift' in r['reasons'][0])
        case('Vref 800/400/200 with an unchanged level: CLAMPED', 'vref',
             [(800, f['a']), (400, f['b']), (200, f['a'])], 'CLAMPED')
        case('Vref 400 unchanged, 200 at -6 dB (neither 0 nor -12): CLAMPED+INCONCLUSIVE', 'vref',
             [(800, f['a']), (400, f['b']), (200, f['half'])], 'CLAMPED+INCONCLUSIVE')
        source_level = r and r['runs'][0]['level_db']
    receipt = dict(schema='AGC_GAIN_JUDGE_TEST_V1', status='FAIL' if failures else 'PASS', failures=failures,
                   source=str(a.source.resolve().relative_to(SUB)), bursts=a.bursts, source_level_db=source_level,
                   judge_sha256=hashlib.sha256(JUDGE.read_bytes()).hexdigest(),
                   test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   scope='Scaled scratch copies of one real OTA run; offline, the source run is only read.', cases=cases)
    with out.open('x') as fh:
        json.dump(receipt, fh, indent=2)
        fh.write('\n')
    print(receipt['status'], len(cases), 'cases', *failures, sep='\n')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
