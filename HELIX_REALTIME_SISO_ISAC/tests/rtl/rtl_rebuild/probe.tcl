# Read-only probe: run every Tcl command form used by veto.tcl once on the opened final.dcp,
# each in its own catch, and record OK/ERR. Nothing is written back to any checkpoint.
lassign $argv dcp
source shared_scope.tcl
set_param general.maxThreads 4
open_checkpoint $dcp
set log [open PROBE.tsv w]
puts $log "id\tstatus\tdetail"
proc try {id script} {
    global log
    set rc [catch {uplevel #0 $script} msg]
    regsub -all {[\t\n]} [string range $msg 0 300] { } msg
    puts $log "$id\t[expr {$rc ? "ERR" : "OK"}]\t$msg"; flush $log
}
set owner design_1_i/tx_blocks/helix_tx_owner_0/inst
try p01 {set ::src [pin1 $owner/ctrl_owner_fault_reg/C]; set ::latchq [pin1 $owner/ctrl_write_veto_latch/Q]; llength $::src}
try p02 {set ::mems [get_cells -hier -filter {REF_NAME =~ RAMB* && NAME =~ */helix_tx_owner_0/inst/buffer/*}]; llength $::mems}
try p03 {set ::rampins [get_pins -quiet -of_objects [lindex $::mems 0] -filter {REF_PIN_NAME =~ WEA* || REF_PIN_NAME == ENARDEN}]; llength $::rampins}
try p04 {netends [lindex $::rampins 0] OUT}
try p05 {get_property -quiet REF_NAME [get_cells -quiet -of_objects [netends [lindex $::rampins 0] OUT]]}
try p06 {set ::pub [list [pin1 [format {%s/buffer/published_reg[%d]/%s} $owner 0 D]] [pin1 [format {%s/buffer/published_reg[%d]/%s} $owner 1 R]]]; llength $::pub}
try p07 {config_timing_analysis -enable_preset_clear_arcs true}
try p08 {config_timing_corners -corner Fast -delay_type min_max; config_timing_corners -corner Slow -delay_type none}
try p09 {set ::p [get_timing_paths -quiet -from $::src -through $::latchq -to [get_pins $::rampins] -delay_type min -max_paths 4 -nworst 1]; llength $::p}
try p10 {set ::q [get_timing_paths -quiet -from $::src -through $::latchq -to [get_pins $::rampins] -delay_type min -max_paths 4 -nworst 1 -user_ignored]; llength $::q}
try p11 {set x [lindex [concat $::p $::q] 0]; list [get_property ENDPOINT_PIN $x] [get_property SLACK $x] [get_property DATAPATH_DELAY $x] [get_property STARTPOINT_PIN $x]}
try p12 {report_timing -of_objects [lindex [concat $::p $::q] 0] -input_pins -path_type full_clock_expanded -file PROBE_report.rpt}
try p13 {llength [get_timing_paths -quiet -from $::src -through $::latchq -to [get_pins $::pub] -delay_type max -max_paths 2 -nworst 1]}
try p14 {config_timing_corners -corner Slow -delay_type min_max; config_timing_corners -corner Fast -delay_type min_max}
try p15 {config_timing_analysis -enable_preset_clear_arcs false}
try p16 {set ::fault [get_cells $owner/ctrl_owner_fault_reg]; set ::pfs [pin1 design_1_i/helix_pfs1_0/inst/stop_boundary/startup_fault_event_reg/PRE]; llength $::pfs}
try p17 {llength [get_timing_paths -quiet -from $::fault -fall_to $::pfs -delay_type max -max_paths 4 -nworst 4]}
try p18 {llength [get_timing_paths -quiet -from $::fault -rise_to $::pfs -delay_type min -max_paths 4 -nworst 4 -user_ignored]}
try p19 {llength [get_timing_paths -quiet -to [pin1 design_1_i/helix_hpm1_control_0/inst/bridge/ctrl_reset_event_reg/PRE] -delay_type max -max_paths 4 -nworst 4 -user_ignored]}
try p20 {llength [get_timing_paths -quiet -to [pin1 design_1_i/stream_manager_0/inst/rx_fifo_restart/stop/rf_stop_latch/PRE] -delay_type min -max_paths 4 -nworst 4]}
try p21 {set x [lindex [get_timing_paths -quiet -from $::fault -to $::pfs -max_paths 4 -nworst 2 -user_ignored] 0]; get_property LOGIC_LEVELS $x}
try p22 {set c [lindex [all_fanin -flat -only_cells -to $::pfs] 0]; list [get_property REF_NAME $c] [get_property -quiet INIT $c]}
try p23 {llength [get_cells -hier -filter {NAME =~ design_1_i/stream_manager_0/inst/rx_fifo_restart/stop/* && IS_PRIMITIVE}]}
try p24 {set cell [get_cells -of_objects $::pfs]; get_clocks -quiet -of_objects [get_pins -quiet -of_objects $cell -filter {IS_CLOCK}]}
try p25 {set d [dict create]; dict set d a 1; dict exists $d a}
try p26 {set fd [open CDC.rpt r]; set t [read $fd]; close $fd; llength [regexp -all -inline {design_1_i/\S+/[A-Z]+[A-Z0-9]*(?:\[\d+\])?} [string range $t 0 200000]]}
try p27 {get_property DIRECTION [get_pins -quiet design_1_i/helix_hpm1_control_0/inst/bridge/startup_armed_reg/D]}
close $log
close_design
puts PASS_PROBE_COMPLETE
