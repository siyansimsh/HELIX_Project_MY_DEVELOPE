# One read-only open of reference final.dcp (nothing written back), REFERENCE_FREEZE check.
# Phase 1 probes each command form once; phase 2 runs only if every probe is OK.
#  a. CDC-7 + 20 waivers -> report_cdc (expect Critical = row 7 only, Waived = 21)
#  b. rows 2/3 reasoning: LUT INIT before pfs_release_to_dac, chain depth, guard position
#  c. report_synchronizer_mtbf
#  d. report_methodology
#  e. check_timing
#  f. exception coverage (report_exceptions -coverage / -ignored)
lassign $argv dcp waiver7 waivers20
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
set ::b design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary
set bad 0
incr bad [step probe p01 {set ::clr [pin1 [format {%s/pfs_release_to_dac/arststages_ff_reg[0]/CLR} $::b]]; get_property DIRECTION $::clr}]
incr bad [step probe p02 {set ::syncs [get_cells -quiet [format {%s/pfs_release_to_dac/arststages_ff_reg[*]} $::b]]; llength $::syncs}]
incr bad [step probe p03 {llength [get_cells -quiet -filter {REF_NAME =~ LUT*} [all_fanin -flat -only_cells -to $::clr]]}]
incr bad [step probe p04 {set ::guard [get_cells -quiet [format {%s/interface_reset/release_pipe_reg[*]} $::b]]; llength $::guard}]
incr bad [step probe p05 {report_synchronizer_mtbf -file PROBE_MTBF.rpt}]
incr bad [step probe p06 {report_methodology -file PROBE_METHODOLOGY.rpt}]
incr bad [step probe p07 {check_timing -verbose -file PROBE_CHECK_TIMING.rpt}]
incr bad [step probe p08 {report_exceptions -coverage -file PROBE_EXC_COV.rpt}]
incr bad [step probe p09 {read_xdc -unmanaged $waiver7; llength [get_waivers -quiet]}]
if {$bad} {close $log; close_design; puts FAIL_PROBE_STOPPED_BEFORE_BATCH; exit 1}

step batch b01 {read_xdc -unmanaged $waivers20}
step batch b02 {set f [open WAIVERS.txt w]; foreach x [get_waivers -quiet] {puts $f "$x\t[get_property -quiet ID $x]"}; close $f; llength [get_waivers -quiet]}
step batch b03 {report_cdc -details -file CDC_WAIVED.rpt}
step batch b04 {
    # rows 2/3: the full fan-in of the release synchronizer CLR, the chain, and what the chain output drives
    set f [stream ROW23_CHECK.tsv {kind object ref detail}]
    foreach c [lsort -unique [all_fanin -flat -only_cells -to $::clr]] {
        set ref [get_property REF_NAME $c]
        if {[string match LUT* $ref]} {emit $f lut $c $ref [get_property INIT $c]} elseif {[get_property IS_SEQUENTIAL $c]} {emit $f seq $c $ref {}}
    }
    foreach s [lsort -unique [all_fanin -flat -startpoints_only -to $::clr]] {emit $f startpoint $s {} {}}
    foreach c [lsort $::syncs] {
        set ckp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
        emit $f chain $c [get_property REF_NAME $c] "ASYNC_REG=[get_property -quiet ASYNC_REG $c] INIT=[get_property -quiet INIT $c] clk=[get_clocks -quiet -of_objects $ckp] CLR_driver=[netends [get_pins -of_objects $c -filter {REF_PIN_NAME == CLR}] OUT]"
    }
    set last [lindex [lsort $::syncs] end]
    foreach l [netends [pin1 $last/Q] IN] {emit $f chain_out_load $l [get_property REF_NAME [get_cells -of_objects $l]] {}}
    foreach c [lsort $::guard] {
        emit $f guard $c [get_property REF_NAME $c] "ASYNC_REG=[get_property -quiet ASYNC_REG $c] CLR_driver=[netends [get_pins -of_objects $c -filter {REF_PIN_NAME == CLR}] OUT]"
        foreach s [lsort -unique [all_fanin -flat -startpoints_only -to [get_pins -of_objects $c -filter {REF_PIN_NAME == CLR}]]] {emit $f guard_clr_start $s {} {}}
    }
    close $f
}
step batch b05 {report_synchronizer_mtbf -file MTBF.rpt}
step batch b06 {report_methodology -file METHODOLOGY.rpt}
step batch b07 {check_timing -verbose -file CHECK_TIMING.rpt}
step batch b08 {report_exceptions -coverage -file EXC_COVERAGE.rpt}
step batch b09 {report_exceptions -ignored -file EXC_IGNORED.rpt}
close $log
close_design
puts PASS_REFERENCE_FREEZE_CHECK
