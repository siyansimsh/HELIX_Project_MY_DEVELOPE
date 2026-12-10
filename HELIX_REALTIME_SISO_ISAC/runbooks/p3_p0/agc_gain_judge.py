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
WRAP_KEYS = ('windows', 'components', 'ge_32000', 'ge_16384', 'polarity_flips', 'wrap_like', 'interference_symbols',
             'empty_windows')


def judge_run(path, setting):
    MW.SUB = SUB if path.is_relative_to(SUB) else Path(path.anchor)   # its run() names the run relative to SUB
    census = MW.run(path)
    s = MW.summary(census) if census['bursts'] else {}
    no_window = sum(b['stamps'] == 0 for b in census['bursts'])
    lv = LG.run_levels(path, None) if census['bursts'] else {}
    wrap = dict.fromkeys(WRAP_KEYS, 0)
    for _, G, raws in WC.bursts(path):
        c = WC.check(G, raws, False)
        for k in WRAP_KEYS:
            wrap[k] += c.get(k, 0)
    return dict(run=str(path.relative_to(SUB)) if path.is_relative_to(SUB) else str(path), setting=setting,
                status=census['status'], end_reason=census['end_reason'],
                level_db=lv.get('signal_db'), noise_db=lv.get('noise_db'), snr_re_db=lv.get('snr_re_db'),
                level_bursts=lv.get('bursts', 0),
                sense_bursts=len(census['bursts']), missed_rate=s.get('missed_rate'),
                bursts_missed_gt3=s.get('bursts_missed_gt3'), bursts_no_window=no_window,
                missing_iq_windows=s.get('missing_iq_windows'),
                sync_failures=no_window + (census['status'] == 'FAULT'), wrap=wrap)


def detection(ref, r):
    if r['missed_rate'] is None or not ref:
        return 'UNKNOWN'
    d = r['missed_rate'] - float(np.mean(ref))
    return 'BETTER' if d <= -0.02 else 'WORSE' if d >= 0.02 else 'SAME'


def verdict(mode, runs):
    out = dict(mode=mode, reasons=[])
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
    a = p.parse_args(argv)
    if a.output.exists():
        p.error('output exists')
    runs = [judge_run(Path(d).resolve(), float(s)) for s, d in a.run]
    v = verdict(a.mode, runs)
    out = dict(schema='AGC_GAIN_JUDGE_V1', script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
               sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               modules={k: hashlib.sha256((SUB/f).read_bytes()).hexdigest() for k, f in MODULES.items()}),
               runs=runs, **v)
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    print(v['verdict'], json.dumps({k: v[k] for k in v if k not in ('mode', 'steps')}),
          *(f"{r['setting']:g}: level {r['level_db']} missed {r['missed_rate']} sync_fail {r['sync_failures']} "
            f"wrap {r['wrap']['wrap_like']}" for r in runs), sep='\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
