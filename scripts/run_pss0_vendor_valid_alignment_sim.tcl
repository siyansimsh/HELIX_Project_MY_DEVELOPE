if {$argc != 1} {
    error "usage: vivado -mode batch -source run_pss0_vendor_valid_alignment_sim.tcl -tclargs OUTPUT_DIR"
}

set output_dir [file normalize [lindex $argv 0]]
set script_dir [file dirname [file normalize [info script]]]
set repo_root [file dirname $script_dir]
set source_ip_root [file join $repo_root fpga IP_REPO 5G_TESTBED SSB_v3_5G_IP src]
set testbench [file join $repo_root tests vhdl pss0_correlator_valid_alignment_tb.vhd]

if {[file exists $output_dir]} {
    error "refusing to overwrite existing PSS0 timing simulation output: $output_dir"
}
if {![file isfile $testbench]} {
    error "PSS0 timing testbench does not exist: $testbench"
}

file mkdir $output_dir
set copied_ip_root [file join $output_dir ip_source]
file copy $source_ip_root $copied_ip_root

create_project helix_pss0_vendor_timing [file join $output_dir project] \
    -part xczu28dr-ffvg1517-2-e
set_property target_language VHDL [current_project]
set_property simulator_language Mixed [current_project]

set vhdl_files [list \
    [file join $source_ip_root PSS0_A.vhd] \
    [file join $source_ip_root PSS0_B.vhd] \
    [file join $source_ip_root PSS0_CORRELATOR.vhd]]
set xci_files [list \
    [file join $copied_ip_root PSS0_A_DIFF PSS0_A_DIFF.xci] \
    [file join $copied_ip_root PSS0_A_IMAG2 PSS0_A_IMAG2.xci] \
    [file join $copied_ip_root PSS0_A_ADD PSS0_A_ADD.xci] \
    [file join $copied_ip_root PSS0_B_DIFF PSS0_B_DIFF.xci] \
    [file join $copied_ip_root PSS0_B_IMAG PSS0_B_IMAG.xci] \
    [file join $copied_ip_root PSS0_B_ADD PSS0_B_ADD.xci]]

foreach required_file [concat $vhdl_files $xci_files] {
    if {![file isfile $required_file]} {
        error "required PSS0 timing source does not exist: $required_file"
    }
}

add_files -norecurse $vhdl_files
add_files -norecurse $xci_files
upgrade_ip [get_ips]
generate_target all [get_ips]
export_ip_user_files -of_objects [get_ips] -no_script -sync -force -quiet
add_files -fileset sim_1 -norecurse $testbench

set_property top pss0_correlator_valid_alignment_tb [get_filesets sim_1]
set_property top_lib xil_defaultlib [get_filesets sim_1]
set custom_sim_tcl [file join $output_dir run_without_wave_logging.tcl]
set custom_sim_file [open $custom_sim_tcl w]
puts $custom_sim_file "run all"
close $custom_sim_file
set_property xsim.simulate.custom_tcl $custom_sim_tcl [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1

launch_simulation -simset sim_1 -mode behavioral
close_sim
close_project
