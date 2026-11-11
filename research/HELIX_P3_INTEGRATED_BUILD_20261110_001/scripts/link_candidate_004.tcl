set task [file normalize [file join [file dirname [info script]] ..]]
proc one {x label} {if {[llength $x]!=1} {error "$label count [llength $x]"};return [lindex $x 0]}
proc sha {p} {lindex [exec sha256sum -- $p] 0}
set manifest [open [file join $task receipts LINK_FACTS_004.tsv] {WRONLY CREAT EXCL}]
set input [file join $task build linked_cells_before_connections_003.dcp]
puts $manifest "INPUT_CHECKPOINT\t$input\nINPUT_SHA256\t[sha $input]"
set_param general.maxThreads 4
open_checkpoint $input
set b design_1_i/tx_blocks/tx_buffer_top_0
set u design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
foreach port {p3_permit p3_collecting p3_commit p3_release p3_frame_fault} {
 set n $port
 create_net $n
 connect_net -hier -net $n -objects [list [get_pins $b/$port] [get_pins $u/$port]]
}
for {set i 0} {$i<3} {incr i} {
 set suffix [format {p3_fault_code[%d]} $i]
 set n p3_fault_code_$i
 create_net $n
 connect_net -hier -net $n -objects [list [get_pins $b/$suffix] [get_pins $u/$suffix]]
}
set boundary [open [file join $task receipts E81_BOUNDARY.txt] r]
while {[gets $boundary line]>=0} {
 if {[regexp {^PIN (\S+) (IN|OUT) NET=(.*)$} $line -> pin dir net]} {
  if {[string match "$b/*" $pin] || [string match "$u/*" $pin]} {
   set actual [get_nets -quiet -of_objects [get_pins -quiet $pin]]
   if {"$actual" ne $net} {error "original pin net changed: $pin expected=$net got=$actual"}
  }
 }
}
close $boundary
one [get_cells $b/U0] BUFFER_U0_PRESERVED
one [get_cells $u/U0] UPSAMPLE_U0_PRESERVED
if {[llength [get_cells -hier -filter {IS_BLACKBOX==1}]]} {error "blackbox remains"}
foreach cell [list $b $u] {
 foreach p [get_pins -of_objects [get_cells $cell] -filter {NAME =~ *p3_*}] {
  set n [one [get_nets -of_objects $p] "connected $p"]
  puts $manifest "CONNECT\t$p\t$n"
 }
 write_verilog -mode funcsim -cell [get_cells $cell] [file join $task reports [file tail $cell]_integrated_004.v]
}
# Prove untouched functional domains by exact normalized instance netlist hashes downstream.
foreach {name cell} {pss design_1_i/rx_blocks/SSB_TOP_v3_0 ofdm design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0} {
 write_verilog -mode funcsim -cell [get_cells $cell] [file join $task reports ${name}_preserved_004.v]
}
write_checkpoint [file join $task build linked_p3_004.dcp]
write_xdc -exclude_physical [file join $task reports linked_effective_004.xdc]
report_cdc -details -no_waiver -file [file join $task reports linked_cdc_004.rpt]
puts $manifest "STATUS\tP3_LINKED_NOT_IMPLEMENTED"
close $manifest
close_design
exit 0
