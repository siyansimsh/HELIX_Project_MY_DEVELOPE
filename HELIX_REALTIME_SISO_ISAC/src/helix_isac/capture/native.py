"""Read-only native loopback capture import with transaction/source binding."""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
from .contracts import SYNTHETIC_UDP, validate_phy
from .models import IDENTITY_MODEL, identity_rx
from ..storage import atomic_json, checked, descriptor, load, sha256
from tools.helix_isac_demo.framing import pack_frame_tbs


def canonical_capture_id(config_descriptor: dict, ordinal: int) -> str:
    digest = hashlib.sha256(json.dumps(config_descriptor,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return f'NATIVE_LOOPBACK_{digest[:16]}_G{ordinal}'


def native_inputs(tests_path: Path, run_root: Path, *, identity_scheme='CONFIG_DESCRIPTOR_V1') -> dict:
    tests_path, run_root = tests_path.resolve(strict=True), run_root.resolve(strict=True)
    tests = load(tests_path)
    if tests.get('status') != 'PASS' or tests.get('hardware_accessed') is not False or tests.get('rf_operations') != 0:
        raise ValueError('native test receipt is not a completed Host-only proof')
    native_path = run_root/'native_run/NATIVE_RECEIPT.json'
    matches = [x for x in tests['scenarios'] if Path(x.get('native_receipt', {}).get('path', '')).resolve() == native_path]
    if len(matches) != 1 or matches[0].get('scenario') != 'success' or matches[0].get('status') != 'PASS':
        raise ValueError('only the explicitly bound successful native case may publish inputs')
    row = matches[0]
    native = load(checked(row['native_receipt']))
    peer = load(checked(row['emulator_receipt']))
    checked(tests['binary'])
    build = load(checked(tests['source_identity']))
    if build.get('status') != 'PASS' or build.get('binary') != tests['binary']:
        raise ValueError('native executable/build identity mismatch')
    profile_path = checked(tests['profile_plan'])
    profile_plan = load(profile_path)
    phy = profile_plan['resolved']['phy']
    validate_phy(phy)
    if profile_plan['resolved']['rf']['center_frequency_mhz'] != 4900:
        raise ValueError('native profile is not exact 4.900 GHz')
    encoded = load(checked(tests['encoder_receipt']))
    if encoded.get('status') != 'PASS' or not 1 <= len(encoded['jobs']) <= 12:
        raise ValueError('finite canonical Camera encoder proof required')
    count = len(encoded['jobs'])
    expected = dict(status='COMPLETE', scope='SYNTHETIC_UDP_LOOPBACK_ONLY', initializations=1,
                    tx_reservations=count+1, trigger_tx_calls=count+1, trigger_rx_calls=count,
                    completed_grids=count, sockets_closed=True, hardware_accessed=False, rf_operations=0)
    if any(native.get(k) != v for k, v in expected.items()):
        raise ValueError('native completion/budget/source contract failed')
    if peer.get('scope') != 'SYNTHETIC_UDP_PROTOCOL_ONLY' or peer.get('scenario') != 'success' or peer.get('error') is not None:
        raise ValueError('native peer provenance/error contract failed')
    if peer['commands'].get('initPlatform') != 1 or peer['commands'].get('triggerTX') != count+1 or \
       peer['commands'].get('triggerRX') != count or len(peer['tx']) != count+1:
        raise ValueError('peer transaction budget differs from native receipt')
    config_path = run_root/'CONFIG.json'
    config = load(config_path)
    if config.get('mode') != 'SYNTHETIC_UDP_LOOPBACK_ONLY' or config.get('peer_ip') != '127.0.0.1':
        raise ValueError('native config is not a loopback test')
    if len(config['measured']) != count:
        raise ValueError('native config/encoder job count mismatch')
    if peer['tx'][0]['sha256'] != config['priming']['sha256'] or peer['tx'][0]['rx_enabled'] is not False:
        raise ValueError('priming identity/RX state failed')
    checked(config['priming'], size=97440)
    if identity_scheme not in ('CONFIG_DESCRIPTOR_V1','RESULT_DIGEST_LEGACY'):
        raise ValueError('unsupported native capture identity scheme')
    inputs = []
    last_frame_id = -1
    for index, job in enumerate(encoded['jobs']):
        if job.get('ordinal') != index or len(job['waveforms']) != 1:
            raise ValueError('this native capture contract requires ordered one-TB frame jobs')
        tx = job['waveforms'][0]
        if config['measured'][index] != tx or peer['tx'][index+1]['sha256'] != tx['sha256'] or \
           peer['tx'][index+1]['rx_enabled'] is not True:
            raise ValueError('measured TX reservation identity mismatch')
        tx_bytes = checked(tx, size=97440).read_bytes()
        frame_path = checked(job['frame']['receipt'])
        frame = load(frame_path)
        if frame.get('schema') != 'HELIX_CAMERA_FRAME_V1' or frame.get('rf_transmitted') is not False or \
           (frame['frame_id'], frame['source_id'], frame['jpeg_sha256']) != \
           (job['frame']['frame_id'], job['frame']['source_id'], job['frame']['jpeg_sha256']):
            raise ValueError('camera/encoder identity mismatch')
        if frame['frame_id'] <= last_frame_id:
            raise ValueError('native Camera wire frame IDs must be increasing within this session')
        last_frame_id = frame['frame_id']
        expected_tbs = pack_frame_tbs(frame['frame_id'], frame['camera_unix_ns'], checked(frame['jpeg']).read_bytes())
        if len(expected_tbs) != 1 or len(frame['transport_blocks']) != 1 or \
           checked(frame['transport_blocks'][0], size=2688).read_bytes() != expected_tbs[0]:
            raise ValueError('camera payload does not bind the canonical TB')
        grid_path = run_root/f'native_run/Grid_{index}.json'
        grid = load(grid_path)
        if grid.get('schema') != 'HELIX_NATIVE_GRID_V1' or grid.get('source_kind') != SYNTHETIC_UDP or \
           grid.get('ordinal') != index or grid.get('transport_status') != 'complete' or \
           grid.get('received_bytes') != 97440 or grid.get('datagrams') != 12 or \
           grid.get('datagram_lengths') != [8192]*11+[7328] or \
           grid.get('p3_output_complete') is not True or grid.get('crc_evaluated') is not False or \
           grid.get('rf_time') is not None or grid.get('phase_epoch') is not None:
            raise ValueError('native grid transport/completion/clock contract failed')
        raw = checked(grid['raw'], root=run_root/'native_run', size=97440)
        if raw.read_bytes() != identity_rx(tx_bytes):
            raise ValueError('native RX bytes do not match this transaction digital model')
        sent = [x for x in peer['events'] if x['event'] == 'RX_SYNTHETIC_GRID_SENT' and x['tx_frame_number'] == index+2]
        if len(sent) != 1 or sent[0]['raw_sha256'] != grid['raw']['sha256']:
            raise ValueError('peer RX event does not identify this TX/raw transaction')
        capture_id = canonical_capture_id(descriptor(config_path),index) if identity_scheme == 'CONFIG_DESCRIPTOR_V1' else \
            f'NATIVE_LOOPBACK_{row["native_receipt"]["sha256"][:16]}_G{index}'
        inputs.append(dict(capture_id=capture_id, source_kind=SYNTHETIC_UDP,
            raw=grid['raw'], grid_receipt=descriptor(grid_path), tx_waveform=tx,
            expected_tb_post_decode=frame['transport_blocks'][0], expected_p0_chunk_index=0,
            expected_jpeg_post_decode=frame['jpeg'], expected_frame_id=frame['frame_id'],
            camera_frame=job['frame']['receipt'], rf_ticks=None, phase_epoch=None))
    public = profile_path.parent/'profile'
    profile = dict(id='QPSK_490_RX72X', phy=phy, public_dir=str(public),
                   public_phy_sha256=sha256(public/'public_phy.mat'), ptrs_sha256=sha256(public/'ptrs.mat'))
    for name in ('public_phy.mat', 'ptrs.mat'):
        checked(profile_plan['resolved']['artifacts'][name], profile_path.parent)
    result = dict(schema='HELIX_CAPTURE_INPUT_V1', source_kind=SYNTHETIC_UDP, hardware_accessed=False,
        rf_operations=0, synthetic_model=IDENTITY_MODEL, profile=profile, inputs=inputs,
        source_documents=dict(native_tests=descriptor(tests_path), native_config=descriptor(config_path),
            native_receipt=row['native_receipt'], emulator_receipt=row['emulator_receipt'],
            profile_plan=tests['profile_plan'], encoder_receipt=tests['encoder_receipt']))
    if identity_scheme != 'RESULT_DIGEST_LEGACY':
        result['capture_identity_scheme'] = identity_scheme
    return result


def import_native(tests_path: Path, run_root: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(output)
    manifest = native_inputs(tests_path, run_root)
    atomic_json(output, manifest)
    return manifest


def validate_input(path: Path) -> dict:
    manifest = load(path)
    if manifest.get('schema') != 'HELIX_CAPTURE_INPUT_V1' or manifest.get('source_kind') != SYNTHETIC_UDP:
        raise ValueError('unsupported native capture input kind')
    docs = manifest['source_documents']
    for item in docs.values():
        checked(item)
    tests = Path(docs['native_tests']['path'])
    run_root = Path(docs['native_config']['path']).parent
    expected = native_inputs(tests, run_root,
        identity_scheme=manifest.get('capture_identity_scheme','RESULT_DIGEST_LEGACY'))
    if manifest != expected:
        raise ValueError('native capture manifest differs from pinned source bindings')
    return manifest
