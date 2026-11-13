"""Configuration/release/RXR1 ordering and failure contracts; model scope."""
import copy
import ast
import fcntl
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest

from helix_isac.storage import PROJECT, atomic_bytes, atomic_json, checked, descriptor, load
from helix_isac.processes import process_identity, publish_terminal
from helix_isac.transport.configured_control import ConfiguredSessionController, ReleaseObservation
from helix_isac.transport.rxr1_control import ControlError, CANCEL
from helix_isac.transport.fcg1_control import ID, FAULTS
from helix_isac.transport.rxm_socket import PreparedSocket
from test_fcg1_control import ConfigBus
from test_rxr1_control import BusModel, Clock, SocketModel


class ConfiguredControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.clock = Clock()
        self.cfg = ConfigBus()
        self.rx = BusModel(self.clock)
        self.records, self.release_calls, self.deadlines, self.sockets = [], [], [], []
        self.gate = self.make_gate()

    def tearDown(self):
        self.temp.cleanup()

    def sink(self, record, blobs):
        folder = self.root / str(len(self.records))
        pins = {}
        for name, data in blobs.items():
            atomic_bytes(folder/name, data)
            pins[name] = descriptor(folder/name)
        path = folder / 'record.json'
        atomic_json(path, dict(record, blobs=pins))
        self.records.append(descriptor(path))
        return descriptor(path)

    def make_gate(self, **changes):
        def rx_exchange(kind, offset, value, deadline):
            self.deadlines.append(deadline)
            return self.rx(kind, offset, value, deadline)
        args = dict(config_exchange=self.cfg, rx_exchange=rx_exchange, data_release=self.release,
            config_sink=self.sink, rx_sink=self.sink, journal_sink=self.sink,
            expected_nonce=0x123456789abcdef0, source_kind='RTL_COMPONENT_SIMULATION',
            socket_factory=self.socket, event_sink=self.sink, failure_sink=self.sink, clock=self.clock)
        args.update(changes)
        return ConfiguredSessionController(**args)

    def release(self, requested, deadline):
        if requested:
            self.assertIsNotNone(self.gate.config_proof)
            self.assertEqual(load(checked(self.gate.config_proof))['phase'], 'ready_observation')
        self.release_calls.append((requested, deadline))
        return ReleaseObservation(requested, requested, bool(self.cfg.words[12] & 1), self.cfg.words[FAULTS])

    def socket(self):
        sock = SocketModel()
        self.sockets.append(sock)
        return PreparedSocket(sock, {})

    def test_configuration_durable_release_then_rx_bootstrap_and_start(self):
        self.gate.initialize()
        self.assertEqual([x[0] for x in self.release_calls], [False, True])
        self.assertEqual(self.gate.state, 'READY')
        b = self.gate.start(('127.0.0.1', 1234))
        self.assertEqual((b.prepare_cookie, b.start_cookie), (1, 2))
        self.assertEqual(self.gate.state, 'RUNNING')
        self.assertEqual(len(self.sockets), 1)

    def test_unhealthy_configuration_never_releases_or_starts_rx(self):
        self.cfg.words[ID] = 0
        with self.assertRaisesRegex(ControlError, 'CONFIG_REGISTER_SCHEMA'):
            self.gate.initialize()
        self.assertTrue(all(not x[0] for x in self.release_calls))
        self.assertEqual(self.rx.calls, [('W', CANCEL, 1)])
        self.assertEqual(self.sockets, [])
        self.assertEqual(self.gate.state, 'FAILED')

    def test_verified_configuration_fault_prevents_new_prepare(self):
        self.gate.initialize()
        n = len(self.rx.calls)
        self.cfg.words[FAULTS] = 32
        with self.assertRaisesRegex(ControlError, 'CONFIG_RETAINED_FAULT'):
            self.gate.start(('127.0.0.1', 1234))
        self.assertEqual(self.rx.calls[n:], [('W', CANCEL, 1)])
        self.assertEqual(self.release_calls[-1][0], False)

    def test_default_outer_deadline_clamps_child_callbacks(self):
        self.gate.initialize()
        self.assertEqual(set(self.deadlines), {25000})
        self.assertEqual({x[-1] for x in self.cfg.calls}, {25000})
        self.assertEqual(self.gate.timeout_us, 25000)

    def test_expired_normal_callback_allows_only_fresh_cleanup_cancel(self):
        def cfg(kind, offset, value, deadline):
            self.clock.now = deadline
            return self.cfg(kind, offset, value, deadline)
        self.gate = self.make_gate(config_exchange=cfg)
        with self.assertRaises(ControlError):
            self.gate.initialize()
        self.assertEqual(self.rx.calls, [('W', CANCEL, 1)])
        self.assertGreater(self.deadlines[-1], 25000)
        self.assertFalse(self.release_calls[-1][0])

    def test_wrong_release_observation_cancels_before_rx_bootstrap(self):
        def release(requested, deadline):
            return ReleaseObservation(requested, False, True, 0)
        self.gate = self.make_gate(data_release=release)
        with self.assertRaisesRegex(ControlError, 'DATA_RELEASE_NOT_OBSERVED'):
            self.gate.initialize()
        self.assertEqual(self.rx.calls, [('W', CANCEL, 1)])

    def test_journal_failure_after_config_proof_prevents_release(self):
        def sink(record, blobs):
            if record['phase'] == 'configuration_ready':
                raise OSError('journal failed')
            return self.sink(record, blobs)
        self.gate = self.make_gate(journal_sink=sink)
        with self.assertRaisesRegex(ControlError, 'journal failed'):
            self.gate.initialize()
        self.assertTrue(all(not x[0] for x in self.release_calls))

    def test_cleanup_failure_keeps_first_error_and_stop_unknown(self):
        calls = 0
        def release(requested, deadline):
            nonlocal calls
            calls += 1
            if calls > 1:
                raise OSError('hold callback failed')
            return ReleaseObservation(False, False, False, 0)
        self.cfg.words[ID] = 0
        self.gate = self.make_gate(data_release=release)
        with self.assertRaisesRegex(ControlError, 'CONFIG_REGISTER_SCHEMA'):
            self.gate.initialize()
        self.assertEqual(self.gate.cleanup_error, 'hold callback failed')
        self.assertEqual(self.gate.attempt['rf_stop_status'], 'UNKNOWN')

    def test_socket_failure_closes_admission_and_cancels_once(self):
        self.gate.initialize()
        def fail():
            raise OSError('socket failed')
        self.gate.session.socket_factory = fail
        with self.assertRaisesRegex(ControlError, 'socket failed'):
            self.gate.start(('127.0.0.1', 1234))
        self.assertEqual(sum(k == 'W' and o == CANCEL for k, o, _ in self.rx.calls), 1)
        n = len(self.rx.calls)
        with self.assertRaises(ControlError):
            self.gate.start(('127.0.0.1', 1234))
        self.assertEqual(len(self.rx.calls), n)

    def test_finished_stop_required_for_quiet_reset_and_resume(self):
        self.gate.initialize()
        self.gate.start(('127.0.0.1', 1234))
        self.gate.stop()
        self.gate.drain()
        self.gate.finish()
        n = len([x for x in self.cfg.calls if x[0] == 'W'])
        self.gate.quiet()
        self.assertEqual(self.gate.state, 'HELD')
        self.gate.start(('127.0.0.1', 1234))
        self.assertEqual(len([x for x in self.cfg.calls if x[0] == 'W']), n)
        self.assertEqual(self.release_calls[-2][0], False)
        self.assertEqual(self.release_calls[-1][0], True)

    def test_reentry_and_copy_are_rejected(self):
        for op in [copy.copy, copy.deepcopy]:
            with self.assertRaises(ControlError):
                op(self.gate)
        def cfg(kind, offset, value, deadline):
            try:
                self.gate.initialize()
            except ControlError:
                pass
            return self.cfg(kind, offset, value, deadline)
        self.gate = self.make_gate(config_exchange=cfg)
        with self.assertRaisesRegex(ControlError, 'CONFIGURED_REENTRY'):
            self.gate.initialize()
        self.assertEqual(len(self.cfg.calls), 1)

    def test_external_abort_uses_same_cleanup_and_preserves_first_error(self):
        self.gate.initialize()
        self.gate.start(('127.0.0.1', 1234))
        with self.assertRaisesRegex(ControlError, 'external failure'):
            self.gate.abort('external failure')
        self.assertEqual(self.gate.state, 'FAILED')
        self.assertFalse(self.gate.cleanup_observation['data_resetn'])
        self.assertEqual(sum(k == 'W' and o == CANCEL for k, o, _ in self.rx.calls), 1)
        n = len(self.rx.calls)
        with self.assertRaisesRegex(ControlError, 'external failure'):
            self.gate.abort('second failure')
        self.assertEqual(len(self.rx.calls), n)


class ConfiguredRunnerFailureTests(unittest.TestCase):
    """Execute the exact nested group AST with real isolated Host children."""
    def exercise(self, operator):
        from helix_isac.runner import requested_stop
        source = PROJECT/'src/helix_isac/transport/fcg1_validation.py'
        tree = ast.parse(source.read_text())
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        group = next(n for n in run.body if isinstance(n, ast.FunctionDef) and n.name == 'group')
        factory = ast.parse('def factory():\n stopped=False\n commands=[]\n').body[0]
        factory.body += [copy.deepcopy(group), ast.parse('return group,commands,lambda:stopped').body[0]]
        module = ast.fix_missing_locations(ast.Module(body=[factory], type_ignores=[]))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            work = root/'work'
            work.mkdir()
            project = root/'isolated_project'
            (project/'state/runtime').mkdir(parents=True)
            runtime = Path(sys.executable).resolve()
            epoch = time.monotonic_ns()
            namespace = dict(Path=Path, fcntl=fcntl, os=os, re=re, subprocess=subprocess, sys=sys, time=time,
                atomic_json=atomic_json, atomic_bytes=atomic_bytes, descriptor=descriptor, checked=checked,
                process_identity=process_identity, publish_terminal=publish_terminal,
                PROJECT=project, root=root, work=work, tool_pins={runtime.name:dict(binary=descriptor(runtime))},
                libraries_pins=[], owner=SimpleNamespace(epoch=epoch, progress=lambda name:None),
                stopping=lambda:requested_stop(root, epoch))
            exec(compile(module, str(source), 'exec'), namespace)
            execute, commands, was_stopped = namespace['factory']()
            peer = ('from pathlib import Path\nimport time\n'
                    + ('time.sleep(.05)\nPath("../STOP_REQUEST.json").write_text("{}")\n' if operator else '')
                    + 'while not Path("BRIDGE_EXIT").exists():time.sleep(.01)\ntime.sleep(.15)\n')
            stages = [('peer', [str(runtime), '-c', peer], None)]
            if not operator:
                stages.append(('host_fail', [str(runtime), '-c', 'raise SystemExit(7)'], None))
            with self.assertRaises(InterruptedError if operator else RuntimeError):
                execute(stages, timeout=5)
            self.assertEqual(was_stopped(), operator)
            self.assertEqual([r['returncode'] for r in commands], [0] if operator else [0, 7])
            for row in commands:
                p, t = load(checked(row['process'])), load(checked(row['terminal']))
                self.assertEqual(p['process_identity'], t['process_identity'])

    def test_self_written_cleanup_marker_does_not_hide_child_failure(self):
        self.exercise(False)

    def test_operator_stop_remains_distinct_with_live_cooperative_child(self):
        self.exercise(True)


class ConfiguredActualEvidenceTests(unittest.TestCase):
    root = PROJECT/'results/configured_host_003'

    def test_host_received_raw_equals_same_run_full_fft_and_actual_wire_bytes(self):
        q = load(self.root/'CONFIGURED_HOST_ANALYSIS.json')
        self.assertEqual(q['status'], 'PASS_SAME_RUN_HOST_CONFIG_FFT_MAC_AND_RECEIVED_BYTES')
        self.assertEqual((q['rx_wire_frames'], q['legacy_wire_frames'], q['ethernet_fcs_verified']), (24, 2, 26))
        for raw, reference in zip(q['host_raw'], q['same_run_references']):
            self.assertEqual(checked(raw).read_bytes(), checked(reference).read_bytes())
        self.assertEqual(q['stop_final_term_fences_verified'], 2)
        self.assertEqual(q['full_actual_banks'], 9)
        self.assertEqual(q['partial_selected_words'], 1045)

    def test_configuration_precedes_release_and_partial_fault_preserves_prefix(self):
        q = load(self.root/'CONFIGURED_HOST_QA.json')
        self.assertTrue(q['same_run_host_full_fft_rxr1_mac_control'])
        journal = [load(checked(pin)) for pin in q['journals']]
        initialize = [r for r in journal if r['operation'] == 'INITIALIZE']
        phases = [r['phase'] for r in initialize]
        self.assertLess(phases.index('configuration_ready'), phases.index('data_released'))
        self.assertEqual([(w['binding']['epoch'], w['binding']['first_sequence']) for w in q['windows']], [(1, 1), (2, 1)])
        self.assertEqual((q['partial_binding']['epoch'], q['partial_binding']['first_sequence']), (2, 2))
        self.assertEqual(q['failure_attempt']['error'], 'RX_STATUS_FAULT')
        self.assertFalse(q['failure_attempt']['cleanup_observation']['data_resetn'])
        self.assertEqual(q['failure_attempt']['rf_stop_status'], 'UNKNOWN')
        self.assertTrue(q['no_io_after_failure'])
        self.assertEqual(q['counts']['wire_packets'], 24)

    def test_original_failure_receipts_and_correction_remain_separate(self):
        first = load(PROJECT/'results/configured_host_001/CONFIGURED_HOST_RECEIPT.json')
        second = load(PROJECT/'results/configured_host_002/CONFIGURED_HOST_RECEIPT.json')
        self.assertEqual(first['status'], 'FAILED')
        self.assertIn('TIMEOUT_LIMIT', first['failure'])
        self.assertEqual(second['status'], 'STOPPED_BY_REQUEST')
        correction = load(PROJECT/'results/configured_host_validation_001/CLASSIFICATION_CORRECTION_002.json')
        self.assertEqual(correction['status'], 'FAILED_FIXTURE_WALL_DEADLINE_NOT_OPERATOR_STOP')
        self.assertFalse(correction['original_receipt_changed'])
        checked(correction['original_receipt'])

    def test_actual_compile_and_tool_identities_are_pinned_without_physical_claim(self):
        r = load(self.root/'CONFIGURED_HOST_RECEIPT.json')
        self.assertEqual(r['status'], 'PASS')
        self.assertEqual(sum(p['path'].endswith('.vhd') for p in r['compile_inputs']), 81)
        for row in r['commands']:
            self.assertEqual(row['returncode'], 0)
            self.assertEqual(load(checked(row['process']))['process_identity'], load(checked(row['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p = checked(pin)
            if p.is_relative_to(self.root/'source_archive'):
                self.assertEqual(descriptor(PROJECT/p.relative_to(self.root/'source_archive'))['sha256'], pin['sha256'])
        for key in ['hardware_accessed', 'p3_dcp_opened', 'new_ip_generated', 'crc_evaluated',
                    'production_25ms_transport_qualified', 'physical_register_map_assigned', 'physical_transport_qualified']:
            self.assertFalse(r[key])
