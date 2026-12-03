# OOC AGC and single-cell substitution in the P3PDU pre-opt checkpoint.
set_param general.maxThreads 4
set here [file dirname [file normalize [info script]]]
set sub [file normalize $here/../../..]
set repo [file dirname $sub]
set parent_build_dir $sub/results/p3pdu_build_001
set p3 $repo/research/HELIX_P3_INTEGRATED_BUILD_20261110_001
set top design_1_automatic_gain_contr_0_0
set cell design_1_i/rx_blocks/automatic_gain_contr_0
set out [pwd]
set project [lindex [glob -type d $repo/research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project/*] 0]
set gen [file join $project [file tail $project].gen sources_1 bd design_1]
set ip $gen/ip/$top
proc boundary {cell} {
    set connections [dict create]
    foreach pin [lsort [get_pins -of_objects [get_cells $cell]]] {
        dict set connections [get_property NAME $pin] [lsort [get_nets -quiet -of_objects $pin]]
    }
    return $connections
}
# The archived ILA recipe both declares local Tcl variables and creates a
# create-exclusive pin receipt. Give it its own scope and fresh receipt folder.
proc attach_parent_debug {p3 out} {
    file mkdir $out
    source $p3/scripts/input_ila.tcl
    source $p3/scripts/frequency_ila.tcl
}
switch -- [lindex $argv 0] {
    ooc {
        create_project -in_memory -part xczu48dr-fsvg1517-2-e
        # Library names and synthesis order from the deployed divider's IP-XACT.
        foreach {lib prefix} {
            xbip_utils_v3_0_10 xbip_utils_v3_0 axi_utils_v2_0_6 axi_utils_v2_0
            xbip_pipe_v3_0_6 xbip_pipe_v3_0 xbip_dsp48_wrapper_v3_0_4 xbip_dsp48_wrapper_v3_0
            xbip_dsp48_addsub_v3_0_6 xbip_dsp48_addsub_v3_0 xbip_bram18k_v3_0_6 xbip_bram18k_v3_0
            mult_gen_v12_0_18 mult_gen_v12_0 floating_point_v7_0_20 floating_point_v7_0
            xbip_dsp48_mult_v3_0_6 xbip_dsp48_mult_v3_0 xbip_dsp48_multadd_v3_0_6 xbip_dsp48_multadd_v3_0
            div_gen_v5_1_19 div_gen_v5_1
        } {
            read_vhdl -library $lib $ip/src/div_gen_0/hdl/${prefix}_vh_rfs.vhd
        }
        read_vhdl $ip/src/div_gen_0/synth/div_gen_0.vhd
        read_verilog [list $gen/ipshared/7a09/src/agc.v $gen/ipshared/7a09/src/agc_S00_AXI.v $here/automatic_gain_control_v1_0.v $ip/synth/$top.v]
        read_xdc $project/[file tail $project].runs/${top}_synth_1/dont_touch.xdc
        synth_design -top $top -part xczu48dr-fsvg1517-2-e -mode out_of_context
        if {[llength [get_cells -hier -quiet -filter IS_BLACKBOX]]} {error "Unresolved AGC leaf"}
        write_checkpoint $out/$top.dcp
    }
    route {
        open_checkpoint $parent_build_dir/p3p_linked.dcp
        if {[llength [get_cells -quiet $cell]] != 1} {error "Missing original AGC"}
        set pins [boundary $cell]
        update_design -cell $cell -black_box
        read_checkpoint -cell $cell $out/$top.dcp
        if {$pins ne [boundary $cell] || [llength [get_cells -hier -quiet -filter IS_BLACKBOX]]} {error "AGC boundary mismatch or black box"}
        puts "AGC_BOUNDARY_PASS [dict size $pins]"
        attach_parent_debug $p3 [file join $out ila_[pid]]
        opt_design
        read_checkpoint -incremental $parent_build_dir/p3pdu_routed.dcp
        place_design -directive ExtraTimingOpt
        route_design -directive NoTimingRelaxation
        write_checkpoint $out/p3pdua_routed.dcp
        report_incremental_reuse -file $out/reuse.rpt
        report_utilization -file $out/util.rpt
        report_utilization -cells [get_cells $cell] -file $out/agc_util.rpt
        report_route_status -file $out/route_status.rpt
        report_timing_summary -delay_type min_max -file $out/route_timing.rpt
        set maxpath [get_timing_paths -delay_type max -max_paths 1]
        set minpath [get_timing_paths -delay_type min -max_paths 1]
        report_property -all $maxpath -file $out/worst_setup.rpt
        report_property -all $minpath -file $out/worst_hold.rpt
        foreach p [list $maxpath $minpath] {
            set slack [get_property SLACK $p]
            if {![string is double -strict $slack] || $slack < 0} {error "P3PDUA timing failed; stop"}
        }
        write_debug_probes $out/p3pdua.ltx
        write_bitstream $out/p3pdua.bit
    }
    default { error "expected ooc or route" }
}
exit
