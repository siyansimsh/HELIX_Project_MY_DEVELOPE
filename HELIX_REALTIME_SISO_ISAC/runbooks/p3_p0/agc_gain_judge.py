"""Judge an OTA gain A/B (QMC x1/x2/x1, or a Vref ladder) from the run directories; offline, read-only.

Per run (results/<run>, as demo.py --ota writes it):
  level    median over SENSE bursts of the burst-mean grid power on the frame101 active REs
           (level_and_gaps.run_levels, results/ota_next_20261210_001)
  census   requested/missed windows, missed rate, bursts with no window at all, missing IQ,
           end_reason (missing_windows.run/summary, same folder)
  sync     sync_failures = bursts with no stamp (no PSS detection opened any window)
           + 1 if the run ended FAULT (e.g. NO_IQ_OR_WINDOWS)
  wrap     wrap_check.check counters (results/agc_wrap_qmc_20261211_001): wrap_like (broadband,
           white, scale within +-3 dB, n90 >= 1000), |v| >= 32000, polarity flips
Verdicts
  qmc   needs settings 1.0, g, 1.0 in time order (drift reference before and after):
          delta = level(g) - mean(level(1.0)); expected 20*log10(g) (6.02 dB at 1.9998)
          CLAMP_CONFIRMED  |delta - expected| <= 1.5 dB and drift <= 1 dB: the AGC is at its gain
                           ceiling, the extra ADC gain passes to the grid
          AGC_IN_RANGE     |delta| <= 1.5 dB and drift <= 1 dB: the AGC took the gain back
          INCONCLUSIVE     anything else, or no 1.0 run after the g run
  vref  settings in time order, the first is the reference (normally 800); a later run at the same
          setting is a drift reference (levels averaged, drift <= 1 dB or INCONCLUSIVE):
          expected if in range: 20*log10(V/V0); if clamped: 0 dB
          per run IN_RANGE / CLAMPED (within 1.5 dB) or INCONCLUSIVE
  WRAP_SUSPECT overrides either verdict when any run has wrap_like > 0 or |v| >= 32000.
  detection  missed rate of each changed run against the mean of the references:
             BETTER (<= -0.02), WORSE (>= +0.02), SAME
  interference (qmc only; a warning, never a FAIL gate and never changes the verdict)
             interference_symbols of the g run against the mean of the 1.0 runs, each reference
             scaled to the g run's window count: expected = mean(n_ref * windows_g / windows_ref).
             WARN when n_g > --interference-ratio (2.0) x expected, or n_g - expected >=
             --interference-excess (3); the warning goes to 'warnings' and 'interference' in the
             receipt, with the g run's flagged symbols. Why: the time-domain injection
             (results/agc_wrap_qmc_20261211_001/REPORT.md section 6) shows that an isolated
             32768 spike wrapped under OTA QMC x2 sits at the 6 dB threshold and about 29 % of
             such wraps are counted as interference, not wrap_like. The 12/10 BOOT02 OFF runs
             varied 4-36 interference symbols, so a WARN asks for a look at the listed symbols
             (a wrap: excess ~6 dB, n90 ~1000, not concentrated near subcarrier 610-630).
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

SUB = Path(__file__).resolve().parents[2]
MODULES = dict(lg='results/ota_next_20261210_001/scripts/level_and_gaps.py',
               mw='results/ota_next_20261210_001/scripts/missing_windows.py',
               wc='results/agc_wrap_qmc_20261211_001/scripts/wrap_check.py')


def load(name):
    spec = importlib.util.spec_from_file_location(name, SUB / MODULES[name])
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


LG, MW, WC = load('lg'), load('mw'), load('wc')
MAX_EXAMPLES = 60
WRAP_KEYS = ('windows', 'components', 'ge_32000', 'ge_16384', 'polarity_flips', 'wrap_like', 'interference_symbols',
             'empty_windows')


def judge_run(path, setting):
    MW.SUB = SUB if path.is_relative_to(SUB) else Path(path.anchor)   # its run() names the run relative to SUB
    census = MW.run(path)
    s = MW.summary(census) if census['bursts'] else {}
    no_window = sum(b['stamps'] == 0 for b in census['bursts'])
    lv = LG.run_levels(path, None) if census['bursts'] else {}
    wrap = dict.fromkeys(WRAP_KEYS, 0)
    examples = []
    for name, G, raws in WC.bursts(path):
        c = WC.check(G, raws, False)
        for k in WRAP_KEYS:
            wrap[k] += c.get(k, 0)
        examples += [dict(burst=name, **{k: f[k] for k in ('window', 'symbol', 'excess_db', 'elevated_share', 'n90', 'amp_db')})
                     for f in c.get('flagged', []) if f['window'] > 0 and f['excess_db'] > 6 and f['amp_db'] > -10]
    return dict(run=str(path.relative_to(SUB)) if path.is_relative_to(SUB) else str(path), setting=setting,
                status=census['status'], end_reason=census['end_reason'],
                level_db=lv.get('signal_db'), noise_db=lv.get('noise_db'), snr_re_db=lv.get('snr_re_db'),
                level_bursts=lv.get('bursts', 0),
                sense_bursts=len(census['bursts']), missed_rate=s.get('missed_rate'),
                bursts_missed_gt3=s.get('bursts_missed_gt3'), bursts_no_window=no_window,
                missing_iq_windows=s.get('missing_iq_windows'),
                sync_failures=no_window + (census['status'] == 'FAULT'), wrap=wrap,
                broadband_examples=examples[:MAX_EXAMPLES], broadband_examples_total=len(examples))


def interference(refs, run, ratio, excess):
    usable = [r for r in refs if r['wrap']['windows'] > 0]
    n = run['wrap']['interference_symbols']
    if not usable or run['wrap']['windows'] == 0:
        return dict(state='UNKNOWN', reason='a run has no grid windows', count=n)
    expected = float(np.mean([r['wrap']['interference_symbols'] * run['wrap']['windows'] / r['wrap']['windows']
                              for r in usable]))
    rules = [f'{n} > {ratio:g} x {expected:.2f}'] if n > ratio * expected else []
    rules += [f'{n} - {expected:.2f} >= {excess:g}'] if n - expected >= excess else []
    return dict(state='WARN' if rules else 'OK', count=n, windows=run['wrap']['windows'],
                reference_counts=[r['wrap']['interference_symbols'] for r in usable],
                reference_windows=[r['wrap']['windows'] for r in usable], expected=expected,
                ratio_threshold=ratio, excess_threshold=excess, rules_hit=rules)


def detection(ref, r):
    if r['missed_rate'] is None or not ref:
        return 'UNKNOWN'
    d = r['missed_rate'] - float(np.mean(ref))
    return 'BETTER' if d <= -0.02 else 'WORSE' if d >= 0.02 else 'SAME'


def verdict(mode, runs, ratio=2.0, excess=3):
    out = dict(mode=mode, reasons=[], warnings=[])
    if any(r['level_db'] is None for r in runs):
        out.update(verdict='INCONCLUSIVE', reasons=['a run has no level (no SENSE burst with >= 8 windows)'])
        return out
    if mode == 'qmc':
        ones = [i for i, r in enumerate(runs) if r['setting'] == 1.0]
        test = [i for i, r in enumerate(runs) if r['setting'] != 1.0]
        if len(test) != 1 or not ones or not (min(ones) < test[0] < max(ones)):
            out.update(verdict='INCONCLUSIVE', reasons=['needs 1.0, g, 1.0 in time order (one g run between two 1.0 runs)'])
        else:
            ref = [runs[i]['level_db'] for i in ones]
            g = runs[test[0]]['setting']
            drift = max(ref) - min(ref)
            delta = runs[test[0]]['level_db'] - float(np.mean(ref))
            expected = 20*math.log10(g)
            out.update(qmc_gain=g, delta_db=delta, expected_if_clamped_db=expected, drift_db=drift,
                       detection=detection([runs[i]['missed_rate'] for i in ones if runs[i]['missed_rate'] is not None],
                                           runs[test[0]]))
            itf = interference([runs[i] for i in ones], runs[test[0]], ratio, excess)
            out['interference'] = itf
            if itf['state'] == 'WARN':
                out['warnings'].append(f"interference symbols of the x{g:g} run: {itf['count']} against an expected "
                                       f"{itf['expected']:.2f} from the x1.0 runs ({'; '.join(itf['rules_hit'])}); "
                                       f"a wrapped spike can hide there: check runs[{test[0]}].broadband_examples "
                                       f"(excess ~6 dB, n90 ~1000, not near subcarrier 610-630). Warning only, not a FAIL")
            if drift > 1:
                out.update(verdict='INCONCLUSIVE', reasons=[f'reference drift {drift:.2f} dB > 1 dB'])
            elif abs(delta - expected) <= 1.5:
                out['verdict'] = 'CLAMP_CONFIRMED'
            elif abs(delta) <= 1.5:
                out['verdict'] = 'AGC_IN_RANGE'
            else:
                out.update(verdict='INCONCLUSIVE', reasons=[f'delta {delta:.2f} dB is neither ~0 nor ~{expected:.2f} dB'])
    else:
        v0 = runs[0]['setting']
        refs = [r['level_db'] for r in runs if r['setting'] == v0]
        l0, drift = float(np.mean(refs)), max(refs) - min(refs)
        steps = []
        for r in runs[1:]:
            if r['setting'] == v0:
                continue
            d, e = r['level_db'] - l0, 20*math.log10(r['setting']/v0)
            steps.append(dict(vref=r['setting'], delta_db=d, expected_if_in_range_db=e,
                              state='CLAMPED' if abs(d) <= 1.5 else 'IN_RANGE' if abs(d - e) <= 1.5 else 'INCONCLUSIVE',
                              detection=detection([runs[0]['missed_rate']] if runs[0]['missed_rate'] is not None else [], r)))
        out.update(reference_vref=v0, reference_runs=len(refs), drift_db=drift if len(refs) > 1 else None, steps=steps,
                   verdict='+'.join(sorted({s['state'] for s in steps})) if steps else 'INCONCLUSIVE')
        if drift > 1:
            out.update(verdict='INCONCLUSIVE', reasons=[f'reference drift {drift:.2f} dB > 1 dB'])
    wrap = [r['run'] for r in runs if r['wrap']['wrap_like'] or r['wrap']['ge_32000']]
    if wrap:
        out['reasons'].append(f"wrap_like or |v| >= 32000 in {wrap}")
        out['verdict'] = 'WRAP_SUSPECT'
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('mode', choices=('qmc', 'vref'))
    p.add_argument('--run', nargs=2, action='append', metavar=('SETTING', 'RUN_DIR'), required=True,
                   help='QMC gain (qmc) or Vref (vref) and the run directory, in time order')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--interference-ratio', type=float, default=2.0, help='qmc: WARN when n_g > ratio x expected')
    p.add_argument('--interference-excess', type=float, default=3, help='qmc: WARN when n_g - expected >= excess')
    a = p.parse_args(argv)
    if a.output.exists():
        p.error('output exists')
    runs = [judge_run(Path(d).resolve(), float(s)) for s, d in a.run]
    v = verdict(a.mode, runs, a.interference_ratio, a.interference_excess)
    out = dict(schema='AGC_GAIN_JUDGE_V1', script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
               sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               modules={k: hashlib.sha256((SUB/f).read_bytes()).hexdigest() for k, f in MODULES.items()}),
               runs=runs, **v)
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    print(v['verdict'], *(f'WARN: {w}' for w in v['warnings']),
          json.dumps({k: v[k] for k in v if k not in ('mode', 'steps', 'warnings', 'interference')}),
          *(f"{r['setting']:g}: level {r['level_db']} missed {r['missed_rate']} sync_fail {r['sync_failures']} "
            f"wrap {r['wrap']['wrap_like']} interference {r['wrap']['interference_symbols']}" for r in runs), sep='\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
