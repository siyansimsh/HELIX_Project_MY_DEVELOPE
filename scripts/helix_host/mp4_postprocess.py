"""Finish a sealed MP4 Bridge batch from its saved fresh decoder outputs.

This is a separate Host process.  It never invokes acquisition or MATLAB, and
every invocation requires a new output and receipt directory.
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
from pathlib import Path
import shutil
import time
import traceback
from contextlib import contextmanager
from unittest.mock import patch

from . import analysis, application, mp4_bridge as bridge
from .common import checked, descriptor, load, put, require, seal, sealed, sha


def _receipt_ok(index, receipt, packet, expected_tb_sha, run_id, raw_sha, summary_sha):
    require(receipt.get('status') == 'DECODED_CHUNK_PASS' and
            receipt.get('chunk_index') == index and
            receipt.get('run_id') == run_id and
            receipt.get('raw_sha256') == raw_sha and
            receipt.get('analysis', {}).get('sha256') == summary_sha,
            'CHUNK_IDENTITY', index)
    require(receipt.get('cb_crc_errors') == [0, 0, 0] and
            receipt.get('tb_crc_pass') is True and
            packet.get('code_block_crc_errors') == [0, 0, 0] and
            packet.get('nr_tb_crc_pass') is True and
            packet.get('nr_tb_crc_remainder') == 0, 'NR_CRC_FAILED', index)
    require(receipt['decoded_tb']['sha256'] == expected_tb_sha and
            receipt.get('reference_used_for_decoding') is False,
            'CHUNK_PAYLOAD_IDENTITY', index)


def _source_chunks(batch):
    plan = bridge.verify_sources()
    context = load(batch / 'RUN_CONTEXT.json')
    claim = load(batch / 'BATCH_CLAIM.json')
    authority = batch / 'BATCH_AUTHORIZATION.json'
    require(context.get('output_root') == str(batch) and
            context.get('batch_id') == batch.name and
            claim.get('batch_id') == batch.name and
            claim.get('authorization_sha256') == sha(authority),
            'BATCH_IDENTITY', 'batch context/claim/authority mismatch')
    canonical = bridge.batch_context(batch.name)
    expected = {item['index']: item for item in canonical['chunks']}
    chunks = context.get('chunks', [])
    require(len(chunks) == 2 and {item['index'] for item in chunks} == {0, 1} and
            all(item == expected[item['index']] for item in chunks) and
            claim.get('chunk_run_ids') == {str(item['index']): item['run_id'] for item in chunks},
            'MISSING_OR_WRONG_CHUNK', 'two distinct original wire chunks required')
    prior = load(batch / 'BATCH_RESULT.json')
    require(prior.get('completed_chunks') == 2,
            'MISSING_CHUNKS', 'the source batch did not complete both fresh decodes')

    completed = []
    evidence = []
    usage = dict(processes=0, tx_reservations=0, triggerTX=0, triggerRX=0)
    app = plan['application']
    for item in chunks:
        index = item['index']
        run = Path(item['output_root'])
        binding = load(run / 'RUN_BINDING.json')
        result = load(run / 'RUN_RESULT.json')
        spent = load(run / 'USAGE_RECEIPT.json')
        bridge.child_entry().context.validate_context(run)
        require(binding.get('offline') is False and
                binding.get('run_id') == item['run_id'] and
                binding.get('plan_sha256') == item['plan']['sha256'] and
                result.get('run_id') == item['run_id'] and
                result.get('classification') == 'RX72_CAPTURE_CONTRACT_PASS',
                'CAPTURE_IDENTITY', index)
        transport = result['transport']
        require(transport.get('bytes') == 97440 and transport.get('datagrams') == 12 and
                transport.get('full_attempt_shape_ok') is True and
                transport.get('pcap_equals_raw') is True and
                transport.get('pcap_kernel_drops') == 0 and
                transport.get('unexpected_rx_endpoint_datagrams') == 0,
                'TRANSPORT_NOT_PASS', index)
        raw = Path(binding['raw_path'])
        require(sha(raw) == transport['raw_sha256'], 'CAPTURE_IDENTITY', index)
        decoded = run / 'host_decode'
        revision = decoded / 'analysis/split7_2x'
        manifest, summary, actual = analysis.validated_analysis(decoded, revision)
        require(manifest['provenance_kind'] == 'NEW_LIVE_CAPTURE' and
                len(summary['packets']) == 1 and summary['packets'][0]['packet_index'] == index,
                'DECODE_IDENTITY', index)
        receipt = load(decoded / 'CHUNK_RECEIPT.json')
        packet = summary['packets'][0]
        tb = checked(actual, packet['decoded_tb'], 2688)
        _receipt_ok(index, receipt, packet, app['tbs'][index]['sha256'],
                    item['run_id'], transport['raw_sha256'], sha(revision / 'summary.json'))
        block = application.p0.validate_transport_block(tb.read_bytes())
        require(block.classification == 'data' and
                block.header.chunk_index == index and
                block.header.file_id.hex() == app['file_id'] and
                block.header.total_chunks == 2 and
                block.header.original_file_size == 4193 and
                sha(tb) == app['tbs'][index]['sha256'],
                'CHUNK_IDENTITY', index)
        for key in usage:
            usage[key] += spent[key]
        source = dict(index=index, run_id=item['run_id'], raw_path=str(raw),
                      raw_sha256=transport['raw_sha256'],
                      context=descriptor(run / 'RUN_BINDING.json'),
                      classification=descriptor(run / 'RUN_RESULT.json'),
                      pcap=descriptor(Path(binding['pcap_path'])))
        completed.append(dict(source=source, decoded_run=str(decoded),
                              revision=str(revision), receipt=receipt))
        evidence.append(dict(index=index, run_id=item['run_id'],
                             raw_sha256=transport['raw_sha256'],
                             decoded_tb=descriptor(tb), usage=descriptor(run / 'USAGE_RECEIPT.json')))
    return completed, evidence, usage, app['sha256']


def execute(source_batch, output, receipt_dir):
    source_batch = Path(source_batch).resolve()
    output = Path(output).resolve()
    receipt_dir = Path(receipt_dir).resolve()
    require(not output.exists() and not receipt_dir.exists() and
            not output.is_relative_to(source_batch) and
            not receipt_dir.is_relative_to(source_batch) and
            output != receipt_dir, 'REFUSE_OVERWRITE',
            'use new paths outside the sealed source batch')
    receipt_dir.mkdir(parents=True)
    stages = dict(acquisition='SOURCE_ONLY', decode='SOURCE_ONLY',
                  assembly='NOT_STARTED', sha_verify='NOT_STARTED',
                  media='NOT_STARTED', playback='NOT_RUN')
    result = dict(contract='HELIX_MP4_SAVED_LIVE_POSTPROCESS_V1',
                  source_batch=str(source_batch), output_root=str(output),
                  operation='HOST_ONLY_SAVED_FRESH_DECODE',
                  new_rf_tx=0, new_board_commands=0, matlab_decode=0,
                  no_rf_retry=True, stages=stages)
    expected_sha = None
    try:
        completed, evidence, usage, expected_sha = _source_chunks(source_batch)
        stages.update(acquisition='TWO_HISTORICAL_LIVE_CAPTURE_PASS',
                      decode='TWO_HISTORICAL_FRESH_DECODE_PASS')
        result.update(source_chunks=evidence, historical_live_usage=usage,
                      original_batch_result=descriptor(source_batch / 'BATCH_RESULT.json'))
        put(receipt_dir / 'SOURCE_VALIDATION.json', result)
        archive = bridge.assemble_received(output, completed, live=True)
        file_receipt, file_result, recovered = application.verify(archive)
        require(recovered.stat().st_size == 4193 and
                sha(recovered) == expected_sha and
                file_result['media_validation']['status'] == 'PASS',
                'POSTPROCESS_VALIDATION', 'file SHA or media validation failed')
        stages.update(assembly='PASS', sha_verify='PASS', media='PASS')
        result.update(status='HOST_POSTPROCESS_OFFLINE_PASS',
                      recovered=descriptor(recovered),
                      file_receipt=descriptor(file_receipt),
                      media_validation=file_result['media_validation']['status'],
                      source_provenance_note='live data from source batch; this invocation is Host-only')
    except BaseException as exc:
        failures = list(output.glob('application/assembly_*.partial/recovered.mp4')) if output.exists() else []
        if expected_sha and len(failures) == 1 and sha(failures[0]) == expected_sha:
            stages.update(assembly='SHA_VERIFIED_IN_UNPUBLISHED_PARTIAL',
                          sha_verify='PASS', media='FAILED_OR_NOT_COMPLETED')
            result['unpublished_partial'] = descriptor(failures[0])
        result.update(status='POSTPROCESS_FAILED_NO_RF_RETRY',
                      error_type=type(exc).__name__, error=str(exc),
                      error_traceback=str(receipt_dir / 'ERROR_TRACEBACK.txt'))
        (receipt_dir / 'ERROR_TRACEBACK.txt').write_text(traceback.format_exc())
        raise
    finally:
        result['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        put(receipt_dir / 'POSTPROCESS_RESULT.json', result)
    return result


@contextmanager
def _stage(timings, name):
    start = time.monotonic_ns()
    record = dict(clock='monotonic_ns', start_ns=start, status='RUNNING')
    timings[name] = record
    try:
        yield
        record['status'] = 'PASS'
    except BaseException:
        record['status'] = 'FAIL'
        raise
    finally:
        end = time.monotonic_ns()
        record.update(end_ns=end, elapsed_ns=end - start, elapsed_seconds=(end - start) / 1e9)


def _separate_paths(source_run, source_plan, output, receipt_dir):
    """Reject either direction of nesting before creating any destination."""
    roots = (source_run, source_plan.parent, output, receipt_dir)
    require(source_run.is_dir() and source_plan.is_file(), 'SOURCE_PATH', 'run and plan required')
    require(not output.exists() and not receipt_dir.exists(), 'REFUSE_OVERWRITE',
            'new output and receipt directories required')
    for i, left in enumerate(roots):
        for right in roots[i + 1:]:
            require(not left.is_relative_to(right) and not right.is_relative_to(left),
                    'SOURCE_PATH_OVERLAP', f'{left} and {right}')
    require(not any(path.is_symlink() for path in source_run.rglob('*')),
            'SOURCE_SYMLINK', 'source archive must not contain symlinks')


def _absolute_descriptor(item):
    path = Path(item['path'])
    require(path.is_absolute() and not path.is_symlink() and path.is_file() and
            descriptor(path) == item, 'PERSISTENT_ARTIFACT_IDENTITY', path)
    return path


def _persistent_evidence(master, worker_root):
    """Validate one finite completed process and every job against the same master."""
    from . import archive, persistent_decode
    from .common import REPO

    master, worker_root = Path(master).resolve(), Path(worker_root).resolve()
    manifest = archive.validate_run(master, check_references=False)
    require(manifest['provenance_kind'] == 'SYNTHETIC_DIGITAL_PATH_STIMULUS' and
            manifest['hardware_accessed'] is False and manifest['actual_tx_reservations'] == 0,
            'OFFLINE_PROVENANCE', master)
    context = load(worker_root / 'BATCH_CONTEXT.json')
    sources_path = _absolute_descriptor(context['sources'])
    workload_path = _absolute_descriptor(context['workload'])
    sources, workload, by_id = persistent_decode.validate_inputs(sources_path, workload_path)
    run_context_descriptor = context.get('run_context')
    require(isinstance(run_context_descriptor, dict) and
            sources.get('run_context') == workload.get('run_context') == run_context_descriptor,
            'PERSISTENT_RUN_CONTEXT', 'one explicit application context required')
    run_context = load(_absolute_descriptor(run_context_descriptor))
    plan_path = _absolute_descriptor(run_context['application_plan'])
    require(run_context.get('contract') == 'HELIX_MP4_APPLICATION_RUN_CONTEXT_V1' and
            run_context.get('source_manifest') == descriptor(master / 'manifest.json') and
            run_context.get('profile_id') == manifest['requested']['profile'] and
            run_context.get('live') is False and run_context.get('actual_rf_tx') == 0 and
            run_context['application_plan']['sha256'] == manifest['plan']['sha256'],
            'PERSISTENT_RUN_CONTEXT', master)
    if manifest['resolved'].get('profile_contract') is not None:
        require(run_context.get('profile_contract') == manifest['resolved']['profile_contract'],
                'PERSISTENT_PROFILE_CONTEXT', master)
    count = manifest['application']['total_chunks']
    require(1 <= count <= 12 and run_context.get('wire_indices') == list(range(count)) and
            len(manifest['inputs']) == count and
            sorted(x['index'] for x in manifest['inputs']) == list(range(count)) and
            len(workload['jobs']) == len(context['prepared_jobs']) == count and
            len(by_id) == count, 'MISSING_OR_DUPLICATE_CHUNK', 'one job per wire index required')
    q = manifest['phy']
    framing = application.framing_for(manifest['resolved'], manifest['application'])
    result = load(worker_root / 'BATCH_RESULT.json')
    config = load(worker_root / 'WORKER_CONFIG.json')
    exited = load(worker_root / 'WORKER_EXIT.json')
    process = load(worker_root / 'PROCESS_EXIT.json')
    batch_ready = load(worker_root / 'DATA_READY.json')
    require(result.get('data_status') == 'VALIDATED_DATA_READY' and
            result.get('status') in ('MP4_DEFERRED_PREVIEW_HOST_OFFLINE_PASS',
                                    'DECODE_PASS_PREVIEW_FAILED',
                                    'MP4_PERSISTENT_DECODE_HOST_OFFLINE_PASS') and
            result.get('completed_jobs') == result.get('planned_jobs') == count and
            len(result.get('completed', [])) == count and
            result.get('sources') == context['sources'] and result.get('workload') == context['workload'] and
            all(result.get(k) == 0 for k in ('board_commands', 'rf_tx', 'live_authorizations', 'retries')),
            'PERSISTENT_BATCH_NOT_PASS', worker_root)
    require(batch_ready.get('contract') == 'HELIX_VALIDATED_BATCH_DATA_READY_V1' and
            batch_ready.get('data_status') == 'VALIDATED_DATA_READY' and
            batch_ready.get('completed_jobs') == batch_ready.get('planned_jobs') == count and
            batch_ready.get('completed') == result['completed'] and
            batch_ready.get('application_bytes_serviced') == result.get('application_bytes_serviced'),
            'PERSISTENT_DATA_READY_IDENTITY', worker_root)
    require(exited.get('status') == 'COMPLETE' and exited.get('exit_code') == 0 and
            exited.get('accepted_count') == exited.get('attempt_count') == count and
            exited.get('decoder_initializations') == 1 and exited.get('hardware_accessed') is False and
            process.get('exit_code') == 0 and process.get('completed_acknowledgements') == list(range(count)) and
            config.get('root') == str(worker_root) and len(config.get('expected_jobs', [])) == count,
            'PERSISTENT_PROCESS_NOT_PASS', worker_root)
    require(context.get('canonical_decoder') == descriptor(REPO / 'matlab/helix_host_backend.m') and
            context.get('production_analysis') == descriptor(REPO / 'scripts/helix_host/analysis.py') and
            context.get('python_worker') == descriptor(persistent_decode.__file__) and
            context.get('matlab_worker') == descriptor(Path(config['candidate_matlab']) / 'helix_persistent_decode_worker.m') and
            context.get('adapter_source_identity') == descriptor(Path(config['candidate_matlab']).parent / 'SOURCE_IDENTITY.json') and
            context.get('hardware_accessed') is False and context.get('live_authorization') is False,
            'PERSISTENT_BACKEND_IDENTITY', worker_root)
    persistent_decode.validate_adapter(Path(config['candidate_matlab']))
    decoded, jobs, indices = [], [], []
    for ordinal, entry in enumerate(context['prepared_jobs']):
        job_id = f'JOB_{ordinal:03d}'
        child = worker_root / 'jobs' / job_id
        require(entry.get('job_id') == job_id and entry.get('position') == ordinal and
                entry.get('archive_root') == str(child) and
                all(entry.get(k) == v for k, v in workload['jobs'][ordinal].items()),
                'PERSISTENT_JOB_IDENTITY', ordinal)
        source = by_id[entry['source_id']]
        index = source['original_packet_index']
        require(source['canonical_run_root'] == str(master) and
                source['source_manifest'] == descriptor(master / 'manifest.json') and
                source['source_context'].get('source_manifest') == descriptor(master / 'manifest.json') and
                source['source_context']['original_application_plan'] == descriptor(plan_path),
                'PERSISTENT_SOURCE_IDENTITY', index)
        m, summary, out = analysis.validated_analysis(child, child / 'analysis/split7_2x')
        require(len(summary['packets']) == 1 and m['phy'] == q and
                m['resolved'] == manifest['resolved'] and m['application'] == manifest['application'] and
                m['plan'] == manifest['plan'] and
                m['execution']['chunk_view']['parent_manifest'] == descriptor(master / 'manifest.json') and
                m['execution']['persistent_worker_replay']['source_manifest'] == descriptor(master / 'manifest.json') and
                m['execution']['persistent_worker_replay']['job_id'] == job_id and
                summary.get('backend') == context['canonical_decoder'] and
                summary.get('reference_used_for_decoding') is False and
                all(summary['configuration'].get(k) == v for k, v in q.items()),
                'PERSISTENT_DECODE_IDENTITY', job_id)
        packet = summary['packets'][0]
        receipt_path = child / 'JOB_RECEIPT.json'
        receipt = load(receipt_path)
        done_path, ack_path = (worker_root / 'ipc' / f'{kind}_{ordinal:03d}.json' for kind in ('DONE', 'ACK'))
        done, ack = load(done_path), load(ack_path)
        submitted_path = worker_root / 'ipc' / f'JOB_{ordinal:03d}.json'
        submitted = load(submitted_path)
        expected = config['expected_jobs'][ordinal]
        require(expected.get('ordinal') == ordinal and expected.get('job_id') == job_id and
                expected.get('job_path') == str(submitted_path) and
                expected.get('job_sha256') == sha(submitted_path) and expected.get('output') == str(out) and
                submitted.get('ordinal') == ordinal and submitted.get('job_id') == job_id and
                submitted.get('phy') == q and submitted.get('output') == str(out) and
                len(submitted.get('inputs', [])) == 1 and
                submitted['inputs'][0]['index'] == index and
                submitted['inputs'][0]['sha256'] == source['raw']['sha256'],
                'PERSISTENT_SUBMISSION_IDENTITY', job_id)
        require(done.get('status') == 'JOB_DECODE_PASS' and done.get('ordinal') == ordinal and
                done.get('job_id') == job_id and done.get('attempt_count') == ordinal + 1 and
                done.get('profile_id') == submitted.get('profile_id') and
                done.get('backend_summary') == descriptor(out / 'backend_summary.json') and
                done.get('no_reference_used_for_decoding') is True and done.get('hardware_accessed') is False and
                ack == dict(ordinal=ordinal, job_id=job_id, decision='ACCEPT', done_sha256=sha(done_path)),
                'PERSISTENT_ACK_IDENTITY', job_id)
        _absolute_descriptor(done['events'])
        tb = checked(out, packet['decoded_tb'], framing['tb_bytes'])
        require(packet['packet_index'] == index and receipt.get('status') == 'DECODED_JOB_PASS' and
                receipt.get('job_id') == job_id and receipt.get('ordinal') == ordinal and
                receipt.get('run_context') == run_context_descriptor and
                receipt.get('raw') == source['raw'] and receipt.get('decoded_tb') == descriptor(tb) and
                receipt.get('summary') == descriptor(out / 'summary.json') and
                receipt.get('analysis_receipt') == descriptor(out / 'ANALYSIS_RECEIPT.json') and
                receipt.get('cb_crc_errors') == [0] * q['code_blocks'] and receipt.get('tb_crc_pass') is True and
                receipt.get('application_identity') == source['application_identity'] and
                receipt.get('application_bytes') == source['application_identity']['valid_length_bytes'] and
                sha(tb) == source['source_context']['planned_tb']['sha256'] and
                result['completed'][ordinal].get('receipt') == descriptor(receipt_path) and
                result['completed'][ordinal].get('job_id') == job_id and
                result['completed'][ordinal].get('ordinal') == ordinal and
                result['completed'][ordinal].get('status') == 'DECODED_JOB_PASS',
                'PERSISTENT_RECEIPT_IDENTITY', job_id)
        ready_path, pending_path = child / 'DATA_READY.json', child / 'preview/PENDING.json'
        ready, pending = load(ready_path), load(pending_path)
        require(ready.get('contract') == 'HELIX_VALIDATED_JOB_DATA_READY_V1' and
                ready.get('job_id') == job_id and ready.get('ordinal') == ordinal and
                ready.get('data_status') == 'VALIDATED_DATA_READY' and
                ready.get('receipt') == descriptor(receipt_path) and
                ready.get('pending') == descriptor(pending_path) and
                result['completed'][ordinal].get('data_ready') == descriptor(ready_path) and
                result['completed'][ordinal].get('preview_pending') == descriptor(pending_path) and
                pending.get('contract') == 'HELIX_DEFERRED_PREVIEW_PENDING_V1' and
                pending.get('status') == 'PENDING' and pending.get('job_receipt') == descriptor(receipt_path) and
                pending.get('binding') == persistent_decode.preview_binding(child, out, job_id, ordinal),
                'PERSISTENT_DATA_READY_IDENTITY', job_id)
        analysis_receipt = load(out / 'ANALYSIS_RECEIPT.json')
        require(analysis_receipt.get('decode_status') == 'PASS' and
                analysis_receipt.get('run_manifest_sha256') == sha(child / 'manifest.json') and
                checked(child, analysis_receipt['summary']) == out / 'summary.json',
                'FRESH_DECODE_EVIDENCE', job_id)
        indices.append(index)
        decoded.append((child, summary, out))
        jobs.append(dict(job_id=job_id, ordinal=ordinal, wire_index=index,
            manifest=descriptor(child / 'manifest.json'), summary=descriptor(out / 'summary.json'),
            receipt=descriptor(receipt_path), submitted=descriptor(submitted_path),
            done=descriptor(done_path), ack=descriptor(ack_path),
            data_ready=descriptor(ready_path), preview_pending=descriptor(pending_path)))
    require(sorted(indices) == list(range(count)), 'MISSING_OR_DUPLICATE_CHUNK', indices)
    return dict(contract='HELIX_PERSISTENT_MP4_SOURCE_HANDOFF_V1',
        source_manifest=descriptor(master / 'manifest.json'), worker_root=str(worker_root),
        run_context=run_context_descriptor, application_plan=descriptor(plan_path),
        shared_process={name: descriptor(worker_root / f'{name}.json') for name in
            ('BATCH_CONTEXT', 'BATCH_RESULT', 'WORKER_CONFIG', 'WORKER_EXIT', 'PROCESS_EXIT', 'DATA_READY')},
        sources=descriptor(sources_path), workload=descriptor(workload_path), jobs=jobs,
        new_rf_tx=0, matlab_decode=0, assembly='NOT_RUN',
        preview_required_for_data_acceptance=False), decoded


def publish_persistent_source_run(master, worker_root, output):
    """Publish an aggregate archive from this process's saved, verified TBs only."""
    master, worker_root, output = (Path(p).resolve() for p in (master, worker_root, output))
    require(not output.exists(), 'REFUSE_OVERWRITE', output)
    for source in (master, worker_root):
        require(not output.is_relative_to(source) and not source.is_relative_to(output) and
                not any(p.is_symlink() for p in source.rglob('*')),
                'SOURCE_PATH_OVERLAP', source)
    handoff, decoded = _persistent_evidence(master, worker_root)
    require(not (master / 'analysis').exists() and not (master / 'PERSISTENT_HANDOFF.json').exists(),
            'PERSISTENT_MASTER_ALREADY_DECODED', master)
    shutil.copytree(master, output, ignore=lambda directory, names:
        ['application'] if Path(directory) == master and 'application' in names else [])
    target = output / 'analysis/split7_2x'
    (target / 'decoded_tbs').mkdir(parents=True)
    (target / 'channel').mkdir()
    packets = []
    for _, child_summary, out in decoded:
        packet = copy.deepcopy(child_summary['packets'][0])
        for key, directory in (('decoded_tb', 'decoded_tbs'), ('channel_identity', 'channel')):
            source = checked(out, packet[key])
            dest = target / directory / source.name
            require(not dest.exists(), 'DUPLICATE_DECODE_PRODUCT', dest)
            shutil.copyfile(source, dest)
            packet[key] = descriptor(dest, target)
        packet['channel_product'] = packet['channel_identity']['path']
        packets.append(packet)
    put(output / 'PERSISTENT_HANDOFF.json', handoff)
    seal(output / 'PERSISTENT_HANDOFF.json')
    summary = copy.deepcopy(decoded[0][1])
    summary.update(run_manifest_sha256=sha(output / 'manifest.json'), packets=packets,
        source_analyses=[descriptor(out / 'summary.json') for _, _, out in decoded],
        persistent_handoff=descriptor(output / 'PERSISTENT_HANDOFF.json', output), preview=None,
        aggregation='Same-context persistent jobs; assembler uses original wire indices')
    put(target / 'summary.json', summary)
    seal(target / 'summary.json')
    put(target / 'ANALYSIS_RECEIPT.json', dict(contract='HELIX_ANALYSIS_RECEIPT_V1',
        summary=descriptor(target / 'summary.json', output),
        run_manifest_sha256=sha(output / 'manifest.json'), decode_status='PASS'))
    _offline_chunks(output, Path(handoff['application_plan']['path']))
    return output


def _fresh_decode_evidence(source_run, manifest, summary, revision):
    """Accept one fresh decoder or explicitly bound fresh per-chunk decoders."""
    from .common import REPO

    if 'persistent_handoff' in summary:
        handoff_path = checked(source_run, summary['persistent_handoff'])
        require(handoff_path == source_run / 'PERSISTENT_HANDOFF.json',
                'PERSISTENT_HANDOFF_PATH', handoff_path)
        handoff = sealed(handoff_path)
        master = Path(handoff['source_manifest']['path']).parent
        require(sha(source_run / 'manifest.json') == handoff['source_manifest']['sha256'],
                'PERSISTENT_MASTER_IDENTITY', source_run)
        expected, decoded = _persistent_evidence(master, Path(handoff['worker_root']))
        require(handoff == expected and summary.get('source_analyses') ==
                [descriptor(out / 'summary.json') for _, _, out in decoded],
                'PERSISTENT_HANDOFF_IDENTITY', source_run)
        aggregate = {packet['packet_index']: packet for packet in summary['packets']}
        require(len(aggregate) == len(decoded), 'MISSING_OR_DUPLICATE_CHUNK', source_run)
        for _, child_summary, _ in decoded:
            original = child_summary['packets'][0]
            item = copy.deepcopy(aggregate.get(original['packet_index']))
            require(item is not None, 'MISSING_OR_DUPLICATE_CHUNK', original['packet_index'])
            for key in ('decoded_tb', 'channel_identity'):
                require(all(item[key][k] == original[key][k] for k in ('sha256', 'size_bytes')),
                        'AGGREGATED_DECODE_IDENTITY', key)
                item[key] = original[key]
            item['channel_product'] = original['channel_product']
            require(item == original, 'AGGREGATED_DECODE_IDENTITY', original['packet_index'])
        return [dict(persistent_handoff=descriptor(handoff_path),
                     shared_process=handoff['shared_process'], jobs=handoff['jobs'])]

    def completed(run, m, s, out):
        receipt = load(out / 'ANALYSIS_RECEIPT.json')
        exit_path = out / 'logs/decode_exit.json'
        require(receipt.get('decode_status') == 'PASS' and
                receipt.get('run_manifest_sha256') == sha(run / 'manifest.json') and
                checked(run, receipt['summary']) == out / 'summary.json' and
                s.get('backend') == descriptor(REPO / 'matlab/helix_host_backend.m') and
                s.get('reference_used_for_decoding') is False and
                load(exit_path).get('exit_code') == 0 and
                m['plan']['sha256'] == manifest['plan']['sha256'] and
                m['provenance_kind'] == s['provenance_kind'] == manifest['provenance_kind'] and
                m.get('hardware_accessed') is False and m.get('actual_tx_reservations') == 0,
                'FRESH_DECODE_EVIDENCE', 'completed decoder receipt/backend/provenance required')
        return dict(summary=descriptor(out / 'summary.json'),
                    analysis_receipt=descriptor(out / 'ANALYSIS_RECEIPT.json'),
                    decode_exit=descriptor(exit_path))

    sources = summary.get('source_analyses')
    if sources is None:
        return [completed(source_run, manifest, summary, revision)]
    require(isinstance(sources, list) and len(sources) == len(summary['packets']),
            'FRESH_DECODE_EVIDENCE', 'one explicit fresh source analysis per chunk required')
    aggregate = {packet['packet_index']: packet for packet in summary['packets']}
    seen = []
    evidence = []
    for source in sources:
        path = Path(source['path'])
        require(path.is_absolute() and path.resolve().is_relative_to(source_run / 'chunks') and
                path.name == 'summary.json' and path.parent.name == 'split7_2x' and
                descriptor(path) == source, 'SOURCE_ANALYSIS_IDENTITY', path)
        child = path.parents[2]
        m, s, out = analysis.validated_analysis(child, path.parent)
        require(len(s['packets']) == 1, 'FRESH_DECODE_EVIDENCE', 'child must decode one chunk')
        packet = s['packets'][0]
        index = packet['packet_index']
        expected = aggregate.get(index)
        keys = ('packet_index', 'attempt_id', 'raw_sha256', 'status', 'crc_pass',
                'nr_tb_crc_pass', 'nr_tb_crc_remainder', 'code_block_crc_errors')
        require(expected is not None and all(packet.get(k) == expected.get(k) for k in keys) and
                packet['decoded_tb']['sha256'] == expected['decoded_tb']['sha256'] and
                packet['decoded_tb']['size_bytes'] == expected['decoded_tb']['size_bytes'],
                'AGGREGATED_DECODE_IDENTITY', index)
        seen.append(index)
        evidence.append(completed(child, m, s, out))
    require(sorted(seen) == sorted(aggregate) and len(set(seen)) == len(seen),
            'FRESH_DECODE_EVIDENCE', 'child decoder set differs from aggregate')
    return evidence


def _offline_chunks(source_run, source_plan):
    """Bind one complete fresh synthetic decode to its sealed application plan."""
    from .common import REPO
    from .profiles import validate_plan

    plan = validate_plan(source_plan)
    manifest, summary, revision = analysis.validated_analysis(source_run, source_run / 'analysis/split7_2x')
    q = plan['resolved']['phy']
    app = plan.get('application') or {}
    framing = application.framing_for(plan['resolved'], app)
    tb_bytes, cap = framing['tb_bytes'], framing['capacity']
    expected_phy = dict(modulation='QPSK', n_re=145, tx_split='SPLIT7_2x',
        rx_split='SPLIT7_2x', bandwidth_mode='BW_MODE_LOW', subcarrier_spacing_khz=30,
        code_rate_x1024=490, tbs_bytes=2688, tbs_bits=21504, code_blocks=3,
        expected_rx_bytes=97440, canonical_generation_gate='PASS')
    if plan['requested'].get('profile') != 'exact4900_bwlow':
        from .qam16_profile import PROFILE_ID, validate_resolved
        require(plan['requested']['profile'] == PROFILE_ID,
                'MULTICHUNK_PHY_CONTRACT', 'explicit supported application profile required')
        validate_resolved(plan['resolved'], root=source_plan.parent)
        expected_phy = q
    else:
        require(plan['resolved'].get('baseline') is True and
                plan['resolved']['rf'].get('center_frequency_mhz') == 4900 and
                all(q.get(k) == v for k, v in expected_phy.items()),
                'MULTICHUNK_PHY_CONTRACT', 'canonical exact4900 QPSK RX7.2x / 2688-byte TB required')
    require(manifest['plan']['sha256'] == sha(source_plan) and
            load(checked(source_run, manifest['plan'])) == plan and
            manifest['resolved'] == plan['resolved'] and
            manifest['requested'] == plan['requested'] and manifest['phy'] == q and
            manifest['rf'] == plan['resolved']['rf'],
            'SOURCE_PLAN_IDENTITY', 'archive and explicit source plan differ')
    provenance = 'SYNTHETIC_DIGITAL_PATH_STIMULUS'
    require(manifest.get('provenance_kind') == summary.get('provenance_kind') == provenance and
            manifest.get('dry_run') is True and manifest.get('hardware_accessed') is False and
            manifest.get('actual_tx_reservations') == 0 and
            manifest.get('execution', {}).get('mode') == 'synthetic' and
            summary.get('reference_used_for_decoding') is False and
            plan.get('execution_authorized') is False,
            'OFFLINE_PROVENANCE', 'only saved fresh synthetic offline decode is eligible')
    count = app.get('total_chunks')
    size = app.get('size_bytes')
    require(app.get('contract') == 'HLXAPPV1_SHARED_RECEIPT_V3' and app.get('kind') == 'mp4' and
            type(count) is int and 1 <= count <= 4096 and type(size) is int and size > 0 and
            count == (size + cap - 1) // cap and app.get('transport_block_bytes') == tb_bytes and
            app.get('payload_capacity') == cap and manifest.get('application') == app,
            'APPLICATION_CONTRACT', 'complete canonical MP4 application plan required')
    lengths = [min(cap, size - i * cap) for i in range(count)]
    require(app.get('payload_lengths') == lengths and len(app.get('tbs', [])) == count and
            len(app.get('waveforms', [])) == count and
            plan['schedule']['measured'] == count and manifest['capture']['requested_packets'] == count and
            manifest['capture']['received_packets'] == count,
            'APPLICATION_COUNT', 'plan, capture and wire payload lengths differ')
    original = checked(source_plan.parent, app['original'], size)
    require(sha(original) == app['sha256'] and
            app['framing_source'] == descriptor(REPO / 'scripts/helix_p0_protocol.py'),
            'APPLICATION_IDENTITY', 'original digest or frozen protocol source differs')
    for name in ('public_phy.mat', 'ptrs.mat', 'phy_contract.json'):
        require(manifest['public'][name]['sha256'] == plan['resolved']['artifacts'][name]['sha256'],
                'PUBLIC_PHY_IDENTITY', name)
    for rows, key in ((manifest['inputs'], 'index'), (summary['packets'], 'packet_index')):
        indices = [row[key] for row in rows]
        require(len(indices) == count and all(type(i) is int for i in indices) and
                sorted(indices) == list(range(count)),
                'MISSING_OR_DUPLICATE_CHUNK', 'indices must be exactly range(N)')
    aggregate_receipt = load(revision / 'ANALYSIS_RECEIPT.json')
    require(aggregate_receipt.get('decode_status') == 'PASS' and
            aggregate_receipt.get('run_manifest_sha256') == sha(source_run / 'manifest.json') and
            checked(source_run, aggregate_receipt['summary']) == revision / 'summary.json' and
            summary.get('backend') == descriptor(REPO / 'matlab/helix_host_backend.m') and
            all(summary['configuration'].get(k) == v for k, v in expected_phy.items()),
            'DECODE_SUMMARY_IDENTITY', 'summary/receipt/backend/PHY binding differs')
    decoder_evidence = _fresh_decode_evidence(source_run, manifest, summary, revision)
    source_by_index = {item['index']: item for item in manifest['inputs']}
    evidence = []
    for packet in sorted(summary['packets'], key=lambda item: item['packet_index']):
        index = packet['packet_index']
        source = source_by_index[index]
        prepared_tb = checked(source_plan.parent, app['tbs'][index], tb_bytes)
        wave = checked(source_plan.parent, app['waveforms'][index], q['grid_bytes'])
        tb = checked(revision, packet['decoded_tb'], tb_bytes)
        block = application.p0.validate_transport_block(tb.read_bytes(), tb_size=tb_bytes)
        require(source.get('expected_chunk_index') == index and
                source.get('source_waveform_sha256') == sha(wave) and
                packet.get('status') == 'decoded' and
                block.classification == 'data' and block.header.chunk_index == index and
                block.header.total_chunks == count and block.header.original_file_size == size and
                block.header.file_id.hex() == app['file_id'] and
                block.header.payload_length == lengths[index] and len(block.payload) == lengths[index] and
                sha(tb) == sha(prepared_tb), 'CHUNK_IDENTITY', index)
        evidence.append(dict(index=index, byte_offset=index * cap, valid_length=lengths[index],
            attempt_id=packet['attempt_id'], raw_sha256=packet['raw_sha256'],
            decoded_tb=descriptor(tb), prepared_tb_sha256=app['tbs'][index]['sha256'],
            code_block_crc_errors=packet['code_block_crc_errors'],
            nr_tb_crc_pass=packet['nr_tb_crc_pass'], nr_tb_crc_remainder=packet['nr_tb_crc_remainder']))
    return plan, manifest, summary, revision, evidence, decoder_evidence


def execute_run(source_run, source_plan, output, receipt_dir):
    """Offline N-chunk AV branch; the sealed two-chunk execute() stays unchanged."""
    from . import native_media

    source_run, source_plan, output, receipt_dir = (
        Path(path).resolve() for path in (source_run, source_plan, output, receipt_dir))
    _separate_paths(source_run, source_plan, output, receipt_dir)
    receipt_dir.mkdir(parents=True)
    timings = {}
    result = dict(contract='HELIX_MP4_MULTICHUNK_AV_POSTPROCESS_HOST_V1',
        source_run=str(source_run), source_plan=str(source_plan), output_root=str(output),
        operation='HOST_ONLY_SAVED_SYNTHETIC_FRESH_DECODE', live=False,
        actual_tx_reservations=0, actual_rf_tx=0, new_board_commands=0, matlab_decode=0,
        manual_playback='NOT_RUN', speaker_output='NOT_RUN', av_sync='NOT_QUALIFIED',
        no_rf_retry=True, timings=timings)
    expected_sha = None
    try:
        with _stage(timings, 'source_validation'):
            plan, manifest, summary, revision, evidence, decoder_evidence = _offline_chunks(source_run, source_plan)
            expected_sha = plan['application']['sha256']
            result.update(source_manifest=descriptor(source_run / 'manifest.json'),
                          plan_identity=descriptor(source_plan),
                          source_analysis=descriptor(revision / 'summary.json'), source_chunks=evidence,
                          source_decoder_evidence=decoder_evidence,
                          provenance_kind=manifest['provenance_kind'], unique_chunks=len(evidence))
        put(receipt_dir / 'SOURCE_VALIDATION.json', dict(result, status='SOURCE_VALIDATION_PASS'))
        with _stage(timings, 'archive_copy'):
            # Reuse the validated archive contract in a new root. Existing published
            # application output is deliberately excluded; assembly consumes only
            # decoded_tbs selected by the verified analysis summary.
            shutil.copytree(source_run, output, ignore=lambda directory, names:
                ['application'] if Path(directory) == source_run and 'application' in names else [])
            copied_revision = output / revision.relative_to(source_run)
            analysis.validated_analysis(output, copied_revision)
        with _stage(timings, 'assembly_sha_and_native_av'):
            with patch.object(application, 'media_validate', native_media.validate):
                application.assemble(output, copied_revision)
        with _stage(timings, 'published_file_verification'):
            receipt_path, file_receipt, recovered = application.verify(output)
            media = file_receipt['media_validation']
            require(recovered.stat().st_size == plan['application']['size_bytes'] and
                    sha(recovered) == expected_sha and file_receipt['unique_chunks'] == len(evidence) and
                    file_receipt['exact_duplicate_count'] == 0 and media['status'] == 'PASS' and
                    media.get('audio_decode') == media.get('video_decode') == 'PASS' and
                    media['native']['decode']['reached_eos'] is True,
                    'POSTPROCESS_VALIDATION', 'published file or native AV result differs')
            result.update(status='MP4_MULTICHUNK_AV_POSTPROCESS_HOST_PASS',
                          recovered=descriptor(recovered), file_receipt=descriptor(receipt_path),
                          media_receipt=descriptor(receipt_path.parent / 'output_media.json'),
                          media_validation='PASS', audio_decode='PASS', video_decode='PASS')
    except BaseException as exc:
        partials = list(output.glob('application/assembly_*.partial/recovered.mp4')) if output.exists() else []
        if expected_sha and len(partials) == 1 and sha(partials[0]) == expected_sha:
            result['unpublished_partial'] = descriptor(partials[0])
        result.update(status='MP4_MULTICHUNK_AV_POSTPROCESS_HOST_FAILED',
                      error=str(exc), error_type=type(exc).__name__,
                      error_traceback=str(receipt_dir / 'ERROR_TRACEBACK.txt'))
        (receipt_dir / 'ERROR_TRACEBACK.txt').write_text(traceback.format_exc())
        raise
    finally:
        result['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        put(receipt_dir / 'POSTPROCESS_RESULT.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--source-batch', type=Path)
    source.add_argument('--source-run', type=Path)
    parser.add_argument('--source-plan', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--receipt-dir', type=Path, required=True)
    args = parser.parse_args()
    if args.source_run:
        if args.source_plan is None:
            parser.error('--source-run requires --source-plan')
        result = execute_run(args.source_run, args.source_plan, args.output, args.receipt_dir)
        print(result['status'], args.output)
    else:
        if args.source_plan is not None:
            parser.error('--source-plan is only valid with --source-run')
        execute(args.source_batch, args.output, args.receipt_dir)
        print('HOST_POSTPROCESS_OFFLINE_PASS', args.output)


if __name__ == '__main__':
    main()
