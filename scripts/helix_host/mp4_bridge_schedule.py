"""Prepare a generic finite MP4 child binding with a compile-time Host-only gate.

The successor reuses the sealed acquisition and cleanup bodies. Only plan/spec
identity binding is generalized. This module has no live mode or authorization
writer; its built executable rejects live modes before reading a session.
"""
from __future__ import annotations

import argparse
import copy
import difflib
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

from . import mp4_multichunk as scheduler
from .common import REPO, checked, descriptor, load, new_root, put, require, seal, sealed, sha


LEGACY = REPO / 'research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001'
CAMPAIGNS = LEGACY.parent
LEGACY_BUDGET = dict(processes=1, tx_reservations=2, triggerTX=2, triggerRX=1, retry=False)


def _outside(output, sources):
    for source in sources:
        require(not output.is_relative_to(source) and not source.is_relative_to(output),
                'OUTPUT_SCOPE', f'{output} overlaps sealed source {source}')


def _legacy_pins():
    pins = load(LEGACY / 'RUNTIME_PINS.json')
    for filename, expected in pins.items():
        require(sha(filename) == expected, 'LEGACY_PIN_CHANGED', filename)
    return dict(manifest=descriptor(LEGACY / 'RUNTIME_PINS.json'), checked=len(pins),
                matched=len(pins), actual_rf_tx=0, board_commands=0)


def _replace_once(source, before, after):
    require(source.count(before) == 1, 'SOURCE_SHAPE_CHANGED', before)
    return source.replace(before, after, 1)


def prepare(schedule_path, output):
    schedule_path = Path(schedule_path).resolve()
    output = Path(output).resolve()
    schedule, app_plan, contexts = scheduler.validated_schedule(schedule_path)
    plan_path = Path(schedule['application_plan']['path'])
    _outside(output, (plan_path.parent, schedule_path.parent, LEGACY))
    old_pins = _legacy_pins()
    root = new_root(output, 'mp4_child_binding')
    source = root / 'source'
    build = root / 'build'
    plans = root / 'plans'
    for folder in (source, build, plans, root / 'waveform_text'):
        folder.mkdir()
    template = load(LEGACY / 'CHUNK_0_PLAN.json')
    context_by_index = {c['wire_index']: c for c in contexts}
    children = []
    for i in range(schedule['total_chunks']):
        context = context_by_index[i]
        wave = Path(context['waveform']['path'])
        text_wave = root / 'waveform_text' / f'Waveform_{i}.txt'
        text_wave.write_text(''.join(f'{value[0]}\n' for value in struct.iter_unpack('<h', wave.read_bytes())))
        p = copy.deepcopy(template)
        context_desc = next(d for d in schedule['chunks']
                            if load(checked(schedule_path.parent, d))['wire_index'] == i)
        p.update(chunk_index=i, total_chunks=schedule['total_chunks'],
                 application_plan=schedule['application_plan'],
                 measured_waveform=context['waveform'], measured_text=descriptor(text_wave),
                 expected_tb=context['tb'], priming_waveform=context['priming_waveform'],
                 source_schedule=descriptor(schedule_path),
                 scheduler_context=descriptor(checked(schedule_path.parent, context_desc)),
                 offset_bytes=context['offset_bytes'], valid_length_bytes=context['valid_length_bytes'],
                 file_sha256=context['file_sha256'], file_id=context['file_id'],
                 output_root=str(root / 'inactive_live_results' / 'PENDING'),
                 adapter_task_id='HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001',
                 host_only=True, execution_authorized=False,
                 inherited_task_id_scope='legacy acquisition schema identifier, not inherited run or RF authority')
        p['parent_plan'] = str(schedule_path)
        p['parent_plan_sha256'] = sha(schedule_path)
        require(p['budget'] == LEGACY_BUDGET, 'CHILD_BUDGET', i)
        target = plans / f'CHUNK_{i}_PLAN.json'
        put(target, p)
        children.append(dict(wire_index=i, plan=descriptor(target),
                             context=p['scheduler_context'], expected_tb_sha256=context['expected_decoded_tb_sha256']))

    for name in ('sealed_runner_base.inc', 'barrier_repro_core.hpp'):
        shutil.copyfile(LEGACY / 'candidate' / name, source / name)
    before = (LEGACY / 'candidate/mp4_runner.cpp').read_text()
    code = _replace_once(before, 'const std::string mode=argv[1];',
        'const std::string mode=argv[1];\n'
        '        require(mode=="--offline-layout" || mode=="--mock",\n'
        '            "HOST_ONLY_SUCCESSOR: live execution is not enabled");')
    code = _replace_once(code,
        'const int chunk=p.get<int>("chunk_index"); require(chunk==0 || chunk==1,"chunk index out of range");',
        'const int chunk=p.get<int>("chunk_index");\n'
        '        const int count=spec.get<int>("total_chunks");\n'
        '        require(count>0 && count<=4096 && chunk>=0 && chunk<count &&\n'
        '            p.get<int>("total_chunks")==count && p.get<bool>("host_only"),\n'
        '            "generic chunk index/count outside pinned schedule");\n'
        '        campaign_a::check_hash(p.get<std::string>("source_schedule.path"),\n'
        '            spec.get<std::string>("source_schedule.sha256"));\n'
        '        campaign_a::check_hash(p.get<std::string>("scheduler_context.path"),\n'
        '            p.get<std::string>("scheduler_context.sha256"));\n'
        '        require(p.get<std::string>("application_plan.sha256")==\n'
        '            spec.get<std::string>("application_plan.sha256"), "application plan binding mismatch");')
    code = _replace_once(code, 'audit.put("actual_board_commands",0); audit.put("actual_TX",0);',
        'audit.put("actual_board_commands",0); audit.put("actual_TX",0);\n'
        '            audit.put("chunk_index",chunk); audit.put("total_chunks",count);\n'
        '            audit.put("source_schedule_sha256",spec.get<std::string>("source_schedule.sha256"));\n'
        '            audit.put("application_plan_sha256",p.get<std::string>("application_plan.sha256"));\n'
        '            audit.put("measured_waveform_sha256",p.get<std::string>("measured_waveform.sha256"));\n'
        '            audit.put("execution_authorized",false);')
    (source / 'mp4_runner.cpp').write_text(code)
    (root / 'SOURCE_DIFF.patch').write_text(''.join(difflib.unified_diff(
        before.splitlines(keepends=True), code.splitlines(keepends=True),
        fromfile=str(LEGACY / 'candidate/mp4_runner.cpp'), tofile=str(source / 'mp4_runner.cpp'))))
    support = CAMPAIGNS / 'HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/build'
    transport = CAMPAIGNS / 'HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/candidate/build'
    libraries = [support / 'runtime_observer.o', support / 'rfdc_runtime_snapshot.o',
                 transport / 'radio_control_10392.o', transport / 'udp_transport.o', support / 'helpers.o',
                 REPO / 'research/exact4900_campaign_a_retest_01/builds/build_001/cmake/libHELIX.a']
    spec = load(LEGACY / 'RUNNER_SPEC.json')
    spec.update(scope='Generic finite MP4 child plan binding; Host-only executable, no live authority',
                source_schedule=descriptor(schedule_path), application_plan=schedule['application_plan'],
                total_chunks=schedule['total_chunks'],
                chunk_plan_sha256={str(c['wire_index']): c['plan']['sha256'] for c in children})
    pinned = {d['path']: d['sha256'] for d in spec['pinned_files']}
    extras = [Path(__file__), source / 'mp4_runner.cpp', source / 'sealed_runner_base.inc',
              source / 'barrier_repro_core.hpp', schedule_path, plan_path, *libraries]
    extras += [Path(c['plan']['path']) for c in children]
    extras += [Path(c['context']['path']) for c in children]
    for path in extras:
        pinned[str(path.resolve())] = sha(path)
    spec['pinned_files'] = [dict(path=path, sha256=digest) for path, digest in sorted(pinned.items())]
    put(root / 'RUNNER_SPEC.json', spec)
    (build / 'campaign_pins.hpp').write_text(
        '#pragma once\nnamespace campaign_a {\n'
        f'inline constexpr const char* kSpecPath="{root}/RUNNER_SPEC.json";\n'
        f'inline constexpr const char* kSpecSha256="{sha(root / "RUNNER_SPEC.json")}";\n}}\n')
    compile_argv = ['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Wpedantic',
        '-I' + str(build), '-I' + str(REPO / 'experiments'), '-I' + str(REPO / 'lib'),
        '-MMD', '-MF', str(build / 'mp4_runner.d'), '-c', str(source / 'mp4_runner.cpp'),
        '-o', str(build / 'mp4_runner.o')]
    link_argv = ['g++', str(build / 'mp4_runner.o'), *map(str, libraries), '-pthread',
                 '-Wl,-Map=' + str(build / 'link.map'), '-o', str(build / 'mp4_runner')]
    put(root / 'BUILD_COMMANDS.json', dict(compile=compile_argv, link=link_argv))
    document = dict(contract='HELIX_MP4_GENERIC_CHILD_BINDING_HOST_V1',
        adapter=descriptor(__file__), schedule=descriptor(schedule_path),
        application_plan=schedule['application_plan'], order=schedule['order'], children=children,
        total_chunks=len(children), planned_budget=schedule['planned_budget'],
        spec=descriptor(root / 'RUNNER_SPEC.json'), build_commands=descriptor(root / 'BUILD_COMMANDS.json'),
        legacy_pins=old_pins, acquisition_core_identical=sha(source / 'barrier_repro_core.hpp') == sha(LEGACY / 'candidate/barrier_repro_core.hpp'),
        base_identical=sha(source / 'sealed_runner_base.inc') == sha(LEGACY / 'candidate/sealed_runner_base.inc'),
        hardware_class_identical=before[before.index('struct ApplicationHardware'):before.index('#ifndef MP4_NO_MAIN')] == code[code.index('struct ApplicationHardware'):code.index('#ifndef MP4_NO_MAIN')],
        execution_authorized=False, live_mode='HARD_DISABLED_IN_CPP_AND_PYTHON',
        rf_tx=0, board_commands=0)
    put(root / 'BINDING.json', document)
    seal(root / 'BINDING.json')
    return root / 'BINDING.json'


def validate_binding(path):
    path = Path(path).resolve()
    binding = sealed(path)
    require(binding['contract'] == 'HELIX_MP4_GENERIC_CHILD_BINDING_HOST_V1' and
            binding['adapter'] == descriptor(__file__) and binding['execution_authorized'] is False,
            'BINDING_IDENTITY', 'adapter or authority differs')
    for key in ('schedule', 'application_plan', 'spec', 'build_commands'):
        require(binding[key] == descriptor(binding[key]['path']), 'BINDING_IDENTITY', key)
    schedule, plan, contexts = scheduler.validated_schedule(binding['schedule']['path'])
    require(binding['order'] == schedule['order'] and binding['planned_budget'] == schedule['planned_budget'] and
            binding['total_chunks'] == schedule['total_chunks'] == len(binding['children']) and
            [c['wire_index'] for c in binding['children']] == list(range(schedule['total_chunks'])),
            'BINDING_COUNT', 'finite child set/order/budget differs')
    spec = load(binding['spec']['path'])
    for d in spec['pinned_files']:
        require(sha(d['path']) == d['sha256'], 'BINDING_PIN_CHANGED', d['path'])
    for row in binding['children']:
        require(row['plan'] == descriptor(row['plan']['path']) and row['context'] == descriptor(row['context']['path']),
                'CHILD_IDENTITY', row['wire_index'])
        p = load(row['plan']['path'])
        c = load(row['context']['path'])
        require(p['chunk_index'] == row['wire_index'] == c['wire_index'] and
                p['total_chunks'] == binding['total_chunks'] and p['budget'] == LEGACY_BUDGET and
                p['offset_bytes'] == c['offset_bytes'] and p['valid_length_bytes'] == c['valid_length_bytes'] and
                p['application_plan'] == binding['application_plan'] and p['source_schedule'] == binding['schedule'] and
                p['measured_waveform'] == c['waveform'] and p['expected_tb'] == c['tb'] and
                p['priming_waveform'] == c['priming_waveform'] and p['execution_authorized'] is False and p['host_only'] is True,
                'CHILD_CONTEXT_BINDING', row['wire_index'])
    return binding


def build(binding_path):
    binding_path = Path(binding_path).resolve()
    binding = validate_binding(binding_path)
    root = binding_path.parent
    require(not (root / 'BUILD_RECEIPT.json').exists() and not (root / 'build/mp4_runner').exists(),
            'REFUSE_REBUILD', 'use a new binding/output')
    commands = load(root / 'BUILD_COMMANDS.json')
    timing = {}
    for stage in ('compile', 'link'):
        start = time.monotonic_ns()
        with (root / f'{stage}.stdout').open('x') as stdout, (root / f'{stage}.stderr').open('x') as stderr:
            process = subprocess.run(commands[stage], cwd=REPO, stdout=stdout, stderr=stderr)
        timing[stage] = dict(start_monotonic_ns=start, end_monotonic_ns=time.monotonic_ns(), returncode=process.returncode)
        put(root / f'{stage}.exit.json', timing[stage])
        require(process.returncode == 0, 'HOST_BUILD_FAILED', stage)
    receipt = dict(status='GENERIC_N_CHILD_HOST_BUILD_PASS', binary=descriptor(root / 'build/mp4_runner'),
                   binding=descriptor(binding_path), spec=binding['spec'], timings=timing,
                   live_mode='HARD_DISABLED', actual_rf_tx=0, board_commands=0)
    put(root / 'BUILD_RECEIPT.json', receipt)
    return root / 'BUILD_RECEIPT.json'


def offline_layout(binding_path, wire_index, output, run_id):
    binding_path = Path(binding_path).resolve()
    binding = validate_binding(binding_path)
    output = Path(output).resolve()
    _outside(output, (binding_path.parent, Path(binding['application_plan']['path']).parent,
                      Path(binding['schedule']['path']).parent, LEGACY))
    require(type(wire_index) is int and 0 <= wire_index < binding['total_chunks'] and
            bool(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', run_id or '')), 'CHILD_REQUEST', wire_index)
    built = load(binding_path.parent / 'BUILD_RECEIPT.json')
    require(built['binary'] == descriptor(built['binary']['path']) and
            built['binding'] == descriptor(binding_path), 'BUILD_IDENTITY', 'binary/binding changed')
    row = binding['children'][wire_index]
    p = load(row['plan']['path'])
    root = new_root(output, 'mp4_child_layout')
    identity = dict(new_runner_sha256=built['binary']['sha256'], canonical_plan_sha256=row['plan']['sha256'],
                    scope='HOST_ONLY_GENERIC_N_CHILD_LAYOUT', execution_authorized=False)
    put(root / 'CHILD_IDENTITY.json', identity)
    run = dict(task_id=p['task_id'], case_id=p['case_id'], run_id=run_id, output_root=str(root),
               raw_split_label=p['rx_split'], plan_path=row['plan']['path'], plan_sha256=row['plan']['sha256'],
               runner_sha256=built['binary']['sha256'], offline=True, actual_board_commands=0,
               actual_TX=0, fixture_kind='CONFIGURATION_ONLY', source=None, eligible_for_live_result=False)
    # Existing file-only child context helper; no preflight, socket, lock or live entry.
    from .mp4_bridge import child_entry
    child_entry().context.bind_context(root, run, root / 'CHILD_IDENTITY.json')
    put(root / 'RUN_BINDING.json', run)
    argv = [built['binary']['path'], '--offline-layout', row['plan']['path'], str(root),
            str(root / 'RUN_BINDING.json'), run_id]
    put(root / 'COMMAND.json', dict(argv=argv, scope='CONFIGURATION_ONLY_NO_NETWORK'))
    start = time.monotonic_ns()
    with (root / 'runner.stdout').open('x') as stdout, (root / 'runner.stderr').open('x') as stderr:
        process = subprocess.run(argv, cwd=REPO, stdout=stdout, stderr=stderr, timeout=30)
    put(root / 'EXIT.json', dict(returncode=process.returncode, start_monotonic_ns=start,
                               end_monotonic_ns=time.monotonic_ns()))
    require(process.returncode == 0, 'CHILD_LAYOUT_FAILED', root)
    result = load(root / 'ACQUISITION_CONFIG.json')
    # The frozen Boost property_tree serializer emits numeric scalar strings.
    require(int(result['chunk_index']) == wire_index and int(result['total_chunks']) == binding['total_chunks'] and
            result['plan_sha256'] == row['plan']['sha256'] and int(result['rx_bytes']) == 97440 and
            int(result['priming']) == int(result['measured']) == 1 and
            int(result['actual_TX']) == int(result['actual_board_commands']) == 0,
            'CHILD_LAYOUT_IDENTITY', result)
    return root


def dispatch(binding_path, callback):
    """Finite callback seam. Production CLI never accepts a live callback."""
    binding = validate_binding(binding_path)
    completed = []
    for index in binding['order']:
        child = binding['children'][index]
        receipt = callback(child)
        require(receipt.get('status') == 'DECODED_CHUNK_PASS' and receipt.get('wire_index') == index and
                receipt.get('child_plan_sha256') == child['plan']['sha256'] and
                receipt.get('decoded_tb_sha256') == child['expected_tb_sha256'] and
                receipt.get('transport_pass') is True and receipt.get('cb_crc_errors') == [0, 0, 0] and
                receipt.get('tb_crc_pass') is True, 'BRIDGE_CHILD_STOP', index)
        completed.append(receipt)
    return completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--schedule', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('build')
    p.add_argument('--binding', type=Path, required=True)
    p = sub.add_parser('offline-layout')
    p.add_argument('--binding', type=Path, required=True)
    p.add_argument('--wire-index', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--run-id', required=True)
    args = parser.parse_args()
    if args.mode == 'prepare':
        result = prepare(args.schedule, args.output)
    elif args.mode == 'build':
        result = build(args.binding)
    else:
        result = offline_layout(args.binding, args.wire_index, args.output, args.run_id)
    print(result)


if __name__ == '__main__':
    main()
