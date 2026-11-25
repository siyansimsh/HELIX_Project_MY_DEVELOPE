# Rebuild A gates on the new routed final.dcp (read only; nothing written back).
#   g01 timing summary + failing endpoints          g05 watchdog/age_cycles_reg[*] count (expect 32)
#   g02 report_cdc with CDC-7 + 20 waivers          g06 F2 endpoints: CDC rows touching pre_qual_sync0 / ps_qual_release
#   g03 report_methodology, check_timing            g07 watchdog_windows: sticky bits 5/6 -> rf_release CLR edges (as _001)
#   g04 report_exceptions -coverage                 g08 rows 2/3 endpoint names (armed_reg -> pfs_release_to_dac) present
# Probes first (each command form once); the batch runs only if every probe is OK.
lassign $argv dcp waiver7 waivers20
set_param general.maxThreads 4
open_checkpoint $dcp
set log [open STEPS.tsv w]
puts $log "phase\tid\tstatus\tdetail"
proc step {phase id script} {
    global log
    set rc [catch {uplevel #0 $script} msg]
    regsub -all {[\t\n]} [string range $msg 0 300] { } msg
    puts $log "$phase\t$id\t[expr {$rc ? "ERR" : "OK"}]\t$msg"; flush $log
    return $rc
}
set ::b design_1_i/helix_pfs1_0/inst/stop_boundary
set bad 0
incr bad [step probe p01 {llength [get_cells -quiet $::b/watchdog/age_cycles_reg[*]]}]
incr bad [step probe p02 {read_xdc -unmanaged $waiver7; read_xdc -unmanaged $waivers20; llength [get_waivers -quiet]}]
incr bad [step probe p03 {source rf_owner_cone.tcl; source session_scope.tcl; llength [get_cells -quiet $::b/watchdog/sticky_faults_reg[*]]}]
incr bad [step probe p04 {llength [get_cells -quiet -hier -filter {NAME =~ *ps_qual_release/release_pipe_reg*}]}]
incr bad [step probe p05 {report_timing_summary -no_detailed_paths -file PROBE_TIMING.rpt}]
if {$bad} {close $log; close_design; puts FAIL_PROBE_STOPPED_BEFORE_BATCH; exit 1}

step batch g01 {
    report_timing_summary -max_paths 20 -file TIMING.rpt
    set f [open FAIL.tsv w]
    foreach mode {max min} {
        foreach p [get_timing_paths -quiet -slack_lesser_than 0 -max_paths 5000 -nworst 1 -delay_type $mode -no_report_unconstrained] {
            puts $f "$mode\t[get_property STARTPOINT_PIN $p]\t[get_property ENDPOINT_PIN $p]\t[get_property SLACK $p]"
        }
    }
    close $f
}
step batch g02 {report_cdc -details -file CDC_WAIVED.rpt}
step batch g03 {report_methodology -file METHODOLOGY.rpt; check_timing -verbose -file CHECK_TIMING.rpt}
step batch g04 {report_exceptions -coverage -file EXC_COVERAGE.rpt}
step batch g05 {set n [llength [get_cells -quiet $::b/watchdog/age_cycles_reg[*]]]; set f [open AGE_CYCLES.txt w]; puts $f $n; close $f; set n}
step batch g06 {
    set f [open F2_ENDPOINTS.tsv w]
    foreach pat {*pre_qual_sync0_reg* *ps_qual_release/release_pipe_reg* *qual_count* *startup_qual*} {
        foreach c [lsort [get_cells -quiet -hier -filter "NAME =~ $pat && IS_PRIMITIVE"]] {
            set ck [get_pins -quiet -of_objects $c -filter {IS_CLOCK}]
            puts $f "$pat\t$c\t[get_property REF_NAME $c]\t[get_property -quiet ASYNC_REG $c]\t[get_clocks -quiet -of_objects $ck]"
        }
    }
    close $f
}
step batch g07 {
    set edge [open WD_EDGES.tsv w]
    puts $edge "bit\tclr\tq_edge\tclr_edge\tkind\ttimed\tignored\trequirement_ns\tslack_ns"
    set stores [open WD_STORAGE.tsv w]
    foreach bit {5 6} {
        set reg [format {%s/watchdog/sticky_faults_reg[%d]} $::b $bit]
        set q [rf_owner_cone::pin $reg/Q]
        set cell [get_cells -of_objects $q]
        set proof [open WD_MAPPED_BIT${bit}.tsv w]
        set rc [catch {rf_owner_cone::verify $reg clk_pl_1 $proof} msg]
        close $proof
        puts $stores [join [list $bit [expr {!$rc}] $msg] "\t"]
        foreach clr {0 1} {
            set target [rf_owner_cone::pin [format {%s/fabric_fence/rf_release/release_pipe_reg[%d]/CLR} $::b $clr]]
            foreach qedge {rise fall} {
                foreach cedge {rise fall} {
                    foreach kind {max min} {
                        set opt [list -quiet -from $cell -${qedge}_through $q -${cedge}_to $target -delay_type $kind -max_paths 1]
                        set timed [get_timing_paths {*}$opt -no_report_unconstrained]
                        set ignored [get_timing_paths {*}$opt -user_ignored]
                        puts $edge [join [list $bit $clr $qedge $cedge $kind [llength $timed] [llength $ignored] [get_property -quiet REQUIREMENT $timed] [get_property -quiet SLACK $timed]] "\t"]
                    }
                }
            }
        }
    }
    close $edge; close $stores
}
step batch g08 {
    set f [open ROW23.tsv w]
    foreach n [list $::b/watchdog/armed_reg design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]] {
        puts $f "$n\t[llength [get_cells -quiet $n]]"
    }
    close $f
}
close $log
close_design
puts PASS_REBUILD_A_GATES
