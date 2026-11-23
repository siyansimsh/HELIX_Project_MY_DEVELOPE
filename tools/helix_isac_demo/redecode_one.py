"""Fresh Host-only decode of one archived RX7.2x grid into a new output root."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import time

from .export_dmrs import REPO, checked, sha256

sys.path.insert(0, str(REPO / 'scripts'))
from helix_host import common  # noqa: E402


def redecode(archive: Path, index: int, output: Path) -> Path:
    archive, output = archive.resolve(), output.resolve()
    manifest_path = archive / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    if manifest.get('contract') != 'HELIX_RUN_ARCHIVE_V1' or manifest['phy']['rx_split'] != 'SPLIT7_2x':
        raise ValueError('expected RX7.2x saved archive')
    backend_sha = manifest['resolved']['backend_identities']['matlab/helix_host_backend.m']
    if backend_sha != sha256(REPO / 'matlab/helix_host_backend.m'):
        raise ValueError('current MATLAB backend differs from archived identity')
    rows = {int(row['index']): row for row in manifest['inputs']}
    if index not in rows:
        raise ValueError('requested wire index has no complete saved grid')
    source = rows[index]
    raw = checked(archive, source['raw'])
    public = {name: checked(archive, manifest['public'][name])
              for name in ('public_phy.mat', 'ptrs.mat')}
    original_summary = archive / 'analysis/split7_2x/summary.json'
    baseline = json.loads(original_summary.read_text())
    if baseline['run_manifest_sha256'] != sha256(manifest_path):
        raise ValueError('saved decoder summary does not match archive manifest')
    original_packet = next((p for p in baseline['packets'] if p['packet_index'] == index), None)
    if original_packet is None or original_packet['raw_sha256'] != source['raw']['sha256']:
        raise ValueError('saved decoder packet does not match raw grid')

    output.mkdir(parents=True, exist_ok=False)
    public_dir = output / 'public'
    public_dir.mkdir()
    for name, path in public.items():
        shutil.copyfile(path, public_dir / name)
    grid = output / f'Grid_{index}.bin'
    shutil.copyfile(raw, grid)
    if sha256(grid) != source['raw']['sha256']:
        raise ValueError('copied grid identity mismatch')
    start = time.monotonic()
    common.matlab(dict(operation='decode', public_dir=str(public_dir), phy=manifest['phy'],
                       inputs=[dict(index=index, attempt_id=source['attempt_id'],
                                    path=str(grid), sha256=source['raw']['sha256'])],
                       output=str(output)), output, 'fresh_redecode')
    elapsed = time.monotonic() - start
    decoded = json.loads((output / 'backend_summary.json').read_text())['packets']
    if len(decoded) != 1:
        raise ValueError('fresh decoder returned an unexpected packet count')
    packet = decoded[0]
    if packet['packet_index'] != index or packet['attempt_id'] != source['attempt_id'] or \
       packet['raw_sha256'] != source['raw']['sha256']:
        raise ValueError('fresh decoder changed acquisition identity')
    if packet['status'] != original_packet['status'] or \
       packet['crc_pass'] != original_packet['crc_pass'] or \
       packet['nr_tb_crc_pass'] != original_packet['nr_tb_crc_pass'] or \
       packet['code_block_crc_errors'] != original_packet['code_block_crc_errors']:
        raise ValueError('fresh decoder disagrees with archived CRC result')
    fresh_tb = output / packet['decoded_tb']['path']
    if sha256(fresh_tb) != packet['decoded_tb']['sha256'] or \
       packet['decoded_tb']['sha256'] != original_packet['decoded_tb']['sha256']:
        raise ValueError('fresh decoder TB differs from archived TB')
    receipt = dict(contract='HELIX_ISAC_FRESH_REDECODE_V1',
                   status='HOST_REPLAY_DECODE_MATCH', source_provenance=manifest['provenance_kind'],
                   source_archive=str(archive), source_manifest_sha256=sha256(manifest_path),
                   wire_index=index, acquisition_id=source['attempt_id'],
                   raw_sha256=source['raw']['sha256'], decoded_tb_sha256=sha256(fresh_tb),
                   cb_crc_errors=packet['code_block_crc_errors'], nr_tb_crc_pass=packet['nr_tb_crc_pass'],
                   crc_pass=packet['crc_pass'], channel_product=packet['channel_product'],
                   matlab_backend_sha256=backend_sha, elapsed_host_seconds=elapsed,
                   hardware_accessed=False, rf_tx=0)
    (output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return output / 'RECEIPT.json'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('wire_index', type=int)
    parser.add_argument('output', type=Path, help='new output root')
    args = parser.parse_args()
    print(redecode(args.archive, args.wire_index, args.output))


if __name__ == '__main__':
    main()
