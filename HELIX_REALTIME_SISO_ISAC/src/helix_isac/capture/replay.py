"""Explicit saved RF import; no directory discovery and no radio access."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from tools.helix_isac_demo.framing import FrameAssembler
from tools.helix_isac_demo.tb_delivery import deliver_packet
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders
from ..storage import atomic_json, checked, descriptor, load


@dataclass(frozen=True)
class SavedObservation:
    acquisition_id: str
    raw_sha256: str
    source_kind: str
    grid: np.ndarray
    cfr: np.ndarray
    subcarriers: np.ndarray
    jpeg: bytes | None
    frame_id: int | None
    frame_sha256: str | None
    tb_sha256: str | None
    crc_pass: bool
    provenance: dict


def import_single(result_path: Path, output: Path) -> dict:
    """Pin the completed _004 result and its actual archive/decode products."""
    result_path = result_path.resolve(strict=True)
    result = load(result_path)
    if result.get('contract') != 'HELIX_ISAC_P3_CONDUCTED_JPEG_CFR_RESULT_V1' or \
       result.get('status') != 'RF_JPEG_AND_SAME_RAW_DMRS_CFR_BROWSER_PASS':
        raise ValueError('requires completed P3 single JPEG result')
    profile = result['profile']
    required = dict(rf_hz=4_900_000_000, bandwidth='BW_LOW', scs_khz=30, n_re=145,
                    modulation='QPSK', code_rate='490/1024', rx_split='SPLIT7_2x')
    if any(profile.get(k) != v for k, v in required.items()):
        raise ValueError('saved profile differs from fixed mainline')
    web = checked(result['evidence']['web_receipt'])
    job_root = web.parent / 'jobs/JOB_000'
    archive, analysis = job_root / 'source_archive', job_root / 'analysis/split7_2x'
    # deliver_packet checks archive -> summary -> CRC -> decoded TB -> P0 identity.
    delivered = deliver_packet(archive, analysis, 0)
    if (delivered.acquisition_id, delivered.raw_sha256) != (result['acquisition_id'], result['raw']['sha256']):
        raise ValueError('result and decoded source disagree')
    checked(result['raw'], size=97440)
    checked(result['frame']['rx_jpeg'])
    checked(result['dmrs_cfr']['product'])
    manifest = dict(schema='HELIX_REALTIME_REPLAY_V1', mode='SAVED_RF_REPLAY',
                    hardware_accessed=False, rf_operations=0,
                    historical_result=descriptor(result_path), entries=[dict(
                        acquisition_id=delivered.acquisition_id, raw=result['raw'], packet_index=0,
                        archive_manifest=descriptor(archive / 'manifest.json'),
                        analysis_summary=descriptor(analysis / 'summary.json'),
                        dmrs_export=result['evidence']['dmrs_export'],
                        dmrs=result['dmrs_cfr']['product'],
                        jpeg=result['frame']['rx_jpeg'],
                        rf_ticks=None, phase_epoch=None, packet_loss=None)])
    read_entry(manifest['entries'][0])
    if output.exists():
        raise FileExistsError(output)
    atomic_json(output, manifest)
    return manifest


def read_entry(entry: dict) -> SavedObservation:
    archive_manifest = checked(entry['archive_manifest'])
    summary = checked(entry['analysis_summary'])
    manifest, analysis = load(archive_manifest), load(summary)
    phy = manifest['phy']
    required = dict(active_subcarriers=1740, symbols_per_slot=14, rx_scale=1024,
                    subcarrier_spacing_khz=30, modulation='QPSK', code_rate_x1024=490,
                    tx_split='SPLIT7_2x', rx_split='SPLIT7_2x', bandwidth_mode='BW_MODE_LOW')
    if manifest.get('provenance_kind') not in ('P3_CONDUCTED_RX72X', 'SAVED_RF_REPLAY') or \
       any(phy.get(k) != v for k, v in required.items()):
        raise ValueError('not the fixed-profile saved RF archive')
    raw = checked(entry['raw'], size=97440)
    index = entry['packet_index']
    source = next(x for x in manifest['inputs'] if x['index'] == index)
    packet = next(x for x in analysis['packets'] if x['packet_index'] == index)
    identity = (entry['acquisition_id'], entry['raw']['sha256'])
    if identity != (source['attempt_id'], source['raw']['sha256']) or \
       identity != (packet['attempt_id'], packet['raw_sha256']):
        raise ValueError('raw/source/packet identity mismatch')
    # Validate the manifest even on CRC failure, without delivering invalid bytes.
    from ..storage import sha256
    if analysis.get('run_manifest_sha256') != sha256(archive_manifest):
        raise ValueError('analysis is not bound to archive')
    checked(source['raw'], archive_manifest.parent, size=97440)
    readers = CanonicalReaders()
    grid = readers.complex_samples(raw, 97440).reshape((1740, 14), order='F') / 1024.0
    dmrs_export = load(checked(entry['dmrs_export']))
    pilots = next(x for x in dmrs_export['rows'] if x['wire_index'] == index)
    if identity != (pilots['acquisition_id'], pilots['raw_sha256']) or \
       pilots['product_sha256'] != entry['dmrs']['sha256'] or pilots['pilot_count'] != 580:
        raise ValueError('CFR/source identity mismatch')
    product = readers.mat(checked(entry['dmrs']))
    cfr = product['pilotCfr'].ravel()
    subcarriers = product['pilotSubcarrierZeroBased'].ravel().astype(int)
    symbols = product['pilotSymbolZeroBased'].ravel()
    reference = product['pilotReference'].ravel()
    if cfr.size != 580 or subcarriers.size != 580 or not np.all(symbols == 2) or \
       not np.all(np.diff(subcarriers) > 0) or np.any(subcarriers < 0) or \
       np.any(subcarriers >= 1740) or np.any(np.abs(reference) == 0):
        raise ValueError('unexpected DMRS mapping')
    # Independently bind numeric CFR back to this raw, rather than trusting a label.
    if not np.allclose(cfr, grid[subcarriers, 2] / reference, atol=1e-12, rtol=1e-12):
        raise ValueError('CFR values do not come from this raw grid')
    if not np.all(np.isfinite(cfr)):
        raise ValueError('non-finite CFR')
    crc = packet.get('crc_pass') is True and packet.get('nr_tb_crc_pass') is True and \
          packet.get('nr_tb_crc_remainder') == 0 and packet.get('code_block_crc_errors') == [0, 0, 0]
    jpeg = frame_id = frame_sha = tb_sha = None
    if crc:
        delivered = deliver_packet(archive_manifest.parent, summary.parent, index)
        assembled = FrameAssembler().ingest(delivered.payload, 1)
        if assembled is None:
            raise ValueError('single JPEG receipt did not reconstruct a frame')
        jpeg, frame_id, frame_sha, tb_sha = assembled.jpeg, assembled.frame_id, assembled.sha256, delivered.decoded_tb_sha256
        if jpeg != checked(entry['jpeg']).read_bytes():
            raise ValueError('saved RX JPEG differs from delivered received TB bytes')
    grid.setflags(write=False)
    cfr.setflags(write=False)
    return SavedObservation(*identity, 'SAVED_RF_REPLAY', grid, cfr, subcarriers, jpeg,
                            frame_id, frame_sha, tb_sha, crc, entry)


def read_manifest(path: Path) -> list[SavedObservation]:
    manifest = load(path)
    if manifest.get('schema') != 'HELIX_REALTIME_REPLAY_V1' or manifest.get('mode') != 'SAVED_RF_REPLAY':
        raise ValueError('unsupported replay manifest')
    checked(manifest['historical_result'])
    if not 1 <= len(manifest['entries']) <= 1024:
        raise ValueError('replay manifest must have 1..1024 explicit entries')
    return [read_entry(x) for x in manifest['entries']]
