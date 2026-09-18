#!/usr/bin/env python3
"""Fixed read-only discrimination after run_001 stopped; never resume config."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import select
import socket
import time

HERE = Path(__file__).resolve().parent
LOCAL = ('192.168.5.1', 10000)
PEER = ('192.168.5.128', 10000)
ADDRESSES = {
    'TX_OFDM_R0': 0xB000B000, 'RFDC_TILES': 0xB00C00A0,
    'GPIO_DATA0': 0xFF0A0040, 'GPIO_DATA3': 0xFF0A004C,
    'GPIO_DIRM3': 0xFF0A02C4, 'GPIO_OEN3': 0xFF0A02C8,
    'GPIO_INPUT3_NOT_OUTPUT_LATCH': 0xFF0A006C,
}
ORDER = list(ADDRESSES) + list(reversed(ADDRESSES)) + ['TX_OFDM_R0', 'RFDC_TILES']


def save(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--execute-read-only', action='store_true')
    args = ap.parse_args()
    if not args.execute_read_only:
        print(json.dumps(dict(offline_only=True, max_reads=len(ORDER),
            commands=[f'readReg 0x{ADDRESSES[k]:08X}  \n' for k in ORDER],
            no_configuration_reset_trigger_load_or_payload=True), indent=2))
        return 0
    out = HERE / 'gpio_readback_001'
    out.mkdir(exist_ok=False)
    pins = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [
        Path(__file__), HERE / 'run_001/RESULT.json', HERE / 'run_001/transactions.jsonl',
        HERE / 'network.trace', HERE.parents[1] / 'sdimage/BOOT_directrf_with_pmufw.bin']}
    save(out / 'CONTEXT.json', dict(started_utc=datetime.now(timezone.utc).isoformat(),
        source_pins=pins, order=ORDER, addresses={n: f'0x{a:08X}' for n, a in ADDRESSES.items()},
        maximum_reads=len(ORDER), local=LOCAL, peer=PEER, no_retries=True,
        authority='User said continue after the original stop; read-only diagnostic, not config resume',
        purpose='Discriminate GPIO latch word from input and independent PL/RFDC values; no writes',
        note='DATA3=input-independent output latch; DATA0 upper6bits documented reservedzero; INPUT3 is not output loopback'))
    values, failure, sends = [], None, 0
    with (out / 'transactions.jsonl').open('x') as log:
        def event(record):
            record['monotonic_ns'] = time.monotonic_ns()
            log.write(json.dumps(record) + '\n')
            log.flush()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.bind(LOCAL)
                sock.settimeout(0.5)
                start = time.monotonic()
                for index, name in enumerate(ORDER):
                    if time.monotonic() - start > 15:
                        raise RuntimeError('read-only diagnostic time limit')
                    if select.select([sock], [], [], 0)[0]:
                        data, peer = sock.recvfrom(65535)
                        event(dict(kind='unexpected_pending', payload_hex=data.hex(), peer=peer))
                        raise RuntimeError('unexpected queued traffic')
                    address = ADDRESSES[name]
                    wire = f'readReg 0x{address:08X}  \n'.encode()
                    event(dict(kind='send_reserved', index=index, name=name,
                               address=f'0x{address:08X}', wire_hex=wire.hex()))
                    sends += 1
                    if sock.sendto(wire, PEER) != len(wire):
                        raise RuntimeError('short send')
                    data, peer = sock.recvfrom(65535)
                    event(dict(kind='reply', index=index, peer=peer, payload_hex=data.hex()))
                    if peer != PEER or len(data) != 4:
                        raise RuntimeError('reply peer or size mismatch')
                    values.append(dict(index=index, name=name, address=f'0x{address:08X}',
                                       value=f'0x{int.from_bytes(data,"little"):08X}'))
                if select.select([sock], [], [], 0)[0]:
                    data, peer = sock.recvfrom(65535)
                    event(dict(kind='unexpected_final_pending', payload_hex=data.hex(), peer=peer))
                    raise RuntimeError('extra queued reply after final read')
        except (Exception, KeyboardInterrupt) as error:
            failure = f'{type(error).__name__}: {error}'
            event(dict(kind='STOP_NO_RETRY', error=failure))
    pin_failures = [name for name, expected in pins.items()
                    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected]
    grouped = {n: [r['value'] for r in values if r['name'] == n] for n in ADDRESSES}
    result = dict(finished_utc=datetime.now(timezone.utc).isoformat(), error=failure,
        status='READS_COMPLETE_NO_CONFIGURATION' if failure is None else 'STOPPED',
        sends=sends, replies=len(values), values=values, grouped=grouped,
        stable={n: len(v) >= 2 and len(set(v)) == 1 for n, v in grouped.items()},
        source_pin_failures=pin_failures, writes_resets_loads_triggers_payloads=0,
        interpretation='No control state repaired or configuration resumed; register evidence only')
    save(out / 'RESULT.json', result)
    print(json.dumps(result, indent=2))
    return 2 if failure or pin_failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
