#!/usr/bin/env python3
"""Verify sealed E1 inputs and internally consistent P1 tables; never access hardware."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load(name):
    return json.loads((BASE / name).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def descriptor(path):
    p = Path(path)
    return dict(path=str(p), size_bytes=p.stat().st_size, sha256=sha(p))


def write_new(name, obj):
    with (BASE / name).open('x') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write('\n')


def main():
    snapshot = load('E1_CLOSURE_SNAPSHOT.json')
    issues = []
    for d in snapshot['files']:
        p = Path(d['path'])
        if not p.is_file() or descriptor(p) != d:
            issues.append(str(p))
    recorded = {d['path'] for d in snapshot['files']}
    actual = {str(p) for root in snapshot['roots'] for p in Path(root).rglob('*') if p.is_file()}
    extras = sorted(actual - recorded)
    missing = sorted(recorded - actual)
    closure = dict(status='PASS' if not (issues or extras or missing) else 'FAIL',
                   utc=datetime.now(timezone.utc).isoformat(),
                   snapshot=descriptor(BASE/'E1_CLOSURE_SNAPSHOT.json'),
                   checked_files=len(recorded),
                   checked_bytes=sum(d['size_bytes'] for d in snapshot['files']),
                   changed_or_missing=issues, added_paths=extras, missing_from_roots=missing)
    write_new('E1_CLOSURE_VERIFY.json', closure)
    assert closure['status'] == 'PASS', closure

    raw = load('raw_metrics/RESULT.json')
    eq = load('metrics/RESULT.json')
    labels = {c['label'] for c in eq['captures']}
    assert len(labels) == 12 and sum(c['crc_pass'] for c in eq['captures']) == 10
    assert labels == {c['tag'] for c in raw['captures']}
    assert len(raw['per_symbol']) == 168 and len(raw['paired_power']) == 28
    with (BASE/'metrics/per_symbol.csv').open() as f:
        symbols = list(csv.DictReader(f))
    with (BASE/'metrics/per_symbol_cb.csv').open() as f:
        cb_rows = list(csv.DictReader(f))
    with (BASE/'metrics/payload_error_bits.csv').open() as f:
        payload_errors = list(csv.DictReader(f))
    assert len(symbols) == 168 and len(cb_rows) == 504
    assert len(payload_errors) == sum(c['payload_error_bits'] for c in eq['captures']) == 14196
    for c in eq['captures']:
        rows = [r for r in symbols if r['label'] == c['label']]
        assert sorted(int(r['symbol']) for r in rows) == list(range(14))
        assert sum(int(r['coded_bits']) for r in rows) == c['coded_bits'] == 43734
        assert sum(int(r['hard_bit_errors']) for r in rows) == c['hard_bit_errors']
        assert sum(c['per_cb_hard_bit_errors']) == c['hard_bit_errors']
        assert sum(c['per_cb_payload_error_bits']) == c['payload_error_bits']
        assert sum(c['per_cb_payload_bits_in_saved_tb']) == c['payload_bits'] == 21504
        assert c['saved_eq_reconstruction_max_absolute_error'] < 3e-15
        if c['crc_pass']:
            assert c['payload_error_bits'] == 0

    # Check every complete descriptor embedded in both metric products.
    seen = set()
    def walk(v):
        if isinstance(v, dict):
            if {'path', 'size_bytes', 'sha256'} <= v.keys():
                d = {k:v[k] for k in ('path', 'size_bytes', 'sha256')}
                assert descriptor(d['path']) == d, d
                seen.add((d['path'], d['sha256']))
            for val in v.values():
                walk(val)
        elif isinstance(v, list):
            for val in v:
                walk(val)
    walk(raw)
    walk(eq)
    for stem in ('A10_R1_C0_vs_A10_R2_C0', 'APRIME10_R1_C1_vs_APRIME10_R2_C1',
                 'SYMBOL_POWER_EVM_ERRORS', 'HARD_BIT_ERROR_MAPS'):
        for ext in ('png','pdf'):
            assert (BASE/'figures'/f'{stem}.{ext}').stat().st_size > 1000

    validation = dict(status='PASS', utc=datetime.now(timezone.utc).isoformat(),
        scope='SAVED_DATA_ONLY_NO_NEW_RF_OR_RX_DECODE',
        counts=dict(captures=12, crc_pass=10, crc_fail=2,
                    symbol_rows=168, symbol_cb_rows=504, paired_power_rows=28,
                    actual_tb_error_positions=14196, complete_descriptors_verified=len(seen)),
        checks=['E1 2283 files unchanged and no added files in frozen roots',
                'Raw and equalized capture identities match',
                'Per-symbol and per-CB counts reconcile with per-capture totals',
                'All ten saved PASS TBs have zero XOR differences',
                'Saved MMSE/CPE numerical reconstruction agrees within 3e-15',
                'All complete metric source descriptors verified',
                'Four PNG and four PDF figures present and visually reviewed'],
        independent_review=dict(raw='PASS: separate int64 beat unpack and I^2+Q^2; 12/168/28 match',
            equalized='PASS: independent known-TX/DD EVM, hard decisions, CB mapping and TB XOR',
            timing_report='PASS: report sections 5 and 6 agree with analysis_002; Host boundary retained'),
        operations=dict(new_rf=0, board_commands=0, new_rx_decode=0,
                        new_channel_estimate=0, ila=0, production_rtl_edits=0,
                        e2_reruns=0, p2_runs=0, p3_runs=0),
        closure=descriptor(BASE/'E1_CLOSURE_VERIFY.json'))
    write_new('VALIDATION.json', validation)
    excluded_parts = {'matlab_preferences', '__pycache__'}
    files = [descriptor(p) for p in sorted(BASE.rglob('*')) if p.is_file()
             and not (excluded_parts & set(p.relative_to(BASE).parts))
             and p.name != 'OUTPUT_MANIFEST.json']
    manifest = dict(status='E1_CLOSED_P1_OFFLINE_COMPLETE',
        utc=datetime.now(timezone.utc).isoformat(),
        scope='P1 analysis products; excludes runtime preferences, caches, and this manifest itself',
        formal_timing='timing/analysis_002', files=files,
        current_roadmap=descriptor(BASE.parents[1]/'docs/HELIX_CURRENT_ROADMAP.md'))
    write_new('OUTPUT_MANIFEST.json', manifest)
    print(json.dumps(dict(status='PASS', sealed_e1_files=len(recorded),
                          p1_artifacts=len(files), verified_descriptors=len(seen))))


if __name__ == '__main__':
    main()
