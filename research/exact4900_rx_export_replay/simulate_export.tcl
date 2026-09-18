if {$argc != 1} {error "usage: NEW_ARM_DIRECTORY"}
set root [file normalize [lindex $argv 0]]
if {[file exists [file join $root project]]} {error "refuse existing project"}
create_project rx_export [file join $root project] -part xczu48dr-fsvg1517-2-e
set_param general.maxThreads 4
set_property target_language Verilog [current_project]
set_property simulator_language Mixed [current_project]
foreach name {fifo_0 fifo_CCD axis_register_slice_0} {
    add_files -norecurse [file join $root inputs ip $name $name.xci]
    if {[get_property IS_LOCKED [get_ips $name]]} {error "locked IP $name; do not upgrade"}
}
generate_target all [get_ips]
source [file join $root inputs create_rx_route.tcl]
create_rx_route $root
add_files -norecurse [glob [file join $root inputs src *.v]]
add_files -norecurse [glob [file join $root inputs src *.vhd]]
set tb [file join $root inputs export_tb.sv]
add_files -fileset sim_1 -norecurse $tb
set_property include_dirs [list [file join $root inputs]] [get_filesets sim_1]
set_property top export_tb [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
report_ip_status -file [file join $root reports ip_status.txt]
set h [open [file join $root reports compile_order.txt] w]
foreach f [get_files -compile_order sources -used_in simulation] {puts $h [file normalize $f]}
close $h
set h [open [file join $root reports effective_ip_properties.txt] w]
foreach ip [get_ips] {
    puts $h "IP $ip"
    foreach prop [list_property $ip] {
        if {[string match CONFIG.* $prop]} {puts $h "$prop=[get_property $prop $ip]"}
    }
}
close $h
set script [file join $root inputs run_all.tcl]
set h [open $script w]; puts $h {run all}; close $h
set_property xsim.simulate.custom_tcl $script [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
set_property xsim.simulate.log_all_signals false [get_filesets sim_1]
launch_simulation -simset sim_1 -mode behavioral
set h [open [file join $root receipts simulation.txt] r]
set receipt [read $h]; close $h
if {![string match "status=COMPLETE*" $receipt]} {error "missing replay completion"}
close_sim
close_project
