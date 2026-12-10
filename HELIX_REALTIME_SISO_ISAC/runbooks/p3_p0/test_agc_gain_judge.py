"""Offline test of agc_gain_judge.py on scaled copies of a real 12/10 OTA run (scratch copies only).

Fixtures: the first --bursts burst folders of the source run (WINDOWS.json, Grid.index.json,
raw/iq.bin, TDM_RECEIPT.json), copied to a temporary directory; the grid samples of a copy are
multiplied by a factor (x2 stands in for QMC x2 with the AGC at its ceiling, x1 for an AGC that
took the gain back, x0.5 for Vref 400 in range), or one sample is set to 32100 (WRAP_SUSPECT).
A copy can also carry n interference symbols: in the first n bursts, window 10 symbol 5 gets complex
noise 20 dB over the burst's residual on subcarriers 400-1399 (broadband but not white: n90 < 1000),
which wrap_check counts as interference_symbols (the QMC interference WARN).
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


def interfere(v, rows, seed):
    q = v.reshape(-1, 4)
    span = [(int(r['raw']['offset']) // 2, int(r['raw']['size_bytes']) // 2) for r in rows]
    windows = [q[o // 4:(o + n) // 4] for o, n in span]
    G = np.array([(w[:, :2].ravel() + 1j*w[:, 2:].ravel()).reshape(1740, 14, order='F') for w in windows])
    m = np.median(G.real, axis=0) + 1j*np.median(G.imag, axis=0)
    sd = np.std(G[1:] - m)
    rng = np.random.default_rng(seed)
    g = G[10]
    g[400:1400, 5] += 10 * sd * (rng.standard_normal(1000) + 1j*rng.standard_normal(1000)) / np.sqrt(2)
    flat = g.reshape(-1, order='F')
    w = windows[10]
    w[:, :2] = np.clip(np.round(flat.real), -32768, 32767).reshape(-1, 2)
    w[:, 2:] = np.clip(np.round(flat.imag), -32768, 32767).reshape(-1, 2)


def fixture(src, dst, bursts, scale=1.0, poke=False, interf=0):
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
            rows = json.loads((f / 'Grid.index.json').read_text())['rows']
            if interf > 0 and len(rows) > 10:
                interfere(v, rows, seed=interf)
                interf -= 1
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
        f.update({k: fixture(a.source, tmp / k, a.bursts, s, p, i) for k, s, p, i in
                  (('x2_i6', 2.0, False, 6), ('a_i4', 1.0, False, 4), ('b_i4', 1.0, False, 4), ('x2_i4', 2.0, False, 4),
                   ('x2_i7', 2.0, False, 7), ('wrap_i6', 2.0, True, 6))})
        n = iter(range(100))

        def case(name, mode, runs, verdict, check=None):
            rc, r, text = judge(tmp / f'{next(n)}.json', mode, *runs)
            try:
                ok = rc == 0 and r['verdict'] == verdict and (check is None or bool(check(r)))
            except Exception as e:
                ok, text = False, text + repr(e)
            cases.append(dict(case=name, verdict=r and r['verdict'], ok=ok,
                              detail={k: r[k] for k in ('delta_db', 'drift_db', 'steps', 'reasons', 'detection', 'warnings')
                                      if r and k in r} | ({'interference': {k: v for k, v in r['interference'].items()
                                                                            if k in ('state', 'count', 'expected', 'rules_hit')}}
                                                           if r and 'interference' in r else {})))
            if not ok:
                failures.append(name + ': ' + text.strip()[-600:])
            return r

        r = case('QMC 1/2/1 with a x2 grid: CLAMP_CONFIRMED', 'qmc',
                 [(1.0, f['a']), (1.9998, f['x2']), (1.0, f['b'])], 'CLAMP_CONFIRMED',
                 lambda r: abs(r['delta_db'] - 6.02) < 0.05 and r['drift_db'] < 0.01 and r['detection'] == 'SAME'
                 and r['interference']['state'] == 'OK' and r['warnings'] == [])
        case('QMC x2 run with 6 more interference symbols: WARN, verdict unchanged, exit 0', 'qmc',
             [(1.0, f['a']), (1.9998, f['x2_i6']), (1.0, f['b'])], 'CLAMP_CONFIRMED',
             lambda r: r['interference']['state'] == 'WARN' and r['interference']['count'] - r['interference']['expected'] == 6
             and len(r['warnings']) == 1 and 'not a FAIL' in r['warnings'][0] and r['runs'][1]['broadband_examples_total'] >= 6)
        case('references with 4, x2 run with 7 (ratio < 2, +3): WARN by the excess rule only', 'qmc',
             [(1.0, f['a_i4']), (1.9998, f['x2_i7']), (1.0, f['b_i4'])], 'CLAMP_CONFIRMED',
             lambda r: r['interference']['state'] == 'WARN' and len(r['interference']['rules_hit']) == 1
             and ' - ' in r['interference']['rules_hit'][0])
        case('references with 4, x2 run with 4: OK', 'qmc',
             [(1.0, f['a_i4']), (1.9998, f['x2_i4']), (1.0, f['b_i4'])], 'CLAMP_CONFIRMED',
             lambda r: r['interference']['state'] == 'OK' and r['warnings'] == [])
        case('32100 sample and 6 interference symbols: WRAP_SUSPECT and the WARN both reported', 'qmc',
             [(1.0, f['a']), (1.9998, f['wrap_i6']), (1.0, f['b'])], 'WRAP_SUSPECT',
             lambda r: r['interference']['state'] == 'WARN' and len(r['warnings']) == 1)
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
    receipt = dict(schema='AGC_GAIN_JUDGE_TEST_V2', status='FAIL' if failures else 'PASS', failures=failures,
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
