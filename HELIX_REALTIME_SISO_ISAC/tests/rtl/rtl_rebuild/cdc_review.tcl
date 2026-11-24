# One read-only open of reference final.dcp (nothing written back).
# Phase 1 probes every command form once (each in its own catch); phase 2 runs only if all are OK.
#  a. apply CDC-7 + 18 waivers in memory, report_cdc
#  b. row 7 trigger cone (start points, LUT INIT)
#  c. rows 16/19/20 LUTs before the fault synchronizers and whether the source FFs are self-holding
#  d. row 15 MAC RX release chain recovery/removal slack
lassign $argv dcp waiver7 waivers18 rowsfile
source shared_scope.tcl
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
# rows file: id<TAB>row<TAB>dest pin
set ::rows {}
set fd [open $rowsfile r]; foreach l [split [string trim [read $fd]] "\n"] {lappend ::rows [split $l "\t"]}; close $fd
proc dest {row} {foreach r $::rows {if {[lindex $r 0] == $row} {return [lindex $r 1]}}; error "no row $row"}

# ---------- phase 1: probe ----------
set bad 0
incr bad [step probe p01 {set ::p7 [pin1 [dest 7]]; get_property DIRECTION $::p7}]
incr bad [step probe p02 {llength [all_fanin -flat -startpoints_only -to $::p7]}]
incr bad [step probe p03 {set c [lindex [get_cells -quiet -filter {REF_NAME =~ LUT*} [all_fanin -flat -only_cells -to $::p7]] 0]; list [get_property REF_NAME $c] [get_property INIT $c]}]
incr bad [step probe p04 {set s [lindex [get_cells -of_objects [all_fanin -flat -startpoints_only -to [pin1 [dest 16]]]] 0]; set d [get_pins -quiet -of_objects $s -filter {REF_PIN_NAME == D}]; llength [all_fanin -flat -startpoints_only -to $d]}]
incr bad [step probe p05 {set rp [get_pins -quiet -of_objects [get_cells -quiet {design_1_i/udp_stack_0/inst/isac_rx_mac_reset.release_pipe_reg[*]}] -filter {REF_PIN_NAME == CLR}]; llength $rp}]
incr bad [step probe p06 {set p [get_timing_paths -quiet -to [lindex $rp 0] -delay_type max -max_paths 1]; expr {[llength $p] ? [get_property SLACK $p] : "none"}}]
incr bad [step probe p07 {set p [get_timing_paths -quiet -to [lindex $rp 0] -delay_type min -max_paths 1]; expr {[llength $p] ? [get_property SLACK $p] : "none"}}]
incr bad [step probe p08 {report_cdc -details -file PROBE_CDC_BEFORE.rpt}]
incr bad [step probe p09 {read_xdc -unmanaged $waiver7}]
incr bad [step probe p10 {llength [get_waivers -quiet]}]
if {$bad} {
    close $log; close_design; puts FAIL_PROBE_STOPPED_BEFORE_BATCH; exit 1
}

# ---------- phase 2: batch ----------
step batch b01 {read_xdc -unmanaged $waivers18}
step batch b02 {set f [open WAIVERS.txt w]; foreach x [get_waivers -quiet] {puts $f "$x\t[get_property -quiet ID $x]"}; close $f; llength [get_waivers -quiet]}
step batch b03 {report_cdc -details -file CDC_WAIVED.rpt}
step batch b04 {report_cdc -details -show_waiver -file CDC_WAIVED_SHOW.rpt}
step batch b05 {report_waivers -file WAIVERS.rpt}
step batch b06 {
    set f [stream ROW7_CONE.tsv {kind object ref init}]
    foreach s [lsort -unique [all_fanin -flat -startpoints_only -to $::p7]] {
        set c [get_cells -quiet -of_objects $s]
        emit $f startpoint $s [expr {[llength $c] ? [get_property REF_NAME $c] : "port"}] {}
    }
    foreach c [lsort -unique [all_fanin -flat -only_cells -to $::p7]] {
        set ref [get_property REF_NAME $c]
        if {[string match LUT* $ref]} {emit $f lut $c $ref [get_property INIT $c]} elseif {[get_property IS_SEQUENTIAL $c]} {emit $f seq $c $ref {}}
    }
    close $f
}
step batch b07 {
    set f [stream FAULT_LUTS.tsv {row kind object ref init_or_selfhold}]
    foreach row {16 19 20} {
        set p [pin1 [dest $row]]
        foreach c [lsort -unique [all_fanin -flat -only_cells -to $p]] {
            set ref [get_property REF_NAME $c]
            if {[string match LUT* $ref]} {emit $f $row lut $c $ref [get_property INIT $c]}
        }
        foreach s [lsort -unique [get_cells -of_objects [all_fanin -flat -startpoints_only -to $p]]] {
            set d [get_pins -quiet -of_objects $s -filter {REF_PIN_NAME == D}]
            set self 0
            if {[llength $d]} {set self [expr {[lsearch -exact [get_cells -quiet -of_objects [all_fanin -flat -startpoints_only -to $d]] $s] >= 0}]}
            emit $f $row source $s [get_property REF_NAME $s] $self
        }
    }
    close $f
}
step batch b08 {
    set f [stream ROW15_RELEASE.tsv {pin mode slack requirement exception}]
    foreach pin [get_pins -of_objects [get_cells {design_1_i/udp_stack_0/inst/isac_rx_mac_reset.release_pipe_reg[*]}] -filter {REF_PIN_NAME == CLR}] {
        foreach mode {max min} {
            set p [get_timing_paths -quiet -to $pin -delay_type $mode -max_paths 1]
            if {[llength $p]} {emit $f $pin $mode [get_property SLACK $p] [get_property REQUIREMENT $p] [get_property -quiet EXCEPTION $p]} else {emit $f $pin $mode none {} {}}
        }
    }
    close $f
}
close $log
close_design
puts PASS_CDC_CRITICAL_REVIEW_DCP
