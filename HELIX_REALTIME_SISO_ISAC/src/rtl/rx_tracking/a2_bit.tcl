# The caller checks the signed-off routed DCP SHA against the CDC receipt.
set_param general.maxThreads 4
set out [file normalize [lindex $argv 0]]
open_checkpoint $out/a2_routed.dcp
foreach delay {max min} {
    set paths [get_timing_paths -delay_type $delay -max_paths 1]
    if {[llength $paths]!=1} {error "Missing worst $delay path"}
    set slack [get_property SLACK [lindex $paths 0]]
    if {![string is double -strict $slack] || $slack<0} {error "Timing $delay: $slack"}
}
write_debug_probes $out/a2.ltx
write_bitstream $out/a2.bit
exit
