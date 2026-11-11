set task [file normalize [file join [file dirname [info script]] ..]]
create_project p3_ooc [file join $task build ooc_project_004] -part xczu48dr-fsvg1517-2-e
set_param general.maxThreads 4
set_property target_language Verilog [current_project]
set_property XPM_LIBRARIES {XPM_CDC} [current_project]
foreach name {axis_data_fifo_0 TxFIFOin FIR_UPSAMPLE_X8} {
 set f [file join $task ip $name $name.xci]
 add_files -norecurse $f
 if {[get_property IS_LOCKED [get_ips $name]]} {error "locked IP $name"}
 set_property GENERATE_SYNTH_CHECKPOINT true [get_files $f]
}
generate_target all [get_ips]
create_ip_run [get_ips]
launch_runs [get_runs *_synth_1] -jobs 3
foreach r [get_runs *_synth_1] {wait_on_run $r;if {![string match {synth_design Complete*} [get_property STATUS $r]]} {error "IP synthesis failed $r"}}
foreach ext {v sv vhd} {add_files -norecurse [glob [file join $task src *.$ext]]}
set_property file_type {VHDL 2008} [get_files [file join $task src *.vhd]]
foreach top {design_1_tx_buffer_top_0_0 design_1_TxUpsampleIFS_5G_IP_0_0} {
 set_property top $top [get_filesets sources_1]
 update_compile_order -fileset sources_1
 set f [open [file join $task receipts SYNTHESIS_${top}_004.tsv] w]
 foreach x [get_files -compile_order sources -used_in synthesis] {if {[file isfile $x]} {puts $f "$x\t[lindex [exec sha256sum -- $x] 0]"}}
 close $f
 synth_design -top $top -part xczu48dr-fsvg1517-2-e -mode out_of_context -flatten_hierarchy none
 write_checkpoint [file join $task build ${top}_004.dcp]
 report_utilization -file [file join $task reports ${top}_004_utilization.rpt]
 close_design
}
close_project
exit 0
