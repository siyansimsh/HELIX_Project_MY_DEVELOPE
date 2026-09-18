#!/usr/bin/env python3
"""Single config-only checkpoint. Defaults to offline preparation, never TX.

This deliberately adds 10-ms pacing and read barriers to the recorded Host
commands. It tests resulting configuration, NOT original campaign timing.
No automatic retries, corrective writes, emergency reconfiguration or resume.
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
PLAN = HERE / 'host_plan/build_001/command_plan.json'
PLAN_SHA = 'a30f876336f12ea00f55fe4d037dd139aaa5a8ab6d4a324769d73ee566b9fda3'
LOCAL = ('192.168.5.1', 10000)
PEER = ('192.168.5.128', 10000)
GPIO = {0xFF0A004C: (0, 0x7F), 0xFF0A02C4: (0x7F, 0x7F),
        0xFF0A02C8: (0x7F, 0x7F)}
ROUTES = {0xB0011000: [0x80000000, 0x80000000, 0, 3, 0x80000000, 0x80000000],
          0xB0013000: [0, 1] + [0x80000000] * 6 + [2, 3]}
RF_FIXED = {
    0xB00C00A0: (0x14, 0xFF), 0xB00C6034: (0, 3),
    0xB00C6088: (3, 15), 0xB00DE088: (5, 15), 0xB00DE488: (5, 15),
    0xB00C608C: (2, 7), 0xB00DE08C: (2, 7), 0xB00DE48C: (2, 7),
    0xB00DE568: (1, 3),
}
NYQUIST = {0xB00C61C4: (0, 2), 0xB00DE154: (0, 4), 0xB00DE554: (0, 4)}
NCOS = {0xB00C6000: 0x3F02AAAAAAAA, 0xB00DE000: 0xC0FD55555556,
        0xB00DE400: 0xC0FD55555556}
SPECIAL = {
    'enableRX 0', 'configUDPServer 819 8192', 'changeRXsplit 4', 'changeTXsplit 4',
    'setNyquistZone 1 0 0 1', 'setNyquistZone 0 2 0 1',
    'setNCOfreq 1 0 0 4900.000000 1', 'setNCOfreq 0 2 0 -4900.000000 1',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_new(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def load_plan():
    if sha(PLAN) != PLAN_SHA:
        raise RuntimeError('recorded Host plan hash changed')
    p = json.loads(PLAN.read_text())
    for name, expected in p['source_pins'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError('source pin changed: ' + name)
    if len(p['commands']) != 59 or len(p['readback_plan']) != 39:
        raise RuntimeError('unexpected plan dimensions')
    for c in p['commands']:
        wire = c['wire_ascii'].encode('ascii')
        if wire.hex() != c['wire_hex'] or c['expects_reply']:
            raise RuntimeError('wire/reply contract changed')
        words = wire.decode().split()
        if words[0] == 'writeReg':
            a, v = int(words[1], 0), int(words[2])
            # Trigger, transfer-size, LBM and direct GPIO writes are excluded.
            if a not in {int(k, 0) for k in p['final_registers']} or a in {
                    0xB000A000, 0xB000A00C, 0xB000A018, 0xB0012000}:
                raise RuntimeError('write outside source configuration whitelist')
            if not 0 <= v <= 0xFFFFFFFF:
                raise RuntimeError('invalid u32 wire value')
        elif ' '.join(words) not in SPECIAL:
            raise RuntimeError('forbidden non-configuration command')
    if not p['no_tx_no_ssb_no_enable1']:
        raise RuntimeError('offline safety validation failed')
    return p


def build_ops(p):
    ops = []

    def read(stage, addr, expected=None, mask=0xFFFFFFFF, stable=False):
        op = dict(kind='read', stage=stage, address=f'0x{addr:08X}',
                  wire_ascii=f'readReg 0x{addr:08X}  \n', mask=mask)
        if expected is not None:
            op['expected'] = expected
        if stable:
            ops.append(dict(op, repetition=1))
            ops.append(dict(op, repetition=2, equal_previous=True))
        else:
            ops.append(op)

    def gpio(stage, stable=True):
        for a, (v, m) in GPIO.items():
            read(stage, a, v, m, stable)

    def routes(stage, expected, stable=True, only=None):
        for base, values in ROUTES.items():
            if only is not None and only != base:
                continue
            read(stage, base, 0, 2, stable)
            for i, v in enumerate(values):
                read(stage, base + 0x40 + 4*i, v if expected else None, stable=stable)

    def rf(stage, fixed_only=False, expected_nco=False):
        for a, (v, m) in RF_FIXED.items():
            read(stage, a, v, m, stable=True)
        if fixed_only:
            return
        for a, (v, m) in NYQUIST.items():
            read(stage, a, v if expected_nco else None, m, stable=True)
        for base, word in NCOS.items():
            for offset in (0x94, 0x98, 0x9C):
                read(stage, base + offset, stable=True)
            if expected_nco:
                ops.append(dict(kind='check_nco', stage=stage, base=base, expected=word,
                                modular_tolerance=1))

    gpio('initial_gpio')
    routes('initial_routes', False)
    rf('initial_rfdc')
    ops.append(dict(kind='command', stage='init', wire_ascii='initPlatform \n',
                    expected_reply_hex='312e3000', wait_after_ms=10))
    gpio('after_init')
    for c in p['commands']:
        ops.append(dict(kind='command', stage=c['phase'], wire_ascii=c['wire_ascii'],
                        source_index=c['index'], wait_after_ms=max(10, c['wait_after_ms'])))
        words = c['wire_ascii'].split()
        # A subsequent read checks control responsiveness and disabled latches;
        # it is NOT a command-specific ack or proof that a no-ack write applied.
        read(f'barrier_{c["index"]}', 0xFF0A004C, 0, 0x7F)
        if words[0] in ('changeTXsplit', 'changeRXsplit'):
            base = 0xB0011000 if words[0] == 'changeTXsplit' else 0xB0013000
            routes(f'after_{words[0]}', True, only=base)
        if c['index'] == 54:
            for r in p['readback_plan']:
                read('digital_readback_' + r['bank'], int(r['address'], 0),
                     r['expected_u32'], stable=True)
            gpio('after_digital')
    rf('final_rfdc', expected_nco=True)
    routes('final_routes', True)
    for r in p['readback_plan']:
        read('final_readback_' + r['bank'], int(r['address'], 0), r['expected_u32'], stable=True)
    gpio('final_gpio')
    for i, op in enumerate(ops):
        op['operation_index'] = i
    return ops


def check_read(op, value, previous):
    if 'expected' in op and value & op['mask'] != op['expected'] & op['mask']:
        raise RuntimeError(f'{op["stage"]} {op["address"]}: got0x{value:08X}, '
                           f'expected0x{op["expected"]:08X} mask0x{op["mask"]:08X}')
    if op.get('equal_previous') and previous != value:
        raise RuntimeError('unstable consecutive read: ' + op['address'])


def execute(p, ops):
    out = HERE / 'run_001'
    out.mkdir(exist_ok=False)  # fixed single run; no resume or overwriting
    pins = {str(ROOT / k): v for k, v in p['source_pins'].items()}
    for rel in ('runtime_check.py', 'OPS.json', 'VALIDATION.json',
                'route_audit/REPORT.md', 'route_audit/AUDIT.json',
                'config_audit/REPORT.md', 'host_plan/build_001/command_plan.json'):
        pins[str(HERE / rel)] = sha(HERE / rel)
    pins[str(ROOT / 'sdimage/BOOT_directrf_with_pmufw.bin')] = sha(ROOT / 'sdimage/BOOT_directrf_with_pmufw.bin')
    diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    context = dict(started_utc=datetime.now(timezone.utc).isoformat(), source_pins=pins,
        pid=__import__('os').getpid(), local=LOCAL, peer=PEER, command_plan_sha=PLAN_SHA,
        tracked_diff_sha256=hashlib.sha256(diff).hexdigest(),
        approval='Owner approved config/readback/routing alternative; no instrument available',
        active_sd_identity='Owner attested existing golden; not independently hashed',
        no_retries=True, timeout_seconds=0.5, maximum_elapsed_seconds=45,
        max_send_requests=sum(o['kind'] in ('read', 'command') for o in ops),
        no_data_socket_or_payload=True, no_ssb_or_lbm_start=True, no_enable_rx_1=True,
        no_trigger_tx_or_rx=True, implicit_resets='init TX/RX10us; enableRX0 twice RX10us; split TX/RX2us',
        timing='10ms minimum after each no-ack command;100ms at Nyquist/NCO stage ends; extra read barriers')
    save_new(out / 'CONTEXT.json', context)
    completed, sends, replies, values, failure = [], 0, 0, {}, None
    started = time.monotonic()
    last_value = None
    with (out / 'transactions.jsonl').open('x') as log:
        def event(value):
            value['monotonic_ns'] = time.monotonic_ns()
            log.write(json.dumps(value) + '\n')
            log.flush()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.bind(LOCAL)
                sock.settimeout(0.5)
                for op in ops:
                    if time.monotonic() - started > 45:
                        raise RuntimeError('fixed total time limit reached')
                    if op['kind'] == 'check_nco':
                        b = op['base']
                        word = sum((values[f'0x{b+off:08X}'] & 0xFFFF) << shift
                                   for off, shift in ((0x94, 32), (0x98, 16), (0x9C, 0)))
                        mask = (1 << 48) - 1
                        delta = min((word - op['expected']) & mask, (op['expected'] - word) & mask)
                        event(dict(kind='nco_check', operation=op, actual=f'0x{word:012X}', distance=delta))
                        if delta > op['modular_tolerance']:
                            raise RuntimeError('NCO readback outside exact4900 tolerance')
                        completed.append(op['operation_index'])
                        continue
                    # No control transaction IDs exist. Reject already-queued
                    # unsolicited/late data; never drain and continue a run.
                    if select.select([sock], [], [], 0)[0]:
                        stale, peer = sock.recvfrom(65535)
                        event(dict(kind='unexpected_queued_reply', peer=peer, payload_hex=stale.hex()))
                        raise RuntimeError('unexpected queued control traffic')
                    wire = op['wire_ascii'].encode('ascii')
                    event(dict(kind='send_reserved', operation=op, wire_hex=wire.hex()))
                    sends += 1
                    sent = sock.sendto(wire, PEER)
                    event(dict(kind='send_return', operation_index=op['operation_index'], sent=sent))
                    if sent != len(wire):
                        raise RuntimeError('short UDP control send')
                    needs_reply = op['kind'] == 'read' or 'expected_reply_hex' in op
                    if needs_reply:
                        data, peer = sock.recvfrom(65535)
                        replies += 1
                        event(dict(kind='reply', operation_index=op['operation_index'],
                                   peer=peer, payload_hex=data.hex()))
                        if peer != PEER or len(data) != 4:
                            raise RuntimeError('unexpected control reply peer/length')
                        if 'expected_reply_hex' in op and data.hex() != op['expected_reply_hex']:
                            raise RuntimeError('firmware version receipt mismatch')
                        if op['kind'] == 'read':
                            value = int.from_bytes(data, 'little')
                            values[op['address']] = value
                            check_read(op, value, last_value)
                            last_value = value
                    time.sleep(op.get('wait_after_ms', 0) / 1000)
                    completed.append(op['operation_index'])
        except (Exception, KeyboardInterrupt) as error:
            failure = f'{type(error).__name__}: {error}'
            event(dict(kind='STOP_NO_RETRY_NO_FURTHER_BOARD_COMMAND', error=failure))
    pin_failures = [name for name, expected in pins.items() if sha(name) != expected]
    diff_after = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    if hashlib.sha256(diff_after).hexdigest() != context['tracked_diff_sha256']:
        pin_failures.append('tracked git diff changed')
    result = dict(finished_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-started,
        status='PASS_CONFIG_ONLY' if failure is None and not pin_failures else 'STOPPED', error=failure,
        source_pin_failures=pin_failures, completed_operations=completed, sends=sends, replies=replies,
        latest_values={a: f'0x{v:08X}' for a, v in values.items()},
        no_automatic_retry_or_cleanup_writes=True,
        limits='No RF burst, SSB load, sample traffic, PSS, TLAST/grid or Host-decode validation; not root-cause closure')
    save_new(out / 'RESULT.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_CONFIG_ONLY' else 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute-config-only', action='store_true')
    args = parser.parse_args()
    p = load_plan()
    ops = build_ops(p)
    if args.execute_config_only:
        if json.loads((HERE / 'OPS.json').read_text()) != ops:
            raise RuntimeError('prospective operation plan changed')
        return execute(p, ops)
    # Default never opens a socket. Serialize the entire prospective sequence.
    check_read(dict(stage='test', address='test', mask=0x7F, expected=0), 0, None)
    for bad in (1, 4, 8, 16, 32, 64):
        try:
            check_read(dict(stage='test', address='test', mask=0x7F, expected=0), bad, None)
        except RuntimeError:
            pass
        else:
            raise RuntimeError('disabled-state validator failed')
    save_new(HERE / 'OPS.json', ops)
    validation = dict(offline_only=True, plan_sha256=PLAN_SHA, operations=len(ops),
        commands=sum(o['kind'] == 'command' for o in ops),
        reads=sum(o['kind'] == 'read' for o in ops), socket_operations=0,
        no_arm_payload_ssb_enable1=True, source_pins_verified=True)
    save_new(HERE / 'VALIDATION.json', validation)
    print(json.dumps(validation, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
