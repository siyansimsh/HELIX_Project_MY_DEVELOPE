set task [file normalize [file join [file dirname [info script]] ..]]
set parent [file normalize [file join $task ../HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/build/linked_fixed_ofdm.dcp]]
proc one {x label} {if {[llength $x]!=1} {error "$label count [llength $x]"};return [lindex $x 0]}
proc sha {p} {lindex [exec sha256sum -- $p] 0}
set manifest [open [file join $task receipts LINK_FACTS_002.tsv] {WRONLY CREAT EXCL}]
puts $manifest "PARENT\t$parent\nPARENT_SHA256\t[sha $parent]"
set_param general.maxThreads 4
open_checkpoint $parent
write_xdc -exclude_physical [file join $task reports parent_effective_002.xdc]
set b design_1_i/tx_blocks/tx_buffer_top_0
set u design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
foreach {cell top} [list $b tx_buffer_top $u TxUpsampleIFS_top_wrp] {
 one [get_cells $cell] $cell
 update_design -cell $cell -black_box
 # Extend only the isolated leaf boundary, keeping every original connected pin.
 foreach port {p3_permit p3_collecting p3_commit p3_release p3_frame_fault} {
  set direction IN
  if {($cell eq $b && $port ne "p3_permit") || ($cell eq $u && $port eq "p3_permit")} {set direction OUT}
  create_pin -direction $direction $cell/$port
 }
 set direction IN
 if {$cell eq $b} {set direction OUT}
 create_pin -direction $direction -from 2 -to 0 $cell/p3_fault_code
 read_checkpoint -cell $cell [file join $task build $top.dcp]
 puts $manifest "$top\t[sha [file join $task build $top.dcp]]"
}
write_checkpoint [file join $task build linked_cells_before_connections.dcp]
foreach port {p3_permit p3_collecting p3_commit p3_release p3_frame_fault} {
 set n $port
 create_net $n
 connect_net -net $n -objects [list [get_pins $b/$port] [get_pins $u/$port]]
}
for {set i 0} {$i<3} {incr i} {
 set suffix [format {p3_fault_code[%d]} $i]
 set n p3_fault_code_$i
 create_net $n
 connect_net -net $n -objects [list [get_pins $b/$suffix] [get_pins $u/$suffix]]
}
if {[llength [get_cells -hier -filter {IS_BLACKBOX==1}]]} {error "blackbox remains"}
foreach cell [list $b $u] {
 foreach p [get_pins -of_objects [get_cells $cell] -filter {NAME =~ *p3_*}] {
  set n [one [get_nets -of_objects $p] "connected $p"]
  puts $manifest "CONNECT\t$p\t$n"
 }
 write_verilog -mode funcsim -cell [get_cells $cell] [file join $task reports [file tail $cell]_integrated.v]
}
# Prove untouched functional domains by exact normalized instance netlist hashes downstream.
foreach {name cell} {pss design_1_i/rx_blocks/SSB_TOP_v3_0 ofdm design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0} {
 write_verilog -mode funcsim -cell [get_cells $cell] [file join $task reports ${name}_preserved.v]
}
write_checkpoint [file join $task build linked_p3.dcp]
write_xdc -exclude_physical [file join $task reports linked_effective.xdc]
report_cdc -details -no_waiver -file [file join $task reports linked_cdc.rpt]
puts $manifest "STATUS\tP3_LINKED_NOT_IMPLEMENTED"
close $manifest
close_design
exit 0
