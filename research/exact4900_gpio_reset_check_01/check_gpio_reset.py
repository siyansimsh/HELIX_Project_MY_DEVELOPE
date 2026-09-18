#!/usr/bin/env python3
"""One approved disable/reset diagnostic; no configuration or RF data.

The all-one input fixture is mandatory. Every other GPIO output bit must
remain unchanged. This is not a resumption of the previous config checkpoint.
Default invocation prepares/tests the finite plan without opening a socket.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import select
import socket
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT / 'research/exact4900_runtime_route_check_01'
PREVIOUS_SEAL = 'a85f1b0105b28e5729a05a828a5d1d0390962a4ce253798c29002f8ee32185b6'
LOCAL = ('192.168.5.1', 10000)
PEER = ('192.168.5.128', 10000)
DATA, DIRM, OEN = 0xFF0A004C, 0xFF0A02C4, 0xFF0A02C8
DISABLE = b'enableRX 0  \n'
INIT = b'initPlatform \n'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_new(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def source_effect(value, command):
    if command == DISABLE:
        return value & ~(0x40 | 0x02)  # RX_ENABLE=0; RX reset1 then0
    if command == INIT:
        return value & ~(0x04 | 0x01 | 0x02)  # LBM_START0; TX/RX reset1 then0
    raise ValueError('not an approved disable/reset command')


def make_plan():
    operations, stages = [], []
    def snapshot(name, value):
        stages.append(dict(stage=name, data=f'0x{value:08X}', mask47=f'0x{value & 0x47:02X}',
                           other_lbm_bits=f'0x{value & 0x38:02X}'))
        for address, expected in ((DATA, value), (DIRM, 0xFFFFFFFF), (OEN, 0xFFFFFFFF)):
            for repetition in (1, 2):
                operations.append(dict(kind='read', stage=name, address=f'0x{address:08X}',
                    expected=expected, repetition=repetition,
                    wire_hex=f'readReg 0x{address:08X}  \n'.encode().hex()))
    value = 0xFFFFFFFF
    snapshot('initial_same_fixture', value)
    for stage, wire in (('after_disable_1', DISABLE), ('after_init', INIT), ('after_disable_2', DISABLE)):
        operations.append(dict(kind='mutation', stage=stage, wire_hex=wire.hex(),
                               reply_hex='312e3000' if wire == INIT else None, settle_ms=10))
        value = source_effect(value, wire)
        snapshot(stage, value)
    for i, op in enumerate(operations):
        op['index'] = i
    return dict(operations=operations, stages=stages, max_sends=27, max_replies=25,
        max_mutating_commands=3, no_retries=True, no_rf_payload_or_ssb=True,
        no_direct_gpio_write=True, no_rfdc_route_pl_configuration=True,
        limitations='PS latch/direction/OEN effects only; not PL pulse waveform or RF state')


def validate_reply(op, data, peer):
    if peer != PEER or len(data) != 4:
        raise RuntimeError('reply peer or length mismatch')
    if op['kind'] == 'read':
        value = int.from_bytes(data, 'little')
        if value != op['expected']:
            raise RuntimeError(f'{op["stage"]} {op["address"]}: got0x{value:08X}, '
                               f'expected0x{op["expected"]:08X}')
    elif op['reply_hex'] is not None and data.hex() != op['reply_hex']:
        raise RuntimeError('initPlatform version receipt mismatch')


def source_pins():
    pins = {str(PREVIOUS / 'SHA256SUMS'): PREVIOUS_SEAL}
    if digest(PREVIOUS / 'SHA256SUMS') != PREVIOUS_SEAL:
        raise RuntimeError('previous evidence seal changed')
    for line in (PREVIOUS / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ', 1)
        pins[str(PREVIOUS / name)] = expected
    prior = json.loads((PREVIOUS / 'run_001/CONTEXT.json').read_text())
    pins.update(prior['source_pins'])
    for name in ('arm_baremetal_app/rx_driver.c', 'arm_baremetal_app/gpio_driver.c',
                 'arm_baremetal_app/gpio_driver.h', 'lib/radio_control.cpp',
                 'research/exact4900_rx_export_replay/software_audit/golden_snapshot/rx_driver.c',
                 'research/exact4900_rx_export_replay/software_audit/golden_snapshot/HELIX_freertos_directrf.elf'):
        pins[str(ROOT / name)] = digest(ROOT / name)
    for name, expected in pins.items():
        if digest(name) != expected:
            raise RuntimeError('input or previous evidence changed: ' + name)
    return pins


def offline_tests(plan):
    assert [s['data'] for s in plan['stages']] == ['0xFFFFFFFF', '0xFFFFFFBD', '0xFFFFFFB8', '0xFFFFFFB8']
    assert len(plan['operations']) == plan['max_sends'] == 27
    mutations = [o for o in plan['operations'] if o['kind'] == 'mutation']
    assert [bytes.fromhex(o['wire_hex']) for o in mutations] == [DISABLE, INIT, DISABLE]
    negatives = 0
    for op in plan['operations']:
        if op['kind'] == 'read':
            good = op['expected'].to_bytes(4, 'little')
        elif op['reply_hex']:
            good = bytes.fromhex(op['reply_hex'])
        else:
            continue
        validate_reply(op, good, PEER)
        for bad, peer in ((good, ('192.168.5.129', 10000)), (good[:3], PEER),
                          ((int.from_bytes(good, 'little') ^ 1).to_bytes(4, 'little'), PEER)):
            try:
                validate_reply(op, bad, peer)
            except RuntimeError:
                negatives += 1
            else:
                raise AssertionError('negative reply test accepted')
    assert negatives == 75
    return negatives


def execute(plan, pins):
    out = HERE / 'run_001'
    out.mkdir(exist_ok=False)
    pins = dict(pins)
    for path in (Path(__file__), HERE / 'PLAN.json', HERE / 'PREPARATION.json'):
        pins[str(path)] = digest(path)
    tracked_diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    save_new(out / 'CONTEXT.json', dict(started_utc=datetime.now(timezone.utc).isoformat(),
        authority='Owner explicitly approved the new GPIO stop-point disable/init/disable diagnostic',
        active_image='Owner-attested existing golden; archived host/ELF pinned, active SD not independently hashed',
        local=LOCAL, peer=PEER, source_pins=pins,
        tracked_diff_sha256=hashlib.sha256(tracked_diff).hexdigest(),
        max_sends=27, max_mutations=3, per_reply_timeout_seconds=0.5,
        elapsed_limit_checked_before_operations_seconds=15, no_retries=True,
        no_rfdc_route_payload_ssb_trigger_or_raw_gpio_writes=True,
        expected_reset_actions='RX10us; TX/RX10us; RX10us, only if each preceding check passes',
        stage_expected=plan['stages']))
    completed, reads, mutations, sends, replies = [], [], [], 0, 0
    error = None
    start = time.monotonic()
    with (out / 'transactions.jsonl').open('x') as stream:
        def record(item):
            item['monotonic_ns'] = time.monotonic_ns()
            stream.write(json.dumps(item) + '\n')
            stream.flush()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.bind(LOCAL)
                sock.settimeout(0.5)
                for op in plan['operations']:
                    if time.monotonic() - start > 15:
                        raise RuntimeError('bounded operation time limit')
                    if select.select([sock], [], [], 0)[0]:
                        data, peer = sock.recvfrom(65535)
                        record(dict(kind='unexpected_pending', peer=peer, payload_hex=data.hex()))
                        raise RuntimeError('unexpected queued control reply')
                    wire = bytes.fromhex(op['wire_hex'])
                    record(dict(kind='send_reserved', operation=op, wire_hex=wire.hex()))
                    sends += 1
                    sent = sock.sendto(wire, PEER)
                    record(dict(kind='send_return', index=op['index'], sent=sent))
                    if op['kind'] == 'mutation':
                        mutations.append(dict(index=op['index'], stage=op['stage'], wire_ascii=wire.decode(),
                                              sent_bytes=sent, execution_ack='version-only' if op['reply_hex'] else 'none'))
                    if sent != len(wire):
                        raise RuntimeError('short control send')
                    if op['kind'] == 'read' or op.get('reply_hex'):
                        data, peer = sock.recvfrom(65535)
                        replies += 1
                        record(dict(kind='reply', index=op['index'], peer=peer, payload_hex=data.hex()))
                        if op['kind'] == 'read' and len(data) == 4 and peer == PEER:
                            reads.append(dict(index=op['index'], stage=op['stage'], address=op['address'],
                                repetition=op['repetition'], value=f'0x{int.from_bytes(data,"little"):08X}',
                                expected=f'0x{op["expected"]:08X}'))
                        validate_reply(op, data, peer)
                    if op['kind'] == 'mutation':
                        time.sleep(op['settle_ms'] / 1000)
                    completed.append(op['index'])
                if select.select([sock], [], [], 0)[0]:
                    data, peer = sock.recvfrom(65535)
                    record(dict(kind='unexpected_final_pending', peer=peer, payload_hex=data.hex()))
                    raise RuntimeError('extra queued reply after final check')
        except (Exception, KeyboardInterrupt) as exc:
            error = f'{type(exc).__name__}: {exc}'
            record(dict(kind='STOP_NO_RETRY_NO_CLEANUP_NO_FURTHER_BOARD_COMMAND', error=error))
    integrity_failures = []
    for name, expected in pins.items():
        try:
            if digest(name) != expected:
                integrity_failures.append(name)
        except Exception as exc:
            integrity_failures.append(f'{name}: {exc}')
    try:
        current_diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
        if current_diff != tracked_diff:
            integrity_failures.append('tracked diff changed')
    except Exception as exc:
        integrity_failures.append('git diff unavailable: ' + str(exc))
    result = dict(finished_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-start,
        status='PASS_GPIO_EFFECT_ONLY' if error is None and not integrity_failures else 'STOPPED',
        error=error, sends=sends, replies=replies, commands_sent=mutations, reads=reads,
        completed_operations=completed, source_pin_failures=integrity_failures,
        unexecuted_operations=[op for op in plan['operations'] if op['index'] not in completed],
        no_retry_or_cleanup_writes=True, rf_payload_ssb_rfdc_route_trigger_commands=0,
        limitation='readback at sample instants; does not prove PL reset pulse propagation, RF silence or historical root cause')
    save_new(out / 'RESULT.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'unexecuted_operations'}, indent=2))
    return 0 if result['status'] == 'PASS_GPIO_EFFECT_ONLY' else 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute-approved-reset-only', action='store_true')
    args = parser.parse_args()
    plan = make_plan()
    pins = source_pins()
    tested = offline_tests(plan)
    if args.execute_approved_reset_only:
        if json.loads((HERE / 'PLAN.json').read_text()) != plan:
            raise RuntimeError('prepared plan changed')
        prepared = json.loads((HERE / 'PREPARATION.json').read_text())
        if digest(Path(__file__)) != prepared['executor_sha256']:
            raise RuntimeError('prepared executor changed')
        return execute(plan, pins)
    save_new(HERE / 'PLAN.json', plan)
    prep = dict(offline_only=True, prior_seal_and_sources_verified=len(pins),
        executor_sha256=digest(Path(__file__)), valid_reply_tests=25,
        rejected_invalid_reply_tests=tested, plan_sha256=digest(HERE / 'PLAN.json'),
        scope='three approved control mutations at most; no socket opened during preparation')
    save_new(HERE / 'PREPARATION.json', prep)
    print(json.dumps(prep, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
