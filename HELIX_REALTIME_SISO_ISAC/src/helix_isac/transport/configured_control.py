"""Single-actor FCG1/RXR1 composition; caller owns physical transport/lease.

Data reset observations cover only the selected receive path, never RF mute.
FCG1 has no nonce: cross-window hardware identity remains the caller's duty.
"""
from dataclasses import dataclass, asdict
import copy
import time

from ..storage import checked
from .fcg1_control import FftConfigOwner
from .rxr1_control import RegisterOwner, SessionController, ControlError, CANCEL


@dataclass(frozen=True)
class ReleaseObservation:
    requested: bool
    data_resetn: bool
    profile_ready: bool
    configuration_faults: int


class ConfiguredSessionController:
    """Bind supplied callback owners and durable sinks, without a board backend.

    One outer deadline clamps all normal register callbacks in an operation.
    Cleanup has separate bounded cancel/hold budgets; a timeout is not stop
    confirmation. Callbacks and sinks must enforce the supplied deadlines.
    """
    def __init__(self, *, config_exchange, rx_exchange, data_release, config_sink,
                 rx_sink, journal_sink, expected_nonce, source_kind,
                 socket_factory, event_sink, failure_sink, timeout_us=25000, clock=None):
        if type(timeout_us) is not int or not 1 <= timeout_us <= 10000000:
            raise ControlError('INVALID_CONFIGURED_TIMEOUT')
        self.clock = clock or (lambda: time.monotonic_ns() // 1000)
        self.timeout_us = timeout_us
        self.data_release, self.journal_sink = data_release, journal_sink
        self.busy = False
        self.first_error = self.attempt = self.config_proof = None
        self.ordinal = 0
        self.state = 'NEW'
        self.release_observation = self.cleanup_observation = self.cleanup_error = None

        def exchange(backend, is_rx):
            def invoke(kind, offset, value, deadline):
                # The existing RX owner admits exactly one fresh-deadline
                # out-of-band CANCEL, including after an ordinary I/O timeout.
                if not (is_rx and kind == 'W' and offset == CANCEL and value == 1):
                    self._check()
                    deadline = min(deadline, self.deadline)
                return backend(kind, offset, value, deadline)
            return invoke

        self.config = FftConfigOwner(exchange(config_exchange, False), config_sink,
                                     clock=self.clock, timeout_us=timeout_us)
        self.registers = RegisterOwner(exchange(rx_exchange, True), rx_sink,
                                        clock=self.clock, timeout_us=timeout_us)
        self.session = SessionController(self.registers, expected_nonce=expected_nonce,
            source_kind=source_kind, socket_factory=socket_factory,
            event_sink=event_sink, failure_sink=failure_sink)

    def __copy__(self):
        raise ControlError('CONFIGURED_OWNER_NOT_COPYABLE')

    def __deepcopy__(self, memo):
        raise ControlError('CONFIGURED_OWNER_NOT_COPYABLE')

    def _check(self):
        if self.first_error:
            raise ControlError(self.first_error)
        if not self.busy or self.clock() >= self.deadline:
            raise ControlError('CONFIGURED_DEADLINE_OR_INACTIVE')

    def _save(self, phase):
        pin = self.journal_sink(copy.deepcopy(dict(self.attempt, phase=phase)), {})
        checked(pin)
        self._check()
        return pin

    @staticmethod
    def _validate_release(reply, requested):
        if not isinstance(reply, ReleaseObservation) or any(type(x) is not bool for x in
                [reply.requested, reply.data_resetn, reply.profile_ready]):
            raise ControlError('DATA_RELEASE_OBSERVATION_SCHEMA')
        if type(reply.configuration_faults) is not int or not 0 <= reply.configuration_faults <= 0xffffffff:
            raise ControlError('DATA_RELEASE_FAULT_SCHEMA')
        if reply.requested != requested or reply.data_resetn != requested:
            raise ControlError('DATA_RELEASE_NOT_OBSERVED')
        if requested and (not reply.profile_ready or reply.configuration_faults):
            raise ControlError('DATA_RELEASE_CONFIGURATION_FAULT')

    def _release(self, requested):
        self._check()
        self.attempt['release_requested'] = requested
        reply = self.data_release(requested, self.deadline)
        self.attempt['release_reply'] = asdict(reply) if isinstance(reply, ReleaseObservation) else None
        self._validate_release(reply, requested)
        self._check()
        self.release_observation = reply
        self._save('data_released' if requested else 'data_held')

    def _run(self, operation, body):
        if self.first_error:
            raise ControlError(self.first_error)
        if self.busy:
            self.first_error = 'CONFIGURED_REENTRY'
            raise ControlError(self.first_error)
        if self.ordinal >= 0xffffffffffffffff:
            self.first_error = 'CONFIGURED_ORDINAL_EXHAUSTED'
            raise ControlError(self.first_error)
        self.busy = True
        self.ordinal += 1
        self.deadline = self.clock() + self.timeout_us
        self.attempt = dict(schema='HELIX_CONFIGURED_CONTROL_ATTEMPT_V1', ordinal=self.ordinal,
            operation=operation, state_before=self.state, deadline_us=self.deadline,
            config_proof=self.config_proof, release_requested=None, release_reply=None,
            status='IN_PROGRESS', error=None, physical_identity_proven=False)
        try:
            self._save('intent')
            result = body()
            self._check()
            self.attempt.update(status='PASS', state_after=self.state, config_proof=self.config_proof)
            self._save('terminal')
            return result
        except Exception as error:
            if self.first_error is None:
                self.first_error = str(error)
            # This is the existing session's failure preservation and one-shot
            # cancel path, not a second independent cancel implementation.
            if self.session.first_error is None:
                try:
                    self.session._fail(ControlError(self.first_error))
                except ControlError:
                    pass
                except Exception as session_cleanup_error:
                    self.attempt['session_cleanup_error'] = str(session_cleanup_error)
            deadline = self.clock() + self.timeout_us
            try:
                reply = self.data_release(False, deadline)
                self.cleanup_observation = asdict(reply) if isinstance(reply, ReleaseObservation) else None
                self._validate_release(reply, False)
                if self.clock() >= deadline:
                    raise ControlError('DATA_HOLD_CLEANUP_DEADLINE')
            except Exception as cleanup_error:
                self.cleanup_error = str(cleanup_error)
            self.state = 'FAILED'
            self.attempt.update(status='FAILED', error=self.first_error, cancel=self.registers.cancel_attempt,
                cleanup_observation=self.cleanup_observation, cleanup_error=self.cleanup_error,
                rf_stop_status='UNKNOWN', session_failure_barrier=self.session.failure_barrier,
                session_failure_sink_error=self.session.failure_sink_error)
            try:
                pin = self.journal_sink(copy.deepcopy(dict(self.attempt, phase='failure')), {})
                checked(pin)
            except Exception as sink_error:
                self.attempt['failure_sink_error'] = str(sink_error)
            raise ControlError(self.first_error) from error
        finally:
            self.busy = False

    def initialize(self):
        def body():
            if self.state != 'NEW':
                raise ControlError('CONFIGURED_INITIALIZE_STATE')
            self._release(False)
            self.config_proof = self.config.configure()
            checked(self.config_proof)
            self._save('configuration_ready')
            self._release(True)
            context = self.registers.open()
            self.state = 'READY'
            return context
        return self._run('INITIALIZE', body)

    def start(self, peer, *, receive_timeout_us=100000):
        def body():
            if self.state not in ['READY', 'STOPPED', 'HELD']:
                raise ControlError('CONFIGURED_START_STATE')
            self.config_proof = self.config.verify()
            checked(self.config_proof)
            self._save('configuration_verified')
            if self.state == 'HELD':
                self._release(True)
            binding = self.session.start(peer, receive_timeout_us=receive_timeout_us)
            self.attempt['binding'] = asdict(binding)
            self.state = 'RUNNING'
            return binding
        return self._run('START', body)

    def quiet(self):
        def body():
            if self.state != 'STOPPED':
                raise ControlError('CONFIGURED_QUIET_REQUIRES_FINISHED_STOP')
            self._release(False)
            self.config_proof = self.config.verify()
            self.state = 'HELD'
        return self._run('QUIET', body)

    def poll(self):
        return self._run('POLL', self.session.poll)

    def stop(self):
        def body():
            result = self.session.stop()
            self.state = 'SOURCE_STOPPED'
            return result
        return self._run('STOP', body)

    def drain(self):
        return self._run('DRAIN', self.session.drain)

    def finish(self):
        def body():
            result = self.session.finish()
            self.state = 'STOPPED'
            return result
        return self._run('FINISH', body)

    def abort(self, reason):
        """Route an external caller failure through the same one-shot cleanup."""
        def body():
            raise ControlError(str(reason))
        return self._run('ABORT', body)
