"""Finite, serial Host-only MATLAB decode jobs using the existing analysis path.

No radio entry, automatic retry, answer cache, assembly or playback. References
stay in Python and are compared only after the fixed decoder has returned.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import traceback
from unittest.mock import patch

from . import analysis, application, archive
from .common import MATLAB, REPO, checked, descriptor, load, new_root, put, require, seal, sealed, sha
from .mp4_multichunk import _single_chunk_view
from .profiles import validate_plan

CANONICAL_SHA = '7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'
SERIAL = threading.Lock()


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def atomic_json(path, value):
    path = Path(path)
    require(not path.exists(), 'REFUSE_OVERWRITE', path)
    temporary = path.with_suffix(path.suffix + '.pending')
    with temporary.open('xb') as stream:
        stream.write(json_bytes(value))
    temporary.rename(path)


def verify_descriptor(item):
    path = Path(item['path'])
    require(not path.is_symlink() and descriptor(path) == item, 'SOURCE_IDENTITY', path)
    return path


def validate_adapter(adapter_dir):
    identity = load(Path(adapter_dir).parent / 'SOURCE_IDENTITY.json')
    require(identity['contract'] == 'HELIX_PERSISTENT_MATLAB_SOURCE_V1' and
            identity['canonical']['sha256'] == CANONICAL_SHA and
            identity['normalized_canonical_core_byte_exact'] is True and
            identity['algorithm_settings_changed'] is False,
            'ADAPTER_CONTRACT', 'canonical-equivalent fixed DSP required')
    for item in identity['source_pins']:
        verify_descriptor(item)
    target = descriptor(Path(adapter_dir) / 'helix_persistent_decode_worker.m')
    require(target in identity['source_pins'], 'ADAPTER_BINDING', target['path'])
    return identity


def validate_inputs(sources_path, workload_path):
    sources, workload = sealed(sources_path), sealed(workload_path)
    prepared = sources.get('contract') == 'HELIX_PERSISTENT_PREPARED_APPLICATION_SOURCES_V1'
    require(prepared or sources.get('contract') == 'HELIX_PERSISTENT_MATLAB_SOURCES_V1',
            'SOURCE_CONTRACT', sources.get('contract'))
    run_context = None
    if prepared:
        run_context = sealed(verify_descriptor(sources['run_context']))
        require(workload.get('run_context') == sources['run_context'] and
                run_context['contract'] == 'HELIX_MP4_APPLICATION_RUN_CONTEXT_V1' and
                run_context['live'] is False and run_context['actual_rf_tx'] == 0,
                'RUN_CONTEXT', 'one explicit offline application context required')
    require(workload['contract'] == 'HELIX_PERSISTENT_MATLAB_WORKLOAD_V1' and
            workload['sources'] == descriptor(sources_path), 'WORKLOAD_SOURCE', sources_path)
    rows = sources['sources']
    by_id = {s['source_id']: s for s in rows}
    require(len(by_id) == len(rows) and rows, 'SOURCE_COUNT', 'unique source IDs required')
    for source in rows:
        for key in ('source_manifest', 'raw', 'reference'):
            verify_descriptor(source[key])
        for item in source['public'].values():
            verify_descriptor(item)
        origin = Path(source['canonical_run_root']).resolve()
        manifest = archive.validate_run(origin, check_references=False)
        require(source['source_manifest'] == descriptor(origin / 'manifest.json') and
                Path(source['public_dir']).resolve() == origin / 'public' and
                all(item == descriptor(checked(origin, manifest['public'][name]))
                    for name, item in source['public'].items()), 'SOURCE_PROFILE_ASSOCIATION', source['source_id'])
        context = source['source_context']
        for key in ('planned_tb', 'original_application_plan', 'original_file'):
            verify_descriptor(context[key])
        if not prepared:
            verify_descriptor(context['decode_summary'])
            prior_packets = load(context['decode_summary']['path'])['packets']
            prior_packet = next((p for p in prior_packets if p['packet_index'] == source['original_packet_index']), None)
            require(prior_packet and prior_packet['raw_sha256'] == source['raw']['sha256'] and
                    prior_packet['attempt_id'] == source['source_attempt_id'] and
                    prior_packet['decoded_tb']['sha256'] == source['reference']['sha256'] == context['planned_tb']['sha256'],
                    'SOURCE_REFERENCE_ASSOCIATION', source['source_id'])
        q = source['phy']
        require(q == sources['baseline_phy'] == manifest['phy'] and
                q['rx_split'] == q['tx_split'] == 'SPLIT7_2x' and q['n_re'] == 145 and
                q['code_rate_x1024'] == 490 and q['subcarrier_spacing_khz'] == 30 and
                q['expected_rx_bytes'] == 97440,
                'FIXED_PROFILE', source['source_id'])
        if prepared:
            from .qam16_profile import PROFILE_ID
            plan_path = Path(context['original_application_plan']['path'])
            plan = validate_plan(plan_path)
            app = plan['application']
            frame = application.framing_for(plan['resolved'], app)
            require(app['framing_source'] == descriptor(REPO / 'scripts/helix_p0_protocol.py'),
                    'FRAMING_SOURCE_IDENTITY', source['source_id'])
            index = source['original_packet_index']
            require(plan['requested']['profile'] == PROFILE_ID and
                    run_context['profile_id'] == PROFILE_ID and
                    manifest['provenance_kind'] == 'SYNTHETIC_DIGITAL_PATH_STIMULUS' and
                    manifest['hardware_accessed'] is False and manifest['actual_tx_reservations'] == 0 and
                    plan['execution_authorized'] is False and
                    manifest['plan']['sha256'] == sha(plan_path) and
                    manifest['resolved'] == plan['resolved'] and manifest['application'] == app and
                    source['source_manifest'] == context['source_manifest'] == run_context['source_manifest'] and
                    context['original_application_plan'] == run_context['application_plan'] and
                    plan['resolved']['profile_contract'] == run_context['profile_contract'] == source['profile_contract'] and
                    source['run_context'] == sources['run_context'],
                    'PREPARED_SOURCE_CONTEXT', source['source_id'])
            require(source['reference'] == context['planned_tb'] ==
                    descriptor(checked(plan_path.parent, app['tbs'][index], frame['tb_bytes'])) and
                    context['original_file'] == descriptor(checked(plan_path.parent, app['original'])) and
                    context['prepared_waveform'] == descriptor(checked(plan_path.parent, app['waveforms'][index])),
                    'PREPARED_REFERENCE_ASSOCIATION', source['source_id'])
        else:
            require(q['modulation'] == 'QPSK' and q['tbs_bytes'] == 2688,
                    'FIXED_PROFILE', source['source_id'])
            frame = dict(tb_bytes=application.p0.TB_SIZE, capacity=application.p0.PAYLOAD_CAPACITY,
                         header_bytes=application.p0.HEADER_SIZE)
        item = next((x for x in manifest['inputs'] if x['index'] == source['original_packet_index']), None)
        require(item and item['attempt_id'] == source['source_attempt_id'] and
                descriptor(checked(Path(source['canonical_run_root']), item['raw'])) == source['raw'],
                'SOURCE_ASSOCIATION', source['source_id'])
        if prepared:
            require(item['source_waveform_sha256'] == context['prepared_waveform']['sha256'] and
                    item['expected_chunk_index'] == index,
                    'PREPARED_WAVEFORM_ASSOCIATION', source['source_id'])
        for name, digest in manifest['resolved']['backend_identities'].items():
            require(sha(REPO / name) == digest, 'BACKEND_CHANGED', name)
        block = application.p0.validate_transport_block(Path(source['reference']['path']).read_bytes(),
                                                       tb_size=frame['tb_bytes'])
        identity = source['application_identity']
        require(block.classification == 'data' and block.header.chunk_index == identity['chunk_index'] and
                block.header.chunk_index == source['original_packet_index'] and
                block.header.file_id.hex() == identity['file_id'] and
                block.header.payload_length == identity['valid_length_bytes'] and
                block.header.original_file_size == identity['original_file_size'] and
                block.header.total_chunks == identity['total_chunks'] and
                identity['offset_bytes'] == block.header.chunk_index * frame['capacity'] and
                identity['payload_capacity'] == frame['capacity'] and
                identity['header_bytes'] == frame['header_bytes'] and
                identity['padding_bytes'] == frame['capacity'] - block.header.payload_length,
                'REFERENCE_CONTEXT', source['source_id'])
        original = Path(context['original_file']['path']).read_bytes()
        require(sha(context['original_file']['path']) == identity['original_sha256'] and
                len(original) == identity['original_file_size'] and
                block.payload == original[identity['offset_bytes']:identity['offset_bytes'] + identity['valid_length_bytes']],
                'REFERENCE_FILE_SLICE', source['source_id'])
    if prepared:
        indices = sorted(s['original_packet_index'] for s in rows)
        require(indices == run_context['wire_indices'] == list(range(app['total_chunks'])),
                'PREPARED_SOURCE_COUNT', indices)
    jobs = workload['jobs']
    require(1 <= len(jobs) == workload['job_count'] <= workload['max_jobs'] <= 12,
            'FINITE_JOB_LIMIT', 'one to twelve explicit jobs required')
    seen = {}
    for ordinal, job in enumerate(jobs):
        require(job['source_id'] in by_id and job['position'] == ordinal and
                job['job_id'] == f'JOB_{ordinal:03d}', 'JOB_ORDER', ordinal)
        source = by_id[job['source_id']]
        require(job['serviced_application_bytes'] == source['application_identity']['valid_length_bytes'] and
                job['original_packet_index'] == source['original_packet_index'] and
                job['original_attempt_id'] == source['source_attempt_id'] and
                job['replay_of_position'] == seen.get(job['source_id']), 'JOB_IDENTITY', ordinal)
        seen.setdefault(job['source_id'], ordinal)
    require(workload['total_serviced_application_bytes'] == sum(j['serviced_application_bytes'] for j in jobs),
            'PAYLOAD_DENOMINATOR', 'use each original valid length')
    if prepared:
        require(len(jobs) == len(rows) and {j['source_id'] for j in jobs} == set(by_id),
                'PREPARED_JOB_SET', 'one fresh job for every planned wire chunk')
    require(sha(REPO / 'matlab/helix_host_backend.m') == CANONICAL_SHA, 'FIXED_DECODER', 'source changed')
    return sources, workload, by_id


def prepare_application_inputs(source_run, source_plan, output, order=None):
    """Bind fresh synthetic application inputs without requiring an old answer.

    The original plan/TB is a post-decode reference, never a decoder input.
    This explicit versioned-profile path does not relabel historical QPSK raw.
    """
    from .qam16_profile import PROFILE_ID
    source_run, source_plan, output = (Path(p).resolve() for p in (source_run, source_plan, output))
    for protected in (source_run, source_plan.parent):
        require(not output.is_relative_to(protected) and not protected.is_relative_to(output),
                'OUTPUT_SCOPE', output)
    plan = validate_plan(source_plan)
    manifest = archive.validate_run(source_run, check_references=False)
    app, q = plan['application'], plan['resolved']['phy']
    frame = application.framing_for(plan['resolved'], app)
    require(plan['requested']['profile'] == PROFILE_ID and
            manifest['plan']['sha256'] == sha(source_plan) and
            manifest['resolved'] == plan['resolved'] and manifest['application'] == app and
            manifest['provenance_kind'] == 'SYNTHETIC_DIGITAL_PATH_STIMULUS' and
            manifest['hardware_accessed'] is False and manifest['actual_tx_reservations'] == 0 and
            not manifest['post_decode_references'],
            'PREPARED_APPLICATION_SOURCE', 'explicit synthetic source with references outside decoder archive required')
    count = app['total_chunks']
    require(1 <= count <= 12 and len(manifest['inputs']) == count and
            sorted(x['index'] for x in manifest['inputs']) == list(range(count)),
            'FINITE_JOB_LIMIT', 'complete finite application source required')
    order = list(range(count)) if order is None else list(order)
    require(len(order) == count and all(type(i) is int for i in order) and
            sorted(order) == list(range(count)), 'JOB_ORDER', order)
    root = new_root(output, 'persistent_application_inputs')
    context_path = root / 'RUN_CONTEXT.json'
    put(context_path, dict(contract='HELIX_MP4_APPLICATION_RUN_CONTEXT_V1',
        application_plan=descriptor(source_plan), source_manifest=descriptor(source_run / 'manifest.json'),
        profile_id=PROFILE_ID, profile_contract=plan['resolved']['profile_contract'],
        wire_indices=list(range(count)), live=False, actual_rf_tx=0,
        reference_use='PREPARED_TB_POST_DECODE_COMPARISON_ONLY'))
    seal(context_path)
    context_desc = descriptor(context_path)
    original = descriptor(checked(source_plan.parent, app['original']))
    sources = []
    for item in sorted(manifest['inputs'], key=lambda x: x['index']):
        index = item['index']
        length = min(frame['capacity'], app['size_bytes'] - index * frame['capacity'])
        tb = descriptor(checked(source_plan.parent, app['tbs'][index], frame['tb_bytes']))
        sources.append(dict(source_id=f'C{index}', provenance_kind='NEW_SYNTHETIC_APPLICATION_RAW',
            canonical_run_root=str(source_run), source_manifest=descriptor(source_run / 'manifest.json'),
            original_packet_index=index, source_attempt_id=item['attempt_id'],
            raw=descriptor(checked(source_run, item['raw'])), reference=tb,
            public_dir=str(source_run / 'public'),
            public={name: descriptor(checked(source_run, desc)) for name, desc in manifest['public'].items()},
            phy=q, run_context=context_desc, profile_contract=plan['resolved']['profile_contract'],
            application_identity=dict(file_id=app['file_id'], original_file_size=app['size_bytes'],
                original_sha256=app['sha256'], total_chunks=count, chunk_index=index,
                offset_bytes=index * frame['capacity'], valid_length_bytes=length,
                payload_capacity=frame['capacity'], header_bytes=frame['header_bytes'],
                padding_bytes=frame['capacity'] - length),
            source_context=dict(source_manifest=descriptor(source_run / 'manifest.json'),
                original_application_plan=descriptor(source_plan), original_file=original, planned_tb=tb,
                prepared_waveform=descriptor(checked(source_plan.parent, app['waveforms'][index])))))
    sources_path, workload_path = root / 'SOURCES.json', root / 'WORKLOAD.json'
    put(sources_path, dict(contract='HELIX_PERSISTENT_PREPARED_APPLICATION_SOURCES_V1',
        run_context=context_desc, sources=sources, baseline_phy=q, hardware_accessed=False, rf_tx=0,
        reference_policy='Prepared TB only compared after fresh decode; no prior decoded summary or answer cache'))
    seal(sources_path)
    jobs = [dict(job_id=f'JOB_{position:03d}', position=position, source_id=f'C{index}',
        replay_of_position=None, serviced_application_bytes=sources[index]['application_identity']['valid_length_bytes'],
        original_packet_index=index, original_attempt_id=sources[index]['source_attempt_id'])
        for position, index in enumerate(order)]
    put(workload_path, dict(contract='HELIX_PERSISTENT_MATLAB_WORKLOAD_V1', sources=descriptor(sources_path),
        run_context=context_desc, jobs=jobs, job_count=count, max_jobs=12,
        total_serviced_application_bytes=sum(j['serviced_application_bytes'] for j in jobs)))
    seal(workload_path)
    validate_inputs(sources_path, workload_path)
    put(root / 'INPUTS_READY.json', dict(status='PREPARED_APPLICATION_INPUTS_PASS',
        sources=descriptor(sources_path), workload=descriptor(workload_path), run_context=context_desc,
        matlab_decode=0, rf_tx=0, live_status='LIVE_NOT_EXECUTED'))
    return root


class MatlabClient:
    """One MATLAB process, one outstanding request, one post-validation ACK."""

    def __init__(self, config, root, jobs):
        self.config, self.root, self.jobs = config, Path(root), jobs
        self.events, self.completed, self.ordinal = [], [], 0
        self.process = None
        self.done = None
        self.observations = {}

    def event(self, name, **fields):
        value = dict(event=name, monotonic_ns=time.monotonic_ns(), **fields)
        self.events.append(value)
        return value['monotonic_ns']

    def wait_for(self, path, timeout, lower_bound_ns=None):
        deadline = time.monotonic() + timeout
        last_missing = lower_bound_ns if lower_bound_ns is not None else self.events[0]['monotonic_ns']
        while True:
            before = time.monotonic_ns()
            if Path(path).is_file():
                after = time.monotonic_ns()
                self.observations[str(path)] = dict(last_missing_before_ns=last_missing, present_after_ns=after)
                return load(path)
            last_missing = before
            if self.process.poll() is not None:
                raise RuntimeError(f'MATLAB exited {self.process.returncode} before {path}; see complete logs')
            if time.monotonic() >= deadline:
                raise TimeoutError(f'bounded wait exceeded for {path}; no retry')
            time.sleep(0.005)

    def start(self):
        escape = lambda value: str(value).replace("'", "''")
        expression = (f"addpath('{escape(self.config['production_matlab'])}'); "
                      f"addpath('{escape(self.config['candidate_matlab'])}','-begin'); "
                      f"helix_persistent_decode_worker('{escape(self.root / 'WORKER_CONFIG.json')}');")
        argv = [MATLAB, '-batch', expression]
        prefs = self.root / 'matlab_preferences'
        prefs.mkdir()
        env = dict(os.environ, MATLAB_PREFDIR=str(prefs))
        put(self.root / 'COMMAND.json', dict(argv=argv, environment_overrides={'MATLAB_PREFDIR': str(prefs)},
            hardware_accessed=False, reference_supplied_to_matlab=False,
            cpu_affinity=sorted(os.sched_getaffinity(0)), load_average=os.getloadavg()))
        self.stdout = (self.root / 'matlab.stdout').open('x')
        self.stderr = (self.root / 'matlab.stderr').open('x')
        self.event('process.spawn.before')
        self.process = subprocess.Popen(argv, cwd=self.root, env=env, stdout=self.stdout, stderr=self.stderr)
        self.event('process.spawn.after', pid=self.process.pid)
        self.wait_for(self.root / 'READY_BEFORE_INIT.json', 120)
        self.event('process.driver_ready.observed')
        self.wait_for(self.root / 'READY.json', 120)
        self.event('process.initialized_ready.observed')

    def decode(self, job, root, phase):
        require(phase == 'decode' and self.ordinal < len(self.jobs), 'WORKER_CALL', phase)
        expected = self.jobs[self.ordinal]
        supplied = dict(contract='HELIX_HOST_JOB_V1', **job, ordinal=self.ordinal,
                        job_id=expected['job_id'], profile_id=expected['profile_id'])
        require(supplied == expected, 'SUBMISSION_IDENTITY', 'canonical analysis job differs from finite plan')
        logs = Path(root) / 'logs'
        logs.mkdir(exist_ok=True)
        put(logs / 'decode_job.json', expected)
        put(logs / 'decode_worker_binding.json', dict(pid=self.process.pid,
            process_command=descriptor(self.root / 'COMMAND.json'), ordinal=self.ordinal,
            note='Shared process; this is not a per-job process exit receipt'))
        submitted = self.event('job.submit.before', ordinal=self.ordinal)
        atomic_json(self.config['expected_jobs'][self.ordinal]['job_path'], expected)
        self.event('job.submit.after', ordinal=self.ordinal)
        path = self.root / 'ipc' / f'DONE_{self.ordinal:03d}.json'
        self.done = self.wait_for(path, self.config['job_timeout_seconds'], submitted)
        observed = self.event('job.complete.observed', ordinal=self.ordinal)
        require(self.done['ordinal'] == self.ordinal and self.done['job_id'] == expected['job_id'],
                'WORKER_RESPONSE_IDENTITY', path)
        require(self.done['profile_id'] == expected['profile_id'] and
                self.done['attempt_count'] == self.ordinal + 1 and
                self.done['no_reference_used_for_decoding'] is True and
                self.done['hardware_accessed'] is False, 'WORKER_RESPONSE_CONTRACT', path)
        require(self.done['status'] == 'JOB_DECODE_PASS', 'WORKER_DECODE_FAILED', self.done)
        require(descriptor(Path(job['output']) / 'backend_summary.json') == self.done['backend_summary'],
                'WORKER_SUMMARY_IDENTITY', path)
        verify_descriptor(self.done['events'])
        put(logs / 'decode_worker_result.json', dict(done=descriptor(path),
            submit_before_ns=submitted, complete_observed_ns=observed, pid=self.process.pid))

    def ack(self, ordinal, decision):
        require(ordinal == self.ordinal and decision in ('ACCEPT', 'REJECT'), 'ACK_ORDER', ordinal)
        path = self.root / 'ipc' / f'DONE_{ordinal:03d}.json'
        if path.is_file():
            atomic_json(self.root / 'ipc' / f'ACK_{ordinal:03d}.json', dict(ordinal=ordinal,
                job_id=self.jobs[ordinal]['job_id'], decision=decision, done_sha256=sha(path)))
            self.event('job.ack.saved', ordinal=ordinal, decision=decision)
        if decision == 'ACCEPT':
            self.completed.append(ordinal)
            self.ordinal += 1
            self.done = None

    def finish(self, success):
        if self.process is not None:
            if not success:
                atomic_json(self.root / 'ABORT.json', dict(reason='Python stop gate; no subsequent jobs',
                                                        completed=self.completed))
            try:
                code = self.process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    code = self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    code = self.process.wait(timeout=10)
                self.event('process.forced_stop', reason='bounded shutdown timeout')
            self.event('process.exit.observed', exit_code=code)
            self.stdout.close()
            self.stderr.close()
            put(self.root / 'PROCESS_EXIT.json', dict(pid=self.process.pid, exit_code=code,
                completed_acknowledgements=self.completed, automatic_restart=False))
            if success:
                require(code == 0, 'WORKER_EXIT', code)
        put(self.root / 'OUTER_EVENTS.json', dict(clock='Python time.monotonic_ns',
            events=self.events, detection_intervals=self.observations, polling_target_ms=5,
            note='Java inner clock origins are never subtracted from this clock'))


def validate_decoded(root, source, revision):
    manifest, summary, output = analysis.validated_analysis(root, revision)
    require(len(summary['packets']) == 1, 'JOB_PACKET_COUNT', root)
    packet = summary['packets'][0]
    identity = source['application_identity']
    tb = checked(output, packet['decoded_tb'], source['phy']['tbs_bytes'])
    require(packet['raw_sha256'] == source['raw']['sha256'] and
            packet['attempt_id'] == source['source_attempt_id'] and
            packet['packet_index'] == source['original_packet_index'], 'JOB_DECODE_IDENTITY', root)
    reference = verify_descriptor(source['reference'])
    require(sha(tb) == source['reference']['sha256'] and tb.read_bytes() == reference.read_bytes(),
            'DECODED_TB_IDENTITY', root)
    block = application.p0.validate_transport_block(tb.read_bytes(), tb_size=source['phy']['tbs_bytes'])
    require(block.classification == 'data' and block.header.file_id.hex() == identity['file_id'] and
            block.header.chunk_index == identity['chunk_index'] and
            block.header.total_chunks == identity['total_chunks'] and
            block.header.original_file_size == identity['original_file_size'] and
            block.header.payload_length == identity['valid_length_bytes'], 'CHUNK_IDENTITY', root)
    return dict(status='DECODED_JOB_PASS', raw=source['raw'], decoded_tb=descriptor(tb),
        reference=source['reference'], reference_use='POST_DECODE_COMPARISON_ONLY',
        cb_crc_errors=packet['code_block_crc_errors'], tb_crc_pass=packet['nr_tb_crc_pass'],
        source_attempt_id=source['source_attempt_id'], application_identity=identity,
        application_bytes=identity['valid_length_bytes'], summary=descriptor(output / 'summary.json'),
        analysis_receipt=descriptor(output / 'ANALYSIS_RECEIPT.json'))


def preview_binding(root, output, job_id, ordinal):
    """Bind display inputs saved by this job; no display computation is required."""
    root, output = Path(root), Path(output)
    manifest, summary = sealed(root / 'manifest.json'), sealed(output / 'summary.json')
    require(manifest['execution']['persistent_worker_replay']['job_id'] == job_id and
            root.name == job_id and job_id == f'JOB_{ordinal:03d}' and
            summary['run_manifest_sha256'] == sha(root / 'manifest.json'),
            'PREVIEW_JOB_BINDING', job_id)
    require(len(manifest['inputs']) == len(summary['packets']) == 1,
            'PREVIEW_INPUT_COUNT', job_id)
    source, packet = manifest['inputs'][0], summary['packets'][0]
    require(packet['packet_index'] == source['index'] and
            packet['attempt_id'] == source['attempt_id'] and
            packet['raw_sha256'] == source['raw']['sha256'] and
            packet['channel_product'] == packet['channel_identity']['path'],
            'PREVIEW_SOURCE_BINDING', job_id)
    return dict(job_id=job_id, ordinal=ordinal, archive_root=str(root), output=str(output),
        manifest=descriptor(root / 'manifest.json'), summary=descriptor(output / 'summary.json'),
        analysis_receipt=descriptor(output / 'ANALYSIS_RECEIPT.json'),
        raw=descriptor(checked(root, source['raw'])),
        channel=descriptor(checked(output, packet['channel_identity'])),
        packet_index=packet['packet_index'], attempt_id=packet['attempt_id'],
        grid_dimensions=manifest['phy']['grid_dimensions'], rx_scale=manifest['phy']['rx_scale'])


def render_deferred_preview(pending_descriptor, renderer):
    """Render only this immutable job's saved inputs, with an independent result.

    Rendering failure does not invalidate a previously published data receipt.
    The historical summary/PENDING receipts are never rewritten as COMPLETE.
    """
    pending_path = Path(pending_descriptor['path'])
    target = pending_path.with_name('RESULT.json')
    result = dict(contract='HELIX_DEFERRED_PREVIEW_RESULT_V1', status='FAILED',
        pending=pending_descriptor, begin_ns=time.monotonic_ns(),
        decode_repeated=False, validated_data_modified=False)
    try:
        pending = load(verify_descriptor(pending_descriptor))
        require(pending['status'] == 'PENDING', 'PREVIEW_PENDING_STATE', pending_path)
        binding = pending['binding']
        result.update(job_id=binding['job_id'], ordinal=binding['ordinal'])
        root, output = Path(binding['archive_root']), Path(binding['output'])
        require(pending_path == root / 'preview/PENDING.json' and
                output == root / 'analysis/split7_2x', 'PREVIEW_PATH_BINDING', pending_path)
        verify_descriptor(pending['job_receipt'])
        receipt = load(pending['job_receipt']['path'])
        require(receipt['job_id'] == binding['job_id'] and receipt['ordinal'] == binding['ordinal'] and
                receipt['status'] == 'DECODED_JOB_PASS' and
                receipt['summary'] == binding['summary'] and
                receipt['analysis_receipt'] == binding['analysis_receipt'],
                'PREVIEW_RECEIPT_BINDING', pending_path)
        verify_descriptor(receipt['decoded_tb'])
        require(preview_binding(root, output, binding['job_id'], binding['ordinal']) == binding,
                'PREVIEW_SAVED_BINDING', pending_path)
        manifest, summary = load(root / 'manifest.json'), load(output / 'summary.json')
        result['render_begin_ns'] = time.monotonic_ns()
        try:
            png = renderer(root, output, manifest, summary['packets'])
        finally:
            result['render_end_ns'] = time.monotonic_ns()
        require(isinstance(png, dict) and 'path' in png and png.get('status') != 'SKIP',
                'PREVIEW_RENDER_FAILED', png)
        path = checked(output, png)
        require(path.name == 'signal_preview.png' and path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'),
                'PREVIEW_PNG_INVALID', path)
        result.update(status='COMPLETE', png=descriptor(path))
    except Exception as exc:
        result.update(error=str(exc), traceback=traceback.format_exc())
    result['end_ns'] = time.monotonic_ns()
    atomic_json(target, result)
    return target


def run(sources_path, workload_path, output, adapter_dir, *, client_factory=MatlabClient,
        preview_mode='immediate'):
    require(threading.current_thread() is threading.main_thread() and SERIAL.acquire(blocking=False),
            'SERIAL_WORKER_ONLY', 'one serial main-thread worker per Python process')
    root = None
    client = None
    completed = []
    shutdown_attempted = False
    shutdown_complete = False
    started = time.monotonic_ns()
    current = None
    try:
        require(preview_mode in ('immediate', 'deferred'), 'PREVIEW_MODE', preview_mode)
        sources, workload, by_id = validate_inputs(sources_path, workload_path)
        output = Path(output).resolve()
        adapter_dir = Path(adapter_dir).resolve()
        validate_adapter(adapter_dir)
        for protected in (Path(sources_path).resolve().parent, Path(workload_path).resolve().parent):
            require(not output.is_relative_to(protected) and not protected.is_relative_to(output),
                    'OUTPUT_SCOPE', 'workload/source evidence must be separate from output')
        for source in by_id.values():
            origin = Path(source['canonical_run_root']).resolve()
            require(not output.is_relative_to(origin) and not origin.is_relative_to(output),
                    'OUTPUT_SCOPE', output)
            for key in ('original_application_plan', 'original_file', 'planned_tb'):
                protected = Path(source['source_context'][key]['path']).resolve().parent
                require(not output.is_relative_to(protected) and not protected.is_relative_to(output),
                        'OUTPUT_SCOPE', protected)
        require(not output.is_relative_to(adapter_dir) and not adapter_dir.is_relative_to(output),
                'OUTPUT_SCOPE', 'worker output must be separate from adapter source')
        root = new_root(output, 'persistent_decode')
        (root / 'ipc').mkdir()
        require((adapter_dir / 'helix_persistent_decode_worker.m').is_file(), 'ADAPTER_MISSING', adapter_dir)
        profiles, profile_keys, jobs, prepared = [], {}, [], []
        for entry in workload['jobs']:
            source = by_id[entry['source_id']]
            public_key = tuple(source['public'][name]['sha256'] for name in ('public_phy.mat', 'ptrs.mat'))
            profile_pin = source.get('profile_contract')
            key = (*public_key, hashlib.sha256(json_bytes(source['phy'])).hexdigest(),
                   profile_pin['sha256'] if profile_pin else None)
            if key not in profile_keys:
                profile_keys[key] = f'PROFILE_{len(profiles)}'
                profiles.append(dict(id=profile_keys[key], public_dir=source['public_dir'], phy=source['phy'],
                    public_phy_sha256=key[0], ptrs_sha256=key[1],
                    cache_identity=dict(phy_sha256=key[2], profile_contract_sha256=key[3],
                        modulation=source['phy']['modulation'], tbs_bits=source['phy']['tbs_bits'],
                        code_blocks=source['phy']['code_blocks'])))
            jobroot = root / 'jobs' / entry['job_id']
            prep_begin = time.monotonic_ns()
            _single_chunk_view(Path(source['canonical_run_root']), jobroot, source['original_packet_index'])
            m = load(jobroot / 'manifest.json')
            m['execution']['persistent_worker_replay'] = dict(source_manifest=source['source_manifest'],
                job_id=entry['job_id'], replay_of_position=entry['replay_of_position'],
                new_rf_tx=0, new_acquisition=False, reference_use='POST_DECODE_ONLY')
            if sources.get('run_context'):
                m['execution']['persistent_worker_replay']['run_context'] = sources['run_context']
            (jobroot / 'manifest.json').write_bytes(json_bytes(m))
            seal(jobroot / 'manifest.json')
            out = jobroot / 'analysis' / 'split7_2x'
            job = dict(contract='HELIX_HOST_JOB_V1', operation='decode', ordinal=entry['position'],
                job_id=entry['job_id'], profile_id=profile_keys[key], public_dir=str(out / 'receiver/public'),
                phy=source['phy'], inputs=[dict(index=source['original_packet_index'],
                    attempt_id=source['source_attempt_id'],
                    path=str(out / 'receiver' / f"Grid_{source['original_packet_index']}.bin"),
                    sha256=source['raw']['sha256'])], output=str(out))
            jobs.append(job)
            prepared.append(dict(**entry, archive_root=str(jobroot),
                preparation_begin_ns=prep_begin, preparation_end_ns=time.monotonic_ns()))
        config = dict(contract='HELIX_PERSISTENT_MATLAB_WORKER_V1', root=str(root),
            production_matlab=str(REPO / 'matlab'), candidate_matlab=str(adapter_dir), max_jobs=12,
            job_timeout_seconds=120, ack_timeout_seconds=120, profiles=profiles,
            expected_jobs=[dict(ordinal=i, job_id=j['job_id'], job_path=str(root / 'ipc' / f'JOB_{i:03d}.json'),
                job_sha256=hashlib.sha256(json_bytes(j)).hexdigest(), output=j['output']) for i,j in enumerate(jobs)])
        put(root / 'WORKER_CONFIG.json', config)
        put(root / 'BATCH_CONTEXT.json', dict(contract='HELIX_PERSISTENT_HOST_BATCH_V1',
            sources=descriptor(sources_path), workload=descriptor(workload_path), prepared_jobs=prepared,
            run_context=sources.get('run_context'),
            python_worker=descriptor(__file__), matlab_worker=descriptor(adapter_dir / 'helix_persistent_decode_worker.m'),
            canonical_decoder=descriptor(REPO / 'matlab/helix_host_backend.m'),
            production_analysis=descriptor(REPO / 'scripts/helix_host/analysis.py'),
            adapter_source_identity=descriptor(adapter_dir.parent / 'SOURCE_IDENTITY.json'),
            preview_mode=preview_mode,
            expected_serviced_bytes=workload['total_serviced_application_bytes'],
            no_assembly=True, hardware_accessed=False, live_authorization=False,
            execution_scope='HOST_REPLAY_SERVICE_ONLY_NOT_NEW_TRANSMISSION'))
        os.environ.setdefault('MPLCONFIGDIR', str(root / 'python_cache'))
        client = client_factory(config, root, jobs)
        client.start()
        original_preview, original_put = analysis.preview_plot, analysis.put
        for current, entry in enumerate(prepared):
            source = by_id[entry['source_id']]
            times = dict(analysis_begin_ns=time.monotonic_ns(), writes=[])

            def preview(*args, **kwargs):
                if preview_mode == 'deferred':
                    return dict(status='PENDING', mode='deferred',
                        job_id=entry['job_id'], ordinal=current,
                        state_receipts=str(Path(entry['archive_root']) / 'preview'),
                        note='Snapshot at decode; current display state is in preview/RESULT.json when present')
                times['preview_begin_ns'] = time.monotonic_ns()
                try:
                    return original_preview(*args, **kwargs)
                finally:
                    times['preview_end_ns'] = time.monotonic_ns()

            def write(path, value):
                begin = time.monotonic_ns()
                original_put(path, value)
                times['writes'].append(dict(path=str(path), begin_ns=begin, end_ns=time.monotonic_ns()))

            def decode_callback(job, where, phase):
                times['callback_begin_ns'] = time.monotonic_ns()
                client.decode(job, where, phase)
                times['callback_end_ns'] = time.monotonic_ns()

            with patch.object(analysis, 'matlab', decode_callback), patch.object(analysis, 'preview_plot', preview), patch.object(analysis, 'put', write):
                out = analysis.decode(entry['archive_root'])
            times['analysis_return_ns'] = time.monotonic_ns()
            result = validate_decoded(entry['archive_root'], source, out)
            if preview_mode == 'deferred':
                binding = preview_binding(entry['archive_root'], out, entry['job_id'], current)
            times['validation_end_ns'] = time.monotonic_ns()
            result.update(job_id=entry['job_id'], ordinal=current, source_id=entry['source_id'],
                          replay_of_position=entry['replay_of_position'], timing=times,
                          run_context=sources.get('run_context'), profile_contract=source.get('profile_contract'),
                          new_rf_tx=0, new_media_delivery=False)
            target = Path(entry['archive_root']) / 'JOB_RECEIPT.json'
            times['job_receipt_begin_ns'] = time.monotonic_ns()
            put(target, result)
            saved = time.monotonic_ns()
            put(Path(entry['archive_root']) / 'RECEIPT_WRITE_TIMING.json',
                dict(begin_ns=times['job_receipt_begin_ns'], end_ns=saved, receipt=descriptor(target)))
            completed.append(dict(job_id=entry['job_id'], ordinal=current, source_id=entry['source_id'],
                application_bytes=result['application_bytes'], receipt=descriptor(target),
                receipt_saved_ns=saved, status='DECODED_JOB_PASS'))
            if preview_mode == 'deferred':
                pending = Path(entry['archive_root']) / 'preview/PENDING.json'
                pending.parent.mkdir()
                atomic_json(pending, dict(contract='HELIX_DEFERRED_PREVIEW_PENDING_V1', status='PENDING',
                    binding=binding, job_receipt=descriptor(target), created_ns=time.monotonic_ns()))
                ready = Path(entry['archive_root']) / 'DATA_READY.json'
                atomic_json(ready, dict(contract='HELIX_VALIDATED_JOB_DATA_READY_V1',
                    job_id=entry['job_id'], ordinal=current, data_status='VALIDATED_DATA_READY',
                    preview_status='PENDING', receipt=descriptor(target), pending=descriptor(pending),
                    publication_begin_ns=time.monotonic_ns()))
                completed[-1].update(data_ready_saved_ns=time.monotonic_ns(),
                    data_ready=descriptor(ready), preview_pending=descriptor(pending))
            client.ack(current, 'ACCEPT')
        data_ready_saved_ns = None
        if preview_mode == 'deferred':
            atomic_json(root / 'DATA_READY.json', dict(contract='HELIX_VALIDATED_BATCH_DATA_READY_V1',
                data_status='VALIDATED_DATA_READY', preview_status='PENDING', completed=completed,
                completed_jobs=len(completed), planned_jobs=len(jobs), batch_begin_ns=started,
                application_bytes_serviced=sum(x['application_bytes'] for x in completed),
                publication_begin_ns=time.monotonic_ns(), live_status='LIVE_NOT_EXECUTED',
                no_assembly=True, new_media_delivery=False))
            data_ready_saved_ns = time.monotonic_ns()
        shutdown_attempted = True
        client.finish(True)
        shutdown_complete = True
        process_ended = time.monotonic_ns()
        preview_results = []
        preview_states = []
        preview_publication_failures = []
        if preview_mode == 'deferred':
            for entry in completed:
                try:
                    preview_result = render_deferred_preview(entry['preview_pending'], original_preview)
                    state = load(preview_result)['status']
                    require(state in ('COMPLETE', 'FAILED'), 'PREVIEW_RESULT_STATE', state)
                    preview_results.append(descriptor(preview_result))
                    preview_states.append(state)
                except Exception as exc:
                    # Even a failed diagnostic receipt write must not re-enter
                    # the decoder stop/ACK path after all data was accepted.
                    preview_publication_failures.append(dict(pending=entry['preview_pending'],
                        status='FAILED', error=str(exc), traceback=traceback.format_exc(),
                        observed_ns=time.monotonic_ns()))
        ended = time.monotonic_ns()
        preview_status = ('COMPLETE' if not preview_publication_failures and
                          all(state == 'COMPLETE' for state in preview_states)
                          else 'FAILED') if preview_mode == 'deferred' else 'INLINE_LEGACY'
        status = 'MP4_PERSISTENT_DECODE_HOST_OFFLINE_PASS'
        if preview_mode == 'deferred':
            status = ('MP4_DEFERRED_PREVIEW_HOST_OFFLINE_PASS' if preview_status == 'COMPLETE'
                      else 'DECODE_PASS_PREVIEW_FAILED')
        result = dict(status=status, live_status='LIVE_NOT_EXECUTED',
            data_status='VALIDATED_DATA_READY', preview_mode=preview_mode, preview_status=preview_status,
            preview_results=preview_results, data_ready_saved_ns=data_ready_saved_ns,
            preview_publication_failures=preview_publication_failures,
            completed=completed, completed_jobs=len(completed), planned_jobs=len(jobs),
            application_bytes_serviced=sum(x['application_bytes'] for x in completed),
            batch_begin_ns=started, batch_end_after_process_ns=process_ended,
            batch_end_after_diagnostics_ns=ended,
            batch_seconds=(ended-started)/1e9, sources=descriptor(sources_path), workload=descriptor(workload_path),
            board_commands=0, rf_tx=0, live_authorizations=0, retries=0,
            classification='FINITE_HOST_REPLAY_SERVICE_NOT_LIVE_GOODPUT_OR_MEDIA_TRANSMISSION')
        put(root / 'BATCH_RESULT.json', result)
        return root
    except BaseException as exc:
        failure = dict(status='STOP_FAILED_NO_RETRY', failed_ordinal=current,
            completed=completed, completed_jobs=len(completed), error=str(exc),
            traceback=traceback.format_exc(), rf_tx=0, board_commands=0, live_authorizations=0,
            retries=0, successful_prior_jobs_preserved=True)
        if root is not None:
            if client is not None:
                if not shutdown_attempted:
                    try:
                        if current is not None:
                            client.ack(current, 'REJECT')
                    except BaseException:
                        failure['ack_rejection_traceback'] = traceback.format_exc()
                # A failed wait/terminate still needs bounded cleanup if the
                # worker is alive. Never reject an already accepted last job.
                if not shutdown_attempted or (not shutdown_complete and client.process is not None
                                              and client.process.poll() is None):
                    try:
                        client.finish(False)
                    except BaseException:
                        failure['cleanup_traceback'] = traceback.format_exc()
            put(root / 'BATCH_RESULT.json', failure)
            (root / 'python_traceback.txt').write_text(failure['traceback'])
        raise
    finally:
        SERIAL.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path)
    parser.add_argument('--workload', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--adapter-dir', type=Path)
    parser.add_argument('--prepare-source-run', type=Path)
    parser.add_argument('--source-plan', type=Path)
    parser.add_argument('--preview-mode', choices=('immediate', 'deferred'), default='immediate')
    args = parser.parse_args()
    if args.prepare_source_run:
        require(args.source_plan and not any((args.sources, args.workload, args.adapter_dir)),
                'PREPARE_ARGUMENTS', 'source run/plan/output only')
        print(prepare_application_inputs(args.prepare_source_run, args.source_plan, args.output))
        return
    require(all((args.sources, args.workload, args.adapter_dir)) and args.source_plan is None,
            'DECODE_ARGUMENTS', 'sources/workload/adapter/output required')
    print(run(args.sources, args.workload, args.output, args.adapter_dir, preview_mode=args.preview_mode))


if __name__ == '__main__':
    main()
