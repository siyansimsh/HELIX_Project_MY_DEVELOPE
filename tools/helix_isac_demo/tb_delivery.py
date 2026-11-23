"""CRC- and identity-gated per-TB payload delivery for an RX7.2x Host result.

The existing MP4 assembler requires a complete batch. This adapter accepts one
saved decoder packet after its own checks pass, so a JPEG receiver can continue
past unrelated missing or failed TBs. It never treats a decoded TB file's mere
existence as proof of CRC success.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from scripts import helix_p0_protocol as p0


@dataclass(frozen=True)
class DeliveredPayload:
    packet_index: int
    acquisition_id: str
    raw_sha256: str
    decoded_tb_sha256: str
    p0_file_id: str
    p0_chunk_index: int
    p0_total_chunks: int
    payload: bytes


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(part)
    return digest.hexdigest()


def _checked(root: Path, descriptor: dict, *, length: int | None = None) -> Path:
    candidate = root / descriptor['path']
    path = candidate.resolve(strict=True)
    if not path.is_relative_to(root.resolve()) or candidate.is_symlink():
        raise ValueError(f'unsafe descriptor path: {path}')
    if (length is not None and path.stat().st_size != length) or \
       path.stat().st_size != descriptor['size_bytes'] or _sha(path) != descriptor['sha256']:
        raise ValueError(f'descriptor identity mismatch: {path}')
    return path


def deliver_packet(archive_root: Path, analysis_dir: Path, packet_index: int) -> DeliveredPayload:
    """Return valid P0 bytes from one CRC-pass packet, independent of batch PASS.

    A caller may feed ``result.payload`` to ``FrameAssembler.ingest``. For a
    failed or absent packet this function raises and the caller records a gap.
    Both roots are saved Host artifacts; no TX, RX, board or MATLAB call occurs.
    """
    archive_root, analysis_dir = archive_root.resolve(), analysis_dir.resolve()
    if type(packet_index) is not int or packet_index < 0:
        raise ValueError('packet_index must be a nonnegative integer')
    manifest_path = archive_root / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    summary = json.loads((analysis_dir / 'summary.json').read_text())
    if manifest.get('contract') != 'HELIX_RUN_ARCHIVE_V1' or \
       summary.get('contract') != 'HELIX_ANALYSIS_V1' or \
       summary.get('run_manifest_sha256') != _sha(manifest_path):
        raise ValueError('source archive and decode summary do not match')
    phy = manifest['phy']
    if phy['rx_split'] != 'SPLIT7_2x' or phy['tbs_bytes'] != 2688:
        raise ValueError('unsupported RX7.2x/QPSK TB contract')
    sources = {int(row['index']): row for row in manifest['inputs']}
    packets = {int(row['packet_index']): row for row in summary['packets']}
    source = sources.get(packet_index)
    packet = packets.get(packet_index)
    if source is None or packet is None:
        raise ValueError('packet has no matching saved acquisition and decode result')
    if packet.get('attempt_id') != source['attempt_id'] or \
       packet.get('raw_sha256') != source['raw']['sha256']:
        raise ValueError('packet/acquisition identity mismatch')
    _checked(archive_root, source['raw'], length=phy['expected_rx_bytes'])
    if packet.get('status') != 'decoded' or packet.get('crc_pass') is not True or \
       packet.get('nr_tb_crc_pass') is not True or packet.get('nr_tb_crc_remainder') != 0 or \
       packet.get('code_block_crc_errors') != [0] * phy['code_blocks']:
        raise ValueError('CB or TB CRC failed; decoded bytes are not deliverable')
    tb = _checked(analysis_dir, packet['decoded_tb'], length=phy['tbs_bytes'])
    block = p0.validate_transport_block(tb.read_bytes(), tb_size=phy['tbs_bytes'])
    if block.classification != 'data':
        raise ValueError('priming TB is not an application payload')
    if source.get('expected_chunk_index') is not None and \
       block.header.chunk_index != source['expected_chunk_index']:
        raise ValueError('P0 chunk index differs from saved acquisition plan')
    return DeliveredPayload(packet_index=packet_index, acquisition_id=source['attempt_id'],
                            raw_sha256=source['raw']['sha256'],
                            decoded_tb_sha256=packet['decoded_tb']['sha256'],
                            p0_file_id=block.header.file_id.hex(),
                            p0_chunk_index=block.header.chunk_index,
                            p0_total_chunks=block.header.total_chunks,
                            payload=block.payload)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive_root', type=Path)
    parser.add_argument('analysis_dir', type=Path)
    parser.add_argument('packet_index', type=int)
    parser.add_argument('--output', type=Path, help='write validated payload to a new file')
    args = parser.parse_args()
    result = deliver_packet(args.archive_root, args.analysis_dir, args.packet_index)
    if args.output is not None:
        with args.output.open('xb') as stream:
            stream.write(result.payload)
    print(json.dumps(dict(packet_index=result.packet_index,
                          acquisition_id=result.acquisition_id,
                          raw_sha256=result.raw_sha256,
                          decoded_tb_sha256=result.decoded_tb_sha256,
                          p0_file_id=result.p0_file_id,
                          p0_chunk_index=result.p0_chunk_index,
                          p0_total_chunks=result.p0_total_chunks,
                          payload_bytes=len(result.payload),
                          payload_sha256=hashlib.sha256(result.payload).hexdigest()), indent=2))


if __name__ == '__main__':
    main()
