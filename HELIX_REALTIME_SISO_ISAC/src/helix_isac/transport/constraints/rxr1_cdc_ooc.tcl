# RXR1 component ONLY, after synth_design and explicit model create_clock.
# No clock-group exception: bounded buses must remain timed. Fail if a named
# structure changes. This is not the deployed top's physical clock/reset map.
if {![info exists rxr_scope]} {set rxr_scope ""}
if {![info exists rxr_source_widths]} {set rxr_source_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 1024 UDP_BUNDLE 1024]}
if {![info exists rxr_dest_widths]} {set rxr_dest_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 1024 UDP_BUNDLE 1024]}
proc rxr_one {name} {
 global rxr_scope
 set cells [get_cells -quiet -hier -filter "NAME == \"$rxr_scope$name\""]
 if {[llength $cells] != 1} {error "RXR1 expected one cell: $name; got [llength $cells]"}
 return $cells
}
proc rxr_bus {pattern count} {
 global rxr_scope
 set cells [get_cells -quiet -hier -filter "NAME =~ \"$rxr_scope$pattern\""]
 if {[llength $cells] != $count} {error "RXR1 bus $pattern expected $count; got [llength $cells]"}
 return $cells
}
set rxr_log [open INSTANCE_CONSTRAINTS.tsv w]
puts $rxr_log "kind name from_count to_count max_delay_ns requirement_ns"
set rxr_attrs [open ASYNC_PROPERTIES.tsv w]
puts $rxr_attrs "cell ASYNC_REG"
# Only receiving stages of real synchronizers. Frame-commit pointer and XPM
# bundled-data registers are intentionally NOT labeled ASYNC_REG.
set rxr_cells {}
foreach base {rd_ptr_gray_sync1_reg_reg rd_ptr_gray_sync2_reg_reg} {
 set rxr_cells [concat $rxr_cells [rxr_bus session/transport/fifo/${base}* 12]]
}
foreach base {s_rst_sync2_reg_reg s_rst_sync3_reg_reg m_rst_sync2_reg_reg m_rst_sync3_reg_reg
 wr_ptr_update_sync1_reg_reg wr_ptr_update_sync2_reg_reg wr_ptr_update_sync3_reg_reg
 wr_ptr_update_ack_sync1_reg_reg wr_ptr_update_ack_sync2_reg_reg} {
 lappend rxr_cells [rxr_one session/transport/fifo/$base]
}
if {[llength $rxr_cells] != 33} {error "RXR1 expected 33 FIFO synchronizer cells"}
set_property ASYNC_REG TRUE $rxr_cells
foreach c $rxr_cells {puts $rxr_attrs "$c [get_property ASYNC_REG $c]"}
close $rxr_attrs

proc rxr_bit {name from to} {
 global rxr_log
 set a [rxr_one $from];set b [rxr_one $to]
 # Cut only the asynchronous launch -> first receiving stage. The receiving
 # stage-to-stage path stays timed for actual placement/metastability review.
 set_false_path -from $a -to $b
 puts $rxr_log "single_bit $name 1 1 NA NA"
}
foreach bridge {commands rf_bank udp_bank} {
 rxr_bit ${bridge}_request session/control/$bridge/src_sendd_ff_reg \
  session/control/$bridge/xpm_cdc_single_src2dest_inst/syncstages_ff_reg\[0\]
 rxr_bit ${bridge}_ack session/control/$bridge/dest_req_ff_reg \
  session/control/$bridge/xpm_cdc_single_dest2src_inst/syncstages_ff_reg\[0\]
}
rxr_bit cancel session/control/command_fault_reg session/control/ctrl_fault_sync_reg\[0\]
rxr_bit udp_fault session/control/udp_fault_level_reg session/control/udp_fault_sync_reg\[0\]
rxr_bit m_fault session/transport/m_fault_level_reg session/transport/m_fault_sync_reg\[0\]
rxr_bit s_fault session/transport/s_fault_level_reg session/transport/s_fault_sync_reg\[0\]
rxr_bit fifo_s_reset session/transport/fifo/s_rst_sync1_reg_reg session/transport/fifo/s_rst_sync2_reg_reg
rxr_bit fifo_m_reset session/transport/fifo/m_rst_sync1_reg_reg session/transport/fifo/m_rst_sync2_reg_reg
rxr_bit fifo_request session/transport/fifo/wr_ptr_update_reg_reg session/transport/fifo/wr_ptr_update_sync1_reg_reg
rxr_bit fifo_ack session/transport/fifo/wr_ptr_update_sync3_reg_reg session/transport/fifo/wr_ptr_update_ack_sync1_reg_reg

proc rxr_bound {name from to count budget {dest_count ""}} {
 global rxr_log
 if {$dest_count == ""} {set dest_count $count}
 set a [rxr_bus $from $count];set b [rxr_bus $to $dest_count]
 set_max_delay $budget -datapath_only -from $a -to $b
 set_bus_skew $budget -from $a -to $b
 set paths [get_timing_paths -from $a -to $b -max_paths 1]
 if {[llength $paths] != 1} {error "RXR1 bound is untimed/overridden: $name"}
 set req [get_property REQUIREMENT [lindex $paths 0]]
 if {$req > $budget+0.002 || $req <= 0} {error "RXR1 max-delay not effective: $name $req"}
 puts $rxr_log "bounded_bus $name $count $dest_count $budget $req"
 report_timing -from $a -to $b -max_paths 1 -file ${name}_BOUND.rpt
}
# Conservative min(source,destination) fixture period, never a physical clock
# entitlement. The return read pointer is Gray; frame write pointer is held
# bundled data selected by request/ack, and can jump by a complete frame.
rxr_bound GRAY_RETURN session/transport/fifo/rd_ptr_gray_reg_reg* \
 session/transport/fifo/rd_ptr_gray_sync1_reg_reg* 12 4.069010416
rxr_bound FRAME_POINTER session/transport/fifo/wr_ptr_sync_gray_reg_reg* \
 session/transport/fifo/wr_ptr_gray_sync1_reg_reg* 12 4.069010416
rxr_bound COMMAND_BUNDLE session/control/commands/src_hsdata_ff_reg* \
 session/control/commands/dest_hsdata_ff_reg* [dict get $rxr_source_widths COMMAND_BUNDLE] 4.069010416 [dict get $rxr_dest_widths COMMAND_BUNDLE]
rxr_bound RF_BUNDLE session/control/rf_bank/src_hsdata_ff_reg* \
 session/control/rf_bank/dest_hsdata_ff_reg* [dict get $rxr_source_widths RF_BUNDLE] 4.069010416 [dict get $rxr_dest_widths RF_BUNDLE]
rxr_bound UDP_BUNDLE session/control/udp_bank/src_hsdata_ff_reg* \
 session/control/udp_bank/dest_hsdata_ff_reg* [dict get $rxr_source_widths UDP_BUNDLE] 6.4 [dict get $rxr_dest_widths UDP_BUNDLE]
close $rxr_log
report_exceptions -file INSTANCE_EXCEPTIONS.rpt
report_bus_skew -file BUS_SKEW.rpt
write_xdc -force APPLIED_CONSTRAINTS.xdc
