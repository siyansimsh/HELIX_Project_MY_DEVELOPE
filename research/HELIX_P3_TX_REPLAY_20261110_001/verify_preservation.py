#!/usr/bin/env python3
"""Verify frozen E1/E2/P1 and production inputs without changing them."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        ap.error('preservation receipt must be new')
    p1 = REPO / 'research/HELIX_E1_P1_CRC_OFFLINE_20261109_001'
    groups = {
        'E2_and_source_inputs': json.loads((HERE / 'PRESERVED_INPUTS.json').read_text()),
        'E1_closed_evidence': {r['path']: r['sha256'] for r in json.loads(
            (p1 / 'E1_CLOSURE_SNAPSHOT.json').read_text())['files']},
        'P1_analysis_evidence': {r['path']: r['sha256'] for r in json.loads(
            (p1 / 'OUTPUT_MANIFEST.json').read_text())['files']},
    }
    results = {}
    cache = {}
    for name, files in groups.items():
        mismatches = []
        for path, expected in files.items():
            if path not in cache:
                cache[path] = sha(path) if Path(path).is_file() else None
            if cache[path] != expected:
                mismatches.append(dict(path=path, expected=expected, actual=cache[path]))
        results[name] = dict(files=len(files), mismatches=mismatches, passed=not mismatches)
    result = dict(utc=datetime.now(timezone.utc).isoformat(), groups=results,
                  unique_files=len(cache), passed=all(r['passed'] for r in results.values()),
                  note='P1 current_roadmap descriptor excluded: current roadmap is a mutable work entry, not a frozen P1 artifact.')
    with args.output.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps(result, indent=2))
    assert result['passed'], 'frozen input changed'


if __name__ == '__main__':
    main()
