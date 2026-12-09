# Substitute the verified P3PDUA AGC and the A2 SSB in the frozen pre-opt parent.
set_param general.maxThreads 4
set here [file dirname [file normalize [info script]]]
set sub [file normalize $here/../../..]
set board [file normalize [lindex $argv 0]]
set out [pwd]
set parent $sub/results/p3pdu_build_001/p3p_linked.dcp
set agc_top design_1_automatic_gain_contr_0_0
set agc design_1_i/rx_blocks/automatic_gain_contr_0
set ssb design_1_i/rx_blocks/SSB_TOP_v3_0
set ups design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
set agc_file $sub/results/p3pduA_agc_fix_001/$agc_top.dcp
set ssb_file $board/design_1_SSB_TOP_v3_0_0.dcp
proc one {collection label} {
    if {[llength $collection]!=1} {error "$label count=[llength $collection] ($collection)"}
    return [lindex $collection 0]
}
proc boundary {cell} {
    set result [dict create]
    foreach p [get_pins -of_objects [get_cells $cell]] {
        set names {}
        foreach n [get_nets -quiet -of_objects $p -boundary_type upper] {
            lappend names [get_property NAME $n]
        }
        dict set result [get_property NAME $p] [list [get_property DIRECTION $p] \
            [lsort $names]]
    }
    return $result
}
proc driver {net} {
    set p [one [get_pins -leaf -quiet -of_objects [get_nets -segments $net] -filter {DIRECTION == OUT}] driver]
    return [get_property NAME $p]
}
proc attach_debug {p3 out} {
    file mkdir $out
    source $p3/scripts/input_ila.tcl
    source $p3/scripts/frequency_ila.tcl
}
set f [open $out/LINK_INPUTS.tsv {WRONLY CREAT EXCL}]
puts $f "role\tpath\tsha256"
foreach {role file expected} [list \
    parent $parent b79cef0a8db2d145696127d169d1b4f71388d76f230a64286a160c9554797af7 \
    agc $agc_file 1454c5cfc47e2ef188c08f040b9ac826dbafaeeb30f495cdae918b9476697bbf \
    ssb $ssb_file ""] {
    set actual [lindex [exec sha256sum -- $file] 0]
    if {$expected ne "" && $actual ne $expected} {error "P3PDUA $role identity changed: $actual"}
    puts $f "$role\t$file\t$actual"
}
close $f
open_checkpoint $parent
set old_agc [boundary $agc]
set old_ssb [boundary $ssb]
set tx_data [one [get_nets -of_objects [get_pins $ups/m00_axis_tvalid] -boundary_type upper] tx_valid]
set tx_clk [one [get_nets -of_objects [get_pins $ups/aclk] -boundary_type upper] tx_clk]
set rx_enable [one [get_nets -quiet -hier -filter {NAME == design_1_i/rx_blocks/enable_recv/sync_0_dest_out}] rx_enable]
# Vivado invalidates net and pin handles when read_checkpoint replaces a cell.
# Retain plain names and resolve them again in the linked design.
set taps [dict create tx_stream_valid [get_property NAME $tx_data] \
    tx_clock [get_property NAME $tx_clk] rx_capture_enable [get_property NAME $rx_enable]]
set required [dict create tx_stream_valid "$ups/U0/B2/validOut_INST_0/O" \
    tx_clock design_1_i/MTS_Block/clk_wiz_0/inst/clkout1_buf/O \
    rx_capture_enable {design_1_i/rx_blocks/enable_recv/sync_0/inst/xpm_cdc_single_inst/syncstages_ff_reg[3]/Q}]
dict for {port name} $taps {
    set net [one [get_nets -quiet $name] $port]
    if {[driver $net] ne [dict get $required $port]} {error "$port changed source"}
}
update_design -cell $agc -black_box
read_checkpoint -cell $agc $agc_file
update_design -cell $ssb -black_box
dict for {port name} $taps {create_pin -direction IN $ssb/$port}
read_checkpoint -cell $ssb $ssb_file
set f [open $out/TAPS.tsv {WRONLY CREAT EXCL}]
puts $f "port\tnet\tsource"
dict for {port name} $taps {
    set net [one [get_nets -quiet $name] $port]
    if {[driver $net] ne [dict get $required $port]} {error "$port changed source after linking"}
    set p [one [get_pins $ssb/$port] $port]
    connect_net -hierarchical -net $net -objects $p
    set sink_net [one [get_nets -of_objects [get_pins $ssb/$port] -boundary_type upper] "new sink net"]
    set src [driver $sink_net]
    if {$src ne [dict get $required $port]} {error "$port connectivity changed"}
    puts $f "$port\t$name\t$src"
}
close $f
set f [open $out/PARENT_BOUNDARY.tsv {WRONLY CREAT EXCL}]
puts $f "pin\tdirection\tparent_net_before\tparent_net_after"
foreach {cell old extra} [list $agc $old_agc 0 $ssb $old_ssb [dict size $taps]] {
    set now [boundary $cell]
    if {[dict size $now] != [dict size $old]+$extra} {error "Unexpected pin count on $cell"}
    dict for {p before} $old {
        if {![dict exists $now $p] || [dict get $now $p] ne $before} {error "Parent boundary changed: $p"}
        lassign $before direction net
        puts $f "$p\t$direction\t$net\t[lindex [dict get $now $p] 1]"
    }
}
close $f
if {[llength [get_cells -hier -quiet -filter IS_BLACKBOX]]} {error "Unresolved board leaf"}
attach_debug [file dirname $sub]/research/HELIX_P3_INTEGRATED_BUILD_20261110_001 $out/debug
write_checkpoint $out/a2_linked.dcp
exit
