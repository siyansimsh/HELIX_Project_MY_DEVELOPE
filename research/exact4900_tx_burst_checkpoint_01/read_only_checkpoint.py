#!/usr/bin/env python3
"""One bounded readReg-only cold-state checkpoint; no RF/setup/reset commands."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PEER = ('192.168.5.128', 10000)
LOCAL = ('192.168.5.1', 10000)
REGISTERS = (
    ('TX OFDM R0', 0xB000B000), ('TX OFDM R1', 0xB000B004),
    ('TX upsample IFS', 0xB000C000), ('TX upsample BW', 0xB000C004),
    ('RX filter BW', 0xB0005000), ('RX SSB delay', 0xB0009000),
    ('RX SSB BW/slot', 0xB0009004), ('RX OFDM R0', 0xB0007000),
    ('RX OFDM R1', 0xB0007004),
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def command(address):
    if address not in {a for _, a in REGISTERS}:
        raise ValueError('address outside fixed configuration-only whitelist')
    return f'readReg 0x{address:08X}  \n'.encode('ascii')


def save_new(name, value):
    with (HERE / name).open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--execute-read-only', action='store_true')
    args = ap.parse_args()
    if not args.execute_read_only:
        # Offline protocol/whitelist checks; no socket creation.
        if command(0xB000B000) != b'readReg 0xB000B000  \n':
            raise RuntimeError('Host wire format mismatch')
        try:
            command(0)
        except ValueError:
            pass
        else:
            raise RuntimeError('whitelist not enforced')
        print(json.dumps({'offline_checks_pass': True, 'max_read_requests': 18,
                          'rf_tx': 0, 'configuration_or_reset_commands': 0}))
        return
    paths = [Path(__file__), ROOT / 'lib/cmd_manager.cpp', ROOT / 'include/defines.h',
             ROOT / 'arm_baremetal_app/cmd_parser.c', ROOT / 'arm_baremetal_app/udp_driver.c',
             ROOT / 'sdimage/BOOT_directrf_with_pmufw.bin',
             ROOT / 'research/helix_idle_ofdm_grid_replay/SHA256SUMS']
    changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=ROOT, text=True).splitlines()
    paths += [ROOT / p for p in changed]
    pins = {str(p): sha(p) for p in paths}
    context = dict(started_utc=datetime.now(timezone.utc).isoformat(),
        purpose='snapshot current configuration, NOT RF burst or campaign acceptance',
        owner_attestation='board powered, application ready, existing 4.9 GHz conducted wiring unchanged',
        independent_rf_instrument='owner replied none; physical RF burst validation unavailable',
        boot_identity='existing host golden is pinned; active SD bytes not independently read',
        peer=PEER, local=LOCAL, max_read_requests=18, timeout_per_request_seconds=0.5,
        no_retries=True, no_initPlatform=True, no_setup_reset_enable_load_arm_or_tx=True,
        source_pins=pins, tracked_changed_paths=changed)
    save_new('CONTEXT.json', context)
    values, failure, requests = [], None, 0
    with (HERE / 'read_transactions.jsonl').open('x') as log:
        def event(value):
            log.write(json.dumps(value) + '\n')
            log.flush()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                # No reuse-port, wildcard peer, datagram injection or packet-data socket.
                sock.bind(LOCAL)
                sock.setblocking(False)
                try:
                    stale, source = sock.recvfrom(65535)
                except BlockingIOError:
                    pass
                else:
                    event(dict(kind='unexpected_before_first_request', source=source, payload_hex=stale.hex()))
                    raise RuntimeError('fresh control socket already has traffic; stop without sending')
                sock.settimeout(0.5)
                for pass_number in (1, 2):
                    for name, address in REGISTERS:
                        wire = command(address)
                        event(dict(kind='request_reserved', pass_number=pass_number, name=name,
                                   address=f'0x{address:08X}', wire_hex=wire.hex(), monotonic_ns=time.monotonic_ns()))
                        requests += 1
                        sent = sock.sendto(wire, PEER)
                        if sent != len(wire):
                            raise RuntimeError('short control send')
                        reply, source = sock.recvfrom(65535)
                        event(dict(kind='reply', source=source, payload_hex=reply.hex(), monotonic_ns=time.monotonic_ns()))
                        if source != PEER or len(reply) != 4:
                            raise RuntimeError('unexpected control reply peer or length')
                        value = int.from_bytes(reply, 'little')
                        values.append(dict(pass_number=pass_number, name=name, address=f'0x{address:08X}',
                                           value=f'0x{value:08X}', decimal=value))
        except Exception as error:
            failure = f'{type(error).__name__}: {error}'
            event(dict(kind='STOP_NO_RETRY', error=failure))
    before = {r['address']: r for r in values if r['pass_number'] == 1}
    after = {r['address']: r for r in values if r['pass_number'] == 2}
    stable = len(before) == len(after) == len(REGISTERS) and all(before[a]['value'] == after[a]['value'] for a in before)
    pin_failures = [p for p, expected in pins.items() if sha(Path(p)) != expected]
    result = dict(finished_utc=datetime.now(timezone.utc).isoformat(), status='complete' if failure is None else 'stopped',
                  read_requests=requests, replies=len(values), values=values, stable_across_two_reads=stable,
                  error=failure, source_pin_failures=pin_failures, rf_payload_transmissions=0,
                  init_reset_setup_enable_load_or_arm_commands=0,
                  limitation='register state only; not RF frequency/power, PSS, packet completion or deployed RTL identity')
    save_new('RESULT.json', result)
    print(json.dumps(result, indent=2))
    if failure or pin_failures or not stable:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
