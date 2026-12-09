# Compare the released and candidate circuits using identical report settings.
# Run with an already-routed checkpoint; this step does not implement the design.
set_param general.maxThreads 2
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set role [lindex $argv 2]
if {$role ni {parent candidate}} {error "Expected parent or candidate"}
open_checkpoint $dcp
set ssb design_1_i/rx_blocks/SSB_TOP_v3_0
proc one {collection name} {
    if {[llength $collection] != 1} {error "$name: expected one, found [llength $collection]"}
    return [lindex $collection 0]
}
proc stages {ssb} {
    set by_index {}
    foreach c [get_cells -quiet -hier -filter "IS_SEQUENTIAL && NAME =~ $ssb/*tx_observer*"] {
        if {[regexp {syncstages_ff_reg\[([0-9]+)\]$} $c -> i]} {dict lappend by_index $i $c}
    }
    set result {}
    foreach i [lsort -integer [dict keys $by_index]] {lappend result [one [dict get $by_index $i] stage_$i]}
    return $result
}
report_cdc -details -no_waiver -file $out/cdc_compare.rpt
if {$role eq "parent"} {report_utilization -cells [get_cells $ssb] -file $out/ssb_util.rpt}
set cells [stages $ssb]
set f [open $out/ENVELOPE_CHAIN.tsv {WRONLY CREAT EXCL}]
puts $f "stage\treceiving_ff\tasync_reg\tsource_ff\tsource_clock\tdestination_clock\tsetup_slack_ns\thold_slack_ns"
if {$role eq "candidate"} {
    set tx [one [get_clocks -of_objects [get_pins $ssb/tx_clock]] envelope_tx_clock]
    set rf [one [get_clocks -of_objects [get_pins $ssb/s00_axis_aclk]] envelope_rx_clock]
    if {[llength $cells] != 3 || $tx eq $rf} {error "Unexpected TX-valid clock or synchronizer length"}
    set prev ""
    set i 0
    # stages runs regexp on each cell, which leaves plain names; resolve each to
    # a cell object before get_property, and compare cells by their NAME property.
    foreach name $cells {
        set c [one [get_cells $name] stage_cell]
        set d [one [get_pins $c/D] stage_data]
        set launch [one [all_fanin -flat -startpoints_only -to $d] stage_source]
        set upstream [one [get_cells -of_objects $launch] source_ff]
        set upstream_name [get_property NAME $upstream]
        if {$prev ne "" && $upstream_name ne $prev} {error "Broken TX-valid synchronizer at $c"}
        if {$i == 0 && (![string match "$ssb/*tx_observer/*" $upstream_name] || ![get_property IS_SEQUENTIAL $upstream])} {
            error "TX-valid must launch from its source-domain register"
        }
        set source_clock [one [get_clocks -of_objects [get_pins $upstream/C]] launch_clock]
        set dest_clock [one [get_clocks -of_objects [get_pins $c/C]] capture_clock]
        if {$dest_clock ne $rf || $source_clock ne [expr {$i==0 ? $tx : $rf}]} {error "Envelope stage clock mismatch"}
        set path [get_timing_paths -quiet -from $upstream -to $d -delay_type max -max_paths 1]
        set slack [expr {[llength $path] ? [get_property SLACK $path] : "UNCOVERED"}]
        set hold "ASYNC_FIRST_STAGE"
        if {$i != 0} {
            set path [get_timing_paths -quiet -from $upstream -to $d -delay_type min -max_paths 1]
            set hold [expr {[llength $path] ? [get_property SLACK $path] : "UNCOVERED"}]
        }
        puts $f "$i\t[get_property NAME $c]\t[get_property ASYNC_REG $c]\t$upstream_name\t$source_clock\t$dest_clock\t$slack\t$hold"
        if {$i < 2} {
            set loads [all_fanout -flat -endpoints_only -from [get_pins $c/Q]]
            if {[llength $loads]!=1 || [get_property NAME [one [get_cells -of_objects $loads] stage_load]]
                    ne [get_property NAME [one [get_cells [lindex $cells [expr {$i+1}]]] next_stage]]} {
                error "Intermediate synchronizer stage drives another endpoint: $c"
            }
        }
        set prev [get_property NAME $c]
        incr i
    }
} elseif {[llength $cells]} {error "Frozen parent already contains candidate TX-valid observer"}
close $f
set f [open $out/CDC_SOURCE.tsv {WRONLY CREAT EXCL}]
puts $f "role\tdcp\tsha256"
puts $f "$role\t$dcp\t[lindex [exec sha256sum -- $dcp] 0]"
close $f
exit
