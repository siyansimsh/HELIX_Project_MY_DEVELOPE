"""Actual localhost/C-handler checks; register values are explicit callback models."""
import copy
import ctypes as C
from pathlib import Path
import socket
import struct
import sys
import tempfile
import threading
import time
import unittest

from helix_isac.storage import atomic_json, descriptor
from helix_isac.transport.register_rpc import Binding, Client, WIRE, ControlError
from helix_isac.transport.rxr1_control import RegisterOwner
from helix_isac.transport.rxs1 import Status
from helix_isac.transport.fcg1_control import FftConfigOwner, CP, BINS
from test_fcg1_control import ConfigBus
from test_rxr1_control import BusModel, Clock

NOW = C.CFUNCTYPE(C.c_uint64, C.c_void_p)
IO = C.CFUNCTYPE(C.c_int, C.c_void_p, *([C.c_uint32] * 5), C.c_uint64,
                 C.POINTER(C.c_uint32), C.POINTER(C.c_uint32))
LIB = ROOT = None
OBSERVATIONS = []
OWNER_OUTCOMES = []


def request(**changes):
    fields = [b'HRC1', 1, 2, 101, 202, 1, 1, 0, 42, 15, 25000, 0, 0, 0]
    keys = ['magic', 'version', 'op', 'instance', 'session', 'transaction', 'window',
            'offset', 'value', 'strobe', 'budget', 'reserved', 'r0', 'r1']
    for key, value in changes.items():
        fields[keys.index(key)] = value
    return WIRE.pack(*fields)


class Service:
    def __init__(self, backend=None, clock=None):
        self.calls, self.errors = [], []
        self.clock = clock or (lambda: time.monotonic_ns() // 1000)
        self.backend = backend or (lambda *args: (77, 0))
        self.now = NOW(lambda _: self.clock())
        def access(_, op, window, offset, value, strobe, deadline, data, response):
            self.calls.append(dict(op=op, window=window, offset=offset, value=value,
                                   strobe=strobe, deadline=deadline))
            try:
                data[0], response[0] = self.backend(op, window, offset, value, strobe, deadline)
                return 0
            except Exception as error:
                self.errors.append(str(error))
                return 1
        self.io = IO(access)
        self.state = C.create_string_buffer(LIB.hrc_service_size())
        assert LIB.hrc_init(self.state, len(self.state), 101, 202, self.now, self.io, None) == 0

    def handle(self, wire):
        result = C.create_string_buffer(64)
        size = LIB.hrc_handle(self.state, wire, len(wire), result, 64)
        assert size in [0, 64]
        return result.raw[:size]


class Server:
    def __init__(self, service=None, mutate=None, drop=False):
        self.service = service or Service()
        self.mutate, self.drop = mutate, drop
        self.requests, self.errors, self.peer = [], [], None
        self.stop = threading.Event()
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(('127.0.0.1', 0))
        self.socket.settimeout(.01)
        self.address = self.socket.getsockname()
        self.thread = threading.Thread(target=self.run)

    def run(self):
        try:
            while not self.stop.is_set():
                try:
                    wire, peer = self.socket.recvfrom(2048)
                except socket.timeout:
                    continue
                if self.peer is None:
                    self.peer = peer
                if peer != self.peer:
                    raise AssertionError('fixture peer changed')
                reply = self.service.handle(wire)
                actual = self.mutate(reply) if self.mutate else reply
                self.requests.append(dict(request=wire.hex(), reply=reply.hex(), sent_reply=actual.hex(),
                                          sent=not self.drop and bool(actual)))
                if actual and not self.drop:
                    self.socket.sendto(actual, peer)
        except Exception as error:
            self.errors.append(str(error))

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join(1)
        self.socket.close()
        assert not self.thread.is_alive(), 'server did not terminate'
        assert not self.errors, self.errors
        OBSERVATIONS.append(dict(requests=self.requests, backend_calls=self.service.calls,
                                 backend_errors=self.service.errors))


def change(reply, **values):
    fields = list(WIRE.unpack(reply))
    names = ['magic', 'version', 'op', 'instance', 'session', 'transaction', 'window', 'offset',
             'data', 'axi', 'status', 'effects', 'r0', 'r1']
    for key, value in values.items():
        fields[names.index(key)] = value
    return WIRE.pack(*fields)


class ServiceChecks(unittest.TestCase):
    def reject(self, expected, **values):
        service = Service()
        self.assertEqual(WIRE.unpack(service.handle(request(**values)))[10], expected)
        self.assertEqual(service.calls, [])

    def test_wire_golden_and_full_bus_completion(self):
        service = Service()
        wire = service.handle(request())
        self.assertEqual(wire[:8], b'HRA1\x01\x00\x02\x00')
        self.assertEqual(WIRE.unpack(wire)[8:], (0, 0, 0, 3, 0, 0))
        self.assertEqual(service.calls[0]['strobe'], 15)

    def test_other_instance_and_session_never_touch_backend(self):
        self.reject(2, instance=303)
        self.reject(3, session=303)

    def test_duplicate_write_has_only_one_effect_and_poisons(self):
        service = Service()
        service.handle(request())
        self.assertEqual(WIRE.unpack(service.handle(request()))[10], 4)
        self.assertEqual(WIRE.unpack(service.handle(request(transaction=2)))[10], 8)
        self.assertEqual(len(service.calls), 1)

    def test_skipped_sequence_is_not_adopted(self):
        self.reject(4, transaction=2)

    def test_exact_window_access_policy_and_no_physical_addresses(self):
        self.reject(5, window=4)
        self.reject(5, offset=0xb0007000)
        self.reject(5, offset=12)
        self.reject(5, op=1, value=0, strobe=0, window=2, offset=16)
        for window in [2, 3]:
            self.assertEqual(LIB.hrc_offset_allowed(1, window, 380), 1)
            self.assertEqual(LIB.hrc_offset_allowed(1, window, 384), 0)
        self.assertEqual(LIB.hrc_offset_allowed(2, 2, 48), 1)
        self.assertEqual(LIB.hrc_offset_allowed(2, 3, 48), 0)

    def test_schema_and_partial_strobes_are_rejected_without_bus(self):
        for values in [dict(strobe=0), dict(strobe=3), dict(reserved=1), dict(budget=25001),
                       dict(budget=0), dict(op=3), dict(op=1)]:
            self.reject(1, **values)
        service = Service()
        for wire in [b'', b'legacy readReg', request()[:63], request() + b'x', request(magic=b'OLD1')]:
            self.assertEqual(service.handle(wire), b'')
        self.assertEqual(service.calls, [])

    def test_backend_error_retains_attempted_without_completion(self):
        def fail(*args):
            raise OSError('backend did not return bus response')
        service = Service(fail)
        self.assertEqual(WIRE.unpack(service.handle(request()))[9:12], (0, 6, 1))
        self.assertEqual(WIRE.unpack(service.handle(request(transaction=2)))[10], 8)
        self.assertEqual(len(service.calls), 1)

    def test_actual_backend_axi_error_is_not_fabricated_success(self):
        service = Service(lambda *args: (0, 2))
        self.assertEqual(WIRE.unpack(service.handle(request()))[9:12], (2, 0, 3))
        self.assertEqual(WIRE.unpack(service.handle(request(transaction=2)))[10], 8)

    def test_late_completed_write_has_flags_but_no_success(self):
        clock = [100]
        def late(*args):
            clock[0] = 25100
            return 0, 0
        service = Service(late, lambda: clock[0])
        self.assertEqual(WIRE.unpack(service.handle(request()))[10:12], (7, 3))
        self.assertEqual(len(service.calls), 1)

    def test_backend_clock_regression_poison(self):
        clock = [100]
        service = Service(clock=lambda: clock[0])
        clock[0] = 99
        self.assertEqual(WIRE.unpack(service.handle(request()))[10], 9)
        self.assertEqual(service.calls, [])

    def test_backend_reentry_prevents_outer_success(self):
        service = Service()
        def reenter(*args):
            self.assertEqual(WIRE.unpack(service.handle(request(transaction=2)))[10], 8)
            return 0, 0
        service.backend = reenter
        self.assertEqual(WIRE.unpack(service.handle(request()))[10], 8)
        self.assertEqual(len(service.calls), 1)


class SocketChecks(unittest.TestCase):
    def setUp(self):
        self.clients = []
        self.first_observation = len(OBSERVATIONS)

    def tearDown(self):
        for client in self.clients:
            client.close()
        atomic_json(ROOT / (self._testMethodName + '.json'), dict(
            clients=[client.trace() for client in self.clients],
            servers=OBSERVATIONS[self.first_observation:]))

    def client(self, server, **kwargs):
        client = Client(Binding(server.address, 101, 202), **kwargs)
        self.clients.append(client)
        return client

    def call(self, client, window=1, kind='R', offset=20, value=0):
        return client.exchange(window, kind, offset, value, time.monotonic_ns() // 1000 + 25000)

    def poisoned(self, client):
        sequence = client.sequence
        with self.assertRaises(ControlError):
            self.call(client)
        self.assertEqual(client.sequence, sequence)

    def test_read_write_and_shared_window_sequence(self):
        with Server() as server:
            client = self.client(server)
            self.assertEqual(self.call(client).value, 77)
            self.assertEqual(self.call(client, 2, 'W', 16, 42).response, 0)
            self.assertEqual(self.call(client, 3, 'R', 0).value, 77)
            self.assertEqual(client.sequence, 3)
        self.assertEqual([WIRE.unpack(bytes.fromhex(row['request']))[5] for row in server.requests], [1, 2, 3])

    def test_reply_identity_mismatches_each_poison(self):
        for key, value in [('transaction', 2), ('instance', 102), ('session', 203),
                           ('window', 2), ('offset', 0), ('op', 2), ('magic', b'OLD1')]:
            with self.subTest(field=key), Server(mutate=lambda wire: change(wire, **{key: value})) as server:
                client = self.client(server)
                with self.assertRaisesRegex(ControlError, 'RPC_REPLY_ASSOCIATION'):
                    self.call(client)
                self.poisoned(client)

    def test_legacy_four_bytes_and_oversize_rejected(self):
        for mutate in [lambda wire: b'\x00' * 4, lambda wire: wire + b'\x00' * 20]:
            with Server(mutate=mutate) as server:
                client = self.client(server)
                with self.assertRaisesRegex(ControlError, 'RPC_REPLY_LENGTH'):
                    self.call(client)
                self.assertTrue(client.attempt['response_received'])
                self.poisoned(client)

    def test_missing_completion_and_schema_fields_rejected(self):
        for values in [dict(effects=1), dict(effects=7), dict(r0=1), dict(axi=4), dict(status=6)]:
            with Server(mutate=lambda wire: change(wire, **values)) as server:
                client = self.client(server)
                with self.assertRaises(ControlError):
                    self.call(client)
                self.poisoned(client)

    def test_axi_error_returns_real_reply_then_poison(self):
        with Server(Service(lambda *args: (0, 2))) as server:
            client = self.client(server)
            self.assertEqual(self.call(client).response, 2)
            self.assertEqual(client.first_error, 'RPC_AXI_RESPONSE_2')
            self.poisoned(client)

    def test_lost_write_ack_observes_effect_once_and_never_retries(self):
        with Server(drop=True) as server:
            client = self.client(server)
            started = time.monotonic_ns()
            with self.assertRaisesRegex(ControlError, 'RPC_DEADLINE'):
                self.call(client, 1, 'W', 0, 42)
            elapsed = (time.monotonic_ns() - started) // 1000
            client.attempt['observed_wall_us'] = elapsed
            self.assertTrue(client.attempt['write_may_have_executed'])
            self.assertLess(elapsed, 200000)  # Scheduling envelope, not a 25ms RT guarantee.
            self.poisoned(client)
        self.assertEqual(len(server.service.calls), 1)
        self.assertEqual(len(server.requests), 1)

    def test_operator_stop_while_waiting_keeps_uncertain_write(self):
        stopped = threading.Event()
        with Server(drop=True) as server:
            client = self.client(server, stop=stopped.is_set)
            timer = threading.Timer(.004, stopped.set)
            timer.start()
            try:
                with self.assertRaisesRegex(ControlError, 'STOPPED_BY_REQUEST'):
                    self.call(client, 1, 'W', 0, 42)
            finally:
                timer.join()
            self.assertTrue(client.attempt['write_may_have_executed'])
            self.poisoned(client)

    def test_stale_reply_is_preserved_before_zero_send(self):
        with Server() as server:
            client = self.client(server)
            server.socket.sendto(b'old', client.socket.getsockname())
            self.assertTrue(__import__('select').select([client.socket], [], [], .1)[0])
            with self.assertRaisesRegex(ControlError, 'RPC_STALE_REPLY_BEFORE_SEND'):
                self.call(client)
            self.assertEqual(client.sequence, 0)
            self.assertEqual(client.attempt['stale_hex'], b'old'.hex())
        self.assertEqual(server.requests, [])

    def test_queued_duplicate_not_adopted_by_next_operation(self):
        with Server() as server:
            client = self.client(server)
            self.call(client)
            server.socket.sendto(bytes.fromhex(client.attempt['reply_hex']), client.socket.getsockname())
            self.assertTrue(__import__('select').select([client.socket], [], [], .1)[0])
            with self.assertRaisesRegex(ControlError, 'RPC_STALE_REPLY_BEFORE_SEND'):
                self.call(client)
            self.assertEqual(client.sequence, 1)
        self.assertEqual(len(server.service.calls), 1)

    def test_preexpired_budget_copy_and_reentry_have_zero_send(self):
        with Server() as server:
            client = self.client(server)
            with self.assertRaisesRegex(ControlError, 'RPC_OWNER_NOT_COPYABLE'):
                copy.copy(client)
            with self.assertRaisesRegex(ControlError, 'RPC_BUDGET_EXCEEDS_25MS'):
                client.exchange(1, 'R', 0, 0, time.monotonic_ns() // 1000 + 100000)
            self.assertEqual(client.sequence, 0)
            self.poisoned(client)
        self.assertEqual(server.requests, [])
        with Server() as server:
            client = self.client(server)
            def reenter():
                self.assertRaises(ControlError, self.call, client)
                return False
            client.stop = reenter
            with self.assertRaisesRegex(ControlError, 'RPC_REENTRY'):
                self.call(client)
            self.assertEqual(client.sequence, 0)
        self.assertEqual(server.requests, [])

    def sink(self, root):
        count = [0]
        def persist(record, blobs):
            started = time.monotonic_ns() // 1000
            count[0] += 1
            bucket = root / str(count[0])
            for name, data in blobs.items():
                from helix_isac.storage import atomic_bytes
                atomic_bytes(bucket / name, data)
            path = bucket / 'RECORD.json'
            atomic_json(path, record)
            self.sink_timings.append(dict(phase=record['phase'], started_us=started,
                                         completed_us=time.monotonic_ns() // 1000, receipt=descriptor(path)))
            return descriptor(path)
        return persist

    def test_fcg1_owner_preserves_25ms_gate_across_real_durable_barriers(self):
        bus = ConfigBus()
        def backend(op, window, offset, value, strobe, deadline):
            self.assertEqual(window, 1)
            reply = bus('R' if op == 1 else 'W', offset, value, deadline)
            return reply.value, reply.response
        with Server(Service(backend)) as server:
            client = self.client(server)
            self.sink_timings = []
            owner = FftConfigOwner(client.channel(1), self.sink(ROOT / 'fcg1'))
            outcome = 'COMPLETED_CONFIGURE_AND_VERIFY'
            try:
                owner.configure()
                owner.verify()
            except ControlError as error:
                self.assertIn(str(error), ['CONFIG_DEADLINE', 'RPC_DEADLINE'])
                outcome = 'REJECTED_BY_UNCHANGED_25MS_GATE'
                count = len(bus.calls)
                with self.assertRaises(ControlError):
                    owner.verify()
                self.assertEqual(len(bus.calls), count)
                self.assertIsNone(owner.barrier)
            writes = [(k, o, v) for k, o, v, _ in bus.calls if k == 'W']
            self.assertEqual(writes, [('W', 0, CP), ('W', 4, BINS), ('W', 8, 1)][:len(writes)])
            OWNER_OUTCOMES.append(dict(owner='FCG1', outcome=outcome, timeout_us=owner.timeout_us,
                last_attempt=copy.deepcopy(owner.attempt), barrier=owner.barrier,
                sink_timings=self.sink_timings, io_count=len(bus.calls)))
        self.assertEqual(len(server.requests), len(bus.calls))

    def test_rxr1_owner_frozen_info_and_complete_bank_over_service(self):
        bus = BusModel(Clock())
        def backend(op, window, offset, value, strobe, deadline):
            self.assertEqual(window, 2)
            reply = bus('R' if op == 1 else 'W', offset, value, deadline)
            return reply.value, reply.response
        with Server(Service(backend)) as server:
            client = self.client(server)
            self.sink_timings = []
            owner = RegisterOwner(client.channel(2), self.sink(ROOT / 'rxr1'))
            outcome = 'COMPLETED_OPEN_AND_PREPARE'
            try:
                owner.open()
                content = owner.transact(1, 555)
                self.assertEqual(Status.decode(content).nonce, 555)
                self.assertEqual(owner.attempt['bank_mask'], 0xffffffff)
                self.assertIsNone(client.first_error)
            except ControlError as error:
                self.assertIn(str(error), ['CONTROL_DEADLINE', 'RPC_DEADLINE'])
                outcome = 'REJECTED_BY_UNCHANGED_25MS_GATE'
                count = len(bus.calls)
                with self.assertRaises(ControlError):
                    owner.transact(1, 555)
                self.assertEqual(len(bus.calls), count)
            OWNER_OUTCOMES.append(dict(owner='RXR1', outcome=outcome, timeout_us=owner.timeout_us,
                last_attempt=copy.deepcopy(owner.attempt), sink_timings=self.sink_timings, io_count=len(bus.calls)))
        self.assertEqual(len(server.requests), len(bus.calls))

    def test_expired_deadline_sequence_exhaustion_and_clock_regression(self):
        for failure in ['expired', 'sequence', 'clock']:
            with Server() as server:
                client = self.client(server)
                deadline = time.monotonic_ns() // 1000 + 25000
                if failure == 'expired':
                    deadline = 0
                elif failure == 'sequence':
                    client.sequence = (1 << 64) - 1
                else:
                    client.last_time = time.monotonic_ns() // 1000 + 100000
                with self.assertRaises(ControlError):
                    client.exchange(1, 'R', 20, 0, deadline)
                self.poisoned(client)
            self.assertEqual(server.requests, [])


def main(library, root):
    global LIB, ROOT
    LIB = C.CDLL(str(library))
    LIB.hrc_service_size.restype = C.c_size_t
    LIB.hrc_init.argtypes = [C.c_void_p, C.c_size_t, C.c_uint64, C.c_uint64, NOW, IO, C.c_void_p]
    LIB.hrc_handle.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p, C.c_size_t]
    LIB.hrc_offset_allowed.argtypes = [C.c_uint32, C.c_uint32, C.c_uint32]
    ROOT = root
    ROOT.mkdir()
    suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(cls)
                               for cls in [ServiceChecks, SocketChecks]])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    atomic_json(ROOT.parent / 'REGISTER_RPC_QA.json', dict(status='PASS' if result.wasSuccessful() else 'FAILED',
        tests_run=result.testsRun, failures=[str(t) for t, _ in result.failures],
        errors=[str(t) for t, _ in result.errors], observations=OBSERVATIONS, owner_outcomes=OWNER_OUTCOMES,
        scope='C service and real literal localhost UDP; register callback models only',
        physical_transport_qualified=False, hardware_accessed=False, rf_operations=0,
        new_crc_evaluations=0, new_simulations=0, deployed_firmware_changed=False))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
