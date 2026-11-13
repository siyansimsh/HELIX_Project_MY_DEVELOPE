# Same full configured-MAC DCP, explicit model clocks only. Preserve timing on all held
# payload buses; never cut whole domains or waive structural CDC warnings.
if {![info exists cfg_common_constraint]} {error "common RXR1 constraint path required"}
set rxr_scope "configured/path/network/receiver/"
set rxr_source_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 622 UDP_BUNDLE 1009]
set rxr_dest_widths [dict create COMMAND_BUNDLE 200 RF_BUNDLE 1024 UDP_BUNDLE 1024]
source $cfg_common_constraint
set rxr_log [open INSTANCE_CONSTRAINTS.tsv a]
set rxr_scope "configured/path/network/"
rxr_bit EGRESS_FATAL final_fault_level_reg final_fault_sync_reg\[0\]
set rxr_scope ""
rxr_bit CONFIG_CTRL_RESET configured/configuration/guard/ctrl_reset_event_reg configured/configuration/guard/ctrl_reset_sync_reg\[0\]
set cfg_attrs [open CONFIGURED_ASYNC_PROPERTIES.tsv w]
puts $cfg_attrs "cell ASYNC_REG"
proc cfg_async {name} {
 global cfg_attrs
 set c [rxr_one $name];set value [get_property ASYNC_REG $c]
 if {[string tolower $value] ni {true 1}} {error "configured receiving stage lacks ASYNC_REG: $c"}
 puts $cfg_attrs "$c $value"
}
foreach n {configured/path/network/final_fault_sync_reg[0] configured/path/network/final_fault_sync_reg[1]
 configured/configuration/guard/ctrl_reset_sync_reg[0] configured/configuration/guard/ctrl_reset_sync_reg[1] configured/configuration/guard/ctrl_reset_sync_reg[2]
 configured/configuration/release_sync_reg[0] configured/configuration/release_sync_reg[1] configured/configuration/release_sync_reg[2]} {cfg_async $n}

set cfg_groups [list \
 [list GRAY_RETURN configured/path/network/receiver/session/transport/fifo/rd_ptr_gray_reg_reg* configured/path/network/receiver/session/transport/fifo/rd_ptr_gray_sync1_reg_reg* 12 12 4.069010416] \
 [list FRAME_POINTER configured/path/network/receiver/session/transport/fifo/wr_ptr_sync_gray_reg_reg* configured/path/network/receiver/session/transport/fifo/wr_ptr_gray_sync1_reg_reg* 12 12 4.069010416] \
 [list COMMAND_BUNDLE configured/path/network/receiver/session/control/commands/src_hsdata_ff_reg* configured/path/network/receiver/session/control/commands/dest_hsdata_ff_reg* 200 200 4.069010416] \
 [list RF_BUNDLE configured/path/network/receiver/session/control/rf_bank/src_hsdata_ff_reg* configured/path/network/receiver/session/control/rf_bank/dest_hsdata_ff_reg* 622 1024 4.069010416] \
 [list UDP_BUNDLE configured/path/network/receiver/session/control/udp_bank/src_hsdata_ff_reg* configured/path/network/receiver/session/control/udp_bank/dest_hsdata_ff_reg* 1009 1024 6.4]]
foreach spec {{fwd_aw 12 15} {fwd_ar 12 15} {fwd_w 36 36} {resp_b 1 2} {resp_r 33 34}} {
 lassign $spec channel src_width dst_width
 set rxr_scope "configured/configuration/converter/inst/gen_clock_conv.gen_async_lite_conv.clock_conv_lite_$channel/"
 rxr_bit ${channel}_REQUEST handshake/src_sendd_ff_reg handshake/xpm_cdc_single_src2dest_inst/syncstages_ff_reg\[0\]
 # Vendor uses external destination handshake, so ACK launches at dest_ack,
 # rather than the internal-handshake dest_req register used by RXS1.
 rxr_bit ${channel}_ACK dest_ack_reg handshake/xpm_cdc_single_dest2src_inst/syncstages_ff_reg\[0\]
 foreach direction {src2dest dest2src} {
  for {set i 0} {$i < 3} {incr i} {cfg_async "handshake/xpm_cdc_single_${direction}_inst/syncstages_ff_reg\[$i\]"}
 }
 rxr_bound CFG_$channel handshake/src_hsdata_ff_reg* handshake/dest_hsdata_ff_reg* $src_width 4.069010416 $dst_width
 lappend cfg_groups [list CFG_$channel ${rxr_scope}handshake/src_hsdata_ff_reg* ${rxr_scope}handshake/dest_hsdata_ff_reg* $src_width $dst_width 4.069010416]
}
close $rxr_log;close $cfg_attrs
set rxr_scope ""

# Enumerate actual timed endpoints, not just one example path per group. Only
# mapped source FFs are expected; constant-pruned source bits have no crossing.
# Each real source FF must be covered. Optimization may merge equal-valued
# source bits; allow their fanout only with actual Q-to-D net identity proof.
set cfg_witness [open CONFIGURED_BUS_PATHS.tsv w]
puts $cfg_witness "group source destination requirement_ns slack_ns index_relation"
set cfg_constants [open CONFIGURED_BUS_CONSTANTS.tsv w]
puts $cfg_constants "group destination driver driver_type"
foreach group $cfg_groups {
 lassign $group name from to src_width dst_width budget
 set a [rxr_bus $from $src_width];set b [rxr_bus $to $dst_width]
 set paths [get_timing_paths -from $a -to $b -max_paths [expr {$dst_width+1}] -nworst 1]
 if {[llength $paths] < $src_width || [llength $paths] > $dst_width} {error "timed destination coverage differs: $name [llength $paths]"}
 set observed {};set destinations {}
 foreach path $paths {
  set start [get_property STARTPOINT_PIN $path];set end [get_property ENDPOINT_PIN $path]
  set src [get_cells -of_objects [get_pins $start]];set dst [get_cells -of_objects [get_pins $end]]
  if {[llength $src] != 1 || [llength $dst] != 1 || [lsearch -exact $a $src] < 0 || [lsearch -exact $b $dst] < 0} {error "unexpected configured timing endpoint: $name"}
  set req [get_property REQUIREMENT $path]
  if {$req <= 0 || $req > $budget+0.002} {error "ineffective configured bound: $name $src $req"}
  if {![regexp {\[([0-9]+)\]$} $src -> src_bit] || ![regexp {\[([0-9]+)\]$} $dst -> dst_bit]} {error "missing configured bit index: $name $src $dst"}
  set from_nets [get_nets -segments -of_objects [get_pins $src/Q]]
  set to_nets [get_nets -segments -of_objects [get_pins $dst/D]]
  set direct 0;foreach net $from_nets {if {[lsearch -exact $to_nets $net] >= 0} {set direct 1}}
  if {!$direct} {error "configured data path lacks direct source-Q/destination-D net identity: $name $src $dst"}
  if {[lsearch -exact $destinations $dst] >= 0} {error "duplicate destination timing witness: $name $dst"}
  lappend observed $src;lappend destinations $dst
  set relation [expr {$src_bit==$dst_bit ? "SAME_INDEX":"OPTIMIZED_ALIAS"}]
  puts $cfg_witness "$name $src $dst $req [get_property SLACK $path] $relation"
 }
 if {[lsort -unique $observed] != [lsort $a]} {error "incomplete actual source timing coverage: $name"}
 foreach dst $b {
  if {[lsearch -exact $destinations $dst] >= 0} {continue}
  # all_fanin omits constant startpoints in this mapped DCP. Inspect the
  # destination's actual leaf net driver, retaining its primitive identity.
  set nets [get_nets -segments -of_objects [get_pins $dst/D]]
  set inputs [get_pins -leaf -of_objects $nets -filter {DIRECTION == OUT}]
  set drivers [get_cells -of_objects $inputs]
  if {[llength $drivers] != 1 || [get_property REF_NAME $drivers] ni {GND VCC}} {error "unexplained untimed destination: $name $dst $inputs"}
  puts $cfg_constants "$name $dst $drivers [get_property REF_NAME $drivers]"
 }
}
close $cfg_witness;close $cfg_constants
report_exceptions -file CONFIGURED_INSTANCE_EXCEPTIONS.rpt
report_bus_skew -file CONFIGURED_BUS_SKEW.rpt
write_xdc -force CONFIGURED_APPLIED_CONSTRAINTS.xdc
