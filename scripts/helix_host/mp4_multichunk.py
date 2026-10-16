"""Plan-bound finite MP4 scheduling over the existing Host generator/decoder.

This successor has schedule and synthetic-only CLI modes. It never imports a
radio backend, creates a live authorization, or changes the sealed two-chunk
Bridge. Per-chunk 1+1 hardware requirements remain explicit pending live binding.
"""
from __future__ import annotations

import argparse
import copy
from pathlib import Path
import shutil
import time

from . import analysis, application, archive
from .common import checked, descriptor, load, new_root, put, require, seal, sealed, sha
from .profiles import validate_plan


def application_contract(plan_path):
    plan_path = Path(plan_path).resolve()
    p = validate_plan(plan_path)
    app, q = p.get('application'), p['resolved']['phy']
    require(app and app['contract'] == 'HLXAPPV1_SHARED_RECEIPT_V3' and
            app['kind'] == 'mp4', 'APPLICATION_CONTRACT', 'prepared MP4 plan required')
    require(p['resolved']['baseline'] and q['modulation'] == 'QPSK' and
            q['tbs_bytes'] == application.p0.TB_SIZE and
            q['tx_split'] == q['rx_split'] == 'SPLIT7_2x',
            'PHY_CONTRACT', 'fixed QPSK TX7.2x/RX7.2x baseline only')
    cap = application.p0.PAYLOAD_CAPACITY
    n = app['total_chunks']
    require(type(n) is int and 1 <= n <= 4096 and app['size_bytes'] > 0 and
            n == (app['size_bytes'] + cap - 1) // cap and
            app['payload_capacity'] == cap and app['transport_block_bytes'] == q['tbs_bytes'],
            'APPLICATION_SIZE', 'file/TBS/capacity/chunk count mismatch')
    require(p['schedule']['measured'] == n and p['schedule']['priming'] == n and
            p['schedule']['planned_tx_reservations'] == 2 * n and
            len(app['tbs']) == len(app['waveforms']) == len(app['payload_lengths']) == n,
            'APPLICATION_COUNT', 'plan must contain all distinct chunks')
    original = checked(plan_path.parent, app['original'], app['size_bytes'])
    require(sha(original) == app['sha256'], 'FILE_IDENTITY', original)
    original_bytes = original.read_bytes()
    rows = []
    for i in range(n):
        tb = checked(plan_path.parent, app['tbs'][i], q['tbs_bytes'])
        waveform = checked(plan_path.parent, app['waveforms'][i], q['grid_bytes'])
        block = application.p0.validate_transport_block(tb.read_bytes())
        offset = i * cap
        length = min(cap, app['size_bytes'] - offset)
        require(block.classification == 'data' and block.header.chunk_index == i and
                block.header.total_chunks == n and block.header.original_file_size == app['size_bytes'] and
                block.header.file_id.hex() == app['file_id'] and
                block.header.payload_length == app['payload_lengths'][i] == length and
                block.payload == original_bytes[offset:offset + length],
                'CHUNK_IDENTITY', f'index/offset/valid length/source mismatch at {i}')
        rows.append(dict(wire_index=i, offset_bytes=offset, valid_length_bytes=length,
                         padding_bytes=cap-length, header_bytes=application.p0.HEADER_SIZE,
                         tb=descriptor(tb), waveform=descriptor(waveform),
                         expected_decoded_tb_sha256=sha(tb)))
    return p, rows


def schedule(plan_path, output, order=None, max_chunks=256):
    plan_path = Path(plan_path).resolve()
    output = Path(output).resolve()
    require(not output.is_relative_to(plan_path.parent) and
            not plan_path.parent.is_relative_to(output),
            'OUTPUT_SCOPE', 'schedule output must be outside the sealed application plan')
    p, rows = application_contract(plan_path)
    n = len(rows)
    require(type(max_chunks) is int and n <= max_chunks <= 4096,
            'BATCH_LIMIT', 'finite reviewed chunk limit required')
    order = list(range(n)) if order is None else list(order)
    require(len(order) == n and all(type(i) is int for i in order) and
            sorted(order) == list(range(n)), 'SCHEDULE_ORDER', 'each wire index exactly once')
    root = new_root(output, 'mp4_schedule')
    recipe = p['resolved']['recipe']
    require(recipe['priming_rx_enabled'] is False and recipe['runtime_ssb_sync'] == 10392,
            'RECIPE', 'original RX-disabled priming recipe required')
    priming = checked(plan_path.parent, p['resolved']['artifacts']['canonical_waveform.bin'])
    chunks = []
    for position, i in enumerate(order):
        row = dict(rows[i], schedule_position=position, attempt_id=f'CHUNK_{i}_ATTEMPT_0',
                   application_plan=descriptor(plan_path), file_sha256=p['application']['sha256'],
                   file_id=p['application']['file_id'], total_chunks=n,
                   priming_waveform=descriptor(priming), recipe=recipe,
                   required_acquisition=dict(priming=1, measured=1, tx_reservations=2,
                        triggerTX=2, triggerRX=1, retry=False,
                        completion_barrier='existing fragmentation 0->1',
                        cleanup='existing 1+1 cleanup on success and failure'),
                   authority='NONE_HOST_ONLY', live_execution_authorized=False)
        target = root / f'CHUNK_{i}_CONTEXT.json'
        put(target, row)
        chunks.append(descriptor(target, root))
    document = dict(contract='HELIX_MP4_MULTICHUNK_SCHEDULE_V1',
        application_plan=descriptor(plan_path), scheduler=descriptor(__file__),
        chunks=chunks, order=order, total_chunks=n,
        planned_budget=dict(processes=n, tx_reservations=2*n, triggerTX=2*n, triggerRX=n, retries=0),
        execution_authorized=False, actual_tx_reservations=0, hardware_accessed=False,
        stop_gate='do not dispatch next chunk unless transport/decode/CRC/identity all pass',
        mode='HOST_SYNTHETIC_ONLY_LIVE_BINDING_PENDING')
    put(root / 'SCHEDULE.json', document)
    seal(root / 'SCHEDULE.json')
    return root / 'SCHEDULE.json'


def validated_schedule(path):
    path = Path(path).resolve()
    s = sealed(path)
    require(s['contract'] == 'HELIX_MP4_MULTICHUNK_SCHEDULE_V1' and
            s['scheduler'] == descriptor(__file__) and s['execution_authorized'] is False,
            'SCHEDULE_IDENTITY', 'scheduler or scope changed')
    pdesc = s['application_plan']
    plan_path = Path(pdesc['path'])
    require(descriptor(plan_path) == pdesc, 'PLAN_IDENTITY', plan_path)
    p, rows = application_contract(plan_path)
    n = len(rows)
    require(s['total_chunks'] == n and len(s['chunks']) == n and
            sorted(s['order']) == list(range(n)) and
            s['planned_budget'] == dict(processes=n, tx_reservations=2*n,
                                      triggerTX=2*n, triggerRX=n, retries=0),
            'SCHEDULE_COUNT', 'finite N-chunk budget mismatch')
    contexts = []
    for position, desc in enumerate(s['chunks']):
        c = load(checked(path.parent, desc))
        i = s['order'][position]
        require(all(c[key] == value for key, value in rows[i].items()) and
                c['schedule_position'] == position and c['application_plan'] == pdesc and
                c['total_chunks'] == n and c['file_id'] == p['application']['file_id'] and
                c['file_sha256'] == p['application']['sha256'] and
                c['recipe'] == p['resolved']['recipe'] and
                c['required_acquisition'] == dict(priming=1, measured=1, tx_reservations=2,
                    triggerTX=2, triggerRX=1, retry=False,
                    completion_barrier='existing fragmentation 0->1',
                    cleanup='existing 1+1 cleanup on success and failure') and
                c['priming_waveform'] == descriptor(checked(plan_path.parent,
                    p['resolved']['artifacts']['canonical_waveform.bin'])) and
                c['live_execution_authorized'] is False,
                'CONTEXT_IDENTITY', f'chunk {i}')
        contexts.append(c)
    return s, p, contexts


def dispatch(contexts, action):
    """Single attempt per planned wire index; an exception stops before the next."""
    completed = []
    for context in contexts:
        receipt = action(context)
        require(receipt['status'] == 'DECODED_CHUNK_PASS' and
                receipt['wire_index'] == context['wire_index'] and
                receipt['decoded_tb']['sha256'] == context['expected_decoded_tb_sha256'] and
                receipt['cb_crc_errors'] == [0, 0, 0] and receipt['tb_crc_pass'] is True,
                'CHUNK_STOP_GATE', context['wire_index'])
        completed.append(receipt)
    return completed


def _single_chunk_view(master, child, index):
    m = archive.validate_run(master)
    source = next(x for x in m['inputs'] if x['index'] == index)
    child.mkdir(parents=True)
    for directory in ('public', 'provenance'):
        shutil.copytree(master / directory, child / directory)
    (child / 'raw').mkdir()
    shutil.copyfile(checked(master, source['raw']), child / source['raw']['path'])
    m['inputs'] = [source]
    m['transport_results'] = [x for x in m['transport_results'] if x['index'] == index]
    m['post_decode_references'] = []
    m['capture'].update(requested_packets=1, received_packets=1)
    m['execution'].update(chunk_view=dict(wire_index=index, parent_manifest=descriptor(master / 'manifest.json')),
                          planned=dict(priming=1, measured=1, planned_tx_reservations=2,
                                       actual_tx_reservations=0))
    put(child / 'manifest.json', m)
    seal(child / 'manifest.json')
    return source


def run_synthetic(schedule_path, output):
    schedule_path = Path(schedule_path).resolve()
    s, p, contexts = validated_schedule(schedule_path)
    root = Path(output).resolve()
    require(not root.is_relative_to(schedule_path.parent) and
            not root.is_relative_to(Path(s['application_plan']['path']).parent),
            'OUTPUT_SCOPE', 'use independent run output')
    root = archive.run(s['application_plan']['path'], root, mode='synthetic', reference=False)
    started = time.monotonic_ns()
    put(root / 'SCHEDULE_BINDING.json', dict(schedule=descriptor(schedule_path),
         order=s['order'], actual_tx_reservations=0, hardware_accessed=False,
         acquisition='SYNTHETIC_GRID_FILE_NOT_RF', barrier_observed=False,
         cleanup='NOT_APPLICABLE_NO_HARDWARE', priming='NOT_EXECUTED'))
    decoded = []
    error = None

    def action(context):
        i = context['wire_index']
        child = root / 'chunks' / f'chunk_{i}'
        begin = time.monotonic_ns()
        source = _single_chunk_view(root, child, i)
        put(child / 'RUN_CONTEXT.json', context)
        revision = analysis.decode(child)
        m, summary, out = analysis.validated_analysis(child, revision)
        packet = summary['packets'][0]
        tb = checked(out, packet['decoded_tb'], p['resolved']['phy']['tbs_bytes'])
        block = application.p0.validate_transport_block(tb.read_bytes())
        require(block.header.chunk_index == i and block.header.total_chunks == len(contexts) and
                block.header.file_id.hex() == context['file_id'] and
                block.header.original_file_size == p['application']['size_bytes'] and
                block.header.payload_length == context['valid_length_bytes'] and
                sha(tb) == context['expected_decoded_tb_sha256'], 'CHUNK_IDENTITY', i)
        receipt = dict(status='DECODED_CHUNK_PASS', wire_index=i, chunk_index=i,
            offset_bytes=context['offset_bytes'], valid_length_bytes=context['valid_length_bytes'],
            run_id=source['attempt_id'], raw=descriptor(checked(child, source['raw'])),
            context=descriptor(child / 'RUN_CONTEXT.json'), analysis=descriptor(out / 'summary.json'),
            decoded_tb=descriptor(tb), cb_crc_errors=packet['code_block_crc_errors'],
            tb_crc_pass=packet['nr_tb_crc_pass'],
            reference_used_for_decoding=False, comparison='post-decode expected TB SHA only',
            start_monotonic_ns=begin, end_monotonic_ns=time.monotonic_ns(),
            scope='FRESH_SYNTHETIC_HOST_DECODE', actual_tx_reservations=0)
        put(child / 'CHUNK_RECEIPT.json', receipt)
        decoded.append((child, out, summary))
        return receipt

    try:
        receipts = dispatch(contexts, action)
        target = root / 'analysis/split7_2x'
        (target / 'decoded_tbs').mkdir(parents=True)
        (target / 'channel').mkdir()
        packets = []
        for child, out, summary in decoded:
            item = copy.deepcopy(summary['packets'][0])
            tb = checked(out, item['decoded_tb'])
            dest = target / 'decoded_tbs' / tb.name
            shutil.copyfile(tb, dest)
            item['decoded_tb'] = descriptor(dest, target)
            channel = checked(out, item['channel_identity'])
            dest = target / 'channel' / channel.name
            shutil.copyfile(channel, dest)
            item['channel_product'] = str(dest.relative_to(target))
            item['channel_identity'] = descriptor(dest, target)
            packets.append(item)
        summary = copy.deepcopy(decoded[0][2])
        summary.update(run_manifest_sha256=sha(root / 'manifest.json'), packets=packets,
            source_analyses=[descriptor(out / 'summary.json') for _, out, _ in decoded],
            aggregation='N fresh child decodes; processing order retained; assembler sorts wire indices',
            preview=None, reference_used_only_for_post_decode_ber=False)
        put(target / 'summary.json', summary)
        seal(target / 'summary.json')
        put(target / 'ANALYSIS_RECEIPT.json', dict(summary=descriptor(target / 'summary.json', root),
             run_manifest_sha256=sha(root / 'manifest.json'), decode_status='PASS'))
        analysis.validated_analysis(root, target)
        put(root / 'CHUNK_RECEIPTS.json', dict(chunks=receipts, order=s['order']))
    except BaseException as exc:
        error = str(exc)
        raise
    finally:
        put(root / 'BATCH_RESULT.json', dict(
            status='STOP_FAILED_NO_RETRY' if error else 'MULTICHUNK_HOST_DECODE_PASS_POSTPROCESS_PENDING',
            error=error, completed_chunks=len(decoded), order=s['order'],
            planned_budget=s['planned_budget'], actual_tx_reservations=0,
            hardware_accessed=False, retry_count=0, start_monotonic_ns=started,
            end_monotonic_ns=time.monotonic_ns(), live_status='LIVE_NOT_EXECUTED'))
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    p = sub.add_parser('schedule')
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--order', help='comma separated original wire indices, default ascending')
    p.add_argument('--max-chunks', type=int, default=256)
    p = sub.add_parser('synthetic')
    p.add_argument('--schedule', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'schedule':
        result = schedule(args.plan, args.output,
                          [int(x) for x in args.order.split(',')] if args.order else None,
                          args.max_chunks)
    else:
        result = run_synthetic(args.schedule, args.output)
    print(result)


if __name__ == '__main__':
    main()
