"""FCG1 Host callback/failure contract; no hardware or simulation tool launch."""
import copy
from pathlib import Path
import tempfile
import unittest

from helix_isac.storage import PROJECT, atomic_json, checked, descriptor, load
from helix_isac.transport.fcg1_control import (
    FftConfigOwner, Reply, ControlError, R1, R2, SEAL, STATE, FAULTS, ID, VER,
    MAP_ID, VERSION, CP, BINS,
)


class Clock:
    now = 0
    def __call__(self):
        return self.now


class ConfigBus:
    def __init__(self):
        self.words = {R1: 0, R2: 0, SEAL: 0, STATE: 0, FAULTS: 0, ID: MAP_ID, VER: VERSION}
        self.calls = []
        self.hook = None

    def __call__(self, kind, offset, value, deadline):
        self.calls.append((kind, offset, value, deadline))
        if kind == 'W':
            if offset in [R1, R2]:
                self.words[offset] = value
                self.words[STATE] |= 4 if offset == R1 else 8
            elif offset == SEAL:
                self.words[SEAL] = 1
                self.words[STATE] = 31
            else:
                raise AssertionError('unexpected configuration/recovery write')
        reply = Reply(kind, offset, 0, self.words[offset] if kind == 'R' else 0)
        return self.hook(kind, offset, value, reply) if self.hook else reply


class Fcg1ControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.clock = Clock()
        self.bus = ConfigBus()
        self.records = []
        self.owner = FftConfigOwner(self.bus, self.sink, clock=self.clock)

    def tearDown(self):
        self.temp.cleanup()

    def sink(self, record, blobs):
        self.assertEqual(blobs, {})
        path = self.root / f'{len(self.records):03d}.json'
        atomic_json(path, record)
        self.records.append(descriptor(path))
        return descriptor(path)

    def test_configuration_and_reverification_use_actual_words_and_no_rewrite(self):
        pin = self.owner.configure()
        saved = load(checked(pin))
        self.assertEqual(saved['phase'], 'ready_observation')
        self.assertEqual(saved['readback'], dict(locked=1, r1=CP, r2=BINS))
        writes = [(k, o, v) for k, o, v, _ in self.bus.calls if k == 'W']
        self.assertEqual(writes, [('W', R1, CP), ('W', R2, BINS), ('W', SEAL, 1)])
        n = len(self.bus.calls)
        self.owner.verify()
        self.assertTrue(all(k == 'R' for k, *_ in self.bus.calls[n:]))
        self.assertFalse(saved['frozen_bank'])
        self.assertFalse(saved['device_nonce_available'])

    def test_intent_precedes_io_and_seal_requires_durable_readback(self):
        phases = []
        def sink(record, blobs):
            phases.append(record['phase'])
            return self.sink(record, blobs)
        def hook(kind, offset, value, reply):
            self.assertIn('intent', phases)
            if kind == 'W' and offset in [R1, R2]:
                self.assertIn('before_profile_writes', phases)
            if kind == 'W' and offset == SEAL:
                saved = load(checked(self.records[-1]))
                self.assertEqual(saved['phase'], 'before_seal')
                self.assertEqual(saved['preseal_readback'], [CP, BINS])
            return reply
        self.owner.sink = sink
        self.bus.hook = hook
        self.owner.configure()

    def test_every_callback_failure_retains_prefix_and_never_retries(self):
        self.owner.configure()
        total = len(self.bus.calls)
        for failed in range(total):
            with self.subTest(callback=failed):
                bus = ConfigBus()
                owner = FftConfigOwner(bus, self.sink, clock=self.clock)
                def hook(kind, offset, value, reply):
                    if len(bus.calls) == failed + 1:
                        raise OSError('transport failed')
                    return reply
                bus.hook = hook
                with self.assertRaisesRegex(ControlError, 'transport failed'):
                    owner.configure()
                self.assertEqual(len(owner.attempt['io']), failed + 1)
                self.assertIsNone(owner.attempt['io'][-1]['reply'])
                n = len(bus.calls)
                with self.assertRaises(ControlError):
                    owner.configure()
                self.assertEqual(len(bus.calls), n)
                self.assertFalse(owner.attempt['recovery_writes_issued'])

    def test_each_persistence_failure_poison_prevents_later_io(self):
        for phase in ['intent', 'before_profile_writes', 'before_seal', 'ready_observation']:
            with self.subTest(phase=phase):
                bus = ConfigBus()
                def sink(record, blobs):
                    if record['phase'] == phase:
                        raise OSError('durable barrier failed')
                    return self.sink(record, blobs)
                owner = FftConfigOwner(bus, sink, clock=self.clock)
                with self.assertRaisesRegex(ControlError, 'durable barrier failed'):
                    owner.configure()
                self.assertIsNone(owner.barrier)
                n = len(bus.calls)
                with self.assertRaises(ControlError):
                    owner.verify()
                self.assertEqual(len(bus.calls), n)
                if phase in ['intent', 'before_profile_writes']:
                    self.assertFalse(any(k == 'W' for k, *_ in bus.calls))
                if phase == 'before_seal':
                    self.assertFalse(any(k == 'W' and o == SEAL for k, o, *_ in bus.calls))

    def test_orphan_or_unknown_schema_is_rejected_before_writes(self):
        for offset, value in [(ID, 0), (VER, 2), (STATE, 31), (STATE, 4),
                              (STATE, 128), (FAULTS, 32), (SEAL, 1)]:
            with self.subTest(offset=offset, value=value):
                bus = ConfigBus()
                bus.words[offset] = value
                owner = FftConfigOwner(bus, self.sink, clock=self.clock)
                with self.assertRaises(ControlError):
                    owner.configure()
                self.assertFalse(any(k == 'W' for k, *_ in bus.calls))

    def test_each_profile_readback_mismatch_prevents_seal(self):
        for offset in [R1, R2]:
            with self.subTest(offset=offset):
                bus = ConfigBus()
                def hook(kind, off, value, reply):
                    return Reply(kind, off, 0, reply.value ^ 1) if kind == 'R' and off == offset else reply
                bus.hook = hook
                owner = FftConfigOwner(bus, self.sink, clock=self.clock)
                with self.assertRaisesRegex(ControlError, 'PRESEAL_READBACK'):
                    owner.configure()
                self.assertFalse(any(k == 'W' and o == SEAL for k, o, *_ in bus.calls))

    def test_reply_association_and_axi_errors_are_not_success(self):
        for reply in [Reply('W', ID, 0), Reply('R', ID + 4, 0), Reply('R', ID, 2),
                      Reply('R', ID, True), Reply('R', ID, 0, True), None]:
            with self.subTest(reply=reply):
                bus = ConfigBus()
                bus.hook = lambda *args: reply
                owner = FftConfigOwner(bus, self.sink, clock=self.clock)
                with self.assertRaises(ControlError):
                    owner.configure()
                self.assertEqual(len(bus.calls), 1)

    def test_absolute_deadline_covers_all_callbacks_and_sink(self):
        def hook(kind, offset, value, reply):
            self.clock.now += 1
            return reply
        self.bus.hook = hook
        self.owner.timeout_us = 10
        with self.assertRaisesRegex(ControlError, 'CONFIG_DEADLINE'):
            self.owner.configure()
        self.assertEqual(len({c[-1] for c in self.bus.calls}), 1)
        self.assertFalse(self.owner.configured)

    def test_late_final_barrier_never_publishes_configured_state(self):
        def sink(record, blobs):
            pin = self.sink(record, blobs)
            if record['phase'] == 'ready_observation':
                self.clock.now = self.owner.deadline
            return pin
        self.owner.sink = sink
        with self.assertRaisesRegex(ControlError, 'CONFIG_DEADLINE'):
            self.owner.configure()
        self.assertFalse(self.owner.configured)
        self.assertIsNone(self.owner.barrier)

    def test_reverification_fault_invalidates_current_barrier(self):
        self.owner.configure()
        self.bus.words[FAULTS] = 32
        with self.assertRaisesRegex(ControlError, 'CONFIG_RETAINED_FAULT'):
            self.owner.verify()
        self.assertIsNone(self.owner.barrier)
        self.assertEqual(self.owner.attempt['observations'][-1]['faults'], 32)

    def test_frozen_clock_has_finite_ready_poll_budget(self):
        self.owner.configure()
        self.bus.words[STATE] = 30
        with self.assertRaisesRegex(ControlError, 'CONFIG_POLL_LIMIT'):
            self.owner.verify()
        self.assertLessEqual(len(self.owner.attempt['io']), 256)

    def test_caught_reentry_still_poison_outer_operation(self):
        def hook(kind, offset, value, reply):
            try:
                self.owner.configure()
            except ControlError:
                pass
            return reply
        self.bus.hook = hook
        with self.assertRaisesRegex(ControlError, 'CONFIG_REENTRY'):
            self.owner.configure()
        self.assertEqual(len(self.bus.calls), 1)

    def test_double_configure_and_unconfigured_verify_issue_no_new_io(self):
        with self.assertRaisesRegex(ControlError, 'NOT_CONFIGURED_BY_OWNER'):
            self.owner.verify()
        self.assertEqual(self.bus.calls, [])
        owner = FftConfigOwner(self.bus, self.sink, clock=self.clock)
        owner.configure()
        n = len(self.bus.calls)
        with self.assertRaisesRegex(ControlError, 'CONFIG_ALREADY_SEALED'):
            owner.configure()
        self.assertEqual(len(self.bus.calls), n)

    def test_owner_cannot_be_copied_and_timeout_is_bounded(self):
        for operation in [copy.copy, copy.deepcopy]:
            with self.assertRaises(ControlError):
                operation(self.owner)
        for timeout in [0, True, 10000001]:
            with self.assertRaises(ControlError):
                FftConfigOwner(self.bus, self.sink, timeout_us=timeout)


class Fcg1ActualEvidenceTests(unittest.TestCase):
    root = PROJECT / 'results/fcg1_host_002'

    def test_four_host_cases_use_original_slave_and_actual_converter(self):
        r = load(self.root / 'FCG1_HOST_RECEIPT.json')
        q = load(checked(r['oracle']))
        self.assertEqual(r['status'], 'PASS')
        self.assertEqual(len(q['cases']), 4)
        self.assertTrue(q['host_to_actual_axi'])
        self.assertFalse(q['control_model_used'])
        self.assertTrue(q['original_vhdl_register_slave'])
        binding = load(checked(r['reference_binding']))
        self.assertEqual(binding['slave_original']['sha256'], binding['slave_archive']['sha256'])
        for pin in r['compile_inputs']:
            path = checked(pin)
            if path.is_relative_to(self.root / 'source_archive'):
                self.assertEqual(descriptor(PROJECT/path.relative_to(self.root/'source_archive'))['sha256'], pin['sha256'])
        for key in ['full_reference_fft_included', 'crc_evaluated', 'hardware_accessed', 'p3_dcp_opened',
                    'production_25ms_transport_qualified', 'physical_register_map_assigned', 'physical_transport_qualified']:
            self.assertFalse(r[key])

    def test_normal_quiet_reset_and_two_actual_fault_causes_keep_raw_evidence(self):
        q = load(self.root / 'FCG1_CONTROL_QA.json')
        normal = load(checked(q['cases'][0]['healthy_counts']))
        self.assertEqual((normal['profile_ready'], normal['data_resetn'], normal['target_writes'], normal['target_reads']), (1, 1, 2, 8))
        for case, row in enumerate(q['cases']):
            final = load(checked(row['final_counts']))
            self.assertEqual(final['faults'], [16, 128, 32, 0][case])
            self.assertEqual(final['target_writes'], 2)
            self.assertEqual(final['target_reads'], [8, 3, 6, 4][case])
            self.assertEqual(final['data_resetn'], 0)
            self.assertIsNone(row['current_barrier'])
        for pin in q['barriers']:
            checked(pin)

    def test_late_seal_reply_after_deadline_is_preserved_without_adoption(self):
        q = load(self.root / 'FCG1_CONTROL_QA.json')
        case = q['cases'][3]
        self.assertEqual(case['first_error'], 'FCG1_FILE_BRIDGE_DEADLINE')
        self.assertFalse(case['configured'])
        self.assertEqual(case['subsequent_owner_io'], 0)
        self.assertTrue(case['late_write_completion_observed'])
        words = [int(x, 16) for x in checked(case['late_reply']).read_text().split()]
        transport = load(self.root / 'FCG1_FILE_TRANSPORT.json')
        missing = [r for r in transport['rows'] if r['response'] is None]
        self.assertEqual(len(missing), 1)
        self.assertEqual((missing[0]['case'], missing[0]['kind'], missing[0]['offset']), (3, 2, SEAL))
        self.assertEqual(words, [missing[0]['sequence'], SEAL, 0, 0])
        final = load(checked(case['final_counts']))
        self.assertEqual((final['sealed'], final['profile_ready'], final['release_request'], final['data_resetn']), (1, 1, 0, 0))
        self.assertFalse(case['rf_stop_confirmed'])

    def test_first_failed_fixture_and_all_matching_terminals_remain_separate(self):
        old = PROJECT / 'results/fcg1_host_001'
        first = load(old / 'FCG1_HOST_RECEIPT.json')
        self.assertEqual(first['status'], 'FAILED')
        output = checked(next(c for c in first['commands'] if c['name'] == 'bridge_simulate')['stdout']).read_text()
        self.assertIn('Fatal: AW timeout', output)
        for root in [old, self.root]:
            r = load(root / 'FCG1_HOST_RECEIPT.json')
            for row in r['commands']:
                process = load(checked(row['process']))
                terminal = load(checked(row['terminal']))
                self.assertEqual(process['process_identity'], terminal['process_identity'])
                self.assertEqual(terminal['returncode'], row['returncode'])
            self.assertEqual(r['owned_processes_after'], [])
