set task [file normalize [file join [file dirname [info script]] ..]]
set out [open [file join $task receipts E81_BOUNDARY.txt] w]
open_checkpoint /home/lab609/HELIX_Project_My_Develope/research/HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/build/linked_fixed_ofdm.dcp
foreach pattern {design_1_i/tx_blocks/tx_buffer_top_0 design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0} {
 set c [get_cells $pattern]
 puts $out "CELL $c REF=[get_property REF_NAME $c]"
 foreach p [get_pins -of_objects $c] { puts $out "PIN $p [get_property DIRECTION $p] NET=[get_nets -of_objects $p]" }
 write_verilog -mode funcsim -cell $c [file join $task reports [file tail $c]_e81.v]
}
puts $out "AXI CLOCKS [get_clocks -of_objects [get_pins design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0/s00_axi_aclk]]"
puts $out "RF CLOCKS [get_clocks -of_objects [get_pins design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0/aclk]]"
close $out
help create_pin
help read_checkpoint
help update_design
close_design
exit 0
