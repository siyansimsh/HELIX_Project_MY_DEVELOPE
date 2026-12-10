"""Read or set the A2 RX tracking CSR between sessions, with readback (operator only).

Register map (SSB AXI-Lite 0xB0009000, src/rtl/rx_tracking/ssb_overlay.patch, a2_config_link.vhd):
  0x00 R0        SSB delay; the RF side keeps R0[13:0]
  0x04 R1        SSB mode/length; the RF side keeps R1[16:0]
  0x28 TRACK_CFG [0] enable, [2:1] K-1. Reset 0x2 = OFF, K=2. Readback is the AXI shadow.
  0x2C STATE     [2:0] configuration applied in the RF domain, [4:3] tracker state,
                 [7:5] miss streak, [8] cadence fault. Reset 0x002.
  0x30 COUNT     [31:16] losses, [15:0] misses
  0x34 OFFSET    [31:16] late, [15:0] early
The RF side applies the requested value only while TX is idle and the packet path is
idle, and clears enable unless R1[16:0] == 30945 and R0[13:0] <= 16379 (csr_002).

Uses the same text commands as the native session on UDP 10000. Run it only when no
session holds the port; bind fails otherwise. It writes only TRACK_CFG.
"""
import argparse
import json
from pathlib import Path
import socket
import sys
import time

BASE = 0xB0009000
R0, R1, CFG, STATE, COUNT, OFFSET = (BASE + o for o in (0x00, 0x04, 0x28, 0x2C, 0x30, 0x34))
NAMES = {R0: 'R0', R1: 'R1', CFG: 'TRACK_CFG', STATE: 'TRACK_STATE', COUNT: 'TRACK_COUNT', OFFSET: 'TRACK_OFFSET'}
NOMINAL_R1, MAX_R0 = 30945, 16379
TRACKER_STATES = {0: 'DISABLED', 1: 'SEARCH', 2: 'TRACKING', 3: 'PACKET_BUSY'}


def cfg_value(mode, k):
    return (1 if mode == 'on' else 0) | (k - 1) << 1


def decode_cfg(v):
    return dict(enable=bool(v & 1), k=((v >> 1) & 3) + 1)


def decode(values):
    out = {}
    if CFG in values:
        out['requested'] = decode_cfg(values[CFG] & 7)
    if STATE in values:
        v = values[STATE]
        out['applied'] = decode_cfg(v & 7)
        out['tracker_state'] = TRACKER_STATES[(v >> 3) & 3]
        out['miss_streak'] = (v >> 5) & 7
        out['cadence_fault'] = bool(v >> 8 & 1)
    if COUNT in values:
        out['misses'], out['losses'] = values[COUNT] & 0xFFFF, values[COUNT] >> 16
    if OFFSET in values:
        out['early'], out['late'] = values[OFFSET] & 0xFFFF, values[OFFSET] >> 16
    if R0 in values and R1 in values:
        out['profile_nominal'] = (values[R1] & 0x1FFFF) == NOMINAL_R1 and (values[R0] & 0x3FFF) <= MAX_R0
    return out


class Board:
    def __init__(self, host, board, port, timeout):
        self.log = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(timeout)
        self.sock.bind((host, port))
        self.sock.connect((board, port))

    def close(self):
        self.sock.close()

    def read(self, address):
        command = f'readReg 0x{address:08X}  \n'
        self.sock.send(command.encode())
        reply = self.sock.recv(65535)
        if len(reply) != 4:
            raise ValueError(f'{NAMES.get(address, hex(address))}: expected one response word')
        value = int.from_bytes(reply, 'little')
        self.log.append(dict(unix_ns=time.time_ns(), op='read', name=NAMES.get(address), address=f'0x{address:08X}',
                             value=f'0x{value:08X}'))
        return value

    def write(self, address, value):
        command = f'writeReg 0x{address:08X} {value}  \n'
        self.sock.send(command.encode())
        self.log.append(dict(unix_ns=time.time_ns(), op='write', name=NAMES.get(address), address=f'0x{address:08X}',
                             value=f'0x{value:08X}'))


def scan(board, addresses):
    return {a: board.read(a) for a in addresses}


ALL = (R0, R1, CFG, STATE, COUNT, OFFSET)


def run(a):
    out = a.output.resolve()
    if out.exists() or not out.parent.is_dir():
        raise SystemExit('output must be a new file in an existing directory')
    receipt = dict(schema='A2_TRACK_CSR_V1', action=a.action, board=f'{a.board}:{a.port}', started_ns=time.time_ns())
    reasons = []
    board = Board(a.host, a.board, a.port, a.timeout)
    try:
        before = scan(board, ALL)
        receipt['before'] = decode(before)
        if a.action == 'set':
            value = cfg_value(a.mode, a.k)
            receipt['written'] = dict(address=f'0x{CFG:08X}', value=value, **decode_cfg(value))
            board.write(CFG, value)
            if board.read(CFG) != value:
                reasons.append('TRACK_CFG readback differs (not an A2 image, or the write was lost)')
            expected = value
        elif a.expect:
            expected = cfg_value(a.expect, a.k)
        else:
            expected = None
        if expected is not None:
            receipt['expected'] = decode_cfg(expected)
            # The RF side applies the value through the configuration link; allow it a few reads.
            for _ in range(a.polls):
                after = scan(board, ALL)
                if after[STATE] & 7 == expected:
                    break
                time.sleep(a.poll_interval)
            receipt['after'] = decode(after)
            if after[CFG] & 7 != expected:
                reasons.append('TRACK_CFG is not the expected value')
            if after[STATE] & 7 != expected:
                why = '' if decode(after)['profile_nominal'] or not expected & 1 else \
                      ' (R0/R1 are not the LOW profile 10392/30945, so enable is cleared)'
                reasons.append('the RF side did not apply the expected value' + why)
        else:
            receipt['after'] = decode(scan(board, ALL))
    finally:
        board.close()
    receipt.update(verdict=('FAIL' if reasons else 'PASS') if expected is not None else 'INFO',
                   reasons=reasons, transactions=board.log, finished_ns=time.time_ns())
    with out.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')
    return receipt


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', choices=('read', 'set'))
    p.add_argument('--mode', choices=('off', 'on'), help='set: OFF or ON')
    p.add_argument('--expect', choices=('off', 'on'), help='read: compare TRACK_CFG and the applied value')
    p.add_argument('--k', type=int, choices=(1, 2, 3, 4), default=2, help='consecutive misses before a loss (reset 2)')
    p.add_argument('--output', type=Path, required=True, help='new receipt JSON')
    p.add_argument('--host', default='192.168.5.1')
    p.add_argument('--board', default='192.168.5.128')
    p.add_argument('--port', type=int, default=10000)
    p.add_argument('--timeout', type=float, default=2.0)
    p.add_argument('--polls', type=int, default=10)
    p.add_argument('--poll-interval', type=float, default=0.05)
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    if (a.action == 'set') != (a.mode is not None) or (a.action == 'set' and a.expect) or a.polls < 1:
        p.error('set needs --mode; read takes only --expect; --polls >= 1')
    r = run(a)
    print(r['verdict'], json.dumps(r['after']), *r['reasons'], flush=True)
    return 1 if r['verdict'] == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())
