#!/usr/bin/env python3
"""One approved exact4900/BW_LOW config+route checkpoint from DATA3=B8.

Reuses the sealed source-recorded 59-command plan. It never loads SSB, enables
RX, triggers TX/RX, creates data sockets, or sends payload. No retries/resume.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import select
import socket
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / 'research/exact4900_runtime_route_check_01'
RESET = ROOT / 'research/exact4900_gpio_reset_check_01'
OLD_SEAL = 'a85f1b0105b28e5729a05a828a5d1d0390962a4ce253798c29002f8ee32185b6'
RESET_SEAL = '54e8065f5e85d6f2c976176aa5e9dc151aac97020640f03edc597c22b18ff121'
LOCAL = ('192.168.5.1', 10000)
PEER = ('192.168.5.128', 10000)
DATA3, DIRM3, OEN3 = 0xFF0A004C, 0xFF0A02C4, 0xFF0A02C8
B8 = 0xFFFFFFB8


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_new(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def pin_seal(folder, expected, pins):
    manifest = folder / 'SHA256SUMS'
    if sha(manifest) != expected:
        raise RuntimeError('prior evidence manifest changed: ' + str(folder))
    pins[str(manifest)] = expected
    for line in manifest.read_text().splitlines():
        digest, name = line.split('  ', 1)
        path = folder / name
        if sha(path) != digest:
            raise RuntimeError('prior sealed file changed: ' + str(path))
        pins[str(path)] = digest


def make_plan():
    # Loading this module calls no main routine and opens no socket. Its
    # load_plan revalidates the actual compiled Host plan and current sources.
    old = runpy.run_path(str(OLD / 'runtime_check.py'), run_name='sealed_runtime_source')
    source_plan = old['load_plan']()
    operations = old['build_ops'](source_plan)
    transformed = []
    removed_init = 0
    for op in operations:
        op = dict(op)
        if op['kind'] == 'command' and op['stage'] == 'init':
            if op['wire_ascii'] != 'initPlatform \n':
                raise RuntimeError('unexpected old init command')
            removed_init += 1
            continue
        if op['kind'] == 'read':
            address = int(op['address'], 0)
            if address == DATA3:
                op['expected'], op['mask'] = B8, 0xFFFFFFFF
            elif address in (DIRM3, OEN3):
                op['expected'], op['mask'] = 0xFFFFFFFF, 0xFFFFFFFF
        transformed.append(op)
    if removed_init != 1:
        raise RuntimeError('did not remove exactly one redundant initPlatform')

    # The old historical receipt covered 28 PL + 11 LDPC words. Check the ten
    # additional unique registers emitted by actual current configuration too.
    historical = {int(r['address'], 0) for r in source_plan['readback_plan']}
    extra = sorted((int(a, 0), v['value_u32']) for a, v in source_plan['final_registers'].items()
                   if int(a, 0) not in historical)
    if len(extra) != 10:
        raise RuntimeError('source-only final register set changed')
    insertion = next(i for i, op in enumerate(transformed) if op['stage'] == 'final_gpio')
    extra_ops = []
    for address, expected in extra:
        for repetition in (1, 2):
            extra_ops.append(dict(kind='read', stage='final_source_extra',
                address=f'0x{address:08X}', wire_ascii=f'readReg 0x{address:08X}  \n',
                mask=0xFFFFFFFF, expected=expected, repetition=repetition,
                equal_previous=(repetition == 2)))
    transformed[insertion:insertion] = extra_ops
    for index, op in enumerate(transformed):
        op['operation_index'] = index

    commands = [op for op in transformed if op['kind'] == 'command']
    reads = [op for op in transformed if op['kind'] == 'read']
    checks = [op for op in transformed if op['kind'] == 'check_nco']
    if len(commands) != 59 or len(reads) != 451 or len(checks) != 3:
        raise RuntimeError(f'unexpected dimensions {len(commands)}/{len(reads)}/{len(checks)}')
    if [op['source_index'] for op in commands] != list(range(59)):
        raise RuntimeError('source command order changed')
    forbidden = ('loadSSB', 'triggerTX', 'triggerRX', 'enableRX 1', 'initPlatform')
    if any(token in op['wire_ascii'] for op in commands for token in forbidden):
        raise RuntimeError('forbidden command in transformed plan')
    return dict(schema='EXACT4900_BW_LOW_CONFIG_ROUTE_FROM_B8_V1',
        inherited_source_plan_sha256=sha(OLD / 'host_plan/build_001/command_plan.json'),
        input_gpio_fullword='0xFFFFFFB8', expected_gpio_fullword_throughout='0xFFFFFFB8',
        expected_mask47=0, expected_mask38=0x38,
        source_commands=59, reads=451, local_nco_checks=3,
        maximum_control_sends=510, removed_redundant_init_platform=1,
        source_extra_readbacks=10, no_retries=True,
        no_ssb_lbm_start_enable_rx1_trigger_or_payload=True,
        timing='>=10ms after each no-ack command;100ms after final Nyquist/NCO command; read barriers',
        interpretation='paced configuration receipt, not original Campaign command timing or data/RF proof',
        operations=transformed)


def offline_validate(plan):
    mutations = [op for op in plan['operations'] if op['kind'] == 'command']
    if sum(op['kind'] != 'check_nco' for op in plan['operations']) != plan['maximum_control_sends']:
        raise RuntimeError('send bound mismatch')
    if mutations[0]['wire_ascii'] != 'enableRX 0  \n' or mutations[-1]['wire_ascii'] != 'setNCOfreq 0 2 0 -4900.000000 1  \n':
        raise RuntimeError('source command endpoints changed')
    for op in plan['operations']:
        if op['kind'] == 'read' and int(op['address'], 0) in (DATA3, DIRM3, OEN3):
            expected = B8 if int(op['address'], 0) == DATA3 else 0xFFFFFFFF
            if op['expected'] != expected or op['mask'] != 0xFFFFFFFF:
                raise RuntimeError('GPIO condition is not exact fullword')
    return dict(offline_only=True, operations=len(plan['operations']),
        source_commands=len(mutations), reads=sum(o['kind'] == 'read' for o in plan['operations']),
        local_checks=sum(o['kind'] == 'check_nco' for o in plan['operations']),
        all_gpio_checks_are_exact_fullword=True, no_socket_opened=True)


def execute(plan, pins):
    output = HERE / 'run_001'
    output.mkdir(exist_ok=False)
    pins = dict(pins)
    for path in (Path(__file__), HERE / 'PLAN.json', HERE / 'PREPARATION.json'):
        pins[str(path)] = sha(path)
    diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    context = dict(started_utc=datetime.now(timezone.utc).isoformat(), pid=__import__('os').getpid(),
        authority='Owner approved unfinished exact4900/BW_LOW config and route readback from measured B8 state',
        active_image='Owner-attested existing golden; archived host BOOT pinned, active SD bytes not independently hashed',
        local=LOCAL, peer=PEER, source_pins=pins,
        tracked_diff_sha256=hashlib.sha256(diff).hexdigest(),
        input_lifecycle='previous approved run ended DATA3=0xFFFFFFB8; exact fullword rechecked before any configuration',
        source_commands=59, maximum_control_sends=510, per_reply_timeout_seconds=0.5,
        elapsed_limit_checked_before_operations_seconds=45, no_retries_or_resume=True,
        no_initPlatform_in_this_run=True,
        implicit_reset_actions='enableRX0 twice: RX10us each; changeRXsplit RX2us; changeTXsplit TX2us',
        no_ssb_lbm_start_enable_rx1_trigger_payload_data_or_metadata_socket=True,
        delay_words=10447, isolated_candidate_10392_not_deployed=True,
        scope_limit='configuration and readable route receipts, not waveform/RF/PSS/TLAST/grid/Host decode')
    save_new(output / 'CONTEXT.json', context)
    completed, sends, replies, read_records, command_records, latest = [], 0, 0, [], [], {}
    previous_read = None
    error = None
    start = time.monotonic()
    with (output / 'transactions.jsonl').open('x') as stream:
        def event(item):
            item['monotonic_ns'] = time.monotonic_ns()
            stream.write(json.dumps(item) + '\n')
            stream.flush()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.bind(LOCAL)
                sock.settimeout(0.5)
                for op in plan['operations']:
                    if time.monotonic() - start > 45:
                        raise RuntimeError('bounded elapsed-time gate reached')
                    if op['kind'] == 'check_nco':
                        base = op['base']
                        actual = sum((latest[f'0x{base+offset:08X}'] & 0xFFFF) << shift
                            for offset, shift in ((0x94, 32), (0x98, 16), (0x9C, 0)))
                        mask = (1 << 48) - 1
                        distance = min((actual-op['expected']) & mask, (op['expected']-actual) & mask)
                        event(dict(kind='nco_check', operation=op, actual=f'0x{actual:012X}', distance=distance))
                        if distance > op['modular_tolerance']:
                            raise RuntimeError('NCO word outside exact4900 tolerance')
                        completed.append(op['operation_index'])
                        continue
                    if select.select([sock], [], [], 0)[0]:
                        data, peer = sock.recvfrom(65535)
                        event(dict(kind='unexpected_pending', peer=peer, payload_hex=data.hex()))
                        raise RuntimeError('unexpected queued control traffic')
                    wire = op['wire_ascii'].encode('ascii')
                    event(dict(kind='send_reserved', operation=op, wire_hex=wire.hex()))
                    sends += 1
                    sent = sock.sendto(wire, PEER)
                    event(dict(kind='send_return', operation_index=op['operation_index'], sent=sent))
                    if op['kind'] == 'command':
                        command_records.append(dict(operation_index=op['operation_index'],
                            source_index=op['source_index'], stage=op['stage'], wire_ascii=op['wire_ascii'], sent=sent))
                    if sent != len(wire):
                        raise RuntimeError('short control send')
                    if op['kind'] == 'read':
                        data, peer = sock.recvfrom(65535)
                        replies += 1
                        event(dict(kind='reply', operation_index=op['operation_index'], peer=peer, payload_hex=data.hex()))
                        if peer != PEER or len(data) != 4:
                            raise RuntimeError('unexpected reply peer or length')
                        value = int.from_bytes(data, 'little')
                        expected, mask = op.get('expected'), op['mask']
                        read_records.append(dict(operation_index=op['operation_index'], stage=op['stage'],
                            address=op['address'], value=f'0x{value:08X}',
                            expected=None if expected is None else f'0x{expected:08X}', mask=f'0x{mask:08X}'))
                        if expected is not None and value & mask != expected & mask:
                            raise RuntimeError(f'{op["stage"]} {op["address"]}: got0x{value:08X}, '
                                               f'expected0x{expected:08X} mask0x{mask:08X}')
                        if op.get('equal_previous') and previous_read != (op['address'], value):
                            raise RuntimeError('unstable consecutive read: ' + op['address'])
                        previous_read = (op['address'], value)
                        latest[op['address']] = value
                    time.sleep(op.get('wait_after_ms', 0) / 1000)
                    completed.append(op['operation_index'])
                if select.select([sock], [], [], 0)[0]:
                    data, peer = sock.recvfrom(65535)
                    event(dict(kind='unexpected_final_pending', peer=peer, payload_hex=data.hex()))
                    raise RuntimeError('extra queued reply after final operation')
        except (Exception, KeyboardInterrupt) as exc:
            error = f'{type(exc).__name__}: {exc}'
            event(dict(kind='STOP_NO_RETRY_NO_CLEANUP_NO_FURTHER_BOARD_COMMAND', error=error))
    integrity = []
    for name, expected in pins.items():
        try:
            if sha(name) != expected:
                integrity.append(name)
        except Exception as exc:
            integrity.append(f'{name}: {exc}')
    try:
        if subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT) != diff:
            integrity.append('tracked git diff changed')
    except Exception as exc:
        integrity.append('git diff check failed: ' + str(exc))
    result = dict(finished_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-start,
        status='PASS_CONFIG_ROUTE_READBACK_ONLY' if error is None and not integrity else 'STOPPED', error=error,
        sends=sends, replies=replies, commands_sent=command_records, reads=read_records,
        completed_operations=completed,
        unexecuted_operations=[o for o in plan['operations'] if o['operation_index'] not in completed],
        latest_values={a: f'0x{v:08X}' for a, v in latest.items()}, source_pin_failures=integrity,
        no_retry_or_cleanup_writes=True, ssb_loads_lbm_start_enable_rx1_triggers_payloads=0,
        limitation='configuration readback only; no data movement, RF, PSS, frame/grid or historical root-cause proof')
    save_new(output / 'RESULT.json', result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('reads', 'commands_sent', 'unexecuted_operations', 'latest_values')}, indent=2))
    return 0 if result['status'] == 'PASS_CONFIG_ROUTE_READBACK_ONLY' else 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute-approved-config-route', action='store_true')
    args = parser.parse_args()
    pins = {}
    pin_seal(OLD, OLD_SEAL, pins)
    pin_seal(RESET, RESET_SEAL, pins)
    plan = make_plan()
    validated = offline_validate(plan)
    if args.execute_approved_config_route:
        if json.loads((HERE / 'PLAN.json').read_text()) != plan:
            raise RuntimeError('prepared operation plan changed')
        preparation = json.loads((HERE / 'PREPARATION.json').read_text())
        if sha(Path(__file__)) != preparation['executor_sha256']:
            raise RuntimeError('prepared executor changed')
        return execute(plan, pins)
    save_new(HERE / 'PLAN.json', plan)
    preparation = dict(validated, executor_sha256=sha(Path(__file__)),
        plan_sha256=sha(HERE / 'PLAN.json'), sealed_input_files=len(pins),
        old_seal_sha256=OLD_SEAL, gpio_reset_seal_sha256=RESET_SEAL)
    save_new(HERE / 'PREPARATION.json', preparation)
    print(json.dumps(preparation, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
