# Exact OOC hierarchy only. Widths measured from mac_owner_synth_001, not
# inherited from the differently pruned full-FFT candidate.
set rxr_scope "receiver/"
set rxr_source_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 1024 UDP_BUNDLE 1024]
set rxr_dest_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 1024 UDP_BUNDLE 1024]
source $mac_owner_common
set rxr_scope ""
set rxr_log [open INSTANCE_CONSTRAINTS.tsv a]
rxr_bit FINAL_MAC_FAULT final_fault_level_reg final_fault_sync_reg\[0\]
close $rxr_log
set f [open MAC_ASYNC_PROPERTIES.tsv w];puts $f "cell ASYNC_REG"
foreach name {final_fault_sync_reg[0] final_fault_sync_reg[1]} {
 set c [rxr_one $name];set value [get_property ASYNC_REG $c]
 if {[string tolower $value] ni {true 1}} {error "new final fault receiver lacks ASYNC_REG"}
 puts $f "$c $value"
}
close $f
set groups [list \
 [list GRAY_RETURN receiver/session/transport/fifo/rd_ptr_gray_reg_reg* receiver/session/transport/fifo/rd_ptr_gray_sync1_reg_reg* 12 12 4.069010416] \
 [list FRAME_POINTER receiver/session/transport/fifo/wr_ptr_sync_gray_reg_reg* receiver/session/transport/fifo/wr_ptr_gray_sync1_reg_reg* 12 12 4.069010416] \
 [list COMMAND_BUNDLE receiver/session/control/commands/src_hsdata_ff_reg* receiver/session/control/commands/dest_hsdata_ff_reg* 200 200 4.069010416] \
 [list RF_BUNDLE receiver/session/control/rf_bank/src_hsdata_ff_reg* receiver/session/control/rf_bank/dest_hsdata_ff_reg* 1024 1024 4.069010416] \
 [list UDP_BUNDLE receiver/session/control/udp_bank/src_hsdata_ff_reg* receiver/session/control/udp_bank/dest_hsdata_ff_reg* 1024 1024 6.4]]
set f [open MAC_BUS_PATHS.tsv w];puts $f "group source destination requirement_ns slack_ns"
foreach group $groups {
 lassign $group name from to sw dw budget
 set sources [rxr_bus $from $sw];set destinations [rxr_bus $to $dw]
 set paths [get_timing_paths -from $sources -to $destinations -max_paths [expr {$dw+1}] -nworst 1]
 if {[llength $paths]!=$dw} {error "one actual timing path per destination required: $name"}
 set covered_sources {};set covered_destinations {}
 foreach path $paths {
  set start [get_property STARTPOINT_PIN $path];set end [get_property ENDPOINT_PIN $path]
  set src [get_cells -of_objects [get_pins $start]];set dst [get_cells -of_objects [get_pins $end]]
  if {[llength $src]!=1 || [llength $dst]!=1 || [lsearch -exact $sources $src]<0 || [lsearch -exact $destinations $dst]<0} {error "unexpected MAC timing endpoint"}
  set req [get_property REQUIREMENT $path]
  if {$req<=0 || $req>$budget+0.002} {error "MAC bounded bus is untimed or overridden: $name"}
  set qnets [get_nets -segments -of_objects [get_pins $src/Q]]
  set dnets [get_nets -segments -of_objects [get_pins $dst/D]]
  set direct 0;foreach net $qnets {if {[lsearch -exact $dnets $net]>=0} {set direct 1}}
  if {!$direct} {error "source-Q/destination-D connection unproven: $name"}
  lappend covered_sources $src;lappend covered_destinations $dst
  puts $f "$name $src $dst $req [get_property SLACK $path]"
 }
 if {[lsort -unique $covered_sources]!=[lsort $sources] || [lsort -unique $covered_destinations]!=[lsort $destinations]} {error "incomplete MAC bus coverage: $name"}
}
close $f
report_exceptions -file MAC_INSTANCE_EXCEPTIONS.rpt
report_bus_skew -file MAC_BUS_SKEW.rpt
write_xdc -force MAC_APPLIED_CONSTRAINTS.xdc
