"""Offline P3 board emulator for the continuous session (no hardware, loopback only).

Register file: seeded from the 11/11 P3 UART session (every Address/Value line,
pinned SHA), then overwritten by writeReg. Behaviour modelled from the deployed
P3 firmware/RTL as observed on 11/11:
  * 0xB000A000: [31:16] = last control write (bit30 TX, bit31 RX trigger),
    bit0 TX transfer_completed: cleared by the TX trigger edge and by
    HARD_RESET_TX (initPlatform, changeTXsplit), set when the TX transfer ends.
  * 0xB000C00C: 0xD3 signature, bit16 permit (armed), four 4-bit counters
    (commit/release/start/complete) that wrap modulo 16; arm/disarm clears them.
  * RF loopback: a completed TX produces one RX window if RX is enabled at
    output time; windows queue (controlled buffer) and triggerRX drains one.
    enableRX 0 pulses HARD_RESET_RX and flushes queued windows.
The emulator is evidence for Host control flow only, never RF behaviour.
"""
from __future__ import annotations
from collections import Counter, deque
import hashlib
from pathlib import Path
import re
import selectors
import socket
import struct
import threading
import time
from ...storage import REPO, atomic_json, sha256
from ..models import identity_rx

UART_SEED = REPO/'results/p3_mp4_30s_conducted_20261111_003/operators/P3MOV_bf67d7cb66a0_A10_R1/UART_CURRENT_SESSION.log'
UART_SEED_SHA = '60c8b6b6e6ad5195084e39dcb29c9013d09826130eda93c663c02592765d355e'
GRID = 97440
SM, P3_KEY, P3_STATUS = 0xB000A000, 0xB000C008, 0xB000C00C
ARM_KEY = 0x50330001
RF_AIRTIME_S = 123776/245.76e6


def seed_registers() -> dict[int, int]:
    if sha256(UART_SEED) != UART_SEED_SHA:
        raise ValueError('11/11 UART seed changed')
    text = re.sub(r'\s+', '', UART_SEED.read_text(errors='replace'))
    table = {}
    for address, value in re.findall(r'Address:([0-9A-F]{8})Value:(\d+)', text):
        table[int(address, 16)] = int(value) & 0xFFFFFFFF
    # Per-transaction state is modelled, never seeded.
    for a in (SM, P3_KEY, P3_STATUS):
        table.pop(a, None)
    return table


class P3BoardEmulator:
    def __init__(self, root: Path, *, rx_source='identity', replay_raw: bytes | None = None, faults=None):
        if rx_source not in ('identity', 'replay'):
            raise ValueError('rx_source must be identity or replay')
        if rx_source == 'replay' and (replay_raw is None or len(replay_raw) != GRID):
            raise ValueError('replay requires one 97,440-byte raw grid')
        self.root, self.rx_source, self.replay_raw = Path(root), rx_source, replay_raw
        self.faults = dict(faults or {})
        self.sockets = {}
        for name in ('control', 'data', 'metadata'):
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8*1024*1024)
            s.bind(('127.0.0.1', 0)); s.setblocking(False)
            self.sockets[name] = s
        self.ports = {k: s.getsockname()[1] for k, s in self.sockets.items()}
        self.selector = selectors.DefaultSelector()
        for name, s in self.sockets.items():
            self.selector.register(s, selectors.EVENT_READ, name)
        self.registers = seed_registers()
        self.sm_control = 0; self.tx_done_bit = 0; self.rx_done_bit = 0
        self.stamps = deque()
        self.window_seq = 0
        self.lost_stamps = 0
        self.remaining_copies = 0
        self.burst = False
        self.drain_count = 0
        self.drain_sent = 0
        self.drain_deadline = None
        self.rx_witness = {}
        self.armed = False; self.counters = [0, 0, 0, 0]  # commit, release, start, complete
        self.busy_until = None; self.rx_enabled = False; self.rx_queue = deque(); self.rx_pending = 0
        self.tx_buffer = None; self.tx_expected = 0; self.ssb_remaining = 0
        self.clients = {}; self.commands = Counter(); self.events = []; self.tx_rows = []; self.rx_rows = []
        self.error = None; self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, name='p3-board-emulator', daemon=True)

    # ---- lifecycle ----
    def __enter__(self):
        self.thread.start(); return self

    def __exit__(self, *_):
        self.stop_event.set(); self.thread.join(timeout=5)
        self.selector.close()
        for s in self.sockets.values():
            s.close()
        atomic_json(self.root/'P3_EMULATOR_RECEIPT.json', dict(
            schema='HELIX_P3_BOARD_EMULATOR_RECEIPT_V1', scope='OFFLINE_EMULATOR_NOT_RF',
            rx_source=self.rx_source, faults=self.faults, commands=dict(self.commands), tx=self.tx_rows,
            rx=self.rx_rows, synthetic_window_witness=self.rx_witness, lost_stamps=self.lost_stamps, events=self.events[-2000:], error=self.error, rx_enabled_after=self.rx_enabled,
            seed=dict(path=str(UART_SEED), sha256=UART_SEED_SHA), hardware_accessed=False, rf_operations=0))
        if self.thread.is_alive():
            raise RuntimeError('emulator thread failed to stop')

    @property
    def shim_map(self) -> str:
        return f"{self.ports['control']},{self.ports['data']},{self.ports['metadata']}"

    def event(self, name, **fields):
        self.events.append(dict(event=name, t_ns=time.monotonic_ns(), **fields))

    # ---- protocol loop ----
    def _run(self):
        try:
            while not self.stop_event.is_set():
                self._tick()
                for key, _ in self.selector.select(0.0002):
                    data, address = key.fileobj.recvfrom(65536)
                    self.clients[key.data] = address
                    if key.data == 'control':
                        self._control(data, address)
                    elif key.data == 'data':
                        self._data(data)
                    else:
                        raise ValueError('unexpected metadata traffic')
        except Exception as exc:
            self.error = f'{type(exc).__name__}: {exc}'
            self.stop_event.set()

    def reply(self, value):
        self.sockets['control'].sendto(struct.pack('<I', value & 0xFFFFFFFF), self.clients['control'])

    def _status(self):
        ordinal = self.commands['triggerTX']
        if self.faults.get('p3_fault_at_tx') == ordinal and ordinal:
            return 0xD3000000 | (1 << 20)
        c = self.counters
        busy = 1 if self.busy_until is not None else 0
        return 0xD3000000 | (busy << 17) | ((1 if self.armed else 0) << 16) | \
            ((c[0] & 15) << 12) | ((c[1] & 15) << 8) | ((c[2] & 15) << 4) | (c[3] & 15)

    def _hard_reset_tx(self):
        self.tx_done_bit = 0

    def _hard_reset_rx(self):
        self.rx_done_bit = 0; self.rx_queue.clear(); self.event('RX_FLUSH')

    def _control(self, data, address):
        if self.ssb_remaining:
            self.ssb_remaining -= len(data)
            if self.ssb_remaining < 0:
                raise ValueError('SSB overrun')
            return
        words = data.rstrip(b'\0').decode('ascii').split()
        command, args = words[0], words[1:]
        self.commands[command] += 1
        if command == 'initPlatform':
            self._hard_reset_tx(); self._hard_reset_rx(); self.reply(0x00302e31)
        elif command == 'writeReg':
            a, v = int(args[0], 16), int(args[1]) & 0xFFFFFFFF
            if a == P3_KEY:
                if v not in (0, ARM_KEY):
                    raise ValueError('invalid arm key')
                self.armed = v == ARM_KEY; self.counters = [0, 0, 0, 0]
            if a == 0xB000C010:
                self.registers[0xB000C018] = v
            if a == 0xB0009020 and v & 1 and self.stamps:
                self.event('STAMP_POP', completed_rx=len(self.rx_rows))
                self.stamps.popleft()
            self.registers[a] = v
        elif command == 'readReg':
            a = int(args[0], 16)
            if self.faults.get('lost_status_reply_at_tx') == self.commands['triggerTX'] and a == P3_STATUS \
                    and self.commands['triggerTX']:
                return
            if a == SM:
                self.reply((self.sm_control << 16) | (self.rx_done_bit << 1) | self.tx_done_bit)
            elif a == 0xB000C014:
                self.reply(self.counters[3])
            elif a == 0xB0009010:
                self.reply(int(bool(self.stamps)))
            elif a in (0xB0009014, 0xB0009018, 0xB000901c):
                seq, tick = self.stamps[0] if self.stamps else (0, 0)
                self.reply({0xB0009014:seq, 0xB0009018:tick, 0xB000901c:tick >> 32}[a])
            elif a == 0xB0009024:
                self.reply(self.lost_stamps)
            elif a == P3_STATUS:
                self.reply(self._status())
            else:
                self.reply(self.registers.get(a, 0))
        elif command == 'enableRX':
            self.rx_enabled = bool(int(args[0]))
            if not self.rx_enabled:
                self._hard_reset_rx()
        elif command == 'changeTXsplit':
            self._hard_reset_tx()
            if int(args[0]) == 4:  # MI2<-SI0, MI3<-SI3, others disabled (11/11 readback)
                for a in (0xB0011040, 0xB0011044, 0xB0011050, 0xB0011054):
                    self.registers[a] = 0x80000000
                self.registers[0xB0011048], self.registers[0xB001104C] = 0, 3
        elif command == 'changeRXsplit':
            self._hard_reset_rx()
        elif command == 'triggerTX':
            if self.tx_buffer is not None:
                raise ValueError('triggerTX before preceding TX data completed')
            self.tx_expected = int(args[0])
            if self.tx_expected != GRID:
                raise ValueError('TX length is not one grid')
            self.reply(16)
            self.sm_control = 0x4000; self.tx_done_bit = 0  # firmware: ctrl=0, size, bit30 (edge clears bit0)
            self.tx_buffer = bytearray()
        elif command == 'drain':
            count = int(args[0])
            if not 2 <= count <= 256 or self.tx_buffer is None or self.drain_deadline is not None:
                raise ValueError('drain requires a prepared TX and a finite count')
            self.drain_count, self.drain_sent = count, 0
            self.rx_pending = count
            self.drain_deadline = time.monotonic() + 0.025
            self.event('DRAIN_READY', count=count)
            if self.faults.get('no_first_rx_edge'):
                self._finish_drain(timeout=True)
            else:
                self.reply(0xd4a00000 | count)
        elif command == 'triggerRX':
            if int(args[0]) != GRID:
                raise ValueError('RX length is not one grid')
            self.reply(16)
            self.sm_control = 0x8000; self.rx_done_bit = 0; self.rx_pending += 1
            self._serve_rx()
        elif command == 'loadSSB':
            self.ssb_remaining = int(args[0]); self.reply(16)
        elif command in ('configUDPServer', 'setNyquistZone', 'setNCOfreq', 'setQMCsettings', 'setFreezeCal'):
            pass
        else:
            raise ValueError('unmodeled command ' + command)

    def _data(self, data):
        if self.tx_buffer is None:
            raise ValueError('TX data without triggerTX')
        self.tx_buffer.extend(data)
        if len(self.tx_buffer) > GRID:
            raise ValueError('TX data overrun')
        if len(self.tx_buffer) == GRID:
            payload = bytes(self.tx_buffer); self.tx_buffer = None
            self.tx_done_bit = 1
            self.counters[0] += 1; self.counters[1] += 1; self.counters[2] += 1
            self.remaining_copies = max(1,self.registers.get(0xB000C010,0))
            self.burst = self.remaining_copies > 1
            self.busy_until = (time.monotonic() + RF_AIRTIME_S, payload)
            self.tx_rows.append(dict(ordinal=self.commands['triggerTX'], sha256=hashlib.sha256(payload).hexdigest(),
                                     rx_enabled_at_trigger=self.rx_enabled))

    def _tick(self):
        if self.drain_deadline is not None and time.monotonic() >= self.drain_deadline:
            self._finish_drain(timeout=True)
        if self.busy_until is not None and time.monotonic() >= self.busy_until[0]:
            due, payload = self.busy_until
            self.remaining_copies -= 1
            self.busy_until = None
            if self.remaining_copies:
                self.counters[1] += 1
                self.counters[2] += 1
                self.busy_until = (due + RF_AIRTIME_S, payload)
            self.counters[3] += 1
            ordinal = self.commands['triggerTX']
            slot = self.counters[3]
            if (self.rx_enabled and self.faults.get('missing_rx_window_at_tx') != ordinal
                    and slot not in self.faults.get('miss_window_slots', ())):
                raw = identity_rx(payload) if self.rx_source == 'identity' else self.replay_raw
                if self.burst:
                    self.window_seq += 1
                    seq = self.window_seq
                    tick = (1 << 32) - 123776 + slot*123776
                    # Independent simulated RF event: input carries an identifiable word
                    # outside the DMRS symbol. Host sees only untagged IQ datagrams.
                    raw = struct.pack('<I', seq) + raw[4:]
                    self.rx_witness[seq] = dict(tick=tick,raw_sha256=hashlib.sha256(raw).hexdigest())
                    if self.faults.get('lose_stamp_seq') == seq or len(self.stamps)>=257:
                        self.lost_stamps += 1
                    else:
                        self.stamps.append((seq + int(seq == self.faults.get('bad_stamp_seq')), tick))
                if not (self.burst and self.faults.get('drop_grid_seq')==self.window_seq):
                    self.rx_queue.append((ordinal, raw))
                if self.faults.get('spurious_rx_window_at_tx') == ordinal:
                    self.rx_queue.append((-ordinal, bytes(GRID)))
            self._serve_rx()

    def _serve_rx(self):
        while self.rx_pending and self.rx_queue:
            self.rx_pending -= 1
            ordinal, raw = self.rx_queue.popleft()
            packets = [raw[i:i+8192] for i in range(0, GRID, 8192)]
            if self.faults.get('drop_datagram_at_tx') == ordinal:
                packets = packets[:-1]
            for p in packets:
                self.sockets['data'].sendto(p, self.clients['data'])
            self.rx_done_bit = 1
            self.rx_rows.append(dict(tx_ordinal=ordinal, sha256=hashlib.sha256(raw).hexdigest(), datagrams=len(packets)))
            if self.drain_deadline is not None:
                self.drain_sent += 1
                self.drain_deadline = time.monotonic() + 0.025
                if self.drain_sent == self.drain_count:
                    self._finish_drain(timeout=False)

    def _finish_drain(self, *, timeout):
        self.drain_deadline = None
        self.rx_pending = 0
        if self.faults.get('observe_raw_before_terminal'):
            raw = self.root/'p3_run/engine/raw'
            self.event('RAW_BEFORE_TERMINAL', count=len(list(raw.glob('Packet_*.bin'))))
        self.event('DRAIN_TERMINAL', sent=self.drain_sent, timeout=timeout)
        if self.faults.get('drop_terminal'):
            return
        if self.faults.get('invalid_terminal'):
            self.reply(0xdeadbeef)
            return
        count = self.faults.get('wrong_drain_count', self.drain_sent)
        self.reply(0xd4d00000 | (int(timeout) << 16) | count)
