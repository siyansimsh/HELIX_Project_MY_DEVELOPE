# Run in a fresh result directory. P3P's original link recipe reuses the
# deployed TX-buffer and RX DCPs and reattaches the same boundary constraints.
set_param general.maxThreads 4
set here [file dirname [file normalize [info script]]]
set p3plus [file normalize $here/../p3plus]
set project [file normalize $here/../../..]
set p3 [file normalize $project/../research/HELIX_P3_INTEGRATED_BUILD_20261110_001]
set ref $project/results/p3p_build_001
set out [pwd]
set top design_1_TxUpsampleIFS_5G_IP_0_0
if {[llength $argv] != 1} {error "choose ooc or route"}
switch -- [lindex $argv 0] {
  ooc {
    create_project -in_memory -part xczu48dr-fsvg1517-2-e
    set_property XPM_LIBRARIES {XPM_CDC} [current_project]
    read_vhdl -vhdl2008 [list $p3/src/vt_single_sync.vhd $p3plus/TxUpsampleIFS_AXI_LITE.vhd $here/TxUpsampleIFS_top.vhd $p3plus/TxUpsampleIFS_top_wrp.vhd]
    read_verilog -sv [list $p3plus/p3_event_bridge.sv $p3plus/telemetry.sv]
    foreach ip {TxFIFOin FIR_UPSAMPLE_X8} {add_files -norecurse $p3/generated/$ip/$ip.dcp}
    read_verilog $p3plus/$top.v
    synth_design -top $top -part xczu48dr-fsvg1517-2-e -mode out_of_context -flatten_hierarchy none
    write_checkpoint $out/$top.dcp
    foreach leaf {design_1_tx_buffer_top_0_0 design_1_SSB_TOP_v3_0_0} {
      file link -symbolic $out/$leaf.dcp $ref/$leaf.dcp
    }
  }
  route {
    set cell design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
    open_checkpoint $ref/p3p_routed.dcp
    report_utilization -file $out/base_util.rpt
    report_utilization -cells [get_cells $cell] -file $out/base_ups_util.rpt
    close_design
    open_checkpoint $out/p3p_linked.dcp
    source $p3/scripts/input_ila.tcl
    source $p3/scripts/frequency_ila.tcl
    opt_design
    read_checkpoint -incremental $ref/p3p_routed.dcp
    place_design -directive ExtraTimingOpt
    route_design -directive NoTimingRelaxation
    write_checkpoint $out/p3pdu_routed.dcp
    report_incremental_reuse -file $out/reuse.rpt
    report_utilization -file $out/util.rpt
    report_utilization -cells [get_cells $cell] -file $out/ups_util.rpt
    report_route_status -file $out/route_status.rpt
    report_timing_summary -delay_type min_max -file $out/route_timing.rpt
    set setup [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
    set hold [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
    puts "P3PDU_WNS=$setup P3PDU_WHS=$hold"
    if {![string is double -strict $setup] || ![string is double -strict $hold] || $setup<0 || $hold<0} {error "P3PDU routed timing failed; stop"}
    write_debug_probes $out/p3pdu.ltx
    write_bitstream $out/p3pdu.bit
  }
  default {error "choose ooc or route"}
}
exit
