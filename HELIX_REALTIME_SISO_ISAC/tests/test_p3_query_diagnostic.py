"""Read-only query API contract and archived license/open evidence; no Vivado."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from helix_isac.storage import PROJECT, checked, load


# Handles deliberately have a different representation from NAME strings.
# This models the API failure, not actual Vivado hierarchy or clock identity.
MOCK_API = r'''
set tx0 design_1_i/tx_blocks/tx_buffer_top_0
set tx1 design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
set rx design_1_i/rx_blocks
set mac design_1_i/udp_stack_0/eth_mac_inst
set cells [list $tx0 $tx1 $tx0/U0 $tx1/U0 $rx $mac $mac/state_reg]
proc unwrap {obj kind} {
 if {[llength $obj]==1} {set obj [lindex $obj 0]}
 if {[llength $obj]!=2 || [lindex $obj 0] ne $kind} {error "untyped object rejected: $obj"}
 return [lindex $obj 1]
}
proc get_cells {args} {
 global cells
 set i [lsearch -exact $args -filter]
 if {$i<0} {set selected [list [lindex $args end]]} else {
  set filter [lindex $args [expr {$i+1}]];set selected {}
  if {$filter eq "IS_PRIMITIVE == 0"} {
   foreach n $cells {if {![string match */U0 $n] && ![string match */state_reg $n]} {lappend selected $n}}
  } elseif {[string match {REF_NAME*} $filter]} {
   foreach n $cells {if {[string match */state_reg $n]} {lappend selected $n}}
  } elseif {[regexp {^NAME == "(.*)"$} $filter -> exact]} {
   foreach n $cells {if {$n eq $exact} {lappend selected $n}}
  } elseif {[regexp {^NAME =~ (.*)$} $filter -> pattern]} {
   foreach n $cells {if {[string match $pattern $n]} {lappend selected $n}}
  } else {error "unmodeled filter: $filter"}
 }
 set out {};foreach n $selected {if {$n in $cells} {lappend out [list CELL $n]}};return $out
}
proc get_property {key obj} {
 set t $obj;if {[llength $t]==1} {set t [lindex $t 0]}
 set kind [lindex $t 0];set name [unwrap $obj $kind]
 switch $kind {
  CELL {
   switch $key {
    NAME {return $name}
    REF_NAME {if {[string match */state_reg $name]} {return FDRE};return fixture_hierarchy}
    INIT {return 0}
   }
  }
  PIN {
   switch $key {NAME {return $name} REF_PIN_NAME {return [lindex [split $name /] end]} DIRECTION {return IN}}
  }
  CLOCK {
   switch $key {NAME {return $name} PERIOD {return 6.4} WAVEFORM {return {0 3.2}} IS_GENERATED {return 0} MASTER_CLOCK {return {}} SOURCE_PINS {return fixture_source}}
  }
 }
 error "unmodeled property: $key $obj"
}
proc list_property {obj} {
 set t $obj;if {[llength $t]==1} {set t [lindex $t 0]};unwrap $obj [lindex $t 0]
 switch [lindex $t 0] {CELL {return {NAME REF_NAME INIT}} CLOCK {return {NAME PERIOD WAVEFORM IS_GENERATED MASTER_CLOCK SOURCE_PINS}}}
 error "unmodeled property list"
}
proc get_pins {args} {
 set n [unwrap [lindex $args [expr {[lsearch -exact $args -of_objects]+1}]] CELL]
 if {[lsearch -exact $args -filter]>=0} {return [list [list PIN $n/C]]}
 return [list [list PIN $n/clk] [list PIN $n/rst]]
}
proc get_nets {args} {
 if {[lsearch -exact $args -segments]<0} {error "electrical net segments not requested"}
 return {fixture_net fixture_alias}
}
proc get_clocks {args} {return [list [list CLOCK fixture_clock]]}
proc report_clocks {args} {set f [open [lindex $args end] w];puts $f "fixture only";close $f}
'''


class P3QueryDiagnosticTests(unittest.TestCase):
    diagnostic = PROJECT / 'results/sdfec_license_diagnostic_002'
    query = PROJECT / 'src/helix_isac/transport/constraints/p3_boundary_query.tcl'

    def run_tcl(self, source):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script = root / 'query.tcl'
            script.write_text(MOCK_API + '\n' + source)
            result = subprocess.run(['/usr/bin/tclsh', str(script)], cwd=root,
                                    capture_output=True, timeout=10)
            files = {p.name: p.read_text() for p in root.glob('*.tsv')}
        return result, files

    def test_original_query_reproduces_raw_name_property_error(self):
        plan = load(self.diagnostic / 'P3_QUERY_CORRECTION_PLAN.json')
        old = checked(plan['executed_query']).read_text()
        result, _ = self.run_tcl(old)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'untyped object rejected', result.stderr)
        self.assertNotIn(b'P3 preserved TX boundary absent', result.stderr)

    def test_complete_corrected_query_retains_typed_handles_and_inventory(self):
        result, files = self.run_tcl(self.query.read_text())
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(files['TX_BEFORE.tsv'], files['TX_AFTER.tsv'])
        self.assertEqual(len(files['TX_BEFORE.tsv'].splitlines()), 9)
        self.assertIn('fixture_alias', files['BOUNDARY_PINS.tsv'])
        self.assertIn('fixture_clock', files['ACTUAL_CLOCKS.tsv'])
        self.assertIn('eth_mac_inst/state_reg\tFDRE', files['MAC_REGISTER_CLOCKS.tsv'])

    def test_actual_license_success_and_query_failure_are_separate(self):
        summary = load(self.diagnostic / 'DIAGNOSTIC_SUMMARY.json')
        diag = load(checked(summary['diagnostic']))
        receipt = load(checked(summary['p3_receipt']))
        self.assertTrue(diag['lmdiag_permitted'])
        self.assertTrue(diag['license_records'][0]['hostid_binding_matches_observed'])
        self.assertTrue(summary['vivado_readonly_open_succeeded'])
        self.assertFalse(summary['boundary_query_completed'])
        self.assertFalse(summary['missing_tx_hierarchy_proven'])
        self.assertEqual(receipt['status'], 'FAILED')
        output = checked(receipt['tool_execution']['stdout']).read_text()
        self.assertIn('open_checkpoint: Time', output)
        self.assertIn('HELIX_PHASE after_read', output)
        self.assertIn('HELIX_PHASE before_boundary_query', output)
        error = checked(receipt['tool_execution']['stderr']).read_text()
        self.assertIn("Invalid option value 'design_1_i/tx_blocks/tx_buffer_top_0'", error)
        self.assertIn('UNKNOWN', summary['original_root_cause'])
        self.assertEqual(summary['p3_opens_this_authorization'], 1)
        for row in diag['commands']:
            p = load(checked(row['process']))
            t = load(checked(row['terminal']))
            self.assertEqual(p['process_identity'], t['process_identity'])
            self.assertEqual(t['returncode'], 0)
        for key in ['license_contents_copied', 'license_modified', 'raw_diagnostic_output_persisted',
                    'hostid_or_signature_published', 'hardware_accessed']:
            self.assertFalse(diag[key])

    def test_loader_failure_is_preserved_and_reference_alias_is_source_only(self):
        summary = load(self.diagnostic / 'DIAGNOSTIC_SUMMARY.json')
        failure = load(checked(summary['initial_loader_failure']))
        self.assertFalse(failure['flexnet_checkout_started'])
        self.assertFalse(failure['p3_retry_started'])
        alias = summary['reference_clock_alias']
        self.assertIn(alias['expression'], checked(alias['source']).read_text())
        self.assertEqual(alias['scope'], 'REFERENCE_SOURCE_ONLY_NOT_ACTUAL_P3_NET_IDENTITY')
        self.assertEqual(summary['native_observer_draft']['status'], 'WIP_UNCOMPILED_NOT_INTEGRATED')
