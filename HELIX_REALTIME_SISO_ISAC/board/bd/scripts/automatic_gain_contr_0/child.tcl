set_param general.maxThreads 4
set_param project.vivado.isBlockSynthRun true
create_project -in_memory -part xczu48dr-fsvg1517-2-e

set_param project.singleFileAddWarning.threshold 0
set_param project.compositeFile.enableAutoGeneration 0
set_param synth.vivado.isSynthRun true
set_msg_config -source 4 -id {IP_Flow 19-2162} -severity warning -new_severity info
set_property webtalk.parent_dir /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.cache/wt [current_project]
set_property parent.project_path /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.xpr [current_project]
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
set_property default_lib xil_defaultlib [current_project]
set_property target_language Verilog [current_project]
set_property board_part xilinx.com:zcu208:part0:2.0 [current_project]
set_property ip_repo_paths /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/fpga/IP_REPO [current_project]
update_ip_catalog
set_property ip_output_repo /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.cache/ip [current_project]
set_property ip_cache_permissions {read write} [current_project]
read_ip -quiet /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.srcs/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/design_1_automatic_gain_contr_0_0.xci
set_property used_in_synthesis false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/src/ila_0/ila_v6_2/constraints/ila_impl.xdc]
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/src/ila_0/ila_v6_2/constraints/ila_impl.xdc]
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/src/ila_0/ila_v6_2/constraints/ila.xdc]
set_property used_in_implementation false [get_files -all /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/src/ila_0/ila_0_ooc.xdc]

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

set rtl [get_files -quiet -all "/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/ps_board_012_agc_registered_boundaries_child_001/work/source/HELIX/HELIX.gen/sources_1/bd/design_1/ipshared/b9f4/src/automatic_gain_control_v1_0.v"]
if {[llength $rtl]!=1} {error "Candidate in cloned IP source did not resolve"}
set ready [open COMPILED_RTL w]
puts $ready [get_property NAME $rtl]
close $ready
synth_design -top design_1_automatic_gain_contr_0_0 -part xczu48dr-fsvg1517-2-e -incremental_mode off -mode out_of_context
set_param constraints.enableBinaryConstraints false
write_checkpoint -force -noxdef -rename_prefix design_1_automatic_gain_contr_0_0_ design_1_automatic_gain_contr_0_0.dcp
proc ports {path} {
    set p [open $path w]
    foreach o [lsort [get_ports]] {puts $p "$o [get_property DIRECTION $o]"}
    close $p
}
ports CANDIDATE_PORTS.txt
close_design
open_checkpoint BASE_CHILD.dcp
ports ORIGINAL_PORTS.txt
close_design
