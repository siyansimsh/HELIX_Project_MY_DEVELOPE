"""One finite MATLAB controller for explicit saved-RF or synthetic captures.

The MATLAB job contains raw inputs and public PHY only. Expected TX bytes are
used by Python after CRC/delivery. The existing worker supports 1..12 jobs.
"""
from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import time
import uuid
from ..storage import PROJECT, REPO, atomic_bytes, atomic_json, checked, descriptor, load, sha256
from ..capture.contracts import HOST_MODES, SAVED_RF, SYNTHETIC_UDP, validate_phy
from ..capture.replay import read_manifest, read_entry
from ..capture.native import validate_input
from ..processes import process_identity, publish_terminal
from .frames import FrameDelivery
from scripts.helix_host.common import MATLAB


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


def decode_finite(sources: list[DecodeSource], profile: dict, root: Path, *, documents: dict,
                  historical_result: dict | None = None):
    if not 1 <= len(sources) <= 12 or len({s.source_kind for s in sources}) != 1:
        raise ValueError('one source kind and 1..12 finite jobs required')
    mode = sources[0].source_kind
    if mode not in HOST_MODES:
        raise ValueError('no physical/live decoder entry is enabled')
    if mode == SYNTHETIC_UDP:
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
    for source in sources:
        checked(source.raw, size=97440)
    root = root.resolve()
    if not root.is_relative_to((PROJECT/'results').resolve()):
        raise ValueError('decoder root must be in subproject results')
    root.mkdir(parents=True, exist_ok=False)
    (root/'ipc').mkdir(); (root/'matlab_preferences').mkdir()
    session_id = 'HOST_DECODE_' + uuid.uuid4().hex[:12]
    jobs, specs, archives = [], [], []
    for ordinal, source in enumerate(sources):
        acquisition = f'{session_id}_J{ordinal:03d}'
        output = root/f'jobs/JOB_{ordinal:03d}/analysis/split7_2x'
        archive = root/f'jobs/JOB_{ordinal:03d}/source_archive'
        raw_path = output/'receiver/Grid_0.bin'
        (output/'receiver').mkdir(parents=True)
        content = checked(source.raw, size=97440).read_bytes()
        atomic_bytes(raw_path, content); atomic_bytes(archive/'raw/Packet_0.bin', content)
        if sha256(raw_path) != source.raw['sha256'] or sha256(archive/'raw/Packet_0.bin') != source.raw['sha256']:
            raise ValueError('raw identity changed while staging')
        atomic_json(archive/'manifest.json', dict(contract='HELIX_RUN_ARCHIVE_V1', schema_version=6,
            provenance_kind=mode, hardware_accessed=False, actual_tx_reservations=0, phy=profile['phy'],
            source_capture_id=source.capture_id, source_documents=documents,
            inputs=[dict(index=0, attempt_id=acquisition, expected_chunk_index=source.expected_chunk_index,
                         raw=dict(path='raw/Packet_0.bin', size_bytes=97440, sha256=source.raw['sha256']))]))
        job = dict(contract='HELIX_HOST_JOB_V1', operation='decode', ordinal=ordinal,
            job_id=f'JOB_{ordinal:03d}', profile_id=profile['id'], public_dir=str(public), phy=profile['phy'],
            inputs=[dict(index=0, attempt_id=acquisition, path=str(raw_path), sha256=source.raw['sha256'])],
            output=str(output))
        specs.append(dict(ordinal=ordinal, job_id=job['job_id'],
            job_path=str(root/f'ipc/JOB_{ordinal:03d}.json'), output=str(output), acquisition_id=acquisition))
        jobs.append(job); archives.append(archive)
    config = dict(contract='HELIX_ISAC_STREAM_WORKER_V1', root=str(root), production_matlab=str(REPO/'matlab'),
        max_jobs=len(sources), expected_jobs=specs, profiles=[profile], job_timeout_seconds=90,
        ack_timeout_seconds=60, worker_timeout_seconds=600)
    atomic_json(root/'WORKER_CONFIG.json', config)
    atomic_json(root/'SOURCE_IDENTITY.json', dict(worker=descriptor(REPO/'matlab/helix_isac_stream_worker.m'),
        dmrs_extractor=descriptor(REPO/'matlab/helix_isac_extract_dmrs.m'),
        backend=descriptor(REPO/'matlab/helix_host_backend.m'), public_phy=descriptor(public/'public_phy.mat'),
        ptrs=descriptor(public/'ptrs.mat'), source_documents=documents, adapter=descriptor(Path(__file__))))
    quote = lambda p: str(p).replace("'", "''")
    command = [str(MATLAB), '-batch', f"addpath('{quote(REPO/'matlab')}');helix_isac_stream_worker('{quote(root/'WORKER_CONFIG.json')}');"]
    atomic_json(root/'COMMAND.json', dict(argv=command, hardware_accessed=False, rf_operations=0))
    process = registry = registry_path = None
    rows, entries = [], []
    delivery = FrameDelivery()
    complete = False
    def wait_json(path, timeout):
        deadline = time.monotonic()+timeout
        while not path.exists():
            if (root/'ABORT.json').exists():
                raise RuntimeError('cooperative abort requested')
            if process.poll() is not None:
                raise RuntimeError(f'MATLAB exited {process.returncode} before {path.name}')
            if time.monotonic() >= deadline:
                raise TimeoutError(f'waiting for {path.name}')
            time.sleep(.05)
        return load(path)
    try:
        with (root/'matlab.stdout').open('xb') as out, (root/'matlab.stderr').open('xb') as err:
            process = subprocess.Popen(command, stdout=out, stderr=err, cwd=REPO,
                                       env=dict(os.environ, MATLAB_PREFDIR=str(root/'matlab_preferences')))
            registry = dict(pid=process.pid, process_identity=process_identity(process.pid),
                            root=str(root), kind='MATLAB_SAVED_REPLAY', operation=mode, hardware_accessed=False)
            registry_path = PROJECT/f'state/runtime/PROCESS_{session_id}.json'
            atomic_json(registry_path, registry); atomic_json(root/'PROCESS.json', registry)
            if wait_json(root/'READY.json', 120).get('decoder_initializations') != 1:
                raise ValueError('worker did not initialize once')
            for ordinal, (source, job, archive) in enumerate(zip(sources, jobs, archives)):
                if (root/'ABORT.json').exists():
                    raise RuntimeError('cooperative abort requested before next job')
                submitted = time.monotonic_ns()
                atomic_json(Path(specs[ordinal]['job_path']), job)
                done_path = root/f'ipc/DONE_{ordinal:03d}.json'
                done = wait_json(done_path, 120)
                if done.get('status') not in ('JOB_DECODE_PASS', 'JOB_CRC_FAIL') or \
                   done.get('ordinal') != ordinal or done.get('job_id') != job['job_id']:
                    raise ValueError('worker job identity/terminal state failed')
                output = Path(job['output'])
                backend = load(checked(done['backend_summary']))
                if backend.get('reference_payload_used_for_decoding') is not False:
                    raise ValueError('reference payload was used for decoding')
                atomic_json(output/'summary.json', dict(contract='HELIX_ANALYSIS_V1',
                    run_manifest_sha256=sha256(archive/'manifest.json'), packets=backend['packets']))
                dmrs = load(checked(done['dmrs_export']))['rows'][0]
                entry = dict(acquisition_id=specs[ordinal]['acquisition_id'], packet_index=0,
                    source_capture_id=source.capture_id, source_kind=mode,
                    raw=descriptor(archive/'raw/Packet_0.bin'), archive_manifest=descriptor(archive/'manifest.json'),
                    analysis_summary=descriptor(output/'summary.json'), dmrs_export=done['dmrs_export'],
                    dmrs=descriptor(Path(dmrs['product'])), rf_ticks=None, phase_epoch=None)
                observation = read_entry(entry, delivery=delivery)
                if observation.crc_pass != (done['status'] == 'JOB_DECODE_PASS'):
                    raise ValueError('worker state differs from CRC products')
                if observation.crc_pass and source.expected_tb_sha256 is not None and \
                   observation.tb_sha256 != source.expected_tb_sha256:
                    raise ValueError('fresh decoded TB differs from post-decode expected identity')
                if observation.jpeg is not None:
                    if source.expected_frame_id is not None and observation.frame_id != source.expected_frame_id:
                        raise ValueError('decoded frame ID differs from source binding')
                    if source.expected_jpeg is not None and observation.jpeg != checked(source.expected_jpeg).read_bytes():
                        raise ValueError('received JPEG differs from post-decode expected bytes')
                    target = root/f'frames/frame_{observation.frame_id}.jpg'
                    atomic_bytes(target, observation.jpeg)
                    entry['jpeg'] = descriptor(target)
                    entry['frame_sources'] = list(observation.frame_sources)
                rows.append(dict(ordinal=ordinal, decode_job_id=observation.acquisition_id,
                    source_capture_id=source.capture_id, raw_sha256=observation.raw_sha256,
                    jpeg_sha256=observation.frame_sha256, tb_sha256=observation.tb_sha256,
                    frame_state=observation.frame_state, frame_id=observation.frame_id,
                    host_job_to_validated_ms=(time.monotonic_ns()-submitted)/1e6, crc_pass=observation.crc_pass))
                entries.append(entry)
                atomic_json(root/f'ipc/ACK_{ordinal:03d}.json', dict(ordinal=ordinal, job_id=job['job_id'],
                    done_sha256=sha256(done_path), decision='ACCEPT' if observation.crc_pass else 'RECORD_CRC_GAP'))
                atomic_json(root/'PARTIAL_RECEIPT.json', dict(status='IN_PROGRESS', completed_jobs=rows,
                    frame_assembly=delivery.assembler.stats(), source_kind=mode, rf_operations=0))
            exited = wait_json(root/'WORKER_EXIT.json', 30); process.wait(timeout=30)
            if process.returncode or exited.get('status') != 'COMPLETE' or exited.get('accepted_count') != len(sources):
                raise ValueError('worker consumption/exit proof incomplete')
            manifest = dict(schema='HELIX_REALTIME_REPLAY_V1' if mode == SAVED_RF else 'HELIX_DECODED_STREAM_V1',
                mode=mode, hardware_accessed=False, rf_operations=0, entries=entries)
            if mode == SAVED_RF:
                manifest['historical_result'] = historical_result
            else:
                manifest['capture_input'] = documents['capture_input']
            atomic_json(root/'REPLAY_MANIFEST.json', manifest)
            status = 'PASS' if all(x['crc_pass'] for x in rows) else 'COMPLETE_WITH_CRC_GAPS'
            expected_frames = {s.expected_frame_id for s in sources if s.expected_frame_id is not None}
            completed_frames = {x['frame_id'] for x in rows if x['frame_state']=='COMPLETE'}
            missing_frames = sorted(expected_frames-completed_frames)
            if status == 'PASS' and missing_frames:
                status = 'COMPLETE_WITH_FRAME_GAPS'
            atomic_json(root/'DECODE_RECEIPT.json', dict(status=status,
                scope='fresh persistent MATLAB Host decode', source_kind=mode, decoder_initializations=1,
                jobs=len(sources), distinct_source_captures=len({s.capture_id for s in sources}),
                distinct_historical_acquisitions=len({s.capture_id for s in sources}) if mode == SAVED_RF else 0,
                completed_jobs=rows, frame_assembly=delivery.assembler.stats(), frame_gaps=list(delivery.gaps),
                expected_frame_ids=sorted(expected_frames), missing_frame_ids=missing_frames,
                worker_exit=descriptor(root/'WORKER_EXIT.json'), source_identity=descriptor(root/'SOURCE_IDENTITY.json'),
                reference_payload_used_for_decoding=False, hardware_accessed=False, rf_operations=0))
            complete = True
            return root/'DECODE_RECEIPT.json'
    finally:
        if not complete:
            atomic_json(root/'ABORT.json', dict(reason='adapter stopped before complete; no further jobs'))
            if process and process.poll() is None:
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    pass
            atomic_json(root/'DECODE_RECEIPT.json', dict(status='FAILED' if not process or process.poll() is not None else 'INTERRUPTED_OR_UNKNOWN',
                completed_jobs=rows, hardware_accessed=False, rf_operations=0,
                process_still_running=bool(process and process.poll() is None)))
        if process is not None and registry is not None and process.poll() is not None:
            publish_terminal(registry, registry_path, returncode=process.returncode)
