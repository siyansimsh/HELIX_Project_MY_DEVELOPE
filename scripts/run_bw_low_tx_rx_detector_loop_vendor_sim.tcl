if {$argc != 2} {
    error "usage: vivado -mode batch -source run_bw_low_tx_rx_detector_loop_vendor_sim.tcl -tclargs OUTPUT_DIR STIMULUS_PATH"
}

set output_dir [file normalize [lindex $argv 0]]
set stimulus_path [file normalize [lindex $argv 1]]
set script_dir [file dirname [file normalize [info script]]]
set repo_root [file dirname $script_dir]
set tx_source_root [file join $repo_root fpga IP_REPO 5G_TESTBED TxUpsampleIFS_5G_IP src]
set rx_filter_root [file join $repo_root fpga IP_REPO 5G_TESTBED FILTER_DS_x8_v3_1.0 hdl]
set ssb_source_root [file join $repo_root fpga IP_REPO 5G_TESTBED SSB_v3_5G_IP src]
set test_root [file join $repo_root tests vhdl]

if {[file exists $output_dir]} {
    error "refusing to overwrite existing TX/RX detector-loop output: $output_dir"
}
if {![file isfile $stimulus_path]} {
    error "TX/RX detector-loop stimulus does not exist: $stimulus_path"
}

file mkdir $output_dir
set copied_tx_root [file join $output_dir tx_ip_source]
set copied_ssb_root [file join $output_dir ssb_ip_source]
file copy $tx_source_root $copied_tx_root
file copy $ssb_source_root $copied_ssb_root

create_project helix_bw_low_tx_rx_detector_loop \
    [file join $output_dir project] -part xczu28dr-ffvg1517-2-e
set_property target_language VHDL [current_project]
set_property simulator_language Mixed [current_project]

# Production 491.52 -> 61.44 MS/s RX filter.  The package must be read first;
# the remaining HDL-coder components are compile-order resolved by Vivado.
set rx_filter_files [list [file join $rx_filter_root HBF_x8_pkg.vhd]]
foreach source [glob -nocomplain [file join $rx_filter_root *.vhd]] {
    set tail [file tail $source]
    if {$tail ni {
        HBF_x8_pkg.vhd
        FILTER_DS_x8_AXI_LITE.vhd
        FILTER_DS_x8_v3_v1_0.vhd
        vt_single_sync.vhd
    }} {
        lappend rx_filter_files $source
    }
}

set ssb_files [list \
    [file join $ssb_source_root Stage_2_pkg.vhd] \
    [file join $ssb_source_root Stage_3_pkg.vhd] \
    [file join $ssb_source_root Stage_4_pkg.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_ST2.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block_ST2.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block1_ST2.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block2_ST2.vhd] \
    [file join $ssb_source_root Centre_Tap_ST2.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_ST2.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_block_ST2.vhd] \
    [file join $ssb_source_root FirRdyLogic_ST2.vhd] \
    [file join $ssb_source_root FIR_1_ST2.vhd] \
    [file join $ssb_source_root Polyphase_Decimator_ST2.vhd] \
    [file join $ssb_source_root Stage_2.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_ST3.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block_ST3.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block1_ST3.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block2_ST3.vhd] \
    [file join $ssb_source_root Centre_Tap_ST3.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_ST3.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_block_ST3.vhd] \
    [file join $ssb_source_root FirRdyLogic_ST3.vhd] \
    [file join $ssb_source_root FIR_1_ST3.vhd] \
    [file join $ssb_source_root Polyphase_Decimator_ST3.vhd] \
    [file join $ssb_source_root Stage_3.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block1_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block2_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block3_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block4_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block5_ST4.vhd] \
    [file join $ssb_source_root Addressable_Delay_Line_block6_ST4.vhd] \
    [file join $ssb_source_root Centre_Tap_ST4.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_ST4.vhd] \
    [file join $ssb_source_root FilterTapSystolicPreAdd_block_ST4.vhd] \
    [file join $ssb_source_root FirRdyLogic_ST4.vhd] \
    [file join $ssb_source_root FIR_1_ST4.vhd] \
    [file join $ssb_source_root Stage_4.vhd] \
    [file join $ssb_source_root HBF_DS8.vhd] \
    [file join $ssb_source_root PSS0_A.vhd] \
    [file join $ssb_source_root PSS0_B.vhd] \
    [file join $ssb_source_root PSS0_CORRELATOR.vhd] \
    [file join $ssb_source_root PSS_THRESHOLD.vhd] \
    [file join $test_root PSS_TH_COMPARE_powerup_initialized.vhd] \
    [file join $ssb_source_root PSS_DETECTION_TOP.vhd]]

set xci_files [list \
    [file join $copied_tx_root FIR_UPSAMPLE_X8 FIR_UPSAMPLE_X8.xci] \
    [file join $copied_ssb_root PSSPrefilter PSSPrefilter.xci] \
    [file join $copied_ssb_root PSS0_A_DIFF PSS0_A_DIFF.xci] \
    [file join $copied_ssb_root PSS0_A_IMAG2 PSS0_A_IMAG2.xci] \
    [file join $copied_ssb_root PSS0_A_ADD PSS0_A_ADD.xci] \
    [file join $copied_ssb_root PSS0_B_DIFF PSS0_B_DIFF.xci] \
    [file join $copied_ssb_root PSS0_B_IMAG PSS0_B_IMAG.xci] \
    [file join $copied_ssb_root PSS0_B_ADD PSS0_B_ADD.xci]]

foreach required_file [concat $rx_filter_files $ssb_files $xci_files] {
    if {![file isfile $required_file]} {
        error "required TX/RX detector-loop source does not exist: $required_file"
    }
}

add_files -norecurse $rx_filter_files
add_files -norecurse $ssb_files
add_files -norecurse $xci_files
upgrade_ip [get_ips]
generate_target all [get_ips]
export_ip_user_files -of_objects [get_ips] -no_script -sync -force -quiet

set testbench [file join $test_root bw_low_tx_rx_detector_loop_tb.vhd]
add_files -fileset sim_1 -norecurse $testbench
set_property top bw_low_tx_rx_detector_loop_tb [get_filesets sim_1]
set_property top_lib xil_defaultlib [get_filesets sim_1]
set_property generic "STIMULUS_PATH=$stimulus_path" [get_filesets sim_1]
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
