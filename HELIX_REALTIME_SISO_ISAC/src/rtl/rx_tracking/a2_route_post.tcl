# Reopen an already-routed A2 checkpoint and write only the post-route tables that
# a2_route.tcl could not finish. No constraint, placement or routing command is issued:
# all timing comes from the constraints saved in the routed checkpoint.
# Usage: vivado -mode batch -source a2_route_post.tcl -tclargs <a2_routed.dcp> <output dir>
set_param general.maxThreads 4
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set ssb design_1_i/rx_blocks/SSB_TOP_v3_0
proc one {objects what} {
    if {[llength $objects]!=1} {error "$what count=[llength $objects]: $objects"}
    return [lindex $objects 0]
}
# Match on NAME without running regexp on the object itself, then return cell objects.
proc first_stages {pattern expression} {
    set answer {}
    foreach c [get_cells -hier -quiet -filter "IS_SEQUENTIAL && NAME =~ $pattern"] {
        if {[regexp $expression [get_property NAME $c]]} {lappend answer [get_property NAME $c]}
    }
    # get_cells with an empty pattern would return every top-level cell.
    if {![llength $answer]} {return {}}
    return [get_cells $answer]
}
open_checkpoint $dcp
set rfclk [one [get_clocks -of_objects [get_pins $ssb/s00_axis_aclk]] rf_clock]
set vt_first [first_stages "$ssb/*vt_single_sync*" {dff_reg\[0\]$}]
if {[llength $vt_first]!=20} {error "Expected 20 existing command lanes, found [llength $vt_first]"}
set tx_first [one [first_stages "$ssb/*tx_observer*" {syncstages_ff_reg\[0\]$}] envelope_first]
set seconds {}
foreach ff $vt_first {
    set sink [one [all_fanout -flat -endpoints_only -from [get_pins $ff/Q]] command_stage2_D]
    set second [one [get_cells -of_objects $sink] command_stage2]
    if {![regexp {dff_reg\[1\]$} [get_property NAME $second]] || [get_clocks -of_objects [get_pins $second/C]] ne $rfclk} {
        error "Unexpected local synchronizer stage: $ff -> $second"
    }
    lappend seconds [get_property NAME $second]
}
set seconds [get_cells $seconds]
if {[llength $seconds]!=20} {error "Expected 20 second stages, found [llength $seconds]"}
# Same command as a2_route.tcl, so the reopened numbers can be checked against route_timing.rpt.
report_timing_summary -delay_type min_max -report_unconstrained -file $out/route_timing_reopen.rpt
proc slack_of {path} {expr {[llength $path] ? [get_property SLACK $path] : "UNCOVERED"}}
proc exception_of {path} {
    if {![llength $path]} {return "UNCOVERED"}
    set e [get_property -quiet EXCEPTION $path]
    return [expr {$e eq "" ? "NONE" : [string map {"\t" " "} $e]}]
}
# Same leading columns as a2_route.tcl; the exception columns show that these paths
# are covered by max-delay bounds, not false paths.
set f [open $out/CDC_PATHS.tsv {WRONLY CREAT EXCL}]
puts $f "first_stage\tasync_reg\tfirst_slack\tdestination_slack\tfirst_exception\tdestination_exception\tsource_cell"
foreach ff [concat $vt_first $tx_first] {
    set ff [one [get_cells $ff] first_stage_cell]
    set d [one [get_pins $ff/D] first_stage_D]
    set from [get_cells -of_objects [all_fanin -flat -startpoints_only -to $d]]
    set first_path [get_timing_paths -quiet -from $from -to $d -delay_type max -max_paths 1]
    set next_path [get_timing_paths -quiet -from $ff -delay_type max -max_paths 1]
    puts $f "[get_property NAME $ff]\t[get_property ASYNC_REG $ff]\t[slack_of $first_path]\t[slack_of $next_path]\t[exception_of $first_path]\t[exception_of $next_path]\t[join [get_property NAME $from] ,]"
}
close $f
set f [open $out/COMMAND_RF_PATHS.tsv {WRONLY CREAT EXCL}]
puts $f "second_stage\tsetup_slack_ns\thold_slack_ns\tsetup_exception\thold_exception"
foreach ff $seconds {
    set ff [one [get_cells $ff] second_stage_cell]
    set setup [get_timing_paths -quiet -from $ff -to $rfclk -delay_type max -max_paths 1]
    set hold [get_timing_paths -quiet -from $ff -to $rfclk -delay_type min -max_paths 1]
    puts $f "[get_property NAME $ff]\t[slack_of $setup]\t[slack_of $hold]\t[exception_of $setup]\t[exception_of $hold]"
}
close $f
set f [open $out/POST_SOURCE.tsv {WRONLY CREAT EXCL}]
puts $f "role\tdcp\tsha256"
puts $f "candidate\t$dcp\t[lindex [exec sha256sum -- $dcp] 0]"
close $f
exit
