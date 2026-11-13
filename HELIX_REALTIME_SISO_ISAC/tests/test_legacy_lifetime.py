"""Verify retained reset evidence, completed wire identity and failed C credit."""
from pathlib import Path
import tempfile
import unittest
import zlib
from helix_isac.storage import PROJECT, load, checked
from helix_isac.transport.legacy_lifetime_analysis import fault_wire


class LifetimeEvidenceTests(unittest.TestCase):
    stage = PROJECT / 'results/legacy_lifetime_validation_001'

    def binding(self):
        return load(self.stage / 'ACCEPTED_EXECUTIONS.json')

    def qa(self):
        return load(checked(self.binding()['qa']))

    def native(self):
        return load(checked(self.binding()['native']))

    def test_five_fresh_cases_keep_normal_queuefault_and_warm_reset_separate(self):
        q = self.qa()
        self.assertEqual([r['case'] for r in q['cases']], list(range(5)))
        self.assertEqual([len(r['frames']) for r in q['cases']], [35, 33, 13, 14, 15])
        self.assertEqual(q['completed_wire_frames'], 110)
        self.assertEqual(q['source'], 'FIVE_FRESH_MODEL_CASES_NOT_OLD_RUN_REPLAY')
        n = self.native()
        self.assertEqual([r['healthy_tx_completions'] for r in n['cases']], [2, 0, 0, 0, 0])
        self.assertEqual([r['router_faults'] for r in n['cases']], [0, 1, 0, 0, 0])
        self.assertEqual([r['lifetime_faults'] for r in n['cases']], [0, 0, 1, 1, 1])

    def test_fault_cause_and_fault_cycle_are_observed_not_assumed_from_injection(self):
        for c, n in zip(self.qa()['cases'][2:], self.native()['cases'][2:]):
            frames, aborted, orphan, first = fault_wire(checked(c['traces'][f'LIFETIME_WIRE_{c["case"]}.hex']))
            event = next(e for e in n['events'] if e['kind'] == 5)
            self.assertEqual(first, event['cycle'])
            self.assertEqual(first, c['lifetime']['fault_cycle'])
            self.assertEqual(event['lifetime_cause'], c['lifetime']['flags'])
            self.assertEqual(c['lifetime']['fatal'], 1)
            self.assertEqual(c['lifetime']['valid'], 0)

    def test_reset_unit_pulses_during_stopped_clock_and_accumulated_causes(self):
        units = self.qa()['guard_units']
        self.assertEqual([u['first_flags'] for u in units], [1, 2, 4, 1, 2, 4, 6])
        self.assertEqual([u['final_flags'] for u in units], [1, 3, 5, 1, 3, 5, 7])
        self.assertEqual([u['clock_stopped_probe'] for u in units], [0, 0, 0, 1, 1, 1, 0])
        self.assertTrue(all(u['cold_valid'] == 1 and u['final_valid'] == 0 for u in units))

    def test_c_fault_retires_logical_pending_and_rejects_late_success_without_io(self):
        n = self.native()
        self.assertEqual([len(c['mailbox_requests']) for c in n['cases']], [176, 26, 101, 101, 101])
        for c in n['cases'][2:]:
            event = next(e for e in c['events'] if e['kind'] == 5)
            self.assertEqual(event['before'], dict(faulted=0, pending=1, sequence=1))
            self.assertEqual(event['after'], dict(faulted=1, pending=0, sequence=1))
            self.assertEqual(event['failed_completion_code'], -1)
            self.assertEqual(event['late_success_api_probe_code'], -1)
            self.assertEqual(event['mailbox_callbacks_before'], event['mailbox_callbacks_after'])
            rejection = c['post_fault_rejection']
            self.assertEqual(rejection['mailbox_before'], rejection['mailbox_after'])
            self.assertEqual(c['final'], dict(faulted=1, pending=0, sequence=1))

    def test_same_edge_actual_hrt_term_cannot_receive_healthy_completion_credit(self):
        c = self.qa()['cases'][4]
        frames = [f for f in c['frames'] if f['kind'] == 'HRT']
        self.assertEqual(len(frames), 1)
        self.assertTrue(frames[0]['invalidated_by_lifetime'])
        self.assertEqual(frames[0]['term'][0], c['lifetime']['fault_cycle'])
        self.assertEqual(c['lifetime']['hrt_enqueued'], 1)
        self.assertEqual(c['lifetime']['hrt_completed'], 0)
        self.assertFalse(any(e['kind'] == 4 for e in self.native()['cases'][4]['events']))

    def test_complete_wire_bytes_match_observed_trace_and_fcs(self):
        for c in self.qa()['cases']:
            frames, aborted, orphan, first = fault_wire(checked(c['traces'][f'LIFETIME_WIRE_{c["case"]}.hex']))
            self.assertEqual(len(frames), len(c['frames']))
            for observed, saved in zip(frames, c['frames']):
                data = checked(saved['wire']).read_bytes()
                self.assertEqual(observed['data'], data)
                self.assertEqual(data[-4:], zlib.crc32(data[:-4]).to_bytes(4, 'little'))
                self.assertEqual(list(observed['term']), saved['term'])
                self.assertEqual(observed['invalidated'], saved['invalidated_by_lifetime'])

    def test_accepted_invalidated_and_unaccepted_words_are_not_crc_failures(self):
        q = self.qa()
        for c in q['cases']:
            self.assertEqual(c['accepted_upload_words'] + c['unaccepted_upload_words'], 1553)
            self.assertEqual(c['accepted_return_words'] + c['unaccepted_return_words'], 113)
            self.assertEqual(c['output_return_words'] + c['invalidated_or_unobserved_accepted_return_words'], c['accepted_return_words'])
        self.assertEqual([c['invalidated_or_unobserved_accepted_return_words'] for c in q['cases']], [0, 0, 12, 12, 12])
        self.assertEqual([len(c['aborted_wire_frames']) for c in q['cases']], [0, 0, 1, 0, 0])
        self.assertFalse(q['partial_or_unaccepted_words_are_crc_failures'])

    def test_parser_rejects_healthy_orphan_data_and_new_start_after_fault(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'trace.hex'
            path.write_text('1 0 0000000000000000 00\n')
            with self.assertRaises(AssertionError):
                fault_wire(path)
            path.write_text('1 1 0707070707070707 ff\n2 1 55555555555555fb 01\n')
            with self.assertRaises(AssertionError):
                fault_wire(path)

    def test_compiled_core_guard_and_wrapper_identity_and_matching_tool_waits(self):
        b = self.binding()
        r = load(checked(b['execution']))
        root = Path(b['execution']['path']).parent
        self.assertEqual(r['status'], 'PASS')
        self.assertEqual([c['returncode'] for c in r['commands']], [0] * 7)
        for c in r['commands']:
            self.assertEqual(load(checked(c['process']))['process_identity'], load(checked(c['terminal']))['process_identity'])
        for name in ['legacy_reset_lifetime.sv', 'legacy_lifetime_fenced_assembly.sv', 'legacy_return_assembly_candidate.sv']:
            relative = Path('src/helix_isac/transport/rtl') / name
            self.assertEqual((root / 'source_archive' / relative).read_bytes(), (PROJECT / relative).read_bytes())
        self.assertEqual(checked(b['method']).read_bytes(), (root / 'source_archive/src/helix_isac/transport/legacy_lifetime_analysis.py').read_bytes())

    def test_model_fault_notification_does_not_claim_irq_dma_quiescence_or_rf_stop(self):
        q = self.qa()
        for key in ['actual_firmware_or_irq_delivery', 'physical_dma_quiescence_or_rf_stop_qualified',
                    'full_cdc_or_physical_clock_reset_timing_qualified', 'continuous_throughput_qualified',
                    'p3_dcp_opened', 'hardware_accessed']:
            self.assertFalse(q[key])
        self.assertFalse(self.native()['physical_dma_quiescence_or_25ms_qualified'])
        self.assertEqual(q['rf_operations'], 0)


if __name__ == '__main__':
    unittest.main()
