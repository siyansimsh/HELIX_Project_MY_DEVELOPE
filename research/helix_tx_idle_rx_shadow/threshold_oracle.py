#!/usr/bin/env python3
"""Literal integer/register replay of current PSS_THRESHOLD and comparator.

Consumes actual pre-edge prefilter/correlation signals; does not replace DUT.
Unknown integers are None. Numeric_std comparisons with unknown operands are
false, matching the behavioral simulator warnings; no arbitrary X-to-zero.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = {
    'PSS_THRESHOLD.vhd': 'abb09aad4aa93797435dfa503819dd4562a141f6bfe56c8d8dfb424df34a837f',
    'PSS_TH_COMPARE.vhd': 'e00539d83215a8d4a0bfe44c525c5e4a5ccfd290fa61075ad54caae93008b91d',
}


def sint(v, width):
    if v is None:
        return None
    v &= (1 << width) - 1
    return v - (1 << width) if v & (1 << (width - 1)) else v


def parse_hex(v, width):
    try:
        return sint(int(v, 16), width)
    except ValueError:
        return None


def add(a, b, width):
    return None if a is None or b is None else sint(a + b, width)


def valid(v):
    return v if v in ('0', '1') else 'X'


class Threshold:
    def __init__(self):
        self.s = dict(sqi=None, sqq=None, abs2=None, v0='X', v0r='X', v1='X',
                      comb=None, v2='X', acc=None, v3='X', out=None, v4='X')
        self.history = [0] * 256

    def step(self, row):
        s = self.s
        n = s.copy()
        i = parse_hex(row['prefilter_i'], 16)
        q = parse_hex(row['prefilter_q'], 16)
        n['sqi'] = None if i is None else sint((i >> 1) ** 2, 30)
        n['sqq'] = None if q is None else sint((q >> 1) ** 2, 30)
        n['abs2'] = add(s['sqi'], s['sqq'], 31)
        n['v0'], n['v0r'] = valid(row['prefilter_valid']), s['v0']
        last = self.history[-1]
        if s['v0r'] == '1':
            self.history = [s['abs2']] + self.history[:-1]
        n['v1'] = s['v0r']
        n['comb'] = None if s['abs2'] is None or last is None else sint(s['abs2'] - last, 31)
        n['v2'] = s['v1']
        if row['reset'] == '1':
            n['acc'] = 0
            # Original reset branch deliberately does not assign b3_data_valid.
        else:
            if s['v2'] == '1':
                n['acc'] = add(s['acc'], s['comb'], 37)
            n['v3'] = s['v2']
        sliced = None if s['acc'] is None else sint(s['acc'] >> 12, 25)
        n['out'] = 16 if sliced is not None and sliced < 16 else sliced
        n['v4'] = s['v3']
        self.s = n


class Comparator:
    def __init__(self):
        self.s = dict(th=None, p0=None, v0='X', exceed='XXXXX', p1=None, v1='X',
                      maximum=None, index=None, count=None, p2=None, v2='X', last='X')
        self.starts = []

    def step(self, row):
        s = self.s
        n = s.copy()
        if row['threshold_valid'] == '1':
            th = parse_hex(row['threshold'], 25)
            n['th'] = None if th is None else sint((th >> 5) & 0xffff, 16)
        n['p0'] = parse_hex(row['correlation'], 16)
        n['v0'] = valid(row['correlation_valid'])
        exceed_bit = s['exceed'] != '00000'
        exceed_last = s['exceed'] == '10000'
        if s['v0'] == '1':
            start = (s['p0'] is not None and s['th'] is not None and
                     s['p0'] > s['th'] and not exceed_bit)
            n['exceed'] = s['exceed'][1:] + ('1' if start else '0')
            if start:
                self.starts.append(dict(cycle=int(row['cycle']),
                                        actual_latched_correlation_s16=s['p0'],
                                        actual_latched_threshold_s16=s['th'],
                                        margin=s['p0'] - s['th']))
        n['v1'], n['p1'] = s['v0'], s['p0']
        if s['v1'] == '1':
            if exceed_bit:
                if s['maximum'] is not None and s['p1'] is not None and s['maximum'] < s['p1']:
                    n['maximum'], n['index'] = s['p1'], s['count']
                n['count'] = add(s['count'], 1, 2)
            else:
                n['maximum'], n['count'] = -32768, 0
        n['p2'], n['v2'] = s['p1'], s['v1']
        n['last'] = '1' if exceed_last else '0'
        self.s = n


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('trace', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--max-rows', type=int, help='bounded prefix self-check only; never a completed-run verdict')
    args = ap.parse_args()
    assert not args.output.exists()
    source_pins = {}
    for name, expected in SOURCES.items():
        p = ROOT / 'fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src' / name
        source_pins[str(p)] = digest(p)
        assert source_pins[str(p)] == expected
    th, comp = Threshold(), Comparator()
    failures, checks, row_count = [], 0, 0
    unknown_counts = dict(threshold=0, compare_value=0, compare_offset=0)
    crossings, valid_th_count = [], 0
    prefix_digest = hashlib.sha256()
    with args.trace.open() as f:
        for row in csv.DictReader(f):
            if args.max_rows is not None and row_count == args.max_rows:
                break
            c = int(row['cycle'])
            assert c == row_count
            prefix_digest.update(json.dumps(row, sort_keys=True).encode())
            pairs = {
                'threshold': (parse_hex(row['threshold'], 25), th.s['out']),
                'threshold_valid': (valid(row['threshold_valid']), th.s['v4']),
                'compare_value': (parse_hex(row['compare_value'], 16), comp.s['p2']),
                'compare_valid': (valid(row['compare_valid']), comp.s['v2']),
                'compare_crossing': (valid(row['compare_crossing']), comp.s['last']),
                'compare_offset': (parse_hex(row['compare_offset'], 2), comp.s['index']),
            }
            for key, (actual, expected) in pairs.items():
                checks += 1
                if actual != expected and len(failures) < 40:
                    failures.append(dict(cycle=c, field=key, actual=actual, predicted=expected))
                if key in unknown_counts and actual is None:
                    unknown_counts[key] += 1
            if row['threshold_valid'] == '1':
                valid_th_count += 1
            if row['compare_valid'] == row['compare_crossing'] == '1':
                crossings.append(dict(cycle=c, offset=row['compare_offset'],
                                      most_recent_predicted_start=comp.starts[-1] if comp.starts else None))
            # Every process below uses old pre-edge state, exactly as the DUT.
            th.step(row)
            comp.step(row)
            row_count += 1
    result = dict(scope='independent literal register arithmetic, actual prefilter/correlation inputs; not full PSS numerical golden',
                  rows=row_count, source_pins=source_pins,
                  check_kind='prefix_only_not_completion' if args.max_rows is not None else 'complete_trace',
                  trace_sha256=None if args.max_rows is not None else digest(args.trace),
                  parsed_rows_digest_sha256=prefix_digest.hexdigest(),
                  checked_values=checks, first_failures=failures,
                  all_checks_pass=not failures, unknown_value_cycles=unknown_counts,
                  threshold_valid_events=valid_th_count, candidate_starts=comp.starts,
                  qualified_comparator_crossings=crossings,
                  unknown_policy='unknown integers retained as None; unknown numeric_std comparisons false; not filled with zero')
    with args.output.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps(result, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
