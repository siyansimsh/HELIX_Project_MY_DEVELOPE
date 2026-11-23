"""Export measured DMRS pilots from a saved HELIX RX7.2x archive.

This is an offline, receive-only operation. It does not use decoded TBs or CRC
status, and it never starts a board process. Its MATLAB companion extracts the
pilot samples before any equalization or payload decoding.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

REPO = Path(__file__).resolve().parents[2]
MATLAB = Path('/usr/local/MATLAB/R2025b/bin/matlab')


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def checked(root: Path, descriptor: dict) -> Path:
    candidate = root / descriptor['path']
    path = candidate.resolve(strict=True)
    if not path.is_relative_to(root.resolve()) or candidate.is_symlink():
        raise ValueError(f'unsafe archive path: {path}')
    if path.stat().st_size != descriptor['size_bytes'] or sha256(path) != descriptor['sha256']:
        raise ValueError(f'archive identity mismatch: {path}')
    return path


def export(archive: Path, output: Path, indices: list[int] | None = None) -> Path:
    archive, output = archive.resolve(), output.resolve()
    manifest_path = archive / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    phy = manifest['phy']
    if manifest['contract'] != 'HELIX_RUN_ARCHIVE_V1' or phy['rx_split'] != 'SPLIT7_2x':
        raise ValueError('expected saved RX7.2x archive')
    if (phy['n_re'], phy['subcarrier_spacing_khz'], phy['expected_rx_bytes']) != (145, 30, 97440):
        raise ValueError('expected exact BW_LOW pilot/grid profile')
    public = checked(archive, manifest['public']['public_phy.mat'])
    entries = {int(row['index']): row for row in manifest['inputs']}
    selected = sorted(entries) if indices is None else indices
    if len(selected) != len(set(selected)) or not selected or any(i not in entries for i in selected):
        raise ValueError('indices must identify distinct saved grids')
    inputs = []
    for i in selected:
        row = entries[i]
        raw = checked(archive, row['raw'])
        inputs.append(dict(wire_index=i, acquisition_id=row['attempt_id'],
                           raw=str(raw), raw_sha256=row['raw']['sha256']))
    output.mkdir(parents=True, exist_ok=False)
    products = output / 'products'
    products.mkdir()
    job = dict(contract='HELIX_ISAC_DMRS_JOB_V1', public_phy=str(public),
               output_dir=str(products), output_summary=str(output / 'DMRS_EXPORT.json'),
               inputs=inputs)
    (output / 'job.json').write_text(json.dumps(job, indent=2) + '\n')
    matlab_path = str(REPO / 'matlab').replace("'", "''")
    matlab_job = str(output / 'job.json').replace("'", "''")
    expression = f"addpath('{matlab_path}'); helix_isac_extract_dmrs('{matlab_job}');"
    environment = os.environ.copy()
    environment['MATLAB_PREFDIR'] = str(output / 'matlab_preferences')
    start = time.monotonic()
    with (output / 'matlab.stdout').open('w') as stdout, (output / 'matlab.stderr').open('w') as stderr:
        process = subprocess.run([str(MATLAB), '-batch', expression], cwd=REPO,
                                 env=environment, stdout=stdout, stderr=stderr)
    if process.returncode:
        raise RuntimeError(f'MATLAB pilot extraction failed ({process.returncode}); see {output / "matlab.stderr"}')
    summary = json.loads((output / 'DMRS_EXPORT.json').read_text())
    if len(summary['rows']) != len(inputs):
        raise ValueError('pilot export dropped an input')
    for expected, actual in zip(inputs, summary['rows'], strict=True):
        if (actual['wire_index'], actual['acquisition_id'], actual['raw_sha256']) != (
            expected['wire_index'], expected['acquisition_id'], expected['raw_sha256']):
            raise ValueError('pilot export acquisition identity mismatch')
        product = Path(actual['product'])
        if product.parent != products or sha256(product) != actual['product_sha256']:
            raise ValueError('pilot product identity mismatch')
    requested = int(manifest['capture']['requested_packets'])
    missing_grids = sorted(set(range(requested)) - set(entries))
    host_command_times = []
    for i in selected:
        receipt = archive.parent / f'CHUNK_{i}_RESULT.json'
        measured_command_ns = None
        if receipt.is_file():
            record = json.loads(receipt.read_text())
            if record.get('attempt_id') == entries[i]['attempt_id']:
                triggers = [tx['command_ns'] for tx in record.get('control', {}).get('transactions', [])
                            if tx.get('command') == 'triggerTX 97440' and tx.get('ack_ok')]
                if len(triggers) == 2:
                    measured_command_ns = triggers[1]
        host_command_times.append(dict(wire_index=i, measured_trigger_command_ns=measured_command_ns))
    binding = dict(contract='HELIX_ISAC_DMRS_BINDING_V1', archive=str(archive),
                   source_manifest_sha256=sha256(manifest_path),
                   public_phy_sha256=sha256(public),
                   matlab_source_sha256=sha256(REPO / 'matlab/helix_isac_extract_dmrs.m'),
                   elapsed_host_seconds=time.monotonic() - start,
                   selected_indices=selected, product_summary_sha256=sha256(output / 'DMRS_EXPORT.json'),
                   requested_grid_count=requested, missing_grid_indices=missing_grids,
                   host_command_time_source='saved triggerTX Host realtime command; not RF pilot time',
                   host_command_times=host_command_times,
                   air_pilot_interval_status='UNKNOWN_NO_SHARED_RF_SAMPLE_COUNTER',
                   cross_acquisition_phase_status='UNQUALIFIED',
                   hardware_accessed=False, rf_tx=0, decoder_invoked=False)
    (output / 'BINDING.json').write_text(json.dumps(binding, indent=2) + '\n')
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='saved HELIX_RUN_ARCHIVE_V1 root')
    parser.add_argument('output', type=Path, help='new output root (must not exist)')
    parser.add_argument('--indices', help='comma-separated saved wire indices; default: all')
    args = parser.parse_args()
    indices = None if args.indices is None else [int(part) for part in args.indices.split(',')]
    print(export(args.archive, args.output, indices))


if __name__ == '__main__':
    main()
