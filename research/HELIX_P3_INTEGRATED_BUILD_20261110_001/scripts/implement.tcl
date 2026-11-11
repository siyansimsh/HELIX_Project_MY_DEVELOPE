# P3 isolated TX leaf synthesis integrated into pinned e81; existing two RX ILAs preserved.
set task [file normalize [file join [file dirname [info script]] ..]]
set out [file join $task build]
if {![file isdirectory $out]} {error "linked build directory missing"}
if {[file exists [file join $out BUILD_FACTS.tsv]]} {error "refuse existing implementation"}
if {![file isfile [file join $task receipts P3_LINK_AUDIT_PASS]]} {error "P3 link gate missing"}
if {![file isfile [file join $task receipts HOST_GUARD_TEST_002.txt]]} {error "Host guard gate missing"}
set input_dcp [file join $out linked_p3_final.dcp]
proc hash {path} {if {![file isfile $path]} {error "missing $path"}; return [lindex [exec /usr/bin/sha256sum -- $path] 0]}
proc eq {actual expected label} {if {$actual ne $expected} {error "$label mismatch: '$actual' != '$expected'"}}
proc one {objects label} {if {[llength $objects] != 1} {error "$label count [llength $objects]: $objects"}; return [lindex $objects 0]}
proc kv {fh key value} {puts $fh "$key\t$value"; flush $fh}
proc bool_true {value label} {if {[string tolower $value] ni {true 1}} {error "$label expected true: $value"}}
proc bool_false {value label} {if {[string tolower $value] ni {false 0}} {error "$label expected false: $value"}}
proc physical_clock {fh stage} {
    foreach {label pattern ref loc} {
        IBUFCTRL {*MTS_Block/util_ds_buf_0/*} IBUFCTRL IOB_X1Y182
        HDIO {*MTS_Block/pl_clk_bufg_0/*} BUFGCE BUFGCE_HDIO_X0Y3
        CMT {*MTS_Block/pl_clk_cmt_bufg_0/*} BUFGCE BUFGCE_X0Y89
        MMCM {*MTS_Block/clk_wiz_0/*} MMCME4_ADV MMCM_X0Y3
    } {
        set c [one [get_cells -quiet -hier -filter "NAME =~ $pattern && REF_NAME == $ref"] "$stage $label"]
        eq [get_property LOC $c] $loc "$stage $label LOC"
        kv $fh [format "%s_%s_CELL" $stage $label] $c
        kv $fh [format "%s_%s_LOC" $stage $label] [get_property LOC $c]
        if {$label in {HDIO CMT}} {eq [get_property DONT_TOUCH $c] 1 "$stage $label DONT_TOUCH"}
    }
    set overrides {}
    foreach n [get_nets -quiet -hier] {
        set value [get_property CLOCK_DEDICATED_ROUTE $n]
        if {$value ni {{} TRUE true 1}} {lappend overrides [list $n $value]}
    }
    eq [llength $overrides] 0 "$stage CDR overrides"
    eq [llength [get_waivers -quiet *]] 0 "$stage waivers"
    kv $fh [format "%s_CDR_OVERRIDES" $stage] 0
    kv $fh [format "%s_WAIVERS" $stage] 0
}


eq [version -short] 2022.2 VIVADO_VERSION
set_param general.maxThreads 8
set facts [open [file join $out BUILD_FACTS.tsv] {WRONLY CREAT EXCL}]
puts $facts "key\tvalue"
kv $facts VIVADO_VERSION [version -short]
kv $facts NEW_FUNCTIONAL_SYNTH_DCP $input_dcp
kv $facts NEW_FUNCTIONAL_SYNTH_DCP_SHA256 [hash $input_dcp]
kv $facts OFDM_CORE_SOURCE_SHA256 3ce217e82ea76557950335e2ce6cd2f1b3470f246508c6eecfe1ae1ccfeb31e0
kv $facts OFDM_IDLE_CONDITION_CHANGED 0
kv $facts P3_TX_PRELOAD_AND_STATUS_INTEGRATED 1
kv $facts OTHER_FUNCTIONAL_RTL_CHANGES 1
kv $facts PSS_CANDIDATE_002_INCLUDED 1
kv $facts FIRMWARE_MODIFIED 0
kv $facts FUNCTIONAL_BD_REGENERATED 0
kv $facts EVENT_ORIGIN_OBSERVER_INCLUDED 0
set phase OPEN_NEW_FUNCTIONAL_DCP
if {[catch {
    open_checkpoint $input_dcp
    eq [get_property PART [current_design]] xczu48dr-fsvg1517-2-e PART
    eq [llength [get_debug_cores -quiet u_ila_ofdm_input]] 0 NO_OLD_INPUT_ILA
    eq [llength [get_debug_cores -quiet u_ila_rx72_s02s03]] 0 NO_OLD_FREQUENCY_ILA
    set phase P3_NET_AND_CLOCK_AUDIT
    set b design_1_i/tx_blocks/tx_buffer_top_0
    set u design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
    set nf [open [file join $task receipts P3_PHYSICAL_BOUNDARY.tsv] {WRONLY CREAT EXCL}]
    foreach port {p3_permit p3_collecting p3_commit p3_release p3_frame_fault {p3_fault_code[0]} {p3_fault_code[1]} {p3_fault_code[2]}} {
        set bn [get_nets -segments -of_objects [get_pins $b/$port]]
        set un [get_nets -segments -of_objects [get_pins $u/$port]]
        set shared 0
        foreach n $bn {if {[lsearch -exact $un $n]>=0} {set shared 1}}
        eq $shared 1 "$port same electrical net"
        set drivers [get_pins -leaf -of_objects $bn -filter {DIRECTION == OUT}]
        one $drivers "$port unique driver"
        puts $nf "$port\t$drivers\t$bn"
    }
    foreach pin [list $b/aclk $u/aclk] {
        set c [one [get_clocks -of_objects [get_pins $pin]] "$pin clock"]
        if {abs(1000.0/[get_property PERIOD $c]-245.76)>0.01} {error "$pin RF clock changed"}
        puts $nf "CLOCK\t$pin\t$c\t[get_property PERIOD $c]"
    }
    set ready_nets [get_nets -segments -of_objects [get_pins $u/m00_axis_tready]]
    set ready_driver [one [get_pins -leaf -of_objects $ready_nets -filter {DIRECTION==OUT}] RFDC_READY_DRIVER]
    puts $nf "RFDC_READY\t$ready_driver\t$ready_nets"
    close $nf
    set phase CONNECT_PARENT_DEBUG
    source [file join $task scripts input_ila.tcl]
    source [file join $task scripts frequency_ila.tcl]
    implement_debug_core
    eq [llength [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}]] 0 DEBUG_IMPLEMENTED_BLACKBOX_COUNT
    eq [llength [get_debug_cores -quiet -filter {NAME =~ u_ila_*}]] 2 TWO_ILA_CORES_ONLY
    set input [one [get_debug_cores u_ila_ofdm_input] INPUT_ILA]
    set frequency [one [get_debug_cores u_ila_rx72_s02s03] FREQUENCY_ILA]
    eq [get_property C_DATA_DEPTH $input] 131072 INPUT_DEPTH
    bool_false [get_property C_EN_STRG_QUAL $input] INPUT_QUALIFICATION
    eq [get_property C_INPUT_PIPE_STAGES $input] 1 INPUT_PIPELINE
    eq [get_property ALL_PROBE_SAME_MU_CNT $input] 2 INPUT_MATCH_UNITS
    eq [get_property C_DATA_DEPTH $frequency] 16384 FREQUENCY_DEPTH
    bool_true [get_property C_EN_STRG_QUAL $frequency] FREQUENCY_QUALIFICATION
    eq [get_property C_INPUT_PIPE_STAGES $frequency] 1 FREQUENCY_PIPELINE
    eq [get_property ALL_PROBE_SAME_MU_CNT $frequency] 2 FREQUENCY_MATCH_UNITS
    eq [llength [get_debug_ports -quiet ${input}/probe*]] 19 INPUT_PHYSICAL_PORTS
    eq [llength [get_debug_ports -quiet ${frequency}/probe*]] 12 FREQUENCY_PHYSICAL_PORTS
    kv $facts INPUT_ILA u_ila_ofdm_input
    kv $facts INPUT_DEPTH 131072
    kv $facts INPUT_BITS 98
    kv $facts INPUT_RUNTIME_TRIGGER_POSITION 12288
    kv $facts INPUT_RUNTIME_TRIGGER {grid_marker=1 AND grid_valid=1 AND resetn=1 AND rx_enable=1}
    kv $facts INPUT_RUNTIME_QUALIFICATION ALWAYS
    kv $facts FREQUENCY_ILA u_ila_rx72_s02s03
    kv $facts FREQUENCY_DEPTH 16384
    kv $facts FREQUENCY_BITS 80
    kv $facts FREQUENCY_RUNTIME_TRIGGER_POSITION 0
    kv $facts TOTAL_ILA_CORES 2
    write_checkpoint [file join $out candidate_synth_debug.dcp]
    write_debug_probes [file join $out candidate_synth_debug.ltx]
    report_debug_core -file [file join $out synth_debug_core.rpt]
    report_utilization -hierarchical -file [file join $out synth_utilization_hierarchical.rpt]
    set phase OPT_DESIGN
    opt_design
    write_checkpoint -force [file join $out candidate_opt.dcp]
    physical_clock $facts POST_OPT

    set phase PLACE_DESIGN
    place_design -directive ExtraTimingOpt
    write_checkpoint -force [file join $out candidate_placed.dcp]
    report_timing_summary -file [file join $out place_timing_summary.rpt]
    report_drc -no_waivers -file [file join $out place_drc.rpt]
    physical_clock $facts POST_PLACE

    set phase ROUTE_DESIGN
    route_design -directive NoTimingRelaxation
    write_checkpoint -force [file join $out candidate_routed.dcp]
    set phase EXPORT_ROUTED_OFDM_FUNCTIONAL_NETLIST
    set ofdm [one [get_cells -quiet -hier -filter {NAME == design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0}] ROUTED_OFDM_CELL]
    write_verilog -mode funcsim -cell $ofdm -rename_top design_1_OFDM_demod_TOP_v3_wr_0_0 [file join $out routed_ofdm_funcsim.v]
    set pss [one [get_cells -quiet -hier -filter {NAME == design_1_i/rx_blocks/SSB_TOP_v3_0}] ROUTED_PSS_CELL]
    write_verilog -mode funcsim -cell $pss -rename_top design_1_SSB_TOP_v3_0_0 [file join $out routed_pss_funcsim.v]
    write_debug_probes -force [file join $out candidate_routed.ltx]
    kv $facts ROUTED_DCP_SHA256 [hash [file join $out candidate_routed.dcp]]
    kv $facts ROUTED_LTX_SHA256 [hash [file join $out candidate_routed.ltx]]
    physical_clock $facts POST_ROUTE

    set phase POST_ROUTE_REPORTS
    report_route_status -file [file join $out route_status.rpt]
    report_timing_summary -file [file join $out route_timing_summary.rpt]
    report_timing -from [get_clocks -of_objects [get_nets design_1_i/MTS_Block_adc_clk]] -max_paths 100 -nworst 10 -file [file join $out route_adc24576_timing.rpt]
    report_drc -no_waivers -file [file join $out route_drc.rpt]
    report_clocks -file [file join $out route_clocks.rpt]
    report_clock_interaction -file [file join $out route_clock_interaction.rpt]
    check_timing -verbose -file [file join $out route_check_timing.rpt]
    check_timing -verbose -override_defaults {no_input_delay} -file [file join $out route_no_input_delay.rpt]
    check_timing -verbose -override_defaults {no_output_delay} -file [file join $out route_no_output_delay.rpt]
    report_cdc -details -no_waiver -file [file join $out route_cdc.rpt]
    report_bus_skew -file [file join $out route_bus_skew.rpt]
    set hs design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0/U0/p3_events/status_cdc
    report_timing -from [get_cells -hier -filter "NAME =~ $hs/src_hsdata_ff_reg* && IS_SEQUENTIAL"] -to [get_cells -hier -filter "NAME =~ $hs/dest_hsdata_ff_reg* && IS_SEQUENTIAL"] -max_paths 100 -file [file join $out route_p3_status_cdc_timing.rpt]
    report_timing -through [get_pins -hier -filter {NAME =~ *p3_events* && DIRECTION == IN}] -max_paths 100 -file [file join $out route_p3_event_timing.rpt]
    report_utilization -file [file join $out route_utilization.rpt]
    report_utilization -hierarchical -file [file join $out route_utilization_hierarchical.rpt]
    report_methodology -file [file join $out route_methodology.rpt]
    report_debug_core -file [file join $out route_debug_core.rpt]

    set setup_path [one [get_timing_paths -quiet -delay_type max -max_paths 1 -nworst 1] WORST_SETUP_PATH]
    set hold_path [one [get_timing_paths -quiet -delay_type min -max_paths 1 -nworst 1] WORST_HOLD_PATH]
    set setup_slack [get_property SLACK $setup_path]
    set hold_slack [get_property SLACK $hold_path]
    set setup_fail [llength [get_timing_paths -quiet -delay_type max -slack_lesser_than 0 -max_paths 10000]]
    set hold_fail [llength [get_timing_paths -quiet -delay_type min -slack_lesser_than 0 -max_paths 10000]]
    kv $facts WORST_SETUP_SLACK $setup_slack
    kv $facts WORST_HOLD_SLACK $hold_slack
    kv $facts NEGATIVE_SETUP_PATHS $setup_fail
    kv $facts NEGATIVE_HOLD_PATHS $hold_fail
    kv $facts RESULT ROUTE_AND_REPORTS_COMPLETE
    close $facts
    if {$setup_fail != 0 || $hold_fail != 0 || $setup_slack < 0 || $hold_slack < 0} {
        set blocked [open [file join $out TIMING_BLOCKED] w]
        puts $blocked "SETUP_SLACK=$setup_slack\nHOLD_SLACK=$hold_slack\nNEGATIVE_SETUP_PATHS=$setup_fail\nNEGATIVE_HOLD_PATHS=$hold_fail"
        close $blocked
        error "timing failed; stopping before BIT/LTX/XSA"
    }
} reason options]} {
    catch {close $facts}
    set blocked [open [file join $out BUILD_BLOCKED] w]
    puts $blocked "PHASE=$phase"
    puts $blocked "ERROR=[string map [list "\n" " " "\r" " "] $reason]"
    puts $blocked "DETAIL=[dict get $options -errorinfo]"
    close $blocked
    puts stderr [dict get $options -errorinfo]
    exit 1
}
set marker [open [file join $out BUILD_EXECUTION_COMPLETE] w]
puts $marker "RESULT=ROUTE_AND_REPORTS_COMPLETE"
puts $marker "DEBUG_CORES=u_ila_ofdm_input,u_ila_rx72_s02s03"
puts $marker "BIT_XSA_BOOT_GENERATED=0"
close $marker
close_design
