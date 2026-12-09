# Read-only: show which timing exception actually applies to the command-lane
# synchronizers and to TX-valid, in a routed checkpoint. Opens one checkpoint
# at a time and issues no constraint, placement or routing command.
# Usage: vivado -mode batch -source a2_exception_probe.tcl -tclargs <out dir> <tag> <dcp> [<tag> <dcp> ...]
set_param general.maxThreads 4
set out [file normalize [lindex $argv 0]]
set ssb design_1_i/rx_blocks/SSB_TOP_v3_0
# get_property needs at least one object; the parent has no TX-valid cell.
# (Run of 2026-12-10 00:12 used the unguarded form and stopped after parent_ignored.rpt.)
proc names {cells} {expr {[llength $cells] ? [lsort [get_property NAME $cells]] : {}}}
foreach {tag dcp} [lrange $argv 1 end] {
    open_checkpoint [file normalize $dcp]
    set f [open $out/${tag}_SOURCE.tsv {WRONLY CREAT EXCL}]
    puts $f "tag\tdcp\tsha256\n$tag\t[file normalize $dcp]\t[lindex [exec sha256sum -- [file normalize $dcp]] 0]"
    close $f
    report_exceptions -ignored -file $out/${tag}_ignored.rpt
    set rpt $out/${tag}_lanes.rpt
    close [open $rpt {WRONLY CREAT EXCL}]
    set firsts [get_cells -quiet -hier -filter "IS_SEQUENTIAL && NAME =~ $ssb/*vt_single_sync*/dff_reg?0?"]
    set seconds [get_cells -quiet -hier -filter "IS_SEQUENTIAL && NAME =~ $ssb/*vt_single_sync*/dff_reg?1?"]
    set envelope [get_cells -quiet -hier -filter "IS_SEQUENTIAL && NAME =~ $ssb/*tx_observer*/syncstages_ff_reg?0?"]
    set f [open $out/${tag}_LANES.tsv {WRONLY CREAT EXCL}]
    puts $f "kind\tcell\tpath\tdelay_type\tslack\texception\tstart_clock\tend_clock"
    foreach {kind cells} [list first [names $firsts] second [names $seconds] envelope_first [names $envelope]] {
        foreach name $cells {
            set c [get_cells $name]
            set d [get_pins $c/D]
            foreach {label from to} [list into [get_cells -of_objects [all_fanin -flat -startpoints_only -to $d]] $d \
                                          out $c {}] {
                foreach delay {max min} {
                    if {$to eq ""} {
                        set p [get_timing_paths -quiet -from $from -delay_type $delay -max_paths 1]
                    } else {
                        set p [get_timing_paths -quiet -from $from -to $to -delay_type $delay -max_paths 1]
                    }
                    if {![llength $p]} {puts $f "$kind\t$name\t$label\t$delay\tNO_PATH\t\t\t"; continue}
                    puts $f "$kind\t$name\t$label\t$delay\t[get_property SLACK $p]\t[get_property -quiet EXCEPTION $p]\t[get_property -quiet STARTPOINT_CLOCK $p]\t[get_property -quiet ENDPOINT_CLOCK $p]"
                }
            }
        }
    }
    close $f
    # One full lane, for the exception names Vivado prints in the path header.
    if {[llength $firsts]} {
        set c [lindex [lsort [get_property NAME $firsts]] 0]
        set d [get_pins $c/D]
        if {[catch {report_exceptions -from [get_cells -of_objects [all_fanin -flat -startpoints_only -to $d]] -to $d -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
        if {[catch {report_exceptions -from [get_cells $c] -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
        if {[catch {report_timing -from [get_cells -of_objects [all_fanin -flat -startpoints_only -to $d]] -to $d -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
    }
    if {[llength $seconds]} {
        if {[catch {report_exceptions -from [get_cells [lindex [lsort [get_property NAME $seconds]] 0]] -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
    }
    if {[llength $envelope]} {
        set d [get_pins [lindex $envelope 0]/D]
        if {[catch {report_exceptions -to $d -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
        if {[catch {report_timing -to $d -append -file $rpt} e]} {puts "PROBE_REPORT_ERROR: $e"}
    }
    close_design
}
exit
