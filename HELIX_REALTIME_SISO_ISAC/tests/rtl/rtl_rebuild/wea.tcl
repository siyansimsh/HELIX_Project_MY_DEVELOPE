# Read-only on rtl_rebuild_004 final.dcp (nothing is written back):
#  (1) why 28 TX RAM WEA pins have no ctrl_owner_fault -> veto latch path;
#  (2) apply the CDC-7 waiver in memory and re-run report_cdc.
# Every command runs in its own catch and is logged; the driver rejects any ERR.
lassign $argv dcp waiver
source shared_scope.tcl
set_param general.maxThreads 4
open_checkpoint $dcp
set log [open STEPS.tsv w]
puts $log "id\tstatus\tdetail"
proc step {id script} {
    global log
    set rc [catch {uplevel #0 $script} msg]
    regsub -all {[\t\n]} [string range $msg 0 300] { } msg
    puts $log "$id\t[expr {$rc ? "ERR" : "OK"}]\t$msg"; flush $log
}
set owner design_1_i/tx_blocks/helix_tx_owner_0/inst
step w01 {set ::latchq [pin1 $owner/ctrl_write_veto_latch/Q]; set ::latch [get_cells $owner/ctrl_write_veto_latch]}
step w02 {set ::targets {}; set fd [open TARGETS.txt r]; foreach l [split [string trim [read $fd]] "\n"] {lappend ::targets $l}; close $fd; llength $::targets}
step w03 {
    set f [stream WEA_TRACE.tsv {pin ram write_width_a net driver driver_ref driver_init const latch_in_fanin enardern_driver same_driver_as_enarden fanin_start_cells}]
    foreach t $::targets {
        set p [pin1 $t]
        set cell [get_cells -of_objects $p]
        set drv [netends $p OUT]
        set dcell [get_cells -quiet -of_objects $drv]
        set ref [expr {[llength $dcell] ? [get_property REF_NAME $dcell] : ""}]
        set net [get_nets -quiet -top_net_of_hierarchical_group -segments -of_objects $p]
        set const [expr {$ref in {GND VCC} || [string match *const* $net] ? 1 : 0}]
        set starts [lsort -unique [get_cells -quiet -of_objects [all_fanin -flat -startpoints_only -to $p]]]
        set has_latch [expr {[lsearch -exact $starts $::latch] >= 0}]
        set en [pin1 [get_property NAME $cell]/ENARDEN]
        set endrv [netends $en OUT]
        emit $f $t $cell [get_property -quiet WRITE_WIDTH_A $cell] $net $drv $ref [get_property -quiet INIT $dcell] $const $has_latch $endrv [expr {$endrv eq $drv}] [join [lrange $starts 0 7] |]
    }
    close $f
}
step w04 {
    # Contrast: for each affected RAM, every A-port enable pin with its driver and whether the latch is in its fan-in.
    set f [stream RAM_PORT_A.tsv {ram pin driver driver_ref latch_in_fanin}]
    set rams [lsort -unique [get_cells -of_objects [get_pins $::targets]]]
    foreach ram $rams {
        foreach p [get_pins -of_objects $ram -filter {REF_PIN_NAME =~ WEA* || REF_PIN_NAME == ENARDEN}] {
            set drv [netends $p OUT]
            set dcell [get_cells -quiet -of_objects $drv]
            set starts [get_cells -quiet -of_objects [all_fanin -flat -startpoints_only -to $p]]
            emit $f $p $ram $drv [expr {[llength $dcell] ? [get_property REF_NAME $dcell] : ""}] [expr {[lsearch -exact $starts $::latch] >= 0}]
        }
    }
    close $f
}
step w05 {report_cdc -details -file CDC_BEFORE_WAIVER.rpt}
step w06 {read_xdc -unmanaged $waiver}
step w07 {report_cdc -details -file CDC_AFTER_WAIVER.rpt}
step w08 {report_cdc -details -show_waiver -file CDC_AFTER_WAIVER_SHOW.rpt}
step w09 {set ::w [get_waivers -quiet]; set f [open WAIVERS.txt w]; foreach x $::w {puts $f "$x\t[get_property -quiet TYPE $x]\t[get_property -quiet ID $x]"}; close $f; llength $::w}
step w10 {report_waivers -file WAIVERS.rpt}
close $log
close_design
puts PASS_WEA_WAIVER_REVIEW
