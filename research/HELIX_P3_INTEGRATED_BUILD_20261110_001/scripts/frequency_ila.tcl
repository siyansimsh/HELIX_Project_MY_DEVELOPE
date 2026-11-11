# Add one passive, storage-qualified ILA immediately before the RX dynamic
# switch.  Run this only after opening the sealed diagnostic synthesis DCP
# which already contains u_ila_ofdm_input.
#
# Functional nets are observed, never driven.  No register slice, FIFO, route,
# reset, enable, or handshake logic is inserted into the datapath.

proc helix_one {objects label} {
    if {[llength $objects] != 1} {
        error "HELIX_UPSTREAM_OBSERVER: $label count=[llength $objects]: $objects"
    }
    return [lindex $objects 0]
}

proc helix_scalar {candidates label} {
    foreach name $candidates {
        set matches [get_nets -quiet -hier -filter "NAME == $name"]
        if {[llength $matches] == 1} {return [lindex $matches 0]}
        if {[llength $matches] > 1} {
            error "HELIX_UPSTREAM_OBSERVER: $label ambiguous exact net $name: $matches"
        }
    }
    error "HELIX_UPSTREAM_OBSERVER: $label not found in exact candidates: $candidates"
}

proc helix_vector {bases width label} {
    set result {}
    for {set bit 0} {$bit < $width} {incr bit} {
        set names {}
        foreach base $bases {lappend names [format {%s[%d]} $base $bit]}
        lappend result [helix_scalar $names "$label\[$bit\]"]
    }
    return $result
}

proc helix_probe {core index width nets} {
    if {$index > 0} {create_debug_port $core probe}
    set port [helix_one [get_debug_ports -quiet ${core}/probe${index}] "probe$index"]
    if {[llength $nets] != $width} {
        error "HELIX_UPSTREAM_OBSERVER: probe$index width=[llength $nets] expected=$width"
    }
    set_property PORT_WIDTH $width $port
    connect_debug_port $port $nets
}

# The new comparison is meaningful only when the already qualified downstream
# observer remains present and unchanged.
set downstream [helix_one [get_debug_cores -quiet u_ila_ofdm_input] downstream_ila]
set downstream_qual [string tolower [get_property C_EN_STRG_QUAL $downstream]]
if {[get_property C_DATA_DEPTH $downstream] != 131072 ||
    $downstream_qual ni {false 0}} {
    error "HELIX_UPSTREAM_OBSERVER: downstream ILA contract changed"
}

set core u_ila_rx72_s02s03
if {[llength [get_debug_cores -quiet $core]] != 0} {
    error "HELIX_UPSTREAM_OBSERVER: debug core already exists: $core"
}
create_debug_core $core ila
set_property C_ADV_TRIGGER false [get_debug_cores $core]
set_property C_DATA_DEPTH 16384 [get_debug_cores $core]
set_property C_EN_STRG_QUAL true [get_debug_cores $core]
set_property C_INPUT_PIPE_STAGES 1 [get_debug_cores $core]
set_property C_TRIGIN_EN false [get_debug_cores $core]
set_property C_TRIGOUT_EN false [get_debug_cores $core]
set_property ALL_PROBE_SAME_MU true [get_debug_cores $core]
set_property ALL_PROBE_SAME_MU_CNT 2 [get_debug_cores $core]
connect_debug_port ${core}/clk [helix_scalar \
    {design_1_i/MTS_Block_adc_clk} adc_observer_clock]

# The first name in each list is the generated BD wrapper net.  The coupler
# name is an exact same-net fallback which may survive synthesis instead.
set s02_data_bases {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TDATA
    design_1_i/rx_blocks/axis_interconnect_0_to_s02_couplers_TDATA
}
set s03_data_bases {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m01_axis_TDATA
    design_1_i/rx_blocks/axis_interconnect_0_to_s03_couplers_TDATA
}
set s02_keep_bases {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TKEEP
    design_1_i/rx_blocks/axis_interconnect_0_to_s02_couplers_TKEEP
}
set s03_keep_bases {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m01_axis_TKEEP
    design_1_i/rx_blocks/axis_interconnect_0_to_s03_couplers_TKEEP
}

helix_probe $core 0 32 [helix_vector $s02_data_bases 32 s02_tdata]
helix_probe $core 1 32 [helix_vector $s03_data_bases 32 s03_tdata]
helix_probe $core 2 4  [helix_vector $s02_keep_bases 4 s02_tkeep]
helix_probe $core 3 4  [helix_vector $s03_keep_bases 4 s03_tkeep]
helix_probe $core 4 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TVALID
    design_1_i/rx_blocks/axis_interconnect_0_to_s02_couplers_TVALID
} s02_tvalid]]
helix_probe $core 5 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m01_axis_TVALID
    design_1_i/rx_blocks/axis_interconnect_0_to_s03_couplers_TVALID
} s03_tvalid]]
helix_probe $core 6 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TREADY
    design_1_i/rx_blocks/axis_interconnect_0_to_s02_couplers_TREADY
} s02_tready]]
helix_probe $core 7 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m01_axis_TREADY
    design_1_i/rx_blocks/axis_interconnect_0_to_s03_couplers_TREADY
} s03_tready]]
helix_probe $core 8 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TLAST
    design_1_i/rx_blocks/axis_interconnect_0_to_s02_couplers_TLAST
} s02_tlast]]
helix_probe $core 9 1 [list [helix_scalar {
    design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m01_axis_TLAST
    design_1_i/rx_blocks/axis_interconnect_0_to_s03_couplers_TLAST
} s03_tlast]]
helix_probe $core 10 1 [list [helix_scalar {
    design_1_i/S02_AXIS_ARESETN_1
} rx_axis_aresetn]]
helix_probe $core 11 1 [list [helix_scalar {
    design_1_i/rx_blocks/enable_recv/sync_0_dest_out
} rx_enable_sync]]

set width 0
foreach port [get_debug_ports -quiet ${core}/probe*] {
    incr width [get_property PORT_WIDTH $port]
}
if {$width != 80} {error "HELIX_UPSTREAM_OBSERVER: probe width=$width expected=80"}

# Hardware Manager contract for the later build/live round:
# - trigger on the RX-enabled S02 data marker while both source lanes are
#   valid.  Do not require S02/S03 TREADY to be equal or asserted; the trace
#   preserves both ready signals and the parser validates each lane's accepted
#   order independently.
# - CONTROL.CAPTURE_MODE BASIC;
# - CONTROL.CAPTURE_CONDITION OR with CAPTURE_COMPARE_VALUE=1 on S02/S03
#   TVALID only.  This retains every valid/stalled source cycle while omitting
#   idle gaps.  Accepted data remains TVALID && TREADY in the parser.
puts "HELIX_RX72_S02S03_OBSERVER_INSERTED depth=16384 width=80 storage_qualification=1 match_units=2"
