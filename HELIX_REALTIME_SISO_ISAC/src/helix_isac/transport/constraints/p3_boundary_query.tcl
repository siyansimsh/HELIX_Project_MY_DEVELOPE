# Read-only discovery. All files go to the managed fresh cwd.
proc p3_prop {object name} {
 if {[lsearch -exact [list_property $object] $name] < 0} {return "N/A"}
 return [get_property $name $object]
}
proc p3_tx_inventory {filename} {
 set f [open $filename w];puts $f "kind\tobject\tref_or_direction\tinit_or_net"
 foreach base {design_1_i/tx_blocks/tx_buffer_top_0 design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0} {
  set top [get_cells -quiet $base]
  if {[llength $top]!=1} {error "P3 preserved TX boundary absent: $base"}
  set names [list $base]
  foreach c [get_cells -hier -filter "NAME =~ $base/*"] {lappend names $c}
  foreach c [lsort -unique $names] {puts $f "cell\t$c\t[get_property REF_NAME $c]\t[p3_prop $c INIT]"}
  foreach pin [lsort [get_pins -of_objects $top]] {
   puts $f "pin\t$pin\t[get_property DIRECTION $pin]\t[lsort [get_nets -quiet -of_objects $pin]]"
  }
 }
 close $f
}
p3_tx_inventory TX_BEFORE.tsv
set f [open HIERARCHY.tsv w];puts $f "cell\tref"
set selected {}
foreach c [lsort [get_cells -hier -filter {IS_PRIMITIVE == 0}]] {
 set ref [get_property REF_NAME $c];puts $f "$c\t$ref"
 set depth [llength [split $c /]]
 if {([string match design_1_i/rx_blocks* $c] && $depth<=4) ||
     ([string match design_1_i/udp_stack_0* $c] &&
      ([regexp -nocase {eth_axis_tx|eth_mac_10g|mac_inst|tx_fifo} "$c $ref"] || $depth<=3)) ||
     ($depth<=3 && [regexp -nocase {mts|reset|rst_|rfdc|rf_data|zynq|axi_interconnect} "$c $ref"])} {lappend selected $c}
}
close $f
set f [open BOUNDARY_PINS.tsv w];puts $f "cell\tpin\tdirection\tnets\tclocks"
foreach c $selected {
 foreach pin [lsort [get_pins -of_objects [get_cells $c]]] {
  set clocks "N/A"
  if {[regexp -nocase {clk|clock} [get_property REF_PIN_NAME $pin]]} {set clocks [lsort [get_clocks -quiet -of_objects $pin]]}
  puts $f "$c\t[get_property REF_PIN_NAME $pin]\t[get_property DIRECTION $pin]\t[lsort [get_nets -quiet -of_objects $pin]]\t$clocks"
 }
}
close $f
set f [open ACTUAL_CLOCKS.tsv w];puts $f "clock\tperiod\twaveform\tgenerated\tmaster\tsource_pins"
foreach c [lsort [get_clocks]] {
 puts $f "$c\t[p3_prop $c PERIOD]\t[p3_prop $c WAVEFORM]\t[p3_prop $c IS_GENERATED]\t[p3_prop $c MASTER_CLOCK]\t[p3_prop $c SOURCE_PINS]"
}
close $f
report_clocks -file ACTUAL_CLOCKS.rpt
p3_tx_inventory TX_AFTER.tsv
