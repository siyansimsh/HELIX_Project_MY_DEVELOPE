set task [file normalize [file join [file dirname [info script]] ..]]
set_param general.maxThreads 4
open_checkpoint [file join $task build linked_p3_004.dcp]
# Restore the two pre-existing scoped e81 synchronizer exceptions dropped by
# update_design -black_box. Exact same scope/filter/directions as the parent.
current_instance design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0/U0
set old_sync [get_cells -hierarchical -filter {NAME =~ *vt_single_sync*/dff* && IS_SEQUENTIAL}]
if {[llength $old_sync]==0} {error "original synchronizers absent"}
set_false_path -to $old_sync
set_false_path -from $old_sync
current_instance -quiet
# Resolve the vendor XPM_HANDSHAKE bound with real top-level clocks. Its OOC
# fallback was 1001 ns because the AXI clock is undefined during OOC synthesis.
# This TIGHTENS that fallback, and does not alter any functional clock.
set hs design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0/U0/p3_events/status_cdc
set src [get_clocks -of_objects [get_pins $hs/src_clk]]
set dst [get_clocks -of_objects [get_pins $hs/dest_clk]]
if {[llength $src]!=1 || [llength $dst]!=1} {error "P3 CDC clocks unresolved"}
set period [get_property PERIOD $dst]
set stages [get_cells -hier -filter "NAME =~ $hs/xpm_cdc_single_src2dest_inst/syncstages_ff_reg* && IS_SEQUENTIAL"]
if {[llength $stages]!=3} {error "P3 CDC depth changed"}
set bound [expr {$period*[llength $stages]}]
if {$bound>30.001 || $bound<=0} {error "unexpected destination clock"}
set from [get_cells -hier -filter "NAME =~ $hs/src_hsdata_ff_reg* && IS_SEQUENTIAL"]
set to [get_cells -hier -filter "NAME =~ $hs/dest_hsdata_ff_reg* && IS_SEQUENTIAL"]
if {[llength $from]!=25 || [llength $to]!=32} {error "P3 CDC synthesized register count changed: src=[llength $from] dst=[llength $to]"}
set_max_delay -datapath_only -from $from -to $to $bound
set_bus_skew -from $from -to $to $bound
set f [open [file join $task receipts CDC_REAL_CLOCK_BOUND.tsv] {WRONLY CREAT EXCL}]
puts $f "source_clock\t$src\ndestination_clock\t$dst\ndestination_period_ns\t$period\nsynchronizer_stages\t[llength $stages]\nmax_delay_and_bus_skew_ns\t$bound\nrestored_original_sync_flops\t[llength $old_sync]\nsource_registers\t[llength $from]\ndestination_registers\t[llength $to]"
close $f
write_checkpoint [file join $task build linked_p3_final.dcp]
write_xdc -exclude_physical [file join $task reports linked_effective_final.xdc]
report_clocks -file [file join $task reports linked_clocks_final.rpt]
report_cdc -details -no_waiver -file [file join $task reports linked_cdc_final.rpt]
check_timing -verbose -file [file join $task reports linked_check_timing_final.rpt]
close_design
exit 0
