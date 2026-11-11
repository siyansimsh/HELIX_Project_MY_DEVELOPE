"""Post-cleanup Host record completeness; never changes acquisition/CRC receipts."""
import csv
import json
from pathlib import Path

from helix_host.common import descriptor, load, put, require

CONTRACT = 'HELIX_LOW_TIME_OBSERVATION_RESULT_V1'


def evaluate(capture, chunk, *, strict=True):
    capture = Path(capture)
    result_path = capture/'LOW_TIME_OBSERVATION_RESULT.json'
    errors, transactions = [], []
    trace, meta_path = capture/'LOW_TIME_OBSERVER.csv', capture/'LOW_TIME_OBSERVER.csv.meta.json'
    manifest_path = capture/'engine/engine_manifest.json'
    plan = load(chunk['plan']['path'])
    inputs = dict(trace=descriptor(trace) if trace.is_file() else None,
                  metadata=descriptor(meta_path) if meta_path.is_file() else None,
                  engine_manifest=descriptor(manifest_path) if manifest_path.is_file() else None)
    if result_path.is_file():
        result = load(result_path)
        require(result.get('contract') == CONTRACT and result.get('run_id') == chunk['attempt_id'] and
                result.get('wire_index') == chunk['wire_index'] and result.get('inputs') == inputs,
                'TIME_OBSERVATION_RECEIPT_IDENTITY', result_path)
    else:
        try:
            require(descriptor(chunk['plan']['path']) == chunk['plan'], 'TIME_PLAN_IDENTITY', capture)
            binding = load(capture/'RUN_BINDING.json')
            require(binding['run_id'] == chunk['attempt_id'] and binding['plan_sha256'] == chunk['plan']['sha256'] and
                    Path(binding['output_root']).resolve() == capture.resolve() and binding['offline'] is False,
                    'TIME_RUN_BINDING_IDENTITY', capture)
            require(trace.is_file() and meta_path.is_file(), 'TIME_RECORD_FILES_MISSING', capture)
            meta = load(meta_path)
            manifest = load(manifest_path)['low_time_observer']
            require(manifest['status'] == 'COLLECTED_HOST_ONLY' and
                    manifest['observation_error'] in (False, 'false') and
                    int(manifest['overflow_count']) == 0 and manifest['run_id'] == chunk['attempt_id'] and
                    Path(manifest['output_root']).resolve() == capture.resolve(),
                    'TIME_DUMP_STATUS_OR_MANIFEST_IDENTITY', capture)
            for field, key in [('trace', 'trace'), ('clock_metadata', 'metadata')]:
                saved, actual = manifest[field], inputs[key]
                require(Path(saved['path']).resolve() == Path(actual['path']).resolve() and
                        saved['sha256'] == actual['sha256'] and int(saved['size_bytes']) == actual['size_bytes'],
                        'TIME_MANIFEST_FILE_IDENTITY', field)
            with trace.open(newline='') as stream:
                records = list(csv.DictReader(stream))
            require(int(manifest['record_count']) == meta['records'] == len(records) and 0 < len(records) <= meta['capacity'] and
                    meta['overflow'] == 0 and meta['single_thread_only'] is True,
                    'TIME_RECORD_OVERFLOW_OR_COUNT', capture)
            require(meta['priming_sha256'] == plan['priming_waveform']['sha256'] and
                    meta['measured_sha256'] == plan['measured_waveform']['sha256'],
                    'TIME_WAVEFORM_IDENTITY', capture)
            require(len(meta['anchors']) == 2 and all(0 < a[0] <= a[2] and a[1] > 0 for a in meta['anchors']),
                    'TIME_CLOCK_ANCHORS_INVALID', capture)
            require([int(r['ordinal']) for r in records] == list(range(len(records))) and
                    all(0 < int(r['enter_mono_ns']) <= int(r['return_mono_ns']) for r in records),
                    'TIME_RECORD_CLOCK_OR_ORDINAL_INVALID', capture)
            for phase, role in [(-1, 'PRIMING'), (0, 'MEASURED')]:
                tx = [r for r in records if int(r['kind']) == 1 and int(r['destination_port']) == 10001 and int(r['phase']) == phase]
                require(len(tx) == 12 and len({r['send_call_id'] for r in tx}) == 1,
                        'TIME_TX_RECORD_COUNT', role)
                expected = [(i*8192, 8192 if i < 11 else 7328) for i in range(12)]
                require([(int(r['buffer_offset']), int(r['requested'])) for r in tx] == expected and
                        all(int(r['returned']) == int(r['requested']) for r in tx),
                        'TIME_TX_RECORD_COVERAGE', role)
                transactions.append(dict(role=role, phase=phase, send_call_id=int(tx[0]['send_call_id']),
                    records=12, payload_bytes=97440, first_record=int(tx[0]['ordinal']), last_record=int(tx[-1]['ordinal']),
                    buffer_base=tx[0]['send_buffer_base'], waveform=plan['priming_waveform' if phase == -1 else 'measured_waveform']))
            initialization = sum(int(r['phase']) == -2 and int(r['last_phase']) == -2 for r in records)
        except Exception as error:
            errors.append(str(error))
            initialization = None
        result = dict(contract=CONTRACT, status='COMPLETE' if not errors else 'OBSERVATION_INCOMPLETE',
            complete=not errors, run_id=chunk['attempt_id'], wire_index=chunk['wire_index'],
            plan=chunk['plan'], inputs=inputs, transactions=transactions,
            initialization_records_excluded_from_TX=initialization, errors=errors,
            acquisition_crc_target_receipts_modified=False,
            stop_rule='Preserve original acquisition/CRC/target result; after its original gate, stop before next acquisition on incomplete observation; no retry/rearm',
            time_scope='Host MONOTONIC method boundaries; realtime anchors only; no PL/DAC timing')
        if capture.is_dir():
            put(result_path, result)
    if strict:
        require(result['complete'], 'TIME_OBSERVATION_INCOMPLETE_STOP_NO_RETRY', result.get('errors'))
    return result
