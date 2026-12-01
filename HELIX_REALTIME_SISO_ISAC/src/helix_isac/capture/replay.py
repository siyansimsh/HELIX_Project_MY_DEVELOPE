"""Explicit saved RF import; no directory discovery and no radio access."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import time
import numpy as np
from tools.helix_isac_demo.tb_delivery import deliver_packet
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders
from ..storage import atomic_json, checked, descriptor, load
from .contracts import P3_SESSION, R0_ADC_REPLAY, SAVED_RF, SYNTHETIC_UDP, source_mode, validate_phy
from ..communication.frames import FrameDelivery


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
    frame_sources: tuple = ()
    capture_time_ns: int | None = None
    frame_state: str = 'COMPLETE'


def read_dmrs(grid, product_path: Path):
    product = CanonicalReaders().mat(product_path)
    cfr = product['pilotCfr'].ravel()
    subcarriers = product['pilotSubcarrierZeroBased'].ravel().astype(int)
    symbols = product['pilotSymbolZeroBased'].ravel()
    reference = product['pilotReference'].ravel()
    if not all(x.size == 580 for x in (cfr, subcarriers, symbols, reference)) or \
       not np.all(symbols == 2) or not np.all(np.diff(subcarriers) > 0) or np.any(subcarriers < 0) or \
       np.any(subcarriers >= 1740) or np.any(np.abs(reference) == 0):
        raise ValueError('unexpected DMRS mapping')
    if not np.all(np.isfinite(cfr)) or not np.allclose(cfr, grid[subcarriers, 2] / reference,
                                                     atol=1e-12, rtol=1e-12):
        raise ValueError('CFR values do not come from this raw grid')
    return cfr, subcarriers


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


def read_entry(entry: dict, *, delivery: FrameDelivery | None = None) -> SavedObservation:
    archive_manifest = checked(entry['archive_manifest'])
    summary = checked(entry['analysis_summary'])
    manifest, analysis = load(archive_manifest), load(summary)
    phy = manifest['phy']
    validate_phy(phy)
    mode = source_mode(manifest.get('provenance_kind'))
    if manifest.get('contract') != 'HELIX_RUN_ARCHIVE_V1' or analysis.get('contract') != 'HELIX_ANALYSIS_V1':
        raise ValueError('archive/analysis schema mismatch')
    if mode == SYNTHETIC_UDP and (manifest.get('hardware_accessed') is not False or manifest.get('actual_tx_reservations') != 0):
        raise ValueError('synthetic archive cannot claim hardware/RF execution')
    if entry.get('source_kind', mode) != mode:
        raise ValueError('declared source kind differs from archive provenance')
    provenance = dict(entry)
    test_tb = None
    if mode == P3_SESSION:
        from .p3.capture import P3_TEST_WAVEFORMS, validate_archive
        binding = validate_archive(manifest, entry)
        test_tb = P3_TEST_WAVEFORMS.get(binding.get('tx_sha256'))
    if mode == SYNTHETIC_UDP:
        from .native import canonical_capture_id
        stream = manifest['source_documents'].get('stream_plan')
        runtime = manifest['source_documents'].get('runtime_session')
        if runtime:
            from .runtime import validate_session,validate_grid as runtime_grid
            session=validate_session(checked(runtime));binding=load(checked(manifest['runtime_transaction']))
            ordinal=binding['ordinal'];item=runtime_grid(checked(runtime),ordinal)
            if item['runtime_transaction']!=manifest['runtime_transaction'] or item['grid_receipt']!=manifest.get('upstream_grid_receipt'):
                raise ValueError('runtime archive does not bind its exact TX admission/grid')
            capture=dict(source_documents=session['source_documents'])
            matches=[(ordinal,item)] if item['capture_id']==entry.get('source_capture_id') and item['raw']['sha256']==entry['raw']['sha256'] else []
        elif stream:
            from .stream_plan import validate_plan,validate_grid
            capture=validate_plan(checked(stream))
        else:
            capture = load(checked(manifest['source_documents']['capture_input']))
        if not runtime:
            matches = [(i,x) for i,x in enumerate(capture['inputs']) if x['capture_id'] == entry.get('source_capture_id')
                       and x['raw']['sha256'] == entry['raw']['sha256']]
        if len(matches) != 1 or manifest.get('source_capture_id') != entry.get('source_capture_id'):
            raise ValueError('packet is not bound to one native input capture')
        if stream:
            grid=validate_grid(checked(stream),matches[0][0])
            if grid['grid_receipt']!=manifest.get('upstream_grid_receipt'):
                raise ValueError('stream archive does not bind its published native grid')
            checked(manifest['upstream_grid_receipt'])
        provenance['canonical_capture_id'] = canonical_capture_id(capture['source_documents']['native_config'],matches[0][0])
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
    cfr, subcarriers = read_dmrs(grid, checked(entry['dmrs']))
    crc = packet.get('crc_pass') is True and packet.get('nr_tb_crc_pass') is True and \
          packet.get('nr_tb_crc_remainder') == 0 and packet.get('code_block_crc_errors') == [0, 0, 0]
    jpeg = frame_id = frame_sha = tb_sha = capture_time = None
    frame_sources = ()
    frame_state = 'CRC_GAP'
    if crc:
        delivered = deliver_packet(archive_manifest.parent, summary.parent, index)
        tb_sha = delivered.decoded_tb_sha256
        assembled = None
        if test_tb is not None:
            if (delivered.p0_chunk_index, tb_sha) != test_tb:
                raise ValueError('received P3 test chunk identity mismatch')
            frame_state = 'VERIFIED_P3_TEST_TB'
        else:
            if delivery is None:
                delivery = FrameDelivery()
            assembled, frame_sources = delivery.accept(delivered.payload,
                dict(acquisition_id=delivered.acquisition_id, raw_sha256=delivered.raw_sha256,
                     decoded_tb_sha256=tb_sha, p0_file_id=delivered.p0_file_id,
                     p0_chunk_index=delivered.p0_chunk_index, p0_total_chunks=delivered.p0_total_chunks,
                     source_capture_id=entry.get('source_capture_id', delivered.acquisition_id)),
                time.monotonic_ns())
            frame_state = delivery.last_state
        if assembled is not None:
            jpeg, frame_id, frame_sha = assembled.jpeg, assembled.frame_id, assembled.sha256
            capture_time = assembled.capture_time_ns
            if 'jpeg' in entry and jpeg != checked(entry['jpeg']).read_bytes():
                raise ValueError('saved RX JPEG differs from delivered received TB bytes')
            if 'frame_sources' in entry and list(frame_sources) != entry['frame_sources']:
                raise ValueError('saved frame fragment sources differ from received TB attribution')
    elif 'decoded_tb' in packet:
        raise ValueError('CRC-failed packet still exposes decoded TB bytes')
    grid.setflags(write=False)
    cfr.setflags(write=False)
    return SavedObservation(*identity, mode, grid, cfr, subcarriers, jpeg,
                            frame_id, frame_sha, tb_sha, crc, provenance, frame_sources, capture_time, frame_state)


def read_manifest(path: Path) -> list[SavedObservation]:
    manifest = load(path)
    if manifest.get('rolling_evidence'):
        from ..communication.runtime_evidence import validate_index
        validate_index(manifest,Path(path).resolve().parent)
    mode = manifest.get('mode')
    if manifest.get('schema') == 'HELIX_R0_ADC_REPLAY_V1' and mode == R0_ADC_REPLAY:
        from .r0_replay import read_r0_replay
        return read_r0_replay(manifest)
    if manifest.get('schema') == 'HELIX_REALTIME_REPLAY_V1' and mode == SAVED_RF:
        historical = load(checked(manifest['historical_result']))
        for entry in manifest['entries']:
            if entry['raw']['sha256'] != historical['raw']['sha256']:
                raise ValueError('saved RF entry is not bound to the declared historical acquisition')
    elif manifest.get('schema') == 'HELIX_DECODED_STREAM_V1' and mode == SYNTHETIC_UDP:
        from .native import validate_input
        capture = validate_input(checked(manifest['capture_input']))
        stream=manifest.get('stream_plan')
        if stream:
            from .stream_plan import reconcile
            reconcile(checked(stream),checked(manifest['capture_input']))
        by_id = {x['capture_id']: x for x in capture['inputs']}
        for entry in manifest['entries']:
            archive = load(checked(entry['archive_manifest']))
            key='runtime_session' if manifest.get('runtime_session') else ('stream_plan' if stream else 'capture_input')
            if archive.get('source_documents',{}).get(key) != manifest[key]:
                raise ValueError('decoded archive references a different capture input batch')
            upstream = by_id.get(entry.get('source_capture_id'))
            if upstream is None or entry['raw']['sha256'] != upstream['raw']['sha256']:
                raise ValueError('decoded entry is not bound to a native capture input')
    else:
        raise ValueError('unsupported replay manifest')
    if not 1 <= len(manifest['entries']) <= 1024:
        raise ValueError('replay manifest must have 1..1024 explicit entries')
    delivery = FrameDelivery()
    observations = [read_entry(x, delivery=delivery) for x in manifest['entries']]
    if any(x.source_kind != mode for x in observations):
        raise ValueError('mixed or relabeled source kinds in stream')
    return observations
