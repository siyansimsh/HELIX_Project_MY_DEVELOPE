"""HRC1 candidate with explicit endpoint/lifetime and one absolute deadline.

Only literal loopback is enabled. No legacy-SDK fallback, base address or RF API.
The echoed identities come from the service; AXI itself does not echo addresses.
One actor shares the transaction sequence across all logical register windows.
"""
from dataclasses import dataclass, asdict
import copy
import select
import socket
import struct
import time

from .rxr1_control import Reply, ControlError

WIRE = struct.Struct('<4sHHQQQIIIIIIII')
MAX64 = (1 << 64) - 1


@dataclass(frozen=True)
class Binding:
    peer: tuple
    instance: int
    session: int
    scope: str = 'HOST_LOOPBACK_MODEL'

    def validate(self):
        if self.scope != 'HOST_LOOPBACK_MODEL':
            raise ControlError('RPC_PHYSICAL_BACKEND_NOT_QUALIFIED')
        if (type(self.peer) is not tuple or len(self.peer) != 2 or self.peer[0] != '127.0.0.1'
                or type(self.peer[1]) is not int or not 1 <= self.peer[1] <= 65535):
            raise ControlError('RPC_LITERAL_LOOPBACK_REQUIRED')
        if any(type(v) is not int or not 1 <= v <= MAX64 for v in [self.instance, self.session]):
            raise ControlError('RPC_EXPLICIT_LIFETIME_REQUIRED')


class Client:
    def __init__(self, binding, *, clock=None, stop=None):
        binding.validate()
        self.binding = binding
        self.clock = clock or (lambda: time.monotonic_ns() // 1000)
        self.stop = stop or (lambda: False)
        self.sequence = 0
        self.first_error = self.attempt = self.last_time = None
        self.busy = self.closed = False
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.socket.bind(('127.0.0.1', 0))
            self.socket.connect(binding.peer)
            self.socket.setblocking(False)
        except BaseException:
            self.socket.close()
            raise

    def __copy__(self):
        raise ControlError('RPC_OWNER_NOT_COPYABLE')

    def __deepcopy__(self, memo):
        return self.__copy__()

    def close(self):
        self.closed = True
        self.socket.close()

    def trace(self):
        return copy.deepcopy(dict(binding=asdict(self.binding), sequence=self.sequence,
            first_error=self.first_error, attempt=self.attempt, closed=self.closed))

    def channel(self, window):
        if type(window) is not int or window not in [1, 2, 3]:
            raise ControlError('RPC_WINDOW')
        return lambda kind, offset, value, deadline: self.exchange(window, kind, offset, value, deadline)

    def _now(self):
        now = self.clock()
        if type(now) is not int or now < 0 or self.last_time is not None and now < self.last_time:
            raise ControlError('RPC_CLOCK_REGRESSED')
        self.last_time = now
        return now

    def _ready(self, deadline):
        if self.first_error:
            raise ControlError(self.first_error)
        if self.stop():
            raise ControlError('STOPPED_BY_REQUEST')
        remaining = deadline - self._now()
        if self.first_error:
            raise ControlError(self.first_error)
        if remaining <= 0:
            raise ControlError('RPC_DEADLINE')
        return remaining

    def exchange(self, window, kind, offset, value, deadline):
        if self.first_error:
            raise ControlError(self.first_error)
        if self.busy:
            self.first_error = 'RPC_REENTRY'
            raise ControlError(self.first_error)
        self.busy = True
        self.attempt = dict(request_hex=None, reply_hex=None, send_attempted=False, sent=False, response_received=False,
                            write_may_have_executed=False, error=None, operation=kind)
        try:
            if self.closed:
                raise ControlError('RPC_CLOSED')
            if (type(window) is not int or window not in [1, 2, 3] or kind not in ['R', 'W']
                    or type(offset) is not int or not 0 <= offset < 4096 or offset % 4
                    or type(value) is not int or not 0 <= value <= 0xffffffff
                    or kind == 'R' and value or type(deadline) is not int):
                raise ControlError('RPC_ARGUMENT')
            remaining = self._ready(deadline)
            if remaining > 25000:
                raise ControlError('RPC_BUDGET_EXCEEDS_25MS')
            if self.sequence == MAX64:
                raise ControlError('RPC_SEQUENCE_EXHAUSTED')
            # Any queued reply is stale input; do not drain it into a new command.
            try:
                stale, _, flags, _ = self.socket.recvmsg(65)
            except BlockingIOError:
                pass
            else:
                self.attempt.update(stale_hex=stale.hex(), stale_flags=flags)
                raise ControlError('RPC_STALE_REPLY_BEFORE_SEND')
            self.sequence += 1
            wire = WIRE.pack(b'HRC1', 1, 1 if kind == 'R' else 2,
                self.binding.instance, self.binding.session, self.sequence, window, offset,
                value, 0 if kind == 'R' else 15, self._ready(deadline), 0, 0, 0)
            self.attempt.update(request_hex=wire.hex(), started_us=self._now(), deadline_us=deadline)
            # No retry, including EAGAIN: an uncertain datagram is never resent.
            self.attempt.update(send_attempted=True, write_may_have_executed=kind == 'W')
            if self.socket.send(wire) != len(wire):
                raise ControlError('RPC_SHORT_SEND')
            self.attempt['sent'] = True
            while True:
                remaining = self._ready(deadline)
                readable, _, _ = select.select([self.socket], [], [], min(remaining, 5000) / 1e6)
                if readable:
                    try:
                        reply, _, flags, peer = self.socket.recvmsg(65)
                    except BlockingIOError:
                        continue
                    break
            self.attempt.update(reply_hex=reply.hex(), response_received=True,
                                returned_us=self._now(), flags=flags, peer=list(peer))
            if flags & socket.MSG_TRUNC or len(reply) != WIRE.size:
                raise ControlError('RPC_REPLY_LENGTH')
            fields = WIRE.unpack(reply)
            self.attempt['decoded_reply'] = list(fields[1:])
            if fields[:2] != (b'HRA1', 1) or fields[2:8] != WIRE.unpack(wire)[2:8]:
                raise ControlError('RPC_REPLY_ASSOCIATION')
            data, response, status, effects, r0, r1 = fields[8:]
            if response not in range(4) or effects & ~3 or r0 or r1 or kind == 'W' and data:
                raise ControlError('RPC_REPLY_SCHEMA')
            if status:
                raise ControlError('RPC_SERVICE_STATUS_' + str(status))
            if effects != 3:
                raise ControlError('RPC_BUS_COMPLETION_MISSING')
            self._ready(deadline)
            if response:
                self.first_error = 'RPC_AXI_RESPONSE_' + str(response)
            return Reply(kind, offset, response, data)
        except Exception as error:
            if self.first_error is None:
                self.first_error = str(error)
            self.attempt['error'] = self.first_error
            raise ControlError(self.first_error) from error
        finally:
            self.busy = False
