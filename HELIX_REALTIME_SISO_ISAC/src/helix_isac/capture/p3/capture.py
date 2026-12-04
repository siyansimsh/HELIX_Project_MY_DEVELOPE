"""Bind P3 continuous-session grids to the existing decoder as source kind P3_CONTINUOUS_SESSION.

A source is accepted only if its raw descriptor is exactly one completed grid of
the named session (Grid_i.json: capture.complete true, raw path and SHA). The
session receipt states whether the session was the offline emulator or the
physical conducted mode; that is preserved, never upgraded.
"""
from __future__ import annotations
from pathlib import Path
from ...storage import checked, descriptor, load, sha256
from ..contracts import P3_SESSION


def session_grids(receipt_path: Path) -> tuple[dict, list[dict]]:
    receipt_path = Path(receipt_path).resolve(strict=True)
    receipt = load(receipt_path)
    if receipt.get('schema') != 'HELIX_P3_CONTINUOUS_RECEIPT_V1' or receipt.get('mode') not in ('OFFLINE_SHIM', 'PHYSICAL_CONDUCTED'):
        raise ValueError('P3 continuous session receipt required')
    root = receipt_path.parent
    grids, i = [], 0
    while (root/f'Grid_{i}.json').exists():
        g = load(root/f'Grid_{i}.json')
        if str(g.get('ordinal')) != str(i):
            raise ValueError('P3 grid ordinal mismatch')
        if g.get('capture', {}).get('complete') == 'true':
            raw = dict(path=g['raw']['path'], size_bytes=int(g['raw']['size_bytes']), sha256=g['raw']['sha256'])
            checked(raw, size=97440)
            if not Path(raw['path']).resolve().is_relative_to(root):
                raise ValueError('P3 raw outside its session root')
            grids.append(dict(ordinal=i, raw=raw, grid_receipt=descriptor(root/f'Grid_{i}.json'),
                              tx_sha256=g.get('tx_sha256')))
        i += 1
    if len(grids) != int(receipt.get('completed_grids', -1)):
        raise ValueError('P3 completed-grid count differs from session receipt')
    return receipt, grids


def capture_id(receipt: dict, ordinal: int) -> str:
    return f"{receipt['run_id']}_G{ordinal}"


def validate_sources(sources, documents: dict):
    receipt, grids = session_grids(checked(documents['p3_session_receipt']))
    by_id = {capture_id(receipt, g['ordinal']): g for g in grids}
    for s in sources:
        g = by_id.get(s.capture_id)
        if s.source_kind != P3_SESSION or g is None or s.raw != g['raw']:
            raise ValueError('decoder source is not an exact completed P3 session grid')


def validate_archive(manifest: dict, entry: dict):
    docs = manifest['source_documents']
    if 'p3_tdm_config' in docs:
        from .tdm_grid import bind
        source, pins = bind(checked(docs['p3_tdm_config']), manifest['tdm_decode_index'])
        if (source.capture_id != manifest['source_capture_id'] or source.capture_id != entry.get('source_capture_id')
                or source.raw['sha256'] != entry['raw']['sha256'] or any(manifest.get(k) != v for k,v in pins.items())):
            raise ValueError('TDM decode archive identity mismatch')
        return pins
    if 'p3_camera_config' in docs:
        from .jobs import live_grid
        source, pins = live_grid(checked(docs['p3_camera_config']), manifest['p3_ordinal'])
        if (source.capture_id != manifest['source_capture_id'] or source.capture_id != entry.get('source_capture_id')
                or source.raw['sha256'] != entry['raw']['sha256'] or any(manifest.get(k) != v for k, v in pins.items())):
            raise ValueError('P3 camera archive identity mismatch')
        return pins
    receipt, grids = session_grids(checked(docs['p3_session_receipt']))
    match = [g for g in grids if capture_id(receipt, g['ordinal']) == entry.get('source_capture_id')
             and g['raw']['sha256'] == entry['raw']['sha256']]
    if len(match) != 1 or manifest.get('source_capture_id') != entry.get('source_capture_id'):
        raise ValueError('archive is not bound to one completed P3 session grid')
    return match[0]


# Frozen S1/S2 vectors from the three 11/11 CHUNK_i_PLAN.json files.
# Keyed by the transmitted waveform hash, verified against decoded TBs after CRC.
P3_TEST_WAVEFORMS = {
    '87aedf1340a9c9c209146ae0b6130f414d6ad144c7b3798fcc317b19a1bb6793':
        (0, 'ac479fdec39650a72f8fdafe51adc7f88a6db411121edcbb2249b7576e4bb9b4'),
    '33aabb0f438ed2306fa65fd16f8a4c9a71009f1d9e74f1616abac50d35be09d4':
        (1, 'aec55227dfc789e11ef6618ff6913bf0bf954b81633bf0701796a6ffd4d54d13'),
    '762efa2b49735fa8ff24f0f308fdf6c5dfbd940acd6a598a279f8b33e3a4e2e5':
        (2, 'aa58c8fe1694825e979032ea34c7ef77b3baecf927aa5650885f47dbb319734d'),
}


def sources(receipt_path: Path, expectations: dict | None = None, *, limit=12):
    """DecodeSource list for completed grids; expectations map ordinal -> (tb_sha, jpeg_descriptor, frame_id)."""
    from ...communication.decoder_core import DecodeSource
    receipt, grids = session_grids(receipt_path)
    out = []
    for g in grids[:limit]:
        tb, jpeg, frame = (expectations or {}).get(g['ordinal'], (None, None, None))
        chunk = 0
        if g['tx_sha256'] in P3_TEST_WAVEFORMS:
            chunk, expected = P3_TEST_WAVEFORMS[g['tx_sha256']]
            if tb is not None and tb != expected:
                raise ValueError('conflicting expected P3 test TB')
            tb = expected
        out.append(DecodeSource(capture_id(receipt, g['ordinal']), P3_SESSION, g['raw'], tb, jpeg, frame, chunk))
    return out


def decode_session(receipt_path: Path, root: Path, profile: dict, expectations=None, *, limit=12):
    from ...communication.decoder_core import decode_finite
    receipt_path = Path(receipt_path).resolve(strict=True)
    srcs = sources(receipt_path, expectations, limit=limit)
    return decode_finite(srcs, profile, root, documents=dict(
        p3_session_receipt=descriptor(receipt_path),
        p3_session_config=descriptor(receipt_path.parent.parent/'P3_SESSION_CONFIG.json')))
