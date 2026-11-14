# Model-only review of the pinned production mount. Existing vendor scalar
# exceptions are imported separately, with fallback data constraints removed.
# No new waiver, blanket clock group, or unbounded bundle exception.
proc mount_one {name} {
 set cells [get_cells -quiet -hier -filter "NAME == \"$name\""]
 if {[llength $cells] != 1} {error "Expected one mapped cell: $name"}
 return $cells
}
proc mount_clock {cell} {
 set pins [get_pins -quiet -of_objects $cell -filter {REF_PIN_NAME == C}]
 if {[llength $pins] != 1} {error "Expected FF clock pin: $cell"}
 set clocks [get_clocks -quiet -of_objects $pins]
 if {[llength $clocks] != 1} {error "Expected one model clock: $cell"}
 return $clocks
}
set attrs [open ASYNC_PROPERTIES.tsv w]
puts $attrs "cell\tbefore\tafter"
set fifo_prefix island/receiver/session/transport/fifo
set receivers {}
foreach base {rd_ptr_gray_sync1_reg_reg rd_ptr_gray_sync2_reg_reg} {
 set cells [get_cells -quiet -hier -filter "NAME =~ \"$fifo_prefix/$base*\""]
 if {[llength $cells] != 12} {error "Expected twelve FIFO Gray synchronizer cells: $base"}
 foreach cell $cells {lappend receivers $cell}
}
foreach base {s_rst_sync2_reg_reg s_rst_sync3_reg_reg m_rst_sync2_reg_reg m_rst_sync3_reg_reg
 wr_ptr_update_sync1_reg_reg wr_ptr_update_sync2_reg_reg wr_ptr_update_sync3_reg_reg
 wr_ptr_update_ack_sync1_reg_reg wr_ptr_update_ack_sync2_reg_reg} {lappend receivers [mount_one $fifo_prefix/$base]}
if {[llength $receivers] != 33} {error "Expected33 actual FIFO receiving FFs"}
foreach cell $receivers {
 set before [get_property ASYNC_REG $cell]
 set_property ASYNC_REG TRUE $cell
 puts $attrs [join [list [get_property NAME $cell] $before [get_property ASYNC_REG $cell]] "\t"]
}
close $attrs

set data_log [open BUNDLE_DESTINATIONS.tsv w]
puts $data_log "bundle\tdestination\tsource_cell\tsource_clock\tdest_clock\tkind"
set bounds [open BUNDLE_BOUNDS.tsv w]
puts $bounds "bundle\tnamed_source_ff\tactual_source_ff\tdestination_ff\tconstants\tbudget_ns"
set paths_file [open SOURCE_BIT_PATHS.tsv w]
puts $paths_file "bundle\tsource_cell\tdestination\tstartpoint\tendpoint\trequirement_ns\tslack_ns"
set jobs {}
set inp [open EXPECTED_BUNDLES.tsv r];gets $inp header
while {[gets $inp line] >= 0} {
 if {$line == ""} {continue}
 lassign [split $line "\t"] prefix expected_sources expected_dest expected_sc expected_dc
 set named_sources [get_cells -quiet -hier -filter "NAME =~ \"$prefix/src_hsdata_ff_reg*\""]
 set destinations [get_cells -quiet -hier -filter "NAME =~ \"$prefix/dest_hsdata_ff_reg*\""]
 if {[llength $named_sources] != $expected_sources || [llength $destinations] != $expected_dest} {error "Mapped bundle inventory differs: $prefix"}
 lappend jobs [list $prefix $named_sources $destinations $expected_sc $expected_dc]
}
close $inp
if {[llength $jobs] != 14} {error "Expected14 actual XPM bundles"}
foreach pair [list [list FIFO_GRAY rd_ptr_gray_reg_reg rd_ptr_gray_sync1_reg_reg] [list FIFO_FRAME wr_ptr_sync_gray_reg_reg wr_ptr_gray_sync1_reg_reg]] {
 lassign $pair label source_base dest_base
 set sources [get_cells -quiet -hier -filter "NAME =~ \"$fifo_prefix/$source_base*\""]
 set destinations [get_cells -quiet -hier -filter "NAME =~ \"$fifo_prefix/$dest_base*\""]
 if {[llength $sources] != 12 || [llength $destinations] != 12} {error "Expected12-bit FIFO bundle: $label"}
 set sc [get_property NAME [mount_clock [lindex $sources 0]]]
 set dc [get_property NAME [mount_clock [lindex $destinations 0]]]
 lappend jobs [list $label $sources $destinations $sc $dc]
}
foreach job $jobs {
 lassign $job prefix named_sources destinations expected_sc expected_dc
 set actual_names [dict create];set timed_rows {};set constants 0;set budget 1.0e9
 foreach dest $destinations {
  set dest_name [get_property NAME $dest];set dc [mount_clock $dest]
  if {[get_property NAME $dc] != $expected_dc} {error "Unexpected destination clock: $dest_name"}
  set dest_pin [get_pins -of_objects $dest -filter {REF_PIN_NAME == D}]
  set starts [all_fanin -flat -startpoints_only -to $dest_pin]
  if {![llength $starts]} {set starts [get_pins -quiet -of_objects [get_nets -of_objects $dest_pin] -filter {DIRECTION == OUT}]}
  if {[llength $starts] != 1} {error "Destination has unknown/non-single source: $dest_name"}
  set start [lindex $starts 0]
  if {[get_property CLASS $start] != "pin"} {error "Unclocked external bundle source: $dest_name"}
  set source [get_cells -of_objects $start];set ref [get_property REF_NAME $source]
  if {$ref == "GND" || $ref == "VCC"} {
   incr constants
   puts $data_log [join [list $prefix $dest_name [get_property NAME $source] NA $expected_dc $ref] "\t"]
  } else {
   if {$ref ni {FDRE FDSE FDCE FDPE}} {error "Unexpected data driver: $dest_name $ref"}
   set sc [mount_clock $source];set source_name [get_property NAME $source]
   if {[get_property NAME $sc] != $expected_sc} {error "Unexpected source clock: $source_name"}
   set budget [expr {min($budget,[get_property PERIOD $sc],[get_property PERIOD $dc])}]
   dict set actual_names $source_name 1
   lappend timed_rows [list $source_name $dest_name]
   puts $data_log [join [list $prefix $dest_name $source_name $expected_sc $expected_dc REGISTER] "\t"]
  }
 }
 if {![llength $timed_rows] || $budget <= 0 || $budget > 10.0} {error "Invalid effective model budget: $prefix"}
 set actual_sources {}
 foreach name [dict keys $actual_names] {lappend actual_sources [mount_one $name]}
 set_max_delay $budget -datapath_only -from $actual_sources -to $destinations
 set_bus_skew $budget -from $actual_sources -to $destinations
 puts $bounds [join [list $prefix [llength $named_sources] [llength $actual_sources] [llength $destinations] $constants $budget] "\t"]
 foreach row $timed_rows {
  lassign $row source_name dest_name
  set source [mount_one $source_name];set dest [mount_one $dest_name]
  set paths [get_timing_paths -from $source -to $dest -delay_type max -max_paths 1]
  if {[llength $paths] != 1} {error "Mapped source bit untimed or overridden: $prefix $source_name $dest_name"}
  set path [lindex $paths 0];set requirement [get_property REQUIREMENT $path]
  if {$requirement <= 0 || abs($requirement-$budget)>0.002} {error "Effective budget differs: $prefix $requirement $budget"}
  puts $paths_file [join [list $prefix $source_name $dest_name [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] $requirement [get_property SLACK $path]] "\t"]
 }
}
close $bounds;close $data_log;close $paths_file
report_bus_skew -file BUS_SKEW.rpt
report_exceptions -file EFFECTIVE_EXCEPTIONS.rpt
write_xdc -force APPLIED_CONSTRAINTS.xdc
