# Survey the frozen routed image before preparing the SSB replacement.
set_param general.maxThreads 2
open_checkpoint [lindex $argv 0]
set out [open [lindex $argv 1] w]
foreach match {*automatic_gain_contr*/slot_detected *automatic_gain_contr*/slot_finished *SSB_TOP_v3_0/aclk *SSB_TOP_v3_0/s00_axi_aclk *SSB_TOP_v3_0/triggerOut *SSB_TOP_v3_0/rf_epoch_resetn *TxUpsampleIFS_5G_IP_0/m00_axis_tvalid} {
    foreach pin [get_pins -hier -quiet -filter "NAME =~ $match"] {
        set nets [get_nets -quiet -segments -of_objects $pin]
        puts $out [list PIN $pin CLOCK [get_clocks -quiet -of_objects $pin] DRIVER [get_pins -quiet -leaf -of_objects $nets -filter {DIRECTION == OUT}] NET [lindex $nets 0]]
    }
}
foreach pattern {*SSB_TOP_v3_0/*sync* *SSB_TOP_v3_0/*R0* *SSB_TOP_v3_0/*R1*} {
    set leaves [get_cells -quiet -hier -filter "IS_PRIMITIVE && NAME =~ $pattern"]
    puts $out [list CELLS $pattern [llength $leaves]]
    foreach cell $leaves {puts $out [list CELL $cell [get_property REF_NAME $cell]]}
}
close $out
exit
