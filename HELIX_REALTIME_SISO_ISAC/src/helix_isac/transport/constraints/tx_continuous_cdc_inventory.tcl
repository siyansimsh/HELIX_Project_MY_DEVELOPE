proc one {name} {
 set c [get_cells -quiet -hier -filter "NAME == \"$name\""]
 if {[llength $c] != 1} {error "Expected one cell: $name"};return $c
}
proc clock_of {c} {
 set cl [get_clocks -quiet -of_objects [get_pins -of_objects $c -filter {REF_PIN_NAME == C}]]
 if {[llength $cl] != 1} {error "Expected one FF clock: $c"};return $cl
}
write_xdc -force IMPORTED.xdc
report_clocks -file CLOCKS.rpt
report_cdc -details -file CDC_IMPORTED.rpt
report_timing_summary -file TIMING_IMPORTED.rpt
set f [open PRIMITIVES.tsv w]
foreach c [lsort [get_cells -hier -filter {IS_PRIMITIVE == 1}]] {
 puts $f [join [list $c [get_property REF_NAME $c] [get_property -quiet INIT $c] [get_property -quiet ASYNC_REG $c]] "\t"]
};close $f
set f [open BUNDLES.tsv w];puts $f "bundle\tnamed_sources\tdestinations\tactual_sources\tconstants"
set d [open BUNDLE_DRIVERS.tsv w];puts $d "bundle\tdestination\tinput_pin\tsource\tsource_pin\ttype\tsource_clock\tdest_clock"
foreach prefix {mailbox/commands mailbox/response_lo mailbox/response_hi} {
 set src [get_cells -hier -filter "NAME =~ \"$prefix/src_hsdata_ff_reg*\""]
 set dst [get_cells -hier -filter "NAME =~ \"$prefix/dest_hsdata_ff_reg*\""]
 set actual [dict create];set constants 0
 foreach c [lsort $dst] {
  set dp [get_pins -of_objects $c -filter {REF_PIN_NAME == D}]
  set starts [all_fanin -flat -startpoints_only -to $dp]
  if {![llength $starts]} {set starts [get_pins -quiet -of_objects [get_nets -of_objects $dp] -filter {DIRECTION == OUT}]}
  if {[llength $starts] != 1} {error "Unknown driver: $c"}
  set start [lindex $starts 0];set sc [get_cells -of_objects $start];set ref [get_property REF_NAME $sc];set clock NA
  if {$ref in {GND VCC}} {incr constants} else {dict set actual $sc 1;set clock [clock_of $sc]}
  puts $d [join [list $prefix $c $dp $sc $start $ref $clock [clock_of $c]] "\t"]
 }
 puts $f [join [list $prefix [llength $src] [llength $dst] [dict size $actual] $constants] "\t"]
};close $f;close $d
set f [open CROSS_CLOCK_PATHS.tsv w];puts $f "source_clock\tdest_clock\tstartpoint\tendpoint\trequirement_ns\tslack_ns"
foreach pair {{rf_model ctrl_model} {ctrl_model rf_model}} {
 lassign $pair sc dc
 foreach path [get_timing_paths -from [get_clocks $sc] -to [get_clocks $dc] -delay_type max -max_paths 5000] {
  puts $f [join [list $sc $dc [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property REQUIREMENT $path] [get_property SLACK $path]] "\t"]
 }
};close $f
if {!$tcc_apply_policy} {helix_phase complete;exit 0}
