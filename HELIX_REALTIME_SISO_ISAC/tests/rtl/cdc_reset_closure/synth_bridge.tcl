# OOC synthesis of the whole HPM1 IP sub-design (design_1_helix_hpm1_control_0_0), mirroring
# Codex's generated IP run (ps_generated_board_synth_026 .../design_1_helix_hpm1_control_0_0.tcl):
# same wrapper, mount, release and synth options; only the fabric is the src startup fix.
# A bridge-only swap is impossible: the IP synthesis optimised across the bridge boundary.
lassign $argv src rel mount wrapper
if {![string match ps_board_113_integrated_cdc_reset_closure_* [file tail [file dirname [pwd]]]]} {error "Unexpected workspace [pwd]"}
set_param general.maxThreads 4
read_verilog -library xil_defaultlib -sv [list $rel $src]
read_verilog -library xil_defaultlib [list $mount $wrapper]
synth_design -top design_1_helix_hpm1_control_0_0 -part xczu48dr-fsvg1517-2-e -incremental_mode off -mode out_of_context
rename_ref -prefix_all design_1_helix_hpm1_control_0_0_
# Recreate the three boundary ports that 20656f34's placer added (BUFG feed-throughs), so the
# routed IP boundary matches: target_release[3]_bufg_place carries target_resetn (= target_release[3]);
# the two peripheral_aresetn feed-through inputs stay unloaded inside the new IP.
create_port -direction OUT {target_release[3]_bufg_place}
create_port -direction IN {peripheral_aresetn[0]_bufg_place}
create_port -direction IN {peripheral_aresetn[0]_bufg_place_replica}
connect_net -net [get_nets -of_objects [get_ports target_resetn]] -objects [get_ports {target_release[3]_bufg_place}]
foreach p {{target_release[3]_bufg_place} {peripheral_aresetn[0]_bufg_place} {peripheral_aresetn[0]_bufg_place_replica}} {
    if {[llength [get_ports -quiet $p]]!=1} {error "Port $p not created"}
}
write_checkpoint -noxdef hpm1_ip.dcp
set armed [get_cells -quiet inst/bridge/startup_armed_reg]
if {[llength $armed]!=1} {error "Expected one mapped startup latch"}
set out [open ARM_FANIN.tsv w]
puts $out "pin\tstartpoints"
foreach pin [get_pins -of_objects $armed -filter {REF_PIN_NAME == D || REF_PIN_NAME == CE}] {
    puts $out [join [list [get_property NAME $pin] [lsort -unique [all_fanin -flat -startpoints_only -to $pin]]] "\t"]
}
close $out
set out [open RELEASE_CELLS.tsv w]
foreach c [lsort [get_cells -hier -filter {NAME =~ inst/bridge/ctrl_startup_release/* && IS_PRIMITIVE}]] {
    puts $out [join [list $c [get_property REF_NAME $c] [get_property ASYNC_REG $c] [get_property INIT $c]] "\t"]
}
close $out
set out [open IP_PORTS.tsv w]
foreach p [lsort [get_ports]] {puts $out "$p\t[get_property DIRECTION $p]"}
close $out
report_utilization -file HPM1_IP_UTIL.rpt
puts PASS_HPM1_BRIDGE_SYNTH
