# New candidate only: capture logical identity, reset INIT and every failing path.
proc lf_write {file values} {puts $file [join $values "\t"]}
proc lf_pairs_equal {left right} {
 set a {};set b {}
 foreach pair $left {lassign $pair from to;lappend a [list $from $to]}
 foreach pair $right {lassign $pair from to;lappend b [list $from $to]}
 return [expr {[lsort $a] eq [lsort $b]}]
}
proc lf_exact_cell {name} {
 set c [get_cells -quiet -hier -filter [format {NAME == "%s"} $name]]
 if {[llength $c]!=1} {error "one exact cell required: $name"}
 return $c
}
proc lf_pin {name} {
 set p [get_pins -quiet -hier -filter [format {NAME == "%s"} $name]]
 if {[llength $p]!=1} {error "one exact pin required: $name"}
 return $p
}
proc lf_prop {name object} {
 set value [get_property -quiet $name $object]
 if {$value eq ""} {return NONE};return $value
}
proc lf_inventory {path} {
 set f [open $path w];lf_write $f {cell type init async_reg}
 foreach c [lsort [get_cells -hier]] {
  lf_write $f [list $c [get_property REF_NAME $c] [lf_prop INIT $c] [lf_prop ASYNC_REG $c]]
 }
 close $f
}
proc lf_paths {path failing} {
 set f [open $path w]
 lf_write $f {source_clock dest_clock start_pin end_pin slack_ns requirement_ns}
 set argv [list -delay_type max -max_paths 100000 -nworst 1]
 if {$failing} {lappend argv -slack_lesser_than 0}
 set observed {}
 foreach p [get_timing_paths {*}$argv] {
  set a [get_property STARTPOINT_PIN $p];set b [get_property ENDPOINT_PIN $p]
  lappend observed [list $a $b]
  lf_write $f [list [get_property STARTPOINT_CLOCK $p] [get_property ENDPOINT_CLOCK $p] $a $b [get_property SLACK $p] [get_property REQUIREMENT $p]]
 }
 close $f;return [lsort $observed]
}
helix_phase before_inventory
lf_inventory [file join $root CELL_INVENTORY_BEFORE.tsv]
write_edif [file join $root NETLIST_BEFORE.edf]
report_clocks -file [file join $root MODEL_CLOCKS.rpt]
report_timing_summary -file [file join $root TIMING_BEFORE.rpt]
report_cdc -all_checks_per_endpoint -details -file [file join $root CDC_BEFORE.rpt]
report_exceptions -file [file join $root IMPORTED_EXCEPTIONS.rpt]
write_xdc [file join $root IMPORTED_CONSTRAINTS.xdc]
set failures [lf_paths [file join $root FAILING_PATHS_BEFORE.tsv] 1]
if {![lf_pairs_equal $failures $lf_expected_failures]} {error "new DCP failing paths differ from pinned 44 endpoint observations"}
set f [open [file join $root LIFETIME_RESET_PRIMITIVES.tsv] w]
lf_write $f {cell type init async_reg clock clr_startpoints d_drivers}
foreach name {
 reset_launch_reg_inv
 lifetime/armed_reg lifetime/udp_event_reg lifetime/rx_event_reg lifetime/rf_event_reg
 {udp_release/release_pipe_reg[0]} {udp_release/release_pipe_reg[1]}
 {rx_release/release_pipe_reg[0]} {rx_release/release_pipe_reg[1]}
 {rf_release/release_pipe_reg[0]} {rf_release/release_pipe_reg[1]}
 {core/sm/vt_single_sync_rx_rst/dff_reg[0]} {core/sm/vt_single_sync_rx_rst/dff_reg[1]}
} {
 set c [lf_exact_cell $name];set clock [get_clocks -of_objects [get_pins $c/C]]
 set clr [get_pins -quiet $c/CLR];set from NONE
 if {[llength $clr]} {set from [all_fanin -flat -startpoints_only -to $clr]}
 set drivers {}
 foreach p [get_pins -quiet -leaf -of_objects [get_nets -segments -of_objects [get_pins $c/D]] -filter {DIRECTION == OUT}] {
  lappend drivers "${p}:[get_property REF_NAME [get_cells -of_objects $p]]"
 }
 if {[llength $drivers]==0} {set drivers NONE}
 lf_write $f [list $c [get_property REF_NAME $c] [lf_prop INIT $c] [lf_prop ASYNC_REG $c] [join $clock ,] [join $from ,] [join $drivers ,]]
}
close $f
lf_inventory [file join $root CELL_INVENTORY_AFTER.tsv]
helix_phase inventory_complete
