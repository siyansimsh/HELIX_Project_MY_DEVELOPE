# Full RTL rebuild, implementation part (no bitstream). cwd = <root>/impl/work.
# Netlist: Codex board_opt link/opt with only the HPM1 IP sub-DCP regenerated from src,
# then Codex's own BRAM write-enable copy (match_read.tcl) -> BRAM_MATCHED.dcp.
# Placement/routing: incremental TimingClosure against routed 20656f34 (read only), as Codex
# placed_001/routed_001 did against their reference. The rest is closure_tail.tcl (from eco.tcl).
lassign $argv matched ref qualified_xdc closure_xdc
if {![string match ps_board_113_integrated_rtl_rebuild_* [file tail [file dirname [file dirname [pwd]]]]]} {error "Unexpected workspace [pwd]"}
source shared_scope.tcl
source sid1_setup.tcl
source receipt_adc_route.tcl
# shared_scope.tcl sets general.maxThreads 2; override after sourcing it.
set_param general.maxThreads 4
puts "THREADS after_source [get_param general.maxThreads]"

set stages [open STAGES.tsv w]
proc stamp {name} {global stages; puts $stages "$name\t[clock seconds]\t[get_param general.maxThreads]"; flush $stages; puts "STAGE $name"}
proc census {tag} {
    report_timing_summary -no_detailed_paths -file ${tag}_SUMMARY.rpt
    set f [stream ${tag}_FAIL.tsv {mode source destination launch capture slack requirement levels data}]
    foreach mode {max min} {
        set hits [get_timing_paths -quiet -slack_lesser_than 0 -max_paths 5000 -nworst 1 -delay_type $mode -no_report_unconstrained]
        if {[llength $hits]>=5000} {emit $f $mode SATURATED_AT_5000 {} {} {} {} {} {} {}}
        foreach p $hits {emit $f $mode {*}[sid1_setup::fields $p]}
    }
    close $f
}

open_checkpoint $matched
stamp opened
set blackboxes [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}]
if {[llength $blackboxes]} {error "Black boxes in rebuilt netlist: $blackboxes"}
# 20656f34 = BRAM_MATCHED + qualified.xdc; the closure draft (A-E, E2) adds on top.
read_xdc $qualified_xdc
read_xdc $closure_xdc
# Unplaced estimates exceed the 1000-path census cap; keep only the summary here.
report_timing_summary -no_detailed_paths -file opt_constrained_SUMMARY.rpt
stamp constrained

read_checkpoint -incremental -force_incr -directive TimingClosure $ref
report_incremental_reuse -file REUSE_READ.rpt
stamp incremental_read
set_param general.maxThreads 6
place_design -directive ExtraTimingOpt
set_param general.maxThreads 4
report_incremental_reuse -file REUSE_PLACED.rpt
report_timing_summary -no_detailed_paths -file placed_SUMMARY.rpt
write_checkpoint placed.dcp
stamp placed
# Codex's preserve{} expects an unfixed net (their reference 012 had no fixed route). 20656f34
# already carries the measured fixed ADC valid route, which the incremental read brings along.
set adc_net [receipt_adc_route::checked_net placed]
if {[get_property IS_ROUTE_FIXED $adc_net]} {
    set want [string trim [receipt_adc_route::file_text ADC_VALID_EXPECTED_ROUTE.txt]]
    set have [string trim [get_property FIXED_ROUTE $adc_net]]
    set f [open ADC_VALID_FIXED_ROUTE_INHERITED.txt w]; puts $f $have; close $f
    if {$have ne $want} {error "Inherited ADC valid FIXED_ROUTE differs from the measured route"}
    puts "ADC_VALID_FIXED_ROUTE_INHERITED_IDENTICAL"
} else {
    receipt_adc_route::preserve
}
route_design -directive NoTimingRelaxation
report_incremental_reuse -file REUSE_ROUTED.rpt
report_route_status -file ROUTED_ROUTE.rpt
receipt_adc_route::verify
census routed
write_checkpoint routed.dcp
stamp routed_bridge
