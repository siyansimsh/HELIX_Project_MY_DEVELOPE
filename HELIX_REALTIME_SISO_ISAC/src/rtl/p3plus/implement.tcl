set_param general.maxThreads 4
set p3 [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
open_checkpoint $out/p3p_linked.dcp
source $p3/scripts/input_ila.tcl
source $p3/scripts/frequency_ila.tcl
opt_design
place_design -directive ExtraTimingOpt
write_checkpoint $out/p3p_placed.dcp
route_design -directive NoTimingRelaxation
write_checkpoint $out/p3p_routed.dcp
report_route_status -file $out/route_status.rpt
report_timing_summary -delay_type min_max -report_unconstrained -file $out/route_timing.rpt
set setup [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
set hold [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
puts "P3P_WNS=$setup P3P_WHS=$hold"
if {![string is double -strict $setup] || ![string is double -strict $hold] || $setup<0 || $hold<0} {error "P3P timing threshold not met"}
write_debug_probes $out/p3p.ltx
write_bitstream $out/p3p.bit
exit
