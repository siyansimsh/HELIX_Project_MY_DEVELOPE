#!/usr/bin/env python3
"""Independent closed-trace checks; no import or write into prior evidence."""
import argparse
from collections import Counter
import csv
import hashlib
from itertools import zip_longest
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TX = ROOT / 'research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a/rf.csv'
STAGES = {
    'hbf': ('filter_valid', ['filter_i', 'filter_q']),
    'repack': ('repack_valid', ['repack_i', 'repack_q']),
    'low': ('low_mux_valid', ['low_mux_i', 'low_mux_q']),
    'prefilter': ('prefilter_valid', ['prefilter_i', 'prefilter_q']),
    'correlation': ('correlation_valid', ['correlation']),
    'threshold': ('threshold_valid', ['threshold']),
    'compare': ('compare_valid', ['compare_value', 'compare_crossing', 'compare_offset']),
    'accepted_pss': ('pss_trigger', ['pss_cell_id']),
    'cp': ('cp_valid', ['cp_re', 'cp_im']),
    'cfo': ('cfo_valid', ['cfo']),
    'packet': ('packet_valid_internal', ['packet_i', 'packet_q', 'packet_last_internal', 'packet_sync_internal']),
}


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def known(values):
    return all(all(c in '0123456789abcdef' for c in x.lower()) for x in values)


def phase(c):
    for end, label in ((13838, 'startup'), (137614, 'priming'),
                       (171125, 'gap'), (294901, 'measured')):
        if c < end:
            return label
    return 'tail'


def check_input(tx, rx, zero):
    c = int(tx['cycle'])
    assert int(rx['cycle']) == c
    assert rx['time_ps'] == tx['time_ps'] == str(2034 + 4069 * c)
    assert rx['reset'] == tx['reset'] == ('1' if c < 101 else '0')
    assert rx['raw_valid'] == '1'
    assert rx['visible_enable'] == ('0' if c < 101 else '1')
    assert rx['tx_valid'].lower() == tx['dac_valid'].lower()
    word = tx['dac_data'].lower()
    if zero and tx['dac_valid'] == '0':
        word = '0' * 16
    want = [word[12:16], word[4:8], word[8:12], word[0:4]]
    got = [rx[k].lower() for k in ('raw_i0', 'raw_i1', 'raw_q0', 'raw_q1')]
    assert got == want, (c, got, want)


def guard_tests():
    tx = dict(cycle='101', time_ps=str(2034 + 4069 * 101), reset='0',
              dac_valid='0', dac_data='05dffe7f0e000529')
    rx = dict(cycle=tx['cycle'], time_ps=tx['time_ps'], reset='0', raw_valid='1',
              visible_enable='1', tx_valid='0', raw_i0='0529', raw_i1='fe7f',
              raw_q0='0e00', raw_q1='05df')
    check_input(tx, rx, False)
    for name, value in (('raw_valid', '0'), ('raw_i0', '0528'), ('reset', '1'),
                        ('time_ps', '0'), ('tx_valid', '1')):
        bad = {**rx, name: value}
        try:
            check_input(tx, bad, False)
        except AssertionError:
            continue
        raise AssertionError(f'guard failed to detect {name}')
    return 5


def new_arm():
    return dict(counts=Counter(), pss_crossings=[], accepted_pss=[], cfo_events=[],
                frames=[], active=None, input_unknown_cycles=[])


def scan_arm(row, arm):
    c = int(row['cycle'])
    for valid, _ in STAGES.values():
        if row[valid] == '1':
            arm['counts'][valid] += 1
    for col in ('packet_sync_internal', 'packet_last_internal', 'packet_valid_visible', 'packet_last_visible'):
        if row[col] == '1':
            arm['counts'][col] += 1
    if not known([row[k] for k in ('raw_i0', 'raw_i1', 'raw_q0', 'raw_q1')]):
        arm['input_unknown_cycles'].append(c)
    if row['compare_valid'] == '1' and row['compare_crossing'] == '1':
        arm['pss_crossings'].append(dict(cycle=c, offset=row['compare_offset'],
                                         compare_ordinal=arm['counts']['compare_valid'] - 1))
    if row['pss_trigger'] == '1':
        arm['accepted_pss'].append(dict(cycle=c, cell=row['pss_cell_id'], threshold=row['threshold']))
    if row['cfo_valid'] == '1':
        value = int(row['cfo'], 16)
        if value >= 2 ** 18:
            value -= 2 ** 19
        arm['cfo_events'].append(dict(cycle=c, hex=row['cfo'], signed_q15=value))
    if row['packet_valid_internal'] == '1':
        if row['packet_sync_internal'] == '1':
            if arm['active']:
                arm['active']['ending'] = 'retrigger_without_tlast'
                arm['frames'].append(arm['active'])
            arm['active'] = dict(start=c, beats=0, payload_sha256=hashlib.sha256(), sync=True)
        if arm['active'] is None:
            arm['active'] = dict(start=c, beats=0, payload_sha256=hashlib.sha256(), sync=False)
        active = arm['active']
        active['beats'] += 1
        active['last_valid'] = c
        active['payload_sha256'].update((row['packet_i'] + row['packet_q']).lower().encode())
        if row['packet_last_internal'] == '1':
            active['ending'] = 'tlast'
            arm['frames'].append(active)
            arm['active'] = None


def finalize(arm):
    if arm['active']:
        arm['active']['ending'] = 'observed_horizon_without_tlast'
        arm['frames'].append(arm['active'])
    del arm['active']
    for frame in arm['frames']:
        frame['payload_sha256'] = frame['payload_sha256'].hexdigest()
        frame['nominal_candidate_beats'] = 15474
        frame['remaining_beats_if_uninterrupted'] = 15474 - frame['beats']
        frame['nominal_last_cycle_if_cadence_remains_8'] = frame['start'] + 8 * 15473
    return arm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw', type=Path)
    ap.add_argument('zero', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    assert not args.output.exists()
    assert sha(TX) == '118bc7aa99701505245aac73c7a91e7bd63f40cdd9a35db9f995534f453fd8df'
    guards = guard_tests()
    arms = [new_arm(), new_arm()]
    divergence = {k: dict(count=0, first=None, last=None, by_phase=Counter(),
                         measured_first=None, measured_last=None) for k in STAGES}
    input_changes, first_change, count = 0, None, 0
    with TX.open() as ft, args.raw.open() as fa, args.zero.open() as fb:
        for tx, a, b in zip_longest(csv.DictReader(ft), csv.DictReader(fa), csv.DictReader(fb)):
            assert tx is not None and a is not None and b is not None, 'trace truncation/extra rows'
            assert int(tx['cycle']) == count
            check_input(tx, a, False)
            check_input(tx, b, True)
            c = count
            if any(a[k] != b[k] for k in ('raw_i0', 'raw_i1', 'raw_q0', 'raw_q1')):
                assert tx['dac_valid'] == '0'
                input_changes += 1
                if first_change is None:
                    first_change = c
            if c < 137614:
                assert a == b, ('arms diverged before intervention', c)
            for row, arm in zip((a, b), arms):
                scan_arm(row, arm)
            for stage, (valid, payload) in STAGES.items():
                differs = a[valid] != b[valid] or (a[valid] == '1' and any(a[k] != b[k] for k in payload))
                if differs:
                    d = divergence[stage]
                    d['count'] += 1
                    if d['first'] is None:
                        d['first'] = c
                    d['last'] = c
                    d['by_phase'][phase(c)] += 1
                    if phase(c) == 'measured':
                        if d['measured_first'] is None:
                            d['measured_first'] = c
                        d['measured_last'] = c
            count += 1
    assert count == 346030 and input_changes == 84640 and first_change == 137614
    result = dict(rows=count, sole_variable_check=True, changed_input_rows=input_changes,
                  first_input_change=first_change, independent_guard_tests=guards,
                  full_pre_intervention_trace_equal=True,
                  raw=finalize(arms[0]), zero=finalize(arms[1]),
                  valid_qualified_stage_divergences=divergence,
                  pins={str(p): sha(p) for p in (TX, args.raw, args.zero)})
    with args.output.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'pins'}, indent=2))


if __name__ == '__main__':
    main()
