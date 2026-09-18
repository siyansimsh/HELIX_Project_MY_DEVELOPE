#!/usr/bin/env python3
"""No-overwrite provenance and final seal for the idle-only RX intervention."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TX = ROOT / 'research/helix_tx_priming_measured_replay'
RX = ROOT / 'research/helix_rx6_shadow_chain_20260904'
BUNDLES = [ROOT / 'research' / n for n in (
    'helix_tx_priming_measured_replay', 'helix_actual_tx_waveform_replay',
    'helix_demux_ready_upstream_audit', 'helix_ssb_transaction_tx_audit',
    'exact4900_rx_export_replay')]


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def verify_seals():
    rows = []
    for folder in BUNDLES:
        failures, count = [], 0
        for line in (folder / 'SHA256SUMS').read_text().splitlines():
            expected, rel = line.split(maxsplit=1)
            rel = rel.removeprefix('*')
            p = folder / rel
            if not p.is_file():
                p = ROOT / rel
            if not p.is_file() or sha(p) != expected:
                failures.append(rel)
            count += 1
        rows.append(dict(bundle=str(folder.relative_to(ROOT)), count=count,
                         failures=failures, passed=count > 0 and not failures,
                         seal_sha256=sha(folder / 'SHA256SUMS')))
    return rows


def source_paths():
    paths = {ROOT / p for p in json.loads((TX / 'INITIAL_CONTEXT.json').read_text())['pins']}
    # Pin existing source, including untracked HDL and IP customizations.
    for suffix in ('*.vhd', '*.v', '*.xci', '*.coe', '*.mif', '*.tcl'):
        paths.update((ROOT / 'fpga').rglob(suffix))
    # Old RX reports, harnesses, accepted input candidates and trace manifests:
    # content snapshots supplement (not silently replace) their historical seals.
    for p in RX.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            rel = p.relative_to(RX)
            if 'runs' not in rel.parts or any(x in rel.parts for x in
                                              ('inputs', 'manifest', 'receipts', 'analysis', 'final_verification', 'seal_002')):
                if p.suffix in ('.py', '.vhd', '.tcl', '.md', '.json', '.sha256', '.txt', '.bin'):
                    paths.add(p)
    paths.update(ROOT / p for p in git('diff', '--name-only').splitlines())
    return sorted(p for p in paths if p.is_file())


def write_new(p, value):
    with p.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('capture', 'verify', 'seal'))
    mode = ap.parse_args().mode
    if mode == 'capture':
        result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                      scope='offline idle-payload-only intervention; no production or hardware writes',
                      git_head=git('rev-parse', 'HEAD'),
                      tracked_changed_paths=git('diff', '--name-only').splitlines(),
                      source_pins={str(p.relative_to(ROOT)): sha(p) for p in source_paths()},
                      old_seals=verify_seals())
        result['pass'] = all(r['passed'] for r in result['old_seals'])
        write_new(HERE / 'INITIAL_CONTEXT.json', result)
    elif mode == 'verify':
        before = json.loads((HERE / 'INITIAL_CONTEXT.json').read_text())
        failed = [rel for rel, expected in before['source_pins'].items()
                  if not (ROOT / rel).is_file() or sha(ROOT / rel) != expected]
        result = dict(pins_checked=len(before['source_pins']), pin_failures=failed,
                      head_unchanged=git('rev-parse', 'HEAD') == before['git_head'],
                      tracked_changed_paths_unchanged=git('diff', '--name-only').splitlines() == before['tracked_changed_paths'],
                      old_seals=verify_seals())
        result['pass'] = (not failed and result['head_unchanged'] and
                          result['tracked_changed_paths_unchanged'] and all(r['passed'] for r in result['old_seals']))
        write_new(HERE / 'INTEGRITY_FINAL.json', result)
    else:
        assert json.loads((HERE / 'INTEGRITY_FINAL.json').read_text())['pass']
        process = json.loads((HERE / 'simulation/runs/idle_001/process_summary.json').read_text())
        assert set(process) == {'raw_idle', 'zero_idle'}
        assert all(r['returncode'] == 0 and r['completed'] and len(r['kernels']) == 1
                   for r in process.values())
        assert len({r['kernels'][0]['pid'] for r in process.values()}) == 2
        independent = json.loads((HERE / 'INDEPENDENT_CHECK.json').read_text())
        assert independent['sole_variable_check'] and independent['rows'] == 346030
        for name in ('ORACLE_RAW.json', 'ORACLE_ZERO.json'):
            oracle = json.loads((HERE / name).read_text())
            assert oracle['all_checks_pass'] and oracle['rows'] == 346030
            assert oracle['check_kind'] == 'complete_trace'
        assert not (HERE / 'SHA256SUMS').exists()
        files = sorted(p for p in HERE.rglob('*') if p.is_file())
        result = dict(scope='sealed offline results, not live hardware acceptance',
                      files_including_summary=len(files) + 1,
                      payload_bytes_excluding_summary=sum(p.stat().st_size for p in files),
                      created_utc=datetime.now(timezone.utc).isoformat(), passed=True)
        summary = HERE / 'SEAL_SUMMARY.json'
        write_new(summary, result)
        files.append(summary)
        with (HERE / 'SHA256SUMS').open('x') as f:
            for p in sorted(files):
                f.write(f'{sha(p)}  {p.relative_to(HERE)}\n')
        result['pass'] = True
    print(json.dumps({k: v for k, v in result.items() if k != 'source_pins'}, indent=2))
    if not result['pass']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
