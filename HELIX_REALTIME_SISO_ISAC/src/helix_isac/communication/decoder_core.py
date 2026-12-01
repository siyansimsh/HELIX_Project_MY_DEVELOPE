"""One finite MATLAB controller for explicit saved-RF or synthetic captures.

The MATLAB job contains raw inputs and public PHY only. Expected TX bytes are
used by Python after CRC/delivery. The existing worker supports 1..12 jobs.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from ..storage import checked, descriptor, load, sha256
from ..capture.contracts import HOST_MODES, P3_SESSION, SAVED_RF, SYNTHETIC_UDP, validate_phy
from ..capture.replay import read_manifest
from ..capture.native import validate_input


@dataclass(frozen=True)
class DecodeSource:
    capture_id: str
    source_kind: str
    raw: dict
    expected_tb_sha256: str | None
    expected_jpeg: dict | None
    expected_frame_id: int | None
    expected_chunk_index: int | None = 0


def redecode(manifest_path: Path, root: Path, *, copies=2):
    observations = read_manifest(manifest_path)
    if len(observations) != 1 or observations[0].source_kind != SAVED_RF or not 1 <= copies <= 12:
        raise ValueError('saved RF verification requires one acquisition and 1..12 copies')
    manifest = load(manifest_path)
    historical = load(checked(manifest['historical_result']))
    original_config = checked(historical['evidence']['web_receipt']).parent/'WORKER_CONFIG.json'
    source = observations[0]
    capture_id = source.provenance.get('source_capture_id',
        source.provenance.get('historical_acquisition_id',source.acquisition_id))
    spec = DecodeSource(capture_id, SAVED_RF, source.provenance['raw'],
                        source.tb_sha256, source.provenance['jpeg'], source.frame_id)
    return decode_finite([spec]*copies, load(original_config)['profiles'][0], root,
        documents=dict(replay_manifest=descriptor(manifest_path), original_worker_config=descriptor(original_config)),
        historical_result=manifest['historical_result'])


def decode_capture(input_path: Path, root: Path):
    capture = validate_input(input_path)
    sources = [DecodeSource(x['capture_id'], SYNTHETIC_UDP, x['raw'],
                    x['expected_tb_post_decode']['sha256'], x['expected_jpeg_post_decode'],
                    x['expected_frame_id'], x['expected_p0_chunk_index']) for x in capture['inputs']]
    return decode_finite(sources, capture['profile'], root,
                         documents=dict(capture_input=descriptor(input_path)))


def validate_sources(sources, profile, documents, historical_result=None):
    if 'runtime_session' in documents:
        from ..capture.runtime import validate_session
        session=validate_session(checked(documents['runtime_session']))
        if sources or historical_result is not None or set(documents)!={'runtime_session'} or profile!=session['profile']:
            raise ValueError('runtime decoder starts with no prebound Camera/RX sources')
        return SYNTHETIC_UDP
    if not 1 <= len(sources) <= 12 or len({s.source_kind for s in sources}) != 1:
        raise ValueError('one source kind and 1..12 finite jobs required')
    mode = sources[0].source_kind
    if mode not in HOST_MODES:
        raise ValueError('no physical/live decoder entry is enabled')
    if 'stream_plan' in documents and mode!=SYNTHETIC_UDP:
        raise ValueError('stream plan requires synthetic UDP source kind')
    if mode == P3_SESSION:
        from ..capture.p3.capture import validate_sources as validate_p3
        if historical_result is not None or set(documents) != {'p3_session_receipt', 'p3_session_config'}:
            raise ValueError('P3 session decode binds exactly its session receipt and config')
        validate_p3(sources, documents)
    elif mode == SYNTHETIC_UDP:
        if 'stream_plan' in documents:
            from ..capture.stream_plan import validate_plan
            if 'capture_input' in documents:raise ValueError('ambiguous decoder source context')
            capture=validate_plan(checked(documents['stream_plan']))
        else:
            capture = validate_input(checked(documents['capture_input']))
        if profile != capture['profile'] or len(sources) != len(capture['inputs']):
            raise ValueError('decoder profile/count differs from capture binding')
        for source, upstream in zip(sources,capture['inputs']):
            if (source.capture_id,source.raw,source.expected_tb_sha256,source.expected_jpeg,
                source.expected_frame_id,source.expected_chunk_index) != \
               (upstream['capture_id'],upstream['raw'],upstream['expected_tb_post_decode']['sha256'],
                upstream['expected_jpeg_post_decode'],upstream['expected_frame_id'],upstream['expected_p0_chunk_index']):
                raise ValueError('decoder source differs from capture binding')
    else:
        historical = load(checked(historical_result))
        if any(s.capture_id != historical['acquisition_id'] or s.raw['sha256'] != historical['raw']['sha256'] for s in sources):
            raise ValueError('saved RF decode sources differ from declared historical acquisition')
    validate_phy(profile['phy'])
    public = Path(profile['public_dir'])
    for filename, key in [('public_phy.mat', 'public_phy_sha256'), ('ptrs.mat', 'ptrs_sha256')]:
        if sha256(public/filename) != profile[key]:
            raise ValueError('public PHY identity changed')
    if 'stream_plan' not in documents:
        for source in sources:checked(source.raw, size=97440)
    return mode


def decode_finite(sources: list[DecodeSource], profile: dict, root: Path, *, documents: dict,
                  historical_result: dict | None = None):
    from .decoder_session import FiniteDecoderSession
    with FiniteDecoderSession(sources,profile,root,documents=documents,
                              historical_result=historical_result) as session:
        for source in sources:
            session.publish(source)
            session.collect()
        return session.finish()
