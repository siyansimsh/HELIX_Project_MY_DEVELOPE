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


def sources(receipt_path: Path, expectations: dict | None = None, *, limit=12):
    """DecodeSource list for completed grids; expectations map ordinal -> (tb_sha, jpeg_descriptor, frame_id)."""
    from ...communication.decoder_core import DecodeSource
    receipt, grids = session_grids(receipt_path)
    out = []
    for g in grids[:limit]:
        tb, jpeg, frame = (expectations or {}).get(g['ordinal'], (None, None, None))
        out.append(DecodeSource(capture_id(receipt, g['ordinal']), P3_SESSION, g['raw'], tb, jpeg, frame, 0))
    return out


def decode_session(receipt_path: Path, root: Path, profile: dict, expectations=None, *, limit=12):
    from ...communication.decoder_core import decode_finite
    receipt_path = Path(receipt_path).resolve(strict=True)
    srcs = sources(receipt_path, expectations, limit=limit)
    return decode_finite(srcs, profile, root, documents=dict(
        p3_session_receipt=descriptor(receipt_path),
        p3_session_config=descriptor(receipt_path.parent.parent/'P3_SESSION_CONFIG.json')))
