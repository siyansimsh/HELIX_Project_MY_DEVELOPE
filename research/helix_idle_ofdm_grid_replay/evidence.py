#!/usr/bin/env python3
"""No-overwrite provenance for replaying the two sealed packet traces."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT / 'research/helix_tx_idle_rx_shadow'
BUNDLES = [ROOT / 'research' / n for n in (
    'helix_tx_idle_rx_shadow', 'helix_tx_priming_measured_replay',
    'helix_actual_tx_waveform_replay', 'helix_demux_ready_upstream_audit',
    'helix_ssb_transaction_tx_audit', 'exact4900_rx_export_replay')]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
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
            path = folder / rel
            if not path.is_file():
                path = ROOT / rel
            if not path.is_file() or sha(path) != expected:
                failures.append(rel)
            count += 1
        rows.append(dict(bundle=str(folder.relative_to(ROOT)), count=count,
                         failures=failures, passed=count > 0 and not failures,
                         seal_sha256=sha(folder / 'SHA256SUMS')))
    return rows


def write_new(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('capture', 'verify', 'seal'))
    mode = ap.parse_args().mode
    if mode == 'capture':
        inherited = json.loads((PREVIOUS / 'INITIAL_CONTEXT.json').read_text())
        paths = {ROOT / p for p in inherited['source_pins']}
        campaign = ROOT / 'research/exact4900_campaign_a_retest_01'
        paths.update(p for p in campaign.rglob('*') if p.is_file() and
                     p.suffix in ('.json', '.md', '.csv', '.log', '.cpp', '.hpp')
                     and 'builds' not in p.parts and '__pycache__' not in p.parts)
        paths.update(ROOT / p for p in git('diff', '--name-only').splitlines())
        paths.add(ROOT / 'sdimage/BOOT_directrf_with_pmufw.bin')
        result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                      scope='offline actual OFDM FFT and crop only; fixed two-arm sealed packet traces',
                      git_head=git('rev-parse', 'HEAD'),
                      tracked_changed_paths=git('diff', '--name-only').splitlines(),
                      source_pins={str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)},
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
                          result['tracked_changed_paths_unchanged'] and
                          all(r['passed'] for r in result['old_seals']))
        write_new(HERE / 'INTEGRITY_FINAL.json', result)
    else:
        assert json.loads((HERE / 'INTEGRITY_FINAL.json').read_text())['pass']
        assert json.loads((HERE / 'FINAL_CHECKS.json').read_text())['pass']
        verification = json.loads((HERE / 'simulation/runs/grid_002/VERIFICATION.json').read_text())
        assert verification['tests']['returncode'] == 0
        for arm in verification['arms'].values():
            assert arm['inverse_observer_restores_original_bytes']
            assert arm['wrapper_output_excerpt_byte_exact']
            assert arm['observer_equal_cycles'] == 346030
            assert all(all(ip['checks'].values()) for ip in arm['ip_checks'])
        assert all(all(arm.values()) for arm in verification['setup_retry_functional_inputs_unchanged'].values())
        assert all((HERE / path).is_file() for path in
                   ('REPORT.md', 'reference/REPORT.md', 'simulation/REPORT.md', 'hardware_audit/REPORT.md'))
        assert not (HERE / 'SHA256SUMS').exists()
        files = sorted(p for p in HERE.rglob('*') if p.is_file())
        result = dict(scope='offline conditional evidence, not deployed or live acceptance',
                      files_including_summary=len(files) + 1,
                      payload_bytes_excluding_summary=sum(p.stat().st_size for p in files),
                      created_utc=datetime.now(timezone.utc).isoformat(), passed=True)
        summary = HERE / 'SEAL_SUMMARY.json'
        write_new(summary, result)
        files.append(summary)
        with (HERE / 'SHA256SUMS').open('x') as f:
            for path in sorted(files):
                f.write(f'{sha(path)}  {path.relative_to(HERE)}\n')
        result['pass'] = True
    print(json.dumps({k: v for k, v in result.items() if k != 'source_pins'}, indent=2))
    if not result['pass']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
