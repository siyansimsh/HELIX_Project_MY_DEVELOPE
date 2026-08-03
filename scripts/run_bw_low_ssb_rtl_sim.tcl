if {$argc != 2} {
    error "usage: vivado -mode batch -source run_bw_low_ssb_rtl_sim.tcl -tclargs OUTPUT_DIR STIMULUS_PATH"
}

set output_dir [file normalize [lindex $argv 0]]
set stimulus_path [file normalize [lindex $argv 1]]
set script_dir [file dirname [file normalize [info script]]]
set repo_root [file dirname $script_dir]
set ip_root [file join $repo_root fpga IP_REPO 5G_TESTBED SSB_v3_5G_IP src]
set testbench [file join $repo_root tests vhdl ssb_bw_low_pss_tb.vhd]
set fir_models [file join $repo_root tests vhdl axis_fir_models.vhd]

if {[file exists $output_dir]} {
    error "refusing to overwrite existing RTL simulation output: $output_dir"
}
if {![file isfile $stimulus_path]} {
    error "RTL stimulus does not exist: $stimulus_path"
}
if {![file isfile $testbench]} {
    error "RTL testbench does not exist: $testbench"
}
if {![file isfile $fir_models]} {
    error "test-only FIR models do not exist: $fir_models"
}

file mkdir $output_dir
create_project helix_bw_low_ssb_pss [file join $output_dir project] \
    -part xczu28dr-ffvg1517-2-e
set_property target_language VHDL [current_project]
set_property simulator_language Mixed [current_project]

set coefficient_files [list \
    [file join $ip_root PSSPrefilter PSSPrefilter.mif] \
    [file join $ip_root PSS0_A_DIFF PSS0_A_DIFF.mif] \
    [file join $ip_root PSS0_A_IMAG2 PSS0_A_IMAG2.mif] \
    [file join $ip_root PSS0_A_ADD PSS0_A_ADD.mif] \
    [file join $ip_root PSS0_B_DIFF PSS0_B_DIFF.mif] \
    [file join $ip_root PSS0_B_IMAG PSS0_B_IMAG.mif] \
    [file join $ip_root PSS0_B_ADD PSS0_B_ADD.mif]]
foreach coefficient_file $coefficient_files {
    if {![file isfile $coefficient_file]} {
        error "required coefficient MIF does not exist: $coefficient_file"
    }
}

set vhdl_files [list \
    [file join $ip_root Stage_2_pkg.vhd] \
    [file join $ip_root Stage_3_pkg.vhd] \
    [file join $ip_root Stage_4_pkg.vhd] \
    [file join $ip_root Addressable_Delay_Line_ST2.vhd] \
    [file join $ip_root Addressable_Delay_Line_block_ST2.vhd] \
    [file join $ip_root Addressable_Delay_Line_block1_ST2.vhd] \
    [file join $ip_root Addressable_Delay_Line_block2_ST2.vhd] \
    [file join $ip_root Centre_Tap_ST2.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_ST2.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_block_ST2.vhd] \
    [file join $ip_root FirRdyLogic_ST2.vhd] \
    [file join $ip_root FIR_1_ST2.vhd] \
    [file join $ip_root Polyphase_Decimator_ST2.vhd] \
    [file join $ip_root Stage_2.vhd] \
    [file join $ip_root Addressable_Delay_Line_ST3.vhd] \
    [file join $ip_root Addressable_Delay_Line_block_ST3.vhd] \
    [file join $ip_root Addressable_Delay_Line_block1_ST3.vhd] \
    [file join $ip_root Addressable_Delay_Line_block2_ST3.vhd] \
    [file join $ip_root Centre_Tap_ST3.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_ST3.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_block_ST3.vhd] \
    [file join $ip_root FirRdyLogic_ST3.vhd] \
    [file join $ip_root FIR_1_ST3.vhd] \
    [file join $ip_root Polyphase_Decimator_ST3.vhd] \
    [file join $ip_root Stage_3.vhd] \
    [file join $ip_root Addressable_Delay_Line_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block1_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block2_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block3_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block4_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block5_ST4.vhd] \
    [file join $ip_root Addressable_Delay_Line_block6_ST4.vhd] \
    [file join $ip_root Centre_Tap_ST4.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_ST4.vhd] \
    [file join $ip_root FilterTapSystolicPreAdd_block_ST4.vhd] \
    [file join $ip_root FirRdyLogic_ST4.vhd] \
    [file join $ip_root FIR_1_ST4.vhd] \
    [file join $ip_root Stage_4.vhd] \
    [file join $ip_root HBF_DS8.vhd] \
    [file join $ip_root PSS0_A.vhd] \
    [file join $ip_root PSS0_B.vhd] \
    [file join $ip_root PSS0_CORRELATOR.vhd] \
    [file join $ip_root PSS_THRESHOLD.vhd] \
    [file join $ip_root PSS_TH_COMPARE.vhd] \
    [file join $ip_root PSS_DETECTION_TOP.vhd]]

foreach vhdl_file $vhdl_files {
    if {![file isfile $vhdl_file]} {
        error "required VHDL source does not exist: $vhdl_file"
    }
}
add_files -norecurse $vhdl_files
add_files -fileset sim_1 -norecurse [list $fir_models $testbench]
add_files -fileset sim_1 -norecurse $coefficient_files

set_property top ssb_bw_low_pss_tb [get_filesets sim_1]
set_property top_lib xil_defaultlib [get_filesets sim_1]
set_property generic "STIMULUS_PATH=$stimulus_path" [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1

launch_simulation -simset sim_1 -mode behavioral
close_sim
close_project
