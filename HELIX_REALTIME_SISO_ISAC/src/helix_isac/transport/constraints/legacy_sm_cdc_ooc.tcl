# This exact new OOC topology only; never a clock-group or CDC waiver.
# Gray budgets follow installed Vivado 2022.2 XPM policy. Other stages stay timed.
if {![info exists sm_verified_top] || $sm_verified_top ne "stream_manager_cdc_candidate"} {error "verified DCP metadata top required"}
set cdc_report [open [file join $root CDC_BEFORE.rpt] r];set cdc_text [read $cdc_report];close $cdc_report
if {[regexp -line {^CDC-[0-9]+[ \t]+Critical[ \t]+[1-9]} $cdc_text]} {error "fix unsafe CDC circuitry before applying constraints"}
proc sm_one {name} {
 set c [get_cells -quiet -hier -filter "NAME == \"$name\""]
 if {[llength $c]!=1} {error "expected one exact cell: $name"}
 return $c
}
proc sm_clock {cell} {
 set c [get_clocks -quiet -of_objects [get_pins $cell/C]]
 if {[llength $c]!=1} {error "one clock required: $cell"}
 if {$c ni {udp_aclk_model rf_aclk_model}} {error "only the two declared model clocks are allowed"}
 return $c
}
proc sm_direct {source dest} {
 set q [get_nets -quiet -segments -of_objects [get_pins $source/Q]]
 set d [get_nets -quiet -segments -of_objects [get_pins $dest/D]]
 set common 0;foreach n $q {if {[lsearch -exact $d $n]>=0} {set common 1}}
 if {!$common} {error "not a direct Q-to-D arc: $source -> $dest"}
}
proc sm_reg {name receiving} {
 set c [sm_one $name]
 if {[get_property REF_NAME $c] ne "FDRE" || [get_property INIT $c] ne "1'b0"} {error "INIT0 FDRE required: $name"}
 if {$receiving && [string tolower [get_property ASYNC_REG $c]] ni {1 true}} {error "receiving register is not ASYNC_REG: $name"}
 return $c
}
set sm_log [open [file join $root SCOPED_CONSTRAINTS.tsv] w]
sm_write_row $sm_log {kind group width max_delay_ns skew_ns}
set sm_bus_paths [open [file join $root BOUNDED_GRAY_PATHS.tsv] w]
sm_write_row $sm_bus_paths {group source dest source_clock dest_clock requirement_ns slack_ns}
set sm_stage_paths [open [file join $root RECEIVING_STAGE_PATHS.tsv] w]
sm_write_row $sm_stage_paths {group source dest clock requirement_ns slack_ns}
set sm_single_samples [open [file join $root SINGLE_QUERY_SAMPLES.tsv] w]
sm_write_row $sm_single_samples {group start_pin end_pin slack_ns requirement_ns}
set sm_gray_endpoints {}
proc sm_chain {group names} {
 global sm_stage_paths
 foreach a [lrange $names 0 end-1] b [lrange $names 1 end] {
  set source [sm_reg $a 1];set dest [sm_reg $b 1];sm_direct $source $dest
  set clock [sm_clock $source]
  if {$clock ne [sm_clock $dest]} {error "receiving stages must share a clock"}
  set paths [get_timing_paths -from $source -to $dest -max_paths 1]
  if {[llength $paths]!=1 || [get_property REQUIREMENT $paths]<=0} {error "receiving stage-to-stage path was cut"}
  set path [lindex $paths 0]
  sm_write_row $sm_stage_paths [list $group $source $dest $clock [get_property REQUIREMENT $path] [get_property SLACK $path]]
 }
}
proc sm_gray {base width depth} {
 global sm_log sm_bus_paths sm_gray_endpoints
 set cells [get_cells -quiet -hier -filter "NAME =~ \"$base/dest_graysync_ff_reg*\""]
 if {[llength $cells]!=$width*$depth} {error "complete Gray receiving chain width/depth differs"}
 set sources {};set destinations {}
 for {set i 0} {$i<$width} {incr i} {
  set src [sm_reg [format {%s/src_gray_ff_reg[%d]} $base $i] 0]
  set dst [sm_reg [format {%s/dest_graysync_ff_reg[0][%d]} $base $i] 1]
  sm_direct $src $dst;lappend sources $src;lappend destinations $dst
  set stages {};for {set n 0} {$n<$depth} {incr n} {lappend stages [format {%s/dest_graysync_ff_reg[%d][%d]} $base $n $i]}
  sm_chain $base $stages
 }
 set from [sm_clock [lindex $sources 0]];set to [sm_clock [lindex $destinations 0]]
 if {$from eq $to} {error "Gray source/destination must have different model clocks"}
 set budget [get_property PERIOD [get_clocks $from]]
 set skew [expr {min($budget,[get_property PERIOD [get_clocks $to]])}]
 set_max_delay $budget -datapath_only -from $sources -to $destinations
 set_bus_skew $skew -from $sources -to $destinations
 set paths [get_timing_paths -from $sources -to $destinations -max_paths [expr {$width+1}] -nworst 1]
 if {[llength $paths]!=$width} {error "each Gray bit must retain a timed path: $base"}
 set actual_sources {};set actual_destinations {}
 foreach path $paths {
  set src [sm_cell [get_property STARTPOINT_PIN $path]];set dst [sm_cell [get_property ENDPOINT_PIN $path]]
  set req [get_property REQUIREMENT $path]
  if {abs($req-$budget)>0.002} {error "Gray max-delay overridden or absent: $base"}
  sm_direct $src $dst;lappend actual_sources $src;lappend actual_destinations $dst
  lappend sm_gray_endpoints $dst/D
  sm_write_row $sm_bus_paths [list $base $src $dst $from $to $req [get_property SLACK $path]]
 }
 if {[lsort -unique $actual_sources] ne [lsort $sources] || [lsort -unique $actual_destinations] ne [lsort $destinations]} {error "incomplete Gray source/destination coverage"}
 sm_write_row $sm_log [list gray $base $width $budget $skew]
}
proc sm_single {label source dest stages} {
 global sm_log sm_single_samples
 set a [sm_reg $source 0];set b [sm_reg $dest 1];sm_direct $a $b
 if {[sm_clock $a] eq [sm_clock $b]} {error "single-bit crossing must change model clock"}
 sm_chain $label $stages
 set_false_path -from $a -to $b
 update_timing
 foreach p [get_timing_paths -quiet -from $a -to $b -max_paths 1] {
  sm_write_row $sm_single_samples [list $label [get_property STARTPOINT_PIN $p] [get_property ENDPOINT_PIN $p] [get_property SLACK $p] [get_property REQUIREMENT $p]]
 }
 sm_write_row $sm_log [list single_bit $label 1 NA NA]
}
foreach fifo {fifo_CCD_RX fifo_CCD_TX} {
 set base ${fifo}/inst/gen_fifo.xpm_fifo_axis_inst/xpm_fifo_base_inst
 foreach pair {{rd_pntr_cdc_dc_inst 5 3} {rd_pntr_cdc_inst 4 3} {wr_pntr_cdc_dc_inst 5 5} {wr_pntr_cdc_inst 4 3}} {
  lassign $pair instance width depth;sm_gray $base/gen_cdc_pntr.$instance $width $depth
 }
 foreach pair {{fifo_rd_rst_ic_reg rrst_wr_inst} {fifo_wr_rst_ic_reg wrst_rd_inst}} {
  lassign $pair launch receiver
  set prefix $base/xpm_fifo_rst_inst/gen_rst_ic.$receiver
  set first [format {%s/syncstages_ff_reg[0]} $prefix]
  set stages {};for {set i 0} {$i<3} {incr i} {lappend stages [format {%s/syncstages_ff_reg[%d]} $prefix $i]}
  sm_single ${fifo}_$receiver $base/xpm_fifo_rst_inst/gen_rst_ic.$launch $first $stages
 }
}
sm_single RX_INIT rx_init_launch_reg {rx_init_pipe_reg[0]} {{rx_init_pipe_reg[0]} {rx_init_pipe_reg[1]}}
close $sm_log;close $sm_bus_paths;close $sm_stage_paths;close $sm_single_samples
set f [open [file join $root FINAL_FINITE_CROSSINGS.tsv] w]
sm_write_row $f {source_clock dest_clock start_pin end_pin slack_ns requirement_ns}
set final_endpoints {}
foreach pair {{udp_aclk_model rf_aclk_model} {rf_aclk_model udp_aclk_model}} {
 lassign $pair from to
 foreach p [get_timing_paths -from [get_clocks $from] -to [get_clocks $to] -max_paths 10000 -nworst 1 -slack_lesser_than 1000000] {
  set end [get_property ENDPOINT_PIN $p];lappend final_endpoints $end
  sm_write_row $f [list $from $to [get_property STARTPOINT_PIN $p] $end [get_property SLACK $p] [get_property REQUIREMENT $p]]
 }
}
close $f
if {[lsort $final_endpoints] ne [lsort $sm_gray_endpoints]} {error "final finite crossings must be exactly the 36 bounded Gray bits"}
helix_phase after_scoped_constraints
report_exceptions -file [file join $root APPLIED_EXCEPTIONS.rpt]
report_exceptions -ignored -file [file join $root IGNORED_EXCEPTIONS.rpt]
report_bus_skew -file [file join $root BUS_SKEW.rpt]
report_cdc -all_checks_per_endpoint -details -file [file join $root CDC_REVIEWED.rpt]
report_timing_summary -file [file join $root TIMING_REVIEWED.rpt]
write_xdc -force [file join $root APPLIED_CONSTRAINTS.xdc]
sm_inventory [file join $root CELL_INVENTORY_REVIEWED.tsv]
write_checkpoint [file join $root candidate_reviewed.dcp]
helix_phase constrained_review_complete
close_design
exit 0
