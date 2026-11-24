set_param general.maxThreads 2
set_param project.vivado.isBlockSynthRun true
set_param ips.modRefOverrideMrefDirPath /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/HELIX/HELIX.gen/sources_1/bd/mref
create_project -in_memory -part xczu48dr-fsvg1517-2-e

set_param project.singleFileAddWarning.threshold 0
set_param project.compositeFile.enableAutoGeneration 0
set_param synth.vivado.isSynthRun true
set_msg_config -source 4 -id {IP_Flow 19-2162} -severity warning -new_severity info
set_property webtalk.parent_dir /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/HELIX/HELIX.cache/wt [current_project]
set_property parent.project_path /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/HELIX/HELIX.xpr [current_project]
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
set_property default_lib xil_defaultlib [current_project]
set_property target_language Verilog [current_project]
set_property board_part xilinx.com:zcu208:part0:2.0 [current_project]
set_property ip_repo_paths /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/fpga/IP_REPO [current_project]
update_ip_catalog
set_property ip_output_repo /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/DAC_PERMIT_IP_CACHE [current_project]
set_property ip_cache_permissions {read write} [current_project]
read_verilog -library xil_defaultlib -sv {
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_publication_verdict.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_grid_publication_bridge.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/helix_tx_continuous_owner.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/legacy_domain_reset_release.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_continuous_command_port.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_continuous_control.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_continuous_grid_buffer.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_dac_emergency_boundary_candidate_002.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_profile_bridge.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_profile_guard.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_profiled_owner.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_register_candidate.sv
  /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/tx_register_frontend.sv
}
read_verilog -library xil_defaultlib /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/RTL/helix_tx_owner_mount.v
read_ip -quiet /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc.xci
set_property used_in_synthesis false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc_clocks.xdc]
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc_clocks.xdc]
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/CLOCK_IP/helix_fft_cfg_cc/helix_fft_cfg_cc_ooc.xdc]

read_ip -quiet /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/HELIX/HELIX.srcs/sources_1/bd/design_1/ip/design_1_helix_tx_owner_0_0_1/design_1_helix_tx_owner_0_0.xci
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_113_tx_control_integration_native_001/work/source/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_helix_tx_owner_0_0_1/design_1_helix_tx_owner_0_0_ooc.xdc]

# Mark all dcp files as not used in implementation to prevent them from being
# stitched into the results of this synthesis run. Any black boxes in the
# design are intentionally left as such for best results. Dcp files will be
# stitched into the design at a later time, either when this synthesis run is
# opened, or when it is stitched into a dependent implementation run.
foreach dcp [get_files -quiet -all -filter file_type=="Design\ Checkpoint"] {
  set_property used_in_implementation false $dcp
}
read_xdc dont_touch.xdc
set_property used_in_implementation false [get_files dont_touch.xdc]
set_param ips.enableIPCacheLiteLoad 1
close [open __synthesis_is_running__ w]

synth_design -top design_1_helix_tx_owner_0_0 -part xczu48dr-fsvg1517-2-e -incremental_mode off -mode out_of_context
if { [get_msg_config -count -severity {CRITICAL WARNING}] > 0 } {
 send_msg_id runtcl-6 info "Synthesis results are not added to the cache due to CRITICAL_WARNING"
}

rename_ref -prefix_all design_1_helix_tx_owner_0_0_

# disable binary constraint mode for synth run checkpoints
set_param constraints.enableBinaryConstraints false
write_checkpoint -noxdef native_tx_owner.dcp
close_design
source native_scope.tcl
