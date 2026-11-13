# Read-only inventory of the already synthesized legacy stream manager.
# No timing exceptions, netlist edits, synthesis, placement or DCP writes.
proc sm_prop {name object} {
 if {[catch {get_property -quiet $name $object} value]} {return "UNAVAILABLE"}
 return $value
}
proc sm_write_row {stream values} {puts $stream [join $values "\t"]}
proc sm_cell {pin} {
 set cells [get_cells -quiet -of_objects [get_pins -quiet $pin]]
 if {[llength $cells] != 1} {error "one cell required for timing pin: $pin"}
 return [lindex $cells 0]
}
proc sm_inventory {path} {
 set f [open $path w]
 sm_write_row $f {cell ref orig_ref init async_reg clocks}
 foreach c [lsort [get_cells -hier]] {
  set clock_pins [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C || REF_PIN_NAME =~ CLK*}]
  set clocks [lsort -unique [get_clocks -quiet -of_objects $clock_pins]]
  sm_write_row $f [list $c [sm_prop REF_NAME $c] [sm_prop ORIG_REF_NAME $c] [sm_prop INIT $c] [sm_prop ASYNC_REG $c] [join $clocks ,]]
 }
 close $f
}
helix_phase before_inventory
sm_inventory [file join $root CELL_INVENTORY_BEFORE.tsv]
report_clocks -file [file join $root MODEL_CLOCKS.rpt]
report_clock_interaction -file [file join $root CLOCK_INTERACTION.rpt]
report_exceptions -file [file join $root IMPORTED_EXCEPTIONS.rpt]
write_xdc -force [file join $root IMPORTED_CONSTRAINTS.xdc]
report_cdc -details -file [file join $root CDC_BEFORE.rpt]
set paths_file [open [file join $root CROSS_CLOCK_PATHS.tsv] w]
sm_write_row $paths_file {source_clock dest_clock start_pin end_pin source_cell dest_cell source_ref dest_ref dest_async_reg dest_init slack_ns requirement_ns logic_levels direct_q_to_d}
foreach pair {{udp_aclk_model rf_aclk_model} {rf_aclk_model udp_aclk_model}} {
 lassign $pair from to
 set source_clock [get_clocks -quiet $from]
 set dest_clock [get_clocks -quiet $to]
 if {[llength $source_clock]!=1 || [llength $dest_clock]!=1} {error "two explicit existing model clocks required"}
 set paths [get_timing_paths -from $source_clock -to $dest_clock -max_paths 10000 -nworst 1]
 foreach path $paths {
  set start [get_property STARTPOINT_PIN $path];set end [get_property ENDPOINT_PIN $path]
  set src [sm_cell $start];set dst [sm_cell $end]
  set qnets [get_nets -quiet -segments -of_objects [get_pins -quiet $src/Q]]
  set dnets [get_nets -quiet -segments -of_objects [get_pins -quiet $dst/D]]
  set direct 0
  foreach n $qnets {if {[lsearch -exact $dnets $n]>=0} {set direct 1}}
  sm_write_row $paths_file [list $from $to $start $end $src $dst [get_property REF_NAME $src] [get_property REF_NAME $dst] [sm_prop ASYNC_REG $dst] [sm_prop INIT $dst] [get_property SLACK $path] [get_property REQUIREMENT $path] [sm_prop LOGIC_LEVELS $path] $direct]
 }
 report_timing -from $source_clock -to $dest_clock -max_paths 10000 -nworst 1 -file [file join $root ${from}_TO_${to}.rpt]
}
close $paths_file
helix_phase before_sync_nets
set f [open [file join $root ASYNC_REGISTER_NETS.tsv] w]
sm_write_row $f {cell ref init async_reg pin direction nets leaf_fanin leaf_fanout}
foreach c [lsort [get_cells -hier -filter {ASYNC_REG == TRUE}]] {
 foreach p [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == D || REF_PIN_NAME == Q || REF_PIN_NAME == R || REF_PIN_NAME == CLR || REF_PIN_NAME == PRE}] {
  set direction [get_property DIRECTION $p]
  set nets [lsort [get_nets -quiet -segments -of_objects $p]]
  set fanin {};set fanout {}
  if {$direction == "IN"} {set fanin [all_fanin -flat -startpoints_only -to $p]}
  if {$direction == "OUT"} {set fanout [all_fanout -flat -endpoints_only -from $p]}
  sm_write_row $f [list $c [get_property REF_NAME $c] [sm_prop INIT $c] [sm_prop ASYNC_REG $c] $p $direction [join $nets ,] [join [lsort $fanin] ,] [join [lsort $fanout] ,]]
 }
}
close $f
report_timing_summary -file [file join $root TIMING_BEFORE.rpt]
sm_inventory [file join $root CELL_INVENTORY_AFTER.tsv]
helix_phase query_complete
if {![info exists sm_continue] || !$sm_continue} {close_design;exit 0}
