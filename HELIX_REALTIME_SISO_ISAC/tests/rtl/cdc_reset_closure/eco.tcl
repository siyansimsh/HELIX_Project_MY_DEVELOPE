# CDC/reset closure on a read-only copy of routed 20656f34 (ECO, no bitstream).
# cwd = results/ps_board_113_integrated_cdc_reset_closure_001/work; every write is relative.
lassign $argv ref bridge_dcp closure_xdc bridge_xpm_xdc
if {![string match ps_board_113_integrated_cdc_reset_closure_* [file tail [file dirname [pwd]]]]} {error "Unexpected workspace [pwd]"}
set_param general.maxThreads 4
source shared_scope.tcl
source sid1_setup.tcl
source receipt_adc_route.tcl

set stages [open STAGES.tsv w]
proc stamp {name} {global stages; puts $stages "$name\t[clock seconds]"; flush $stages; puts "STAGE $name"}
proc census {tag} {
    report_timing_summary -no_detailed_paths -file ${tag}_SUMMARY.rpt
    set f [stream ${tag}_FAIL.tsv {mode source destination launch capture slack requirement levels data}]
    foreach mode {max min} {
        set hits [get_timing_paths -quiet -slack_lesser_than 0 -max_paths 1000 -nworst 1 -delay_type $mode -no_report_unconstrained]
        if {[llength $hits]>=1000} {error "Failure census saturated at $tag"}
        foreach p $hits {emit $f $mode {*}[sid1_setup::fields $p]}
    }
    close $f
}
proc bridge_pins {b file} {
    set f [stream $file {pin direction net}]
    foreach p [lsort [get_pins -of_objects $b]] {emit $f [get_property REF_PIN_NAME $p] [get_property DIRECTION $p] [get_nets -quiet -of_objects $p]}
    close $f
}

open_checkpoint $ref
stamp opened
receipt_adc_route::verify
census reference

# ---- Item 2: replace only the HPM1 IP sub-design (bridge boundary was optimised away in IP synthesis) ----
set bname design_1_i/helix_hpm1_control_0
set b [get_cells $bname]
if {[llength $b]!=1 || [get_property IS_PRIMITIVE $b]} {error "HPM1 IP is not one hierarchical cell"}
bridge_pins $b BRIDGE_PINS_BEFORE.tsv
set f [open BRIDGE_PRIMITIVES_BEFORE.txt w]; puts $f [join [lsort [get_cells -hier -filter "NAME =~ $bname/* && IS_PRIMITIVE"]] "\n"]; close $f
update_design -cells $b -black_box
# 20656f34's placer added three BUFG feed-through ports on the IP boundary; synth_bridge.tcl
# recreates them on the new IP (target_release[3]_bufg_place = target_resetn), so the external
# netlist, BUFGs and routes are left untouched. Record them here.
set rm [stream BUFG_PLACE_PORTS.tsv {pin direction net}]
foreach p [get_pins -quiet -of_objects $b -filter {REF_PIN_NAME =~ *_bufg_place*}] {emit $rm [get_property NAME $p] [get_property DIRECTION $p] [get_nets -quiet -of_objects $p]}
close $rm
read_checkpoint -cell $b $bridge_dcp
set b [get_cells $bname]
bridge_pins $b BRIDGE_PINS_AFTER.tsv
set f [open BRIDGE_PRIMITIVES_AFTER.txt w]; puts $f [join [lsort [get_cells -hier -filter "NAME =~ $bname/* && IS_PRIMITIVE"]] "\n"]; close $f
set floating {}
foreach p [get_pins -of_objects $b -filter {DIRECTION == IN}] {
    if {![llength [get_nets -quiet -of_objects $p]]} {lappend floating $p}
}
# 20656f34's opt_design pushed constants / dead drivers across the IP boundary and removed these
# 15 input nets. Their values are 0 (ext_ps_causes[11] folded out of combined_ps_causes[11];
# resp[0] is 0 for OKAY/SLVERR-only CSRs; prot, event_irq_ctrl and ext[15] feed unused outputs).
# Tie exactly this set to the design's existing GND net; anything else stops the run.
set expected_float {axm_bresp[0] axm_rresp[0] ctrl_arprot[0] ctrl_arprot[1] ctrl_arprot[2] ctrl_awprot[0] ctrl_awprot[1] ctrl_awprot[2] event_irq_ctrl external_ps_causes[11] external_ps_causes[15] hwe_bresp[0] hwe_rresp[0] lwe_bresp[0] lwe_rresp[0]}
set names {}
foreach p $floating {lappend names [get_property REF_PIN_NAME $p]}
set names [lsort $names]
if {$names ne [lsort $expected_float]} {error "Unexpected unconnected HPM1 inputs: $names"}
set gnd [get_nets -of_objects [get_pins design_1_i/GND/G]]
connect_net -net $gnd -objects $floating
set f [stream TIED_GND.tsv {pin net}]
foreach p $floating {emit $f $p [get_nets -of_objects [get_pins $p]]}
close $f
stamp replaced

# In-context XPM scoped constraints of the bridge (verbatim from reference EFFECTIVE.xdc),
# then the closure constraints A-E.
read_xdc -unmanaged $bridge_xpm_xdc
read_xdc $closure_xdc
stamp constrained

# A partial ECO place on the fully placed design fails in the clock placer (run 006). Use the
# planned incremental flow: unroute/unplace, reuse 20656f34 (read only) as incremental reference.
set adc_net [receipt_adc_route::checked_net routed]
set adc_route [get_property FIXED_ROUTE $adc_net]
set f [open ADC_VALID_FIXED_ROUTE_SAVED.txt w]; puts $f $adc_route; close $f
route_design -unroute
place_design -unplace
# The reference WNS (-2.97 ns under the new constraints) is below Vivado's -1.0 ns incremental
# threshold, which silently falls back to full placement (run 007). Force reuse.
read_checkpoint -incremental -force_incr $ref
report_incremental_reuse -file INCR_REUSE_READ.rpt
stamp incremental_read
place_design
report_incremental_reuse -file INCR_REUSE_PLACED.rpt
stamp placed
set adc_net [receipt_adc_route::checked_net placed]
set_property FIXED_ROUTE $adc_route $adc_net
route_design
report_incremental_reuse -file INCR_REUSE_ROUTED.rpt
stamp routed_bridge

# Item 1/A: the eight first-stage D pins are routed under the new 4.069 ns datapath budgets by
# route_design itself. Re-route only those still negative after route (2026-11-24 decision: the
# unconditional re-route of all eight turned two passing pins negative in rtl_rebuild_004).
set first {}
foreach row [rows_in CDC_INPUT.tsv] {
    lassign [split $row "\t"] key launch sink
    if {$key in {ctrl_sync request_sync peer_sync dff ctrl_fault_sync ctrl_reset_sync udp_fault_sync_control udp_fault_sync_outer}} {lappend first [pin1 $sink]}
}
if {[llength $first]!=8} {error "Expected eight first-stage sinks, got [llength $first]"}
set f [stream FIRST_STAGE_REROUTE.tsv {sink setup_slack action}]
foreach d $first {
    set p [get_timing_paths -quiet -to $d -delay_type max -max_paths 1]
    set s [expr {[llength $p] ? [get_property SLACK $p] : "none"}]
    if {$s ne "none" && $s < 0} {
        route_design -unroute -pins $d
        route_design -delay -pins $d
        emit $f $d $s rerouted
    } else {
        emit $f $d $s kept
    }
}
close $f
stamp rerouted_first
report_route_status -file ECO_ROUTE.rpt
receipt_adc_route::verify
census eco
write_checkpoint eco_routed.dcp
stamp saved_eco

# ---- Item 3: tool-only physical work on BRAM 20 / RXR / TXbuildGrid ----
set bram20 [get_cells {design_1_i/rx_controlled_buffer_0/inst/fifo_0/inst/gen_fifo.xpm_fifo_axis_inst/xpm_fifo_base_inst/gen_sdpram.xpm_memory_base_inst/gen_wr_a.gen_word_narrow.mem_reg_bram_20}]
if {[llength $bram20]!=1} {error "BRAM 20 not unique"}
set bpins [get_pins -of_objects $bram20 -filter {REF_PIN_NAME == ENARDEN || REF_PIN_NAME =~ WEA*}]
set targets [list \
    {*}$bpins \
    [pin1 design_1_i/helix_rxr_path_0/inst/receiver/session/producer/capturing_reg/D] \
    [pin1 {design_1_i/helix_rxr_path_0/inst/receiver/session/producer/faults_reg[2]/D}] \
    [pin1 {design_1_i/tx_blocks/txBuildGrid_wrp_v2_5_0/U0/TXbuildGrid_UUT/U0/ap_phi_reg_pp0_iter1_pdschIn_s_V_8_loc_1_reg_714_reg[8]/D}]]
proc target_slacks {tag} {
    global targets
    set f [stream ${tag}_TARGETS.tsv {pin setup_slack hold_slack}]
    foreach t $targets {
        set s [get_timing_paths -quiet -to $t -delay_type max -max_paths 1]
        set h [get_timing_paths -quiet -to $t -delay_type min -max_paths 1]
        emit $f $t [expr {[llength $s] ? [get_property SLACK $s] : "none"}] [expr {[llength $h] ? [get_property SLACK $h] : "none"}]
    }
    close $f
}
target_slacks eco
set wen {}
set worst [get_timing_paths -to [get_pins -of_objects $bram20 -filter {REF_PIN_NAME == ENARDEN}] -delay_type max -max_paths 1]
foreach n [get_nets -quiet -of_objects $worst] {
    set top [get_nets -top_net_of_hierarchical_group -segments $n]
    if {[get_property FLAT_PIN_COUNT $top] > 21} {lappend wen $top}
}
set wen [lsort -unique $wen]
set f [open PHYSOPT_LOG.txt w]
puts $f "bram20_high_fanout_nets\t$wen"
foreach n $wen {puts $f "fanout\t$n\t[expr {[get_property FLAT_PIN_COUNT $n]-1}]"}
if {[llength $wen]} {
    set rc [catch {phys_opt_design -force_replication_on_nets $wen} msg]
    puts $f "force_replication\trc=$rc\t$msg"
}
set rc [catch {phys_opt_design -directive AggressiveExplore} msg]
puts $f "aggressive_explore\trc=$rc\t$msg"
close $f
route_design
stamp physopt
receipt_adc_route::verify
census physopt
target_slacks physopt
report_route_status -file PHYSOPT_ROUTE.rpt
write_checkpoint physopt_routed.dcp
stamp saved_physopt

# Keep phys_opt only if it does not worsen setup TNS and adds no hold failure.
proc tns_ths {} {
    set tns 0.0; set ths 0.0
    foreach p [get_timing_paths -quiet -slack_lesser_than 0 -max_paths 1000 -nworst 1 -delay_type max -no_report_unconstrained] {set tns [expr {$tns + [get_property SLACK $p]}]}
    foreach p [get_timing_paths -quiet -slack_lesser_than 0 -max_paths 1000 -nworst 1 -delay_type min -no_report_unconstrained] {set ths [expr {$ths + [get_property SLACK $p]}]}
    return [list $tns $ths]
}
lassign [tns_ths] p_tns p_ths
set choice [open CHOICE.tsv w]
puts $choice "physopt\t$p_tns\t$p_ths"
close_design
open_checkpoint eco_routed.dcp
lassign [tns_ths] e_tns e_ths
puts $choice "eco\t$e_tns\t$e_ths"
if {$p_ths >= 0.0 && $p_tns >= $e_tns} {
    close_design
    open_checkpoint physopt_routed.dcp
    puts $choice "selected\tphysopt_routed.dcp"
    file copy physopt_routed.dcp final.dcp
} else {
    puts $choice "selected\teco_routed.dcp"
    file copy eco_routed.dcp final.dcp
}
close $choice
stamp selected

# ---- Item 4: reports on the selected design ----
receipt_adc_route::verify
report_timing_summary -delay_type min_max -report_unconstrained -max_paths 8 -file TIMING.rpt
census final
report_route_status -file ROUTE.rpt
report_drc -checks {LUTLP-1 MDRV-1 RTSTAT-1 RTSTAT-4 PDIL-1 RTSTAT-11} -file SIX_DRC.rpt
report_drc -file DRC_FULL.rpt
write_xdc -force EFFECTIVE.xdc
report_cdc -details -file CDC.rpt
report_exceptions -ignored -file IGNORED.rpt
report_exceptions -coverage -file EXCEPTIONS.rpt
chains final
stamp reports

# ---- Items 5, 6, 8 helpers ----
source veto.tcl
stamp extras
close_design
close $stages
puts PASS_CDC_RESET_CLOSURE_ECO
