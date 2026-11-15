# Pinned TCC1 control OOC candidate ONLY; input clocks RF4.069 / CTRL10ns.
# No clock groups or waivers. Actual data sources remain individually timed.
set cuts [open SYNC_CUTS.tsv w]
puts $cuts "source\tdestination\tsource_clock\tdest_clock\tasync_reg\tignored_path_count\tignored_slack"
set stages [open RECEIVING_STAGE_PATHS.tsv w]
puts $stages "source\tdestination\trequirement_ns\tslack_ns"
set groups {}
foreach prefix {mailbox/commands mailbox/response_lo mailbox/response_hi} {
 lappend groups [list $prefix/src_sendd_ff_reg $prefix/xpm_cdc_single_src2dest_inst/syncstages_ff_reg 3]
 lappend groups [list $prefix/dest_req_ff_reg $prefix/xpm_cdc_single_dest2src_inst/syncstages_ff_reg 3]
}
# The retained fault_level is mapped onto command_fault in this exact netlist.
lappend groups [list mailbox/command_fault_reg mailbox/peer_sync_reg 2]
lappend groups [list rf_command_ready_reg mailbox/ready_sync_reg 2]
foreach group $groups {
 lassign $group launch base count
 set a [one $launch];set first [one [format {%s[0]} $base]]
 set sc [clock_of $a];set dc [clock_of $first]
 if {$sc == $dc} {error "Expected asynchronous launch: $launch"}
 set dp [get_pins -of_objects $first -filter {REF_PIN_NAME == D}]
 set before [get_timing_paths -from $a -to $dp -max_paths 1]
 if {[llength $before] != 1} {error "First-stage path missing/previously overridden: $launch"}
 foreach i [lrange {0 1 2} 0 [expr {$count-1}]] {
  set c [one [format {%s[%d]} $base $i]]
  if {![get_property ASYNC_REG $c]} {error "Receiving stage lacks ASYNC_REG: $c"}
  if {$i != 0} {
   set prev [one [format {%s[%d]} $base [expr {$i-1}]]]
   set paths [get_timing_paths -from $prev -to $c -max_paths 1]
   if {[llength $paths] != 1} {error "Receiving stage-to-stage path not timed: $c"}
   set path [lindex $paths 0]
   puts $stages [join [list $prev $c [get_property REQUIREMENT $path] [get_property SLACK $path]] "\t"]
  }
 }
 set_false_path -from $a -to $dp
 # Explicit -from/-to can return an ignored path object rather than an empty
 # collection. Prove the exact path with the dedicated user_ignored selector.
 set ignored [get_timing_paths -from $a -to $dp -user_ignored -max_paths 1]
 if {[llength $ignored] != 1} {error "First-stage exception not present in user_ignored"}
 set ignored_path [lindex $ignored 0]
 if {[get_property STARTPOINT_PIN $ignored_path] != "$a/C" || [get_property ENDPOINT_PIN $ignored_path] != $dp} {error "Ignored path identity differs"}
 puts $cuts [join [list $a $first $sc $dc [get_property ASYNC_REG $first] [llength $ignored] [get_property SLACK $ignored_path]] "\t"]
};close $cuts;close $stages

set bounds [open BUNDLE_BOUNDS.tsv w]
puts $bounds "bundle\tactual_sources\tdestinations\tbudget_ns"
set bits [open SOURCE_BIT_PATHS.tsv w]
puts $bits "bundle\tsource\tdestination\tstartpoint\tendpoint\trequirement_ns\tslack_ns"
foreach spec {{mailbox/commands 360 ctrl_model rf_model} {mailbox/response_lo 704 rf_model ctrl_model} {mailbox/response_hi 704 rf_model ctrl_model}} {
 lassign $spec prefix width expected_sc expected_dc
 set destinations [get_cells -hier -filter "NAME =~ \"$prefix/dest_hsdata_ff_reg*\""]
 if {[llength $destinations] != $width} {error "Expected full destination bus: $prefix"}
 set actual [dict create];set pairs {};set budget 1.0e9
 foreach dest [lsort $destinations] {
  set dp [get_pins -of_objects $dest -filter {REF_PIN_NAME == D}]
  set starts [all_fanin -flat -startpoints_only -to $dp]
  if {[llength $starts] != 1 || [get_property CLASS [lindex $starts 0]] != "pin"} {error "Unknown bundle driver: $dest"}
  set source [get_cells -of_objects [lindex $starts 0]]
  if {[get_property REF_NAME $source] ni {FDRE FDSE FDCE FDPE}} {error "Unexpected non-FF source: $source"}
  set sc [clock_of $source];set dc [clock_of $dest]
  if {$sc != $expected_sc || $dc != $expected_dc} {error "Unexpected bundle clocks: $prefix"}
  set budget [expr {min($budget,[get_property PERIOD $sc],[get_property PERIOD $dc])}]
  dict set actual $source 1;lappend pairs [list $source $dest]
 }
 if {[dict size $actual] != $width || abs($budget-4.069)>0.000001} {error "Pinned mapping/budget differs: $prefix"}
 set sources {};foreach name [dict keys $actual] {lappend sources [one $name]}
 set_max_delay $budget -datapath_only -from $sources -to $destinations
 set_bus_skew $budget -from $sources -to $destinations
 puts $bounds [join [list $prefix [llength $sources] [llength $destinations] $budget] "\t"]
 foreach pair $pairs {
  lassign $pair source dest
  set paths [get_timing_paths -from $source -to $dest -delay_type max -max_paths 1]
  if {[llength $paths] != 1} {error "Bundle bit is untimed or overridden: $source $dest"}
  set path [lindex $paths 0];set requirement [get_property REQUIREMENT $path]
  if {abs($requirement-$budget)>0.002} {error "Effective bit budget differs: $source"}
  puts $bits [join [list $prefix $source $dest [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] $requirement [get_property SLACK $path]] "\t"]
 }
};close $bounds;close $bits

set f [open CROSS_CLOCK_REVIEWED.tsv w]
puts $f "source_clock\tdest_clock\tstartpoint\tendpoint\trequirement_ns\tslack_ns"
foreach pair {{rf_model ctrl_model} {ctrl_model rf_model}} {
 lassign $pair sc dc
 foreach path [get_timing_paths -from [get_clocks $sc] -to [get_clocks $dc] -delay_type max -no_report_unconstrained -max_paths 5000] {
  puts $f [join [list $sc $dc [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property REQUIREMENT $path] [get_property SLACK $path]] "\t"]
 }
};close $f
set f [open PRIMITIVES_AFTER.tsv w]
foreach c [lsort [get_cells -hier -filter {IS_PRIMITIVE == 1}]] {
 puts $f [join [list $c [get_property REF_NAME $c] [get_property -quiet INIT $c] [get_property -quiet ASYNC_REG $c]] "\t"]
};close $f
report_timing_summary -file TIMING_REVIEWED.rpt
report_cdc -details -file CDC_REVIEWED.rpt
report_bus_skew -file BUS_SKEW.rpt
report_exceptions -file EFFECTIVE_EXCEPTIONS.rpt
report_exceptions -ignored -file IGNORED_EXCEPTIONS.rpt
report_timing -user_ignored -max_paths 20 -file IGNORED_FIRST_STAGE_PATHS.rpt
set latch [one mailbox/reset_event_reg]
set preset [get_pins -of_objects $latch -filter {REF_PIN_NAME == PRE}]
if {[llength $preset] != 1} {error "Expected reset-event preset pin"}
set driver_pins [get_pins -of_objects [get_nets -of_objects $preset] -filter {DIRECTION == OUT}]
if {[llength $driver_pins] != 1} {error "Expected single reset-event preset driver"}
set driver [get_cells -of_objects $driver_pins]
set input_pins [get_pins -of_objects $driver -filter {DIRECTION == IN}]
set starts [all_fanin -flat -startpoints_only -to $input_pins]
set f [open RESET_PRESET.tsv w]
puts $f "latch\tlatch_ref\tclock\tpreset_pin\tdriver\tdriver_ref\tdriver_init\tinput_count\tsource_count\tsource_class\tsource_name"
puts $f [join [list $latch [get_property REF_NAME $latch] [clock_of $latch] $preset $driver [get_property REF_NAME $driver] [get_property -quiet INIT $driver] [llength $input_pins] [llength $starts] [get_property CLASS $starts] [get_property NAME $starts]] "\t"]
close $f
report_methodology -file METHODOLOGY.rpt
check_timing -verbose -file CHECK_TIMING.rpt
write_xdc -force APPLIED_CONSTRAINTS.xdc
set f [open REVIEW_METRICS.json w]
set rf [get_property SLACK [get_timing_paths -from [get_clocks rf_model] -to [get_clocks rf_model] -max_paths 1]]
set ctrl [get_property SLACK [get_timing_paths -from [get_clocks ctrl_model] -to [get_clocks ctrl_model] -max_paths 1]]
set worst [get_property SLACK [get_timing_paths -max_paths 1]]
puts $f [format {{"rf_internal_wns_ns":%.6f,"ctrl_internal_wns_ns":%.6f,"model_all_clock_wns_ns":%.6f}} $rf $ctrl $worst]
close $f
helix_phase before_derived_checkpoint
write_checkpoint candidate_scoped_review.dcp
helix_phase complete
exit 0
