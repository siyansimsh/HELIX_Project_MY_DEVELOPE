# Read the frozen A DCP after the candidate survey has closed. Report true unwaived
# CDC rows and the same expanded GT enumeration used on B; leave the DCP untouched.
open_checkpoint [lindex $argv 7]
set af [open A_EMBEDDED_WAIVERS.txt w]; puts $af [llength [get_waivers -quiet]]; close $af
report_cdc -details -no_waiver -file A_CDC_NO_WAIVER.rpt
set af [stream A_GT_ALL.tsv {tag start end src_clock dst_clock exception datapath slack}]
foreach {s t} [list $rx $tx $tx $rx $rx $pcs $pcs $rx $tx $pcs $pcs $tx] {
    foreach {kind opt} {timed {} ignored {-user_ignored}} {
        foreach mode {min max} {
            foreach path [get_timing_paths -quiet -from [clk1 $s] -to [clk1 $t] -delay_type $mode -nworst 128 -max_paths 2000 {*}$opt] {
                emit $af "$kind:$mode" [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property STARTPOINT_CLOCK $path] [get_property ENDPOINT_CLOCK $path] [get_property EXCEPTION $path] [get_property DATAPATH_DELAY $path] [get_property SLACK $path]
            }
        }
    }
}
close $af
close_design
puts PASS_A_BASELINE_MEASUREMENTS
