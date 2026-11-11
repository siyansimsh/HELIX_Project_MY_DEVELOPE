# Passive post-synthesis replacement. No functional BD regeneration.
# Input PIPE_STAGES remains one, matching the retained S02/S03 observer.
proc unique {objects label} {
    if {[llength $objects] != 1} {error "$label count=[llength $objects]: $objects"}
    return [lindex $objects 0]
}
proc exact_net {name} {
    return [unique [get_nets -quiet -hier -filter "NAME == $name"] $name]
}
proc pin_net {name} {
    set p [unique [get_pins -quiet -hier -filter "NAME == $name"] $name]
    return [unique [get_nets -quiet -of_objects $p] "$name net"]
}
proc vec_nets {base width} {
    set result {}
    for {set b 0} {$b < $width} {incr b} {lappend result [exact_net [format {%s[%d]} $base $b]]}
    return $result
}
proc reg_nets {base width} {
    set result {}
    for {set b 0} {$b < $width} {incr b} {lappend result [pin_net [format {%s[%d]/Q} $base $b]]}
    return $result
}
set base design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1
# Resolve all inputs BEFORE removing the old core. Hierarchical register Q pins
# resolve synthesis aliases; do not guess counter bit net spellings.
set mapping [list \
    [list input_i 32 [vec_nets $base/s00_axis_tdata 32]] \
    [list input_q 32 [vec_nets $base/s01_axis_tdata 32]] \
    [list valid_in 1 [list [exact_net $base/s00_axis_tvalid]]] \
    [list cp_fifo_rd 1 [list [pin_net $base/b0_FIFO_rd_reg/Q]]] \
    [list rstn 1 [list [exact_net design_1_i/S02_AXIS_ARESETN_1]]] \
    [list rx_enable 1 [list [exact_net design_1_i/rx_blocks/enable_recv/sync_0_dest_out]]] \
    [list processing 1 [list [pin_net $base/b0_state_reg/Q]]] \
    [list count_sym 12 [reg_nets $base/b0_countSym_reg 12]] \
    [list count_ofdm 7 [reg_nets $base/b0_countOFDMsyms_reg 7]] \
    [list fifo_error 1 [list [pin_net $base/b0_force_rst_reg/Q]]] \
    [list fifo_empty 1 [list [pin_net $base/b1_re/empty]]] \
    [list cp_fifo_wr 1 [list [pin_net $base/b0_FIFO_wr_reg/Q]]] \
    [list fifo_reset 1 [list [pin_net $base/b1_re/srst]]] \
    [list grid_marker 1 [list [exact_net design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_triggerOut]]] \
    [list grid_valid 1 [list [exact_net design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TVALID]]] \
    [list grid_last 1 [list [exact_net design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0_m00_axis_TLAST]]] \
    [list fft_valid 1 [list [exact_net $base/b2_validOut]]] \
    [list grid_counting 1 [list [pin_net $base/b3_state_reg/Q]]] \
    [list cp_direct_valid 1 [list [pin_net $base/b0_valid_reg/Q]]]]
set width 0
foreach spec $mapping {incr width [lindex $spec 1]}
if {$width != 98} {error "input observer width $width != 98"}
create_debug_core u_ila_ofdm_input ila
set core [get_debug_cores u_ila_ofdm_input]
foreach {key value} {
    C_ADV_TRIGGER false C_DATA_DEPTH 131072 C_EN_STRG_QUAL false
    C_INPUT_PIPE_STAGES 1 C_TRIGIN_EN false C_TRIGOUT_EN false
    ALL_PROBE_SAME_MU true ALL_PROBE_SAME_MU_CNT 2
} {set_property $key $value $core}
connect_debug_port ${core}/clk [exact_net design_1_i/MTS_Block_adc_clk]
set f [open [file join $out INPUT_PROBES.tsv] {WRONLY CREAT EXCL}]
puts $f "index\tname\twidth\tnets_lsb_first"
set index 0
foreach spec $mapping {
    lassign $spec name width nets
    if {$index > 0} {create_debug_port $core probe}
    set port [unique [get_debug_ports ${core}/probe$index] probe$index]
    set_property PORT_WIDTH $width $port
    connect_debug_port $port $nets
    puts $f "$index\t$name\t$width\t[join $nets ,]"
    incr index
}
close $f
puts "INPUT_ILA_CREATED_FROM_PARENT_MAPPING depth=131072 width=98"
