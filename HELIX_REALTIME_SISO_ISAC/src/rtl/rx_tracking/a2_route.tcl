# A single strategy per fresh output directory. The only new RF-domain input is TX-valid.
set_param general.maxThreads 4
set here [file dirname [file normalize [info script]]]
set sub [file normalize $here/../../..]
set board [file normalize [lindex $argv 0]]
set attempt [lindex $argv 1]
set out [pwd]
set strategies {{ExtraTimingOpt NoTimingRelaxation} {ExtraTimingOpt Explore} {Explore AggressiveExplore}}
if {![string is integer -strict $attempt] || $attempt<1 || $attempt>3} {error "Expected strategy number 1..3"}
lassign [lindex $strategies [expr {$attempt-1}]] place_directive route_directive
set ssb design_1_i/rx_blocks/SSB_TOP_v3_0
proc one {objects what} {
    if {[llength $objects]!=1} {error "$what count=[llength $objects]: $objects"}
    return [lindex $objects 0]
}
proc first_stages {pattern expression} {
    set answer {}
    foreach c [get_cells -hier -quiet -filter "IS_SEQUENTIAL && NAME =~ $pattern"] {
        if {[regexp $expression $c]} {lappend answer $c}
    }
    return $answer
}
set linked $board/a2_linked.dcp
set reference $sub/results/p3pduA_agc_fix_001/p3pdua_routed.dcp
set reference_sha [lindex [exec sha256sum -- $reference] 0]
if {$reference_sha ne "8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb"} {
    error "Incremental reference identity changed"
}
set f [open $out/ROUTE_INPUTS.tsv {WRONLY CREAT EXCL}]
puts $f "role\tpath\tsha256"
puts $f "linked\t$linked\t[lindex [exec sha256sum -- $linked] 0]"
puts $f "incremental_reference\t$reference\t$reference_sha"
close $f
open_checkpoint $linked
opt_design
set txclk [one [get_clocks -of_objects [get_pins $ssb/tx_clock]] tx_clock]
set rfclk [one [get_clocks -of_objects [get_pins $ssb/s00_axis_aclk]] rf_clock]
set axiclk [one [get_clocks -of_objects [get_pins $ssb/s00_axi_aclk]] axi_clock]
set rf_period [get_property PERIOD $rfclk]
set axi_period [get_property PERIOD $axiclk]
set vt_first [first_stages "$ssb/*vt_single_sync*" {dff_reg\[0\]$}]
if {[llength $vt_first]!=20} {error "Expected 20 existing command lanes, found [llength $vt_first]"}
# The full address and payload are launched one AXI edge ahead of request
# and held until credit. Bound all routes into the existing first stages.
set bundle_budget [expr {min($rf_period,$axi_period-$rf_period)-0.20}]
if {$bundle_budget<=0} {error "Control clock relationship changed"}
set starts {}
set endpoints {}
foreach ff $vt_first {
    set d [one [get_pins $ff/D] command_first_D]
    set launch [one [all_fanin -flat -startpoints_only -to $d] command_launch]
    set reg [one [get_cells -of_objects $launch] command_register]
    if {![get_property IS_SEQUENTIAL $reg]} {error "Unregistered command $launch"}
    lappend starts $reg
    lappend endpoints $d
}
# The parent exported a false path to/from its vt_single_sync registers.
# Replace it on the actual matched command paths, then time the RF stages.
set_max_delay -reset_path -datapath_only $bundle_budget -from $starts -to $endpoints
set_bus_skew $bundle_budget -from $starts -to $endpoints
set seconds {}
foreach ff $vt_first {
    set sink [one [all_fanout -flat -endpoints_only -from [get_pins $ff/Q]] command_stage2_D]
    set second [one [get_cells -of_objects $sink] command_stage2]
    if {![regexp {dff_reg\[1\]$} $second] || [get_clocks -of_objects [get_pins $second/C]] ne $rfclk} {
        error "Unexpected local synchronizer stage: $ff -> $second"
    }
    lappend seconds $second
    set_max_delay -reset_path $rf_period -from $ff -to $sink
}
# Address capture, payload and request are consumed in the receiving RF domain.
# Keep setup with propagated clocks and normal hold at their consumers.
set_max_delay -reset_path $rf_period -from $seconds -to $rfclk
set tx_first [one [first_stages "$ssb/*tx_observer*" {syncstages_ff_reg\[0\]$}] envelope_first]
set tx_launch [one [all_fanin -flat -startpoints_only -to [get_pins $tx_first/D]] envelope_launch]
set_max_delay -reset_path -datapath_only $rf_period -from [get_cells -of_objects $tx_launch] -to [get_pins $tx_first/D]
# Replacement of SSB can remove scoped constraints on its existing loss
# snapshot; restore the same three-destination-period bound on that XPM alone.
set hs [one [get_cells -hier -quiet -filter "NAME =~ $ssb/*records/losses/x && (REF_NAME =~ xpm_cdc_handshake* || ORIG_REF_NAME == xpm_cdc_handshake)"] loss_snapshot]
set data_src [get_cells -hier -quiet -filter "NAME =~ $hs/src_hsdata_ff_reg* && IS_SEQUENTIAL"]
set data_dst [get_cells -hier -quiet -filter "NAME =~ $hs/dest_hsdata_ff_reg* && IS_SEQUENTIAL"]
if {![llength $data_src] || ![llength $data_dst]} {error "No snapshot data endpoints"}
set_max_delay -datapath_only [expr {3*$axi_period}] -from $data_src -to $data_dst
set_bus_skew [expr {3*$axi_period}] -from $data_src -to $data_dst
read_checkpoint -incremental $reference
place_design -directive $place_directive
route_design -directive $route_directive
write_checkpoint $out/a2_routed.dcp
report_timing_summary -delay_type min_max -report_unconstrained -file $out/route_timing.rpt
report_route_status -file $out/route_status.rpt
report_utilization -file $out/util.rpt
report_utilization -cells [get_cells $ssb] -file $out/ssb_util.rpt
report_incremental_reuse -file $out/reuse.rpt
report_cdc -details -no_waiver -file $out/cdc.rpt
report_cdc -from $txclk -to $rfclk -details -no_waiver -file $out/tx_to_rx_cdc.rpt
report_bus_skew -file $out/bus_skew.rpt
report_exceptions -coverage -file $out/exceptions.rpt
foreach {delay name} {max worst_setup min worst_hold} {
    report_property -all [one [get_timing_paths -delay_type $delay -max_paths 1] $name] -file $out/$name.rpt
}
# Record both intra-domain stages, as well as the max delay into each first stage.
# A pre-existing broad exception must not silently mask the collection.
# regexp in first_stages and in the stage-2 check turns Vivado objects into
# plain names; get_property needs a cell object, so resolve each name again.
set f [open $out/CDC_PATHS.tsv {WRONLY CREAT EXCL}]
puts $f "first_stage\tasync_reg\tfirst_slack\tdestination_slack"
foreach name [concat $vt_first $tx_first] {
    set ff [one [get_cells $name] first_stage_cell]
    set d [get_pins $ff/D]
    set from [get_cells -of_objects [all_fanin -flat -startpoints_only -to $d]]
    set first_path [get_timing_paths -quiet -from $from -to $d -delay_type max -max_paths 1]
    set next_path [get_timing_paths -quiet -from $ff -delay_type max -max_paths 1]
    set sf [expr {[llength $first_path] ? [get_property SLACK $first_path] : "UNCOVERED"}]
    set sn [expr {[llength $next_path] ? [get_property SLACK $next_path] : "UNCOVERED"}]
    puts $f "$ff\t[get_property ASYNC_REG $ff]\t$sf\t$sn"
}
close $f
set f [open $out/COMMAND_RF_PATHS.tsv {WRONLY CREAT EXCL}]
puts $f "second_stage\tsetup_slack_ns\thold_slack_ns"
foreach name $seconds {
    set ff [one [get_cells $name] second_stage_cell]
    set setup [get_timing_paths -quiet -from $ff -to $rfclk -delay_type max -max_paths 1]
    set hold [get_timing_paths -quiet -from $ff -to $rfclk -delay_type min -max_paths 1]
    set sm [expr {[llength $setup] ? [get_property SLACK $setup] : "UNCOVERED"}]
    set sh [expr {[llength $hold] ? [get_property SLACK $hold] : "UNCOVERED"}]
    puts $f "$ff\t$sm\t$sh"
}
close $f
exit
