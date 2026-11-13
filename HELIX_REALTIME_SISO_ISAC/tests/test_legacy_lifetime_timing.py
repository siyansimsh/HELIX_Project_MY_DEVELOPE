"""Evidence for bounded assembly timing constraints, never physical qualification."""
from pathlib import Path
import unittest
import subprocess
from helix_isac.storage import PROJECT, load, checked
from helix_isac.transport.legacy_lifetime_timing import rows, logical_edif


class LifetimeTimingEvidenceTests(unittest.TestCase):
    stage = PROJECT / 'results/legacy_lifetime_timing_validation_001'

    def binding(self):
        return load(self.stage / 'ACCEPTED_EXECUTIONS.json')

    def qa(self):
        return load(checked(self.binding()['qa']))

    def root(self):
        return Path(self.binding()['execution']['path']).parent

    def test_actual_inverted_launch_init_and_six_destination_stages(self):
        q = self.qa()
        self.assertEqual((q['registered_launch']['cell'], q['registered_launch']['type'], q['registered_launch']['init']),
                         ('reset_launch_reg_inv', 'FDCE', "1'b0"))
        release = [r for r in q['reset_primitives'] if '_release/' in r['cell']]
        self.assertEqual(len(release), 6)
        for r in release:
            self.assertEqual(r['init'], "1'b0")
            self.assertEqual(r['type'], 'FDCE')
            self.assertIn(r['async_reg'].lower(), ['true', '1'])
        reset = [r for r in q['reset_primitives'] if r['cell'].startswith('core/sm/vt_single_sync_rx_rst/')]
        self.assertEqual(len(reset), 2)
        self.assertTrue(all(r['init'] == "1'b1" for r in reset))
        self.assertFalse(q['sm_init1_cold_clock_stop_qualification'])

    def test_original44_failing_paths_are_explicit_and_reviewed_model_passes(self):
        q = self.qa()
        self.assertEqual(len(q['failing_paths_before']), 44)
        self.assertTrue(all(float(r['slack_ns']) < 0 for r in q['failing_paths_before']))
        self.assertEqual(q['failing_paths_after'], 0)
        self.assertGreaterEqual(q['wns_ns'], 0)

    def test_all36_gray_bits_remain_timed_under_source_period_budget(self):
        r = rows(self.root() / 'BOUNDED_GRAY_PATHS.tsv')
        self.assertEqual(len(r), 36)
        self.assertEqual(len({x['dest'] for x in r}), 36)
        for x in r:
            self.assertAlmostEqual(float(x['requirement_ns']), 6.4 if x['source_clock'] == 'udp_model' else 4.069, places=3)
            self.assertGreaterEqual(float(x['slack_ns']), 0)
        groups = self.qa()['groups']
        self.assertEqual(sum(g['kind'] == 'gray' for g in groups), 8)

    def test_all105_receiving_stage_arcs_are_finite_and_nonnegative(self):
        r = rows(self.root() / 'RECEIVING_STAGE_PATHS.tsv')
        self.assertEqual(len(r), 105)
        self.assertTrue(all(float(x['requirement_ns']) > 0 and float(x['slack_ns']) >= 0 for x in r))
        self.assertEqual(sum(x['group'].endswith('_RESET_RELEASE') for x in r), 3)

    def test_six_scalar_cuts_are_first_stage_and_reset_clr_cuts_are_exact(self):
        q = self.qa()
        self.assertEqual(sum(g['kind'] == 'single_bit' for g in q['groups']), 6)
        r = rows(self.root() / 'RESET_EXCEPTIONS.tsv')
        self.assertEqual(len(r), 4)
        self.assertEqual({x['dest'] for x in r}, {f'{d}_release/release_pipe_reg[{s}]/CLR' for d in ['rx', 'rf'] for s in range(2)})
        self.assertTrue(all(x['source'] == 'reset_launch_reg_inv/C' for x in r))

    def test_same_clock_udp_reset_recovery_paths_are_left_timed(self):
        r = rows(self.root() / 'UDP_RESET_PATHS_LEFT_TIMED.tsv')
        self.assertEqual(len(r), 2)
        self.assertTrue(all(float(x['requirement_ns']) > 0 and float(x['slack_ns']) >= 0 for x in r))
        self.assertEqual({x['dest'] for x in r}, {f'udp_release/release_pipe_reg[{i}]/CLR' for i in range(2)})

    def test_edif_cells_nets_and_properties_are_unchanged(self):
        root = self.root()
        self.assertEqual(logical_edif((root / 'NETLIST_BEFORE.edf').read_text()), logical_edif((root / 'NETLIST_AFTER.edf').read_text()))
        self.assertEqual((root / 'CELL_INVENTORY_BEFORE.tsv').read_bytes(), (root / 'CELL_INVENTORY_REVIEWED.tsv').read_bytes())
        q = self.qa()
        self.assertTrue(q['logical_netlist_unchanged'])
        self.assertTrue(q['cell_properties_unchanged'])

    def test_edif_normalization_cannot_hide_function_or_property_changes(self):
        a = '(edif test (timeStamp 2026 11 14 1 2 3) (property INIT 0))'
        b = '(edif test (timeStamp 2026 11 14 9 8 7) (property INIT 0))'
        self.assertEqual(logical_edif(a), logical_edif(b))
        self.assertNotEqual(logical_edif(a), logical_edif(b.replace('INIT 0', 'INIT 1')))
        with self.assertRaises(AssertionError):
            logical_edif('(edif test (property INIT 0))')

    def test_tcl_pair_comparison_accepts_quoting_but_rejects_wrong_or_missing_endpoint(self):
        path = PROJECT / 'src/helix_isac/transport/constraints/legacy_lifetime_inventory.tcl'
        definitions = path.read_text().split('helix_phase before_inventory\n')[0]
        body = r'''
set a [list [list source/C {dest[0]/D}] [list second/C {dest[1]/D}]]
set b {{{second/C} {dest[1]/D}} {{source/C} {dest[0]/D}}}
if {![lf_pairs_equal $a $b]} {error "equivalent quoting/order rejected"}
if {[lf_pairs_equal $a [lrange $b 0 0]]} {error "missing endpoint accepted"}
if {[lf_pairs_equal $a {{{source/C} {wrong[0]/D}} {{second/C} {dest[1]/D}}}]} {error "wrong endpoint accepted"}
puts PASS
'''
        result = subprocess.run(['/usr/bin/tclsh'], input=definitions + body, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'PASS')

    def test_only_new_input_dcp_is_used_and_tool_waits_match(self):
        b = self.binding()
        r = load(checked(b['execution']))
        self.assertEqual(r['status'], 'PASS')
        i = load(checked(self.qa()['input']))
        self.assertEqual(Path(i['original']['path']), PROJECT / 'results/legacy_lifetime_cdc_synth_002/legacy_lifetime_cdc_assembly/candidate_synth.dcp')
        self.assertEqual(i['original']['sha256'], i['copy']['sha256'])
        checked(i['original']); checked(i['copy'])
        tool = r['tool_execution']
        self.assertEqual(load(checked(tool['process']))['process_identity'], load(checked(tool['terminal']))['process_identity'])
        self.assertEqual(r['new_synthesis_runs'], 0)

    def test_model_constraints_do_not_claim_board_dma_or_production_timing(self):
        q = self.qa()
        for key in ['cdc_waivers_added', 'blanket_clock_groups_added', 'resynthesized', 'actual_firmware_or_dma_integrated',
                    'physical_clock_reset_io_or_pnr_qualified', 'continuous_throughput_or_25ms_qualified',
                    'rf_stop_qualified', 'p3_dcp_opened', 'hardware_accessed']:
            self.assertFalse(q[key])
        self.assertFalse(any(r['severity'] == 'Critical' and r['count'] for r in q['cdc_summary']))


if __name__ == '__main__':
    unittest.main()
