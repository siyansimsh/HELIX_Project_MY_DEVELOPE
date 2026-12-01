set_param general.maxThreads 4
set src [file dirname [file normalize [info script]]]
set p3 [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
foreach top {design_1_tx_buffer_top_0_0 design_1_TxUpsampleIFS_5G_IP_0_0} {
 create_project -in_memory -part xczu48dr-fsvg1517-2-e
 set_property XPM_LIBRARIES {XPM_CDC} [current_project]
 if {$top eq "design_1_tx_buffer_top_0_0"} {
   set ips {axis_data_fifo_0}
   read_verilog $src/tx_buffer_top.v
 } else {
   set ips {TxFIFOin FIR_UPSAMPLE_X8}
   read_vhdl -vhdl2008 [list $p3/src/vt_single_sync.vhd $src/TxUpsampleIFS_AXI_LITE.vhd $p3/src/TxUpsampleIFS_top.vhd $src/TxUpsampleIFS_top_wrp.vhd]
   read_verilog -sv [list $src/p3_event_bridge.sv $src/telemetry.sv]
 }
 foreach ip $ips {add_files -norecurse $p3/generated/$ip/$ip.dcp}
 read_verilog $src/$top.v
 synth_design -top $top -part xczu48dr-fsvg1517-2-e -mode out_of_context -flatten_hierarchy none
 write_checkpoint $out/$top.dcp
 close_project
}
exit
