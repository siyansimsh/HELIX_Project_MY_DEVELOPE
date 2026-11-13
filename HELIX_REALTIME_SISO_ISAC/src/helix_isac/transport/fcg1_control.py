"""One-lifetime FCG1 configuration owner; symbolic callbacks, no board backend.

Successful configuration is an observation, not a BOOT/session identity. The
FCG1 ABI has no nonce or frozen bank. The caller must bind the actual transport
and keep data_release_request low until the durable result is accepted.
"""
from dataclasses import asdict
import copy
import time

from ..storage import checked
from .rxr1_control import Reply, ControlError

R1, R2, SEAL, STATE, FAULTS, ID, VER = 0, 4, 8, 12, 16, 20, 24
MAP_ID, VERSION = 0x46434731, 1
CP = 176 | (144 << 9) | (14 << 18)
BINS = 153 | (1894 << 12)
READY_STATE = 0x1f


class FftConfigOwner:
    """A callback implements full-WSTRB writes and returns an RXR1-style Reply.

    One absolute deadline covers I/O and durable barriers per operation. The
    callback/sink must enforce its deadline; this actor cannot preempt them.
    There is no FCG1 cancel/reset/unseal register: a failure poisons this owner
    without issuing recovery writes. RF stop and data release are external.
    """
    def __init__(self, exchange, sink, *, clock=None, timeout_us=25000):
        if type(timeout_us) is not int or not 1 <= timeout_us <= 10000000:
            raise ControlError('INVALID_CONFIG_TIMEOUT')
        self.exchange, self.sink = exchange, sink
        self.clock = clock or (lambda: time.monotonic_ns() // 1000)
        self.timeout_us = timeout_us
        self.busy = self.configured = False
        self.first_error = self.attempt = self.barrier = None
        self.ordinal = 0

    def __copy__(self):
        raise ControlError('CONFIG_OWNER_NOT_COPYABLE')

    def __deepcopy__(self, memo):
        raise ControlError('CONFIG_OWNER_NOT_COPYABLE')

    def _time(self):
        if self.clock() >= self.deadline:
            raise ControlError('CONFIG_DEADLINE')

    def _io(self, kind, offset, value=0):
        if self.first_error:
            raise ControlError(self.first_error)
        self._time()
        if len(self.attempt['io']) >= 256:
            raise ControlError('CONFIG_IO_BUDGET')
        row = dict(kind=kind, offset=offset, value=value,
                   wstrb=15 if kind == 'W' else None, started_us=self.clock(), reply=None)
        self.attempt['io'].append(row)
        reply = self.exchange(kind, offset, value, self.deadline)
        row['returned_us'] = self.clock()
        if isinstance(reply, Reply):
            row['reply'] = asdict(reply)
        if self.first_error:
            raise ControlError(self.first_error)
        if not isinstance(reply, Reply) or reply.kind != kind or reply.offset != offset:
            raise ControlError('CONFIG_TRANSPORT_ASSOCIATION')
        if type(reply.response) is not int or reply.response not in range(4):
            raise ControlError('CONFIG_INVALID_AXI_RESPONSE')
        if reply.response:
            raise ControlError('CONFIG_AXI_RESPONSE_' + str(reply.response))
        if type(reply.value) is not int or not 0 <= reply.value <= 0xffffffff:
            raise ControlError('CONFIG_INVALID_WORD')
        # Retain a complete returned observation even if late. Its containing
        # phase validates faults/schema before the final deadline decision.
        return reply.value

    def _persist(self, phase):
        record = copy.deepcopy(dict(self.attempt, phase=phase))
        pin = self.sink(record, {})
        checked(pin)
        if self.first_error:
            raise ControlError(self.first_error)
        return pin

    def _health(self):
        status = self._io('R', STATE)
        faults = self._io('R', FAULTS)
        self.attempt['observations'].append(dict(state=status, faults=faults))
        if faults or status & 0x40:
            raise ControlError('CONFIG_RETAINED_FAULT')
        if status & ~0x7f:
            raise ControlError('CONFIG_STATUS_SCHEMA')
        self._time()
        return status

    def _schema(self):
        if (self._io('R', ID), self._io('R', VER)) != (MAP_ID, VERSION):
            raise ControlError('CONFIG_REGISTER_SCHEMA')

    def _ready(self):
        # AR is serialized by FCG1, so this is not a progress monitor for a
        # stopped/in-flight SEAL. That transaction must meet its own deadline.
        for _ in range(64):
            status = self._health()
            if status == READY_STATE:
                break
            if status & 0x1e != 0x1e:
                raise ControlError('CONFIG_SEAL_STATE')
        else:
            raise ControlError('CONFIG_POLL_LIMIT')
        observed = [self._io('R', offset) for offset in [SEAL, R1, R2]]
        self.attempt['readback'] = dict(zip(['locked', 'r1', 'r2'], observed))
        if observed != [1, CP, BINS]:
            raise ControlError('CONFIG_READBACK')
        if self._health() != READY_STATE:
            raise ControlError('CONFIG_NOT_READY')

    def _run(self, operation, body):
        if self.first_error:
            raise ControlError(self.first_error)
        if self.busy:
            self.first_error = 'CONFIG_REENTRY'
            raise ControlError(self.first_error)
        if self.ordinal >= 0xffffffffffffffff:
            self.first_error = 'CONFIG_ORDINAL_EXHAUSTED'
            raise ControlError(self.first_error)
        self.busy = True
        self.barrier = None
        self.ordinal += 1
        self.deadline = self.clock() + self.timeout_us
        self.attempt = dict(schema='HELIX_FCG1_HOST_ATTEMPT_V1', ordinal=self.ordinal,
            operation=operation, started_us=self.clock(), deadline_us=self.deadline,
            profile=dict(r1=CP, r2=BINS), io=[], observations=[], readback=None,
            status='IN_PROGRESS', error=None, identity_scope='SYMBOLIC_TRANSPORT_OBSERVATION',
            frozen_bank=False, device_nonce_available=False, data_release_controlled=False)
        try:
            self._persist('intent')
            self._time()
            body()
            self._time()
            self.attempt['status'] = 'OBSERVED_HEALTHY'
            pin = self._persist('ready_observation')
            self._time()
            self.attempt['status'] = 'PASS'
            self.barrier = pin
            return pin
        except Exception as error:
            if self.first_error is None:
                self.first_error = str(error)
            self.attempt.update(status='FAILED', error=self.first_error,
                recovery_writes_issued=False, rf_stop_status='UNKNOWN_EXTERNAL_CONTROL_REQUIRED')
            try:
                # Failure persistence must be attempted even after poisoning.
                pin = self.sink(copy.deepcopy(dict(self.attempt, phase='failure')), {})
                checked(pin)
            except Exception as sink_error:
                self.attempt['failure_sink_error'] = str(sink_error)
            raise ControlError(self.first_error) from error
        finally:
            self.busy = False

    def configure(self):
        def body():
            if self.configured:
                raise ControlError('CONFIG_ALREADY_SEALED')
            self._schema()
            if self._health() != 0 or self._io('R', SEAL) != 0:
                raise ControlError('CONFIG_ORPHAN_STATE')
            self._persist('before_profile_writes')
            self._io('W', R1, CP)
            self._io('W', R2, BINS)
            values = [self._io('R', R1), self._io('R', R2)]
            self.attempt['preseal_readback'] = values
            if values != [CP, BINS] or self._health() != 12:
                raise ControlError('CONFIG_PRESEAL_READBACK_OR_STATE')
            self._persist('before_seal')
            self._io('W', SEAL, 1)
            self._ready()
        pin = self._run('CONFIGURE', body)
        self.configured = True
        return pin

    def verify(self):
        def body():
            if not self.configured:
                raise ControlError('CONFIG_NOT_CONFIGURED_BY_OWNER')
            self._schema()
            self._ready()
        return self._run('VERIFY', body)
