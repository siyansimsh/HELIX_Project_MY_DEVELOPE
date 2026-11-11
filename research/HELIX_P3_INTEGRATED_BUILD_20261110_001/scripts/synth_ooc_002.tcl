set task [file normalize [file join [file dirname [info script]] ..]]
create_project p3_ooc [file join $task build ooc_project_002] -part xczu48dr-fsvg1517-2-e
set_param general.maxThreads 4
set_property target_language Verilog [current_project]
set_property XPM_LIBRARIES {XPM_CDC} [current_project]
foreach name {axis_data_fifo_0 TxFIFOin FIR_UPSAMPLE_X8} {
 add_files -norecurse [file join $task ip $name $name.xci]
 if {[get_property IS_LOCKED [get_ips $name]]} {error "locked IP $name"}
}
generate_target all [get_ips]
synth_ip [get_ips]
add_files -norecurse [glob [file join $task src *.v]]
add_files -norecurse [glob [file join $task src *.sv]]
add_files -norecurse [glob [file join $task src *.vhd]]
set_property file_type {VHDL 2008} [get_files *.vhd]
update_compile_order -fileset sources_1
set f [open [file join $task receipts SYNTHESIS_INPUTS.tsv] w]
foreach x [get_files -compile_order sources -used_in synthesis] {if {[file isfile $x]} {puts $f "$x\t[lindex [exec sha256sum -- $x] 0]"}}
close $f
foreach top {tx_buffer_top TxUpsampleIFS_top_wrp} {
 synth_design -top $top -part xczu48dr-fsvg1517-2-e -mode out_of_context -flatten_hierarchy none
 write_checkpoint [file join $task build ${top}.dcp]
 write_verilog -mode funcsim [file join $task build ${top}_funcsim.v]
 report_utilization -file [file join $task reports ${top}_utilization.rpt]
 close_design
}
close_project
exit 0
