# Standalone SSB synthesis from the same IP recipe as P3P. No other IP is regenerated.
set_param general.maxThreads 4
set src [file dirname [file normalize [info script]]]
set sub [file normalize $src/../../..]
set repo [file dirname $sub]
set out [file normalize [lindex $argv 0]]
set name HELIX_exact4900_bwlow_rx6_atomic_candidate_016
set top design_1_SSB_TOP_v3_0_0
create_project -in_memory -part xczu48dr-fsvg1517-2-e
set_param project.compositeFile.enableAutoGeneration 0
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
set_property target_language Verilog [current_project]
set_property board_part xilinx.com:zcu208:part0:2.0 [current_project]
set origin $repo/research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate
set_property ip_repo_paths [list $origin/candidate_ip_repo $origin/source_overlay_v14_rx6_atomic/fpga/IP_REPO] [current_project]
update_ip_catalog
set_property ip_cache_permissions {disabled} [current_project]
read_ip $out/$name/${name}.srcs/sources_1/bd/design_1/ip/$top/$top.xci
foreach d [get_files -all -quiet -filter {FILE_TYPE == "Design Checkpoint"}] {
    set_property used_in_implementation false $d
}
read_vhdl [list $src/a2_config_link.vhd $src/a2_tracker.vhd $src/a2_packet_sync.vhd]
read_verilog -sv [list $src/../p3plus/stamp_from_trigger.sv $src/a2_snapshot.sv \
                       $out/wrappers/telemetry.sv $src/a2_tx_envelope.sv]
read_xdc $out/ssb_original_synthesis.xdc
set_property used_in_implementation false [get_files $out/ssb_original_synthesis.xdc]
report_compile_order -fileset sources_1 -used_in synthesis -file $out/compile_order.rpt
synth_design -top $top -part xczu48dr-fsvg1517-2-e -incremental_mode off -mode out_of_context
if {[llength [get_cells -hier -quiet -filter IS_BLACKBOX]]} {error "SSB has unresolved cells"}
foreach port {tx_clock tx_stream_valid rx_capture_enable} {
    if {[llength [get_ports -quiet $port]] != 1} {error "Missing candidate observation port $port"}
}
report_utilization -hierarchical -hierarchical_depth 3 -file $out/ssb_util.rpt
write_checkpoint -noxdef $out/$top.dcp
close_project
exit
