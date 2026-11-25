# Read-only watchdog_windows measurement (gate g07 of rebuild_a_gates.tcl) on the reference final.dcp 5f290515,
# the baseline for rebuild A (user 2026-11-25). Nothing is written back.
lassign $argv dcp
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
set bad [step probe p01 {source rf_owner_cone.tcl; source session_scope.tcl; llength [get_cells -quiet $::b/watchdog/sticky_faults_reg[*]]}]
if {$bad} {close $log; close_design; puts FAIL_PROBE; exit 1}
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
close $log
close_design
puts PASS_WD_WINDOWS_REF
