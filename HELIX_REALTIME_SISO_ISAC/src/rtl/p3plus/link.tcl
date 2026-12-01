set_param general.maxThreads 4
set parent [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
open_checkpoint $parent
proc one {v what} {
 if {[llength $v] != 1} {error "$what: expected one object, found [llength $v]"}
 return [lindex $v 0]
}
set b design_1_i/tx_blocks/tx_buffer_top_0
set u design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
set r design_1_i/rx_blocks/SSB_TOP_v3_0
proc net_names {pin} {
 set names [list]
 foreach n [get_nets -quiet -of_objects $pin] {lappend names [get_property NAME $n]}
 return $names
}
set originals [dict create]
foreach c [list $b $u $r] {
 foreach pin [get_pins -of_objects [get_cells $c]] {dict set originals [get_property NAME $pin] [net_names $pin]}
}
proc address_driver {tier bit} {
 set arb design_1_i/axi_interconnect_7/tier2_xbar_${tier}/inst/gen_sasd.crossbar_sasd_0/addr_arbiter_inst
 return [one [get_pins [format {%s/gen_no_arbiter.m_amesg_i_reg[%d]/Q} $arb [expr {$bit+1}]]] address_driver]
}
foreach {c tier} [list $u 0 $r 1] {
 for {set i 0} {$i < 4} {incr i} {
  foreach ch {aw ar} {
   set old [get_pins [format {%s/s00_axi_%saddr[%d]} $c $ch $i]]
   set driver [one [get_pins -leaf -of_objects [get_nets -segments -of_objects $old] -filter {DIRECTION == OUT}] original_driver]
   if {$driver ne [address_driver $tier $i]} {error "address mapping differs from P3"}
  }
 }
}
foreach {c top} [list $b design_1_tx_buffer_top_0_0 $u design_1_TxUpsampleIFS_5G_IP_0_0 $r design_1_SSB_TOP_v3_0_0] {
 update_design -cell $c -black_box
 if {$c eq $b} {create_pin -direction IN -from 31 -to 0 $b/copies_rf}
 if {$c eq $u} {create_pin -direction OUT -from 31 -to 0 $u/replay_to_buffer}
 if {$c eq $r} {create_pin -direction IN $r/epoch_resetn}
 if {$c ne $b} {
  foreach ch {aw ar} {create_pin -direction IN -from 7 -to 0 $c/${ch}addr_hi}
 }
 read_checkpoint -cell $c $out/$top.dcp
}
foreach {c tier} [list $u 0 $r 1] {
 for {set i 4} {$i < 12} {incr i} {
  set source [address_driver $tier $i]
  set n [get_nets -quiet -of_objects $source]
  set sinks [list]
  foreach ch {aw ar} {lappend sinks [get_pins [format {%s/%saddr_hi[%d]} $c $ch [expr {$i-4}]]]}
  if {[llength $n]} {
   connect_net -hier -net $n -objects $sinks
  } else {
   set n [create_net p1_addr_${tier}_$i]
   connect_net -hier -net $n -objects [linsert $sinks 0 $source]
  }
  foreach sink $sinks {
   if {[one [get_pins -leaf -of_objects [get_nets -segments -of_objects $sink] -filter {DIRECTION==OUT}] driver] ne $source} {error "address source mismatch $sink"}
  }
 }
}
for {set i 0} {$i < 32} {incr i} {
 set n [create_net p1_replay_$i]
 connect_net -hier -net $n -objects [list [get_pins [format {%s/replay_to_buffer[%d]} $u $i]] [get_pins [format {%s/copies_rf[%d]} $b $i]]]
}
set epoch [one [get_nets -of_objects [get_pins design_1_i/usp_rf_data_converter_0/m2_axis_aresetn]] adc_epoch]
connect_net -hier -net $epoch -objects [get_pins $r/epoch_resetn]
dict for {p n} $originals {
 if {[net_names [get_pins $p]] ne $n} {error "original boundary $p changed"}
}
if {[llength [get_cells -hier -filter {IS_BLACKBOX}]]} {error "unresolved modules: [get_cells -hier -filter {IS_BLACKBOX}]"}
# Preserve the original local synchronizer constraints when replacing the P3 leaves.
foreach c [list $r $u] {
 current_instance $c/U0
 set old [get_cells -hier -filter {NAME =~ *vt_single_sync*/dff* && IS_SEQUENTIAL}]
 if {[llength $old]} {set_false_path -from $old; set_false_path -to $old}
 current_instance -quiet
}
# The handshake data bus stays stable for three destination clock edges.
foreach hs [get_cells -hier -filter {REF_NAME =~ xpm_cdc_handshake* || ORIG_REF_NAME == xpm_cdc_handshake}] {
 if {![string match "$u/*" $hs] && ![string match "$r/*" $hs]} {continue}
 set dst [one [get_clocks -of_objects [get_pins $hs/dest_clk]] destination_clock]
 set bound [expr {3.0 * [get_property PERIOD $dst]}]
 set from [get_cells -hier -filter "NAME =~ $hs/src_hsdata_ff_reg* && IS_SEQUENTIAL"]
 set to [get_cells -hier -filter "NAME =~ $hs/dest_hsdata_ff_reg* && IS_SEQUENTIAL"]
 if {![llength $from] || ![llength $to]} {error "handshake endpoint missing: $hs"}
 set_max_delay -datapath_only -from $from -to $to $bound
 set_bus_skew -from $from -to $to $bound
}
write_checkpoint $out/p3p_linked.dcp
exit
