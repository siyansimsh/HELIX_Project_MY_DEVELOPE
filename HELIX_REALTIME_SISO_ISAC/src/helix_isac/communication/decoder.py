"""Fresh saved-RF jobs through the existing finite persistent MATLAB worker.

The 1..12 job limit belongs to the existing worker contract. This adapter
does not claim an unbounded decoder or a continuous RF session.
"""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import time
import uuid
from ..storage import PROJECT, REPO, atomic_bytes, atomic_json, checked, descriptor, load, sha256
from ..capture.replay import read_manifest, read_entry
from ..cli import process_identity
from ..processes import publish_terminal
from scripts.helix_host.common import MATLAB


def redecode(manifest_path: Path, root: Path, *, copies=2):
    if not 1 <= copies <= 12:
        raise ValueError('finite MATLAB adapter supports 1..12 jobs')
    observations = read_manifest(manifest_path)
    if len(observations) != 1:
        raise ValueError('this verification entry requires one explicit historical acquisition')
    manifest = load(manifest_path)
    historical = load(checked(manifest['historical_result']))
    web = checked(historical['evidence']['web_receipt'])
    original_config = web.parent / 'WORKER_CONFIG.json'
    profile = load(original_config)['profiles'][0]
    public = Path(profile['public_dir'])
    for filename, key in [('public_phy.mat', 'public_phy_sha256'), ('ptrs.mat', 'ptrs_sha256')]:
        if sha256(public / filename) != profile[key]:
            raise ValueError('public PHY identity changed')
    root = root.resolve()
    if not root.is_relative_to((PROJECT / 'results').resolve()):
        raise ValueError('decoder root must be in subproject results')
    root.mkdir(parents=True, exist_ok=False)
    (root / 'ipc').mkdir()
    (root / 'matlab_preferences').mkdir()
    session_id = 'REPLAY_DECODE_' + uuid.uuid4().hex[:12]
    source = observations[0]
    jobs, specs, archives = [], [], []
    for ordinal in range(copies):
        acquisition = f'{session_id}_J{ordinal:03d}'
        output = root / f'jobs/JOB_{ordinal:03d}/analysis/split7_2x'
        archive = root / f'jobs/JOB_{ordinal:03d}/source_archive'
        raw_path = output / 'receiver/Grid_0.bin'
        (output / 'receiver').mkdir(parents=True)
        atomic_bytes(raw_path, checked(source.provenance['raw'], size=97440).read_bytes())
        atomic_bytes(archive / 'raw/Packet_0.bin', raw_path.read_bytes())
        fresh = dict(contract='HELIX_RUN_ARCHIVE_V1', schema_version=6, provenance_kind='SAVED_RF_REPLAY',
                     hardware_accessed=False, actual_tx_reservations=0, phy=profile['phy'],
                     original_manifest=manifest['historical_result'], historical_acquisition_id=source.acquisition_id,
                     inputs=[dict(index=0, attempt_id=acquisition, expected_chunk_index=0,
                                  raw=dict(path='raw/Packet_0.bin', size_bytes=97440, sha256=source.raw_sha256))])
        atomic_json(archive / 'manifest.json', fresh)
        job = dict(contract='HELIX_HOST_JOB_V1', operation='decode', ordinal=ordinal,
                   job_id=f'JOB_{ordinal:03d}', profile_id=profile['id'], public_dir=str(public),
                   phy=profile['phy'], inputs=[dict(index=0, attempt_id=acquisition, path=str(raw_path),
                                                   sha256=source.raw_sha256)], output=str(output))
        specs.append(dict(ordinal=ordinal, job_id=job['job_id'], job_path=str(root / f'ipc/JOB_{ordinal:03d}.json'),
                          output=str(output), acquisition_id=acquisition))
        jobs.append(job)
        archives.append(archive)
    config = dict(contract='HELIX_ISAC_STREAM_WORKER_V1', root=str(root), production_matlab=str(REPO/'matlab'),
                  max_jobs=copies, expected_jobs=specs, profiles=[profile], job_timeout_seconds=90,
                  ack_timeout_seconds=60, worker_timeout_seconds=600)
    atomic_json(root/'WORKER_CONFIG.json', config)
    worker = REPO/'matlab/helix_isac_stream_worker.m'
    atomic_json(root/'SOURCE_IDENTITY.json', dict(worker=descriptor(worker),
        dmrs_extractor=descriptor(REPO/'matlab/helix_isac_extract_dmrs.m'),
        backend=descriptor(REPO/'matlab/helix_host_backend.m'), public_phy=descriptor(public/'public_phy.mat'),
        ptrs=descriptor(public/'ptrs.mat'), original_worker_config=descriptor(original_config),
        replay_manifest=descriptor(manifest_path), adapter=descriptor(Path(__file__))))
    quote = lambda p: str(p).replace("'", "''")
    command = [str(MATLAB), '-batch', f"addpath('{quote(REPO/'matlab')}');helix_isac_stream_worker('{quote(root/'WORKER_CONFIG.json')}');"]
    atomic_json(root/'COMMAND.json', dict(argv=command, hardware_accessed=False, rf_operations=0))
    process = None
    registry = registry_path = None
    rows = []
    complete = False
    def wait_json(path, timeout):
        deadline = time.monotonic() + timeout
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
                            root=str(root), kind='MATLAB_SAVED_REPLAY', hardware_accessed=False)
            registry_path=PROJECT/f'state/runtime/PROCESS_{session_id}.json'
            atomic_json(registry_path, registry)
            atomic_json(root/'PROCESS.json', registry)
            ready = wait_json(root/'READY.json', 120)
            if ready.get('decoder_initializations') != 1:
                raise ValueError('worker did not initialize once')
            new_entries = []
            for ordinal, (job, archive) in enumerate(zip(jobs, archives)):
                submitted = time.monotonic_ns()
                atomic_json(Path(specs[ordinal]['job_path']), job)
                done_path = root/f'ipc/DONE_{ordinal:03d}.json'
                done = wait_json(done_path, 120)
                if done.get('status') != 'JOB_DECODE_PASS' or done.get('ordinal') != ordinal:
                    raise ValueError('fresh decoder job not PASS')
                output = Path(job['output'])
                backend = load(checked(done['backend_summary']))
                if backend.get('reference_payload_used_for_decoding') is not False:
                    raise ValueError('reference payload was used for decoding')
                atomic_json(output/'summary.json', dict(contract='HELIX_ANALYSIS_V1',
                    run_manifest_sha256=sha256(archive/'manifest.json'), packets=backend['packets']))
                dmrs = load(checked(done['dmrs_export']))['rows'][0]
                entry = dict(acquisition_id=specs[ordinal]['acquisition_id'], packet_index=0,
                    historical_acquisition_id=source.acquisition_id, raw=descriptor(archive/'raw/Packet_0.bin'),
                    archive_manifest=descriptor(archive/'manifest.json'), analysis_summary=descriptor(output/'summary.json'),
                    dmrs_export=done['dmrs_export'], dmrs=descriptor(Path(dmrs['product'])),
                    jpeg=source.provenance['jpeg'], rf_ticks=None, phase_epoch=None)
                observation = read_entry(entry)
                if observation.frame_sha256 != source.frame_sha256 or observation.tb_sha256 != source.tb_sha256:
                    raise ValueError('fresh received bytes differ from historical received decode')
                rows.append(dict(ordinal=ordinal, replay_acquisition_id=observation.acquisition_id,
                    historical_acquisition_id=source.acquisition_id, raw_sha256=observation.raw_sha256,
                    jpeg_sha256=observation.frame_sha256, tb_sha256=observation.tb_sha256,
                    host_job_to_validated_ms=(time.monotonic_ns()-submitted)/1e6, crc_pass=True))
                new_entries.append(entry)
                atomic_json(root/f'ipc/ACK_{ordinal:03d}.json', dict(ordinal=ordinal, job_id=job['job_id'],
                            done_sha256=sha256(done_path), decision='ACCEPT'))
                atomic_json(root/'PARTIAL_RECEIPT.json', dict(status='IN_PROGRESS', completed_jobs=rows, rf_operations=0))
            exited = wait_json(root/'WORKER_EXIT.json', 30)
            process.wait(timeout=30)
            if process.returncode or exited.get('status') != 'COMPLETE' or exited.get('accepted_count') != copies:
                raise ValueError('worker consumption/exit proof incomplete')
            atomic_json(root/'REPLAY_MANIFEST.json', dict(schema='HELIX_REALTIME_REPLAY_V1', mode='SAVED_RF_REPLAY',
                        hardware_accessed=False, rf_operations=0, historical_result=manifest['historical_result'], entries=new_entries))
            atomic_json(root/'DECODE_RECEIPT.json', dict(status='PASS', scope='fresh persistent MATLAB saved RF replay',
                decoder_initializations=1, jobs=copies, distinct_historical_acquisitions=1, completed_jobs=rows,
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
                    pass  # preserve process identity; never force-kill a worker
            atomic_json(root/'DECODE_RECEIPT.json', dict(status='FAILED' if not process or process.poll() is not None else 'INTERRUPTED_OR_UNKNOWN',
                        completed_jobs=rows, hardware_accessed=False, rf_operations=0,
                        process_still_running=bool(process and process.poll() is None)))
        if process is not None and registry is not None and process.poll() is not None:
            publish_terminal(registry,registry_path,returncode=process.returncode)
