# This script only reads a frozen checkpoint. No Hardware Manager is involved.
set_param general.maxThreads 2
lassign $argv checkpoint output
open_checkpoint $checkpoint
set fh [open $output {WRONLY CREAT EXCL}]
puts $fh "pin\tdirection\tlocal_net\tclocks\tleaf_drivers"
set tx design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
set rx design_1_i/rx_blocks/SSB_TOP_v3_0
foreach name [list $tx/m00_axis_tvalid $tx/aclk $rx/s00_axis_aclk $rx/s00_axis_aresetn $rx/epoch_resetn design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/s00_axis_aclk u_ila_ofdm_input/probe5] {
    set pin [get_pins -quiet $name]
    if {[llength $pin] != 1} {
        puts $fh "$name\tABSENT\t-\t-\t-"
        continue
    }
    set nets [get_nets -quiet -of_objects $pin]
    set segments [get_nets -quiet -segments -of_objects $pin]
    set drivers [get_pins -quiet -leaf -of_objects $segments -filter {DIRECTION == OUT}]
    puts $fh [join [list $name [get_property DIRECTION $pin] $nets [get_clocks -quiet -of_objects $pin] $drivers] "\t"]
}
close $fh
close_design
