# OOC synthesis of the HPM1 IP sub-design, same settings as Codex's generated IP run
# (ps_generated_board_synth_026 .../design_1_helix_hpm1_control_0_0.tcl): synth_design OOC,
# rename_ref -prefix_all, write_checkpoint -noxdef. No boundary edits of any kind.
# variant: "control" = archived fabric e84a8daf (for an equivalence check), "candidate" = src fix.
lassign $argv fabric rel mount wrapper variant
if {![string match ps_board_113_integrated_rtl_rebuild_* [file tail [file dirname [file dirname [pwd]]]]]} {error "Unexpected workspace [pwd]"}
set_param general.maxThreads 4
# Same in-memory project properties as Codex's IP run; without them the 9 XPM XDC files are not
# applied during synthesis and the archived fabric maps to 575 instead of 573 registers.
set_param project.vivado.isBlockSynthRun true
create_project -in_memory -part xczu48dr-fsvg1517-2-e
set_param project.singleFileAddWarning.threshold 0
set_param project.compositeFile.enableAutoGeneration 0
set_param synth.vivado.isSynthRun true
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
set_property default_lib xil_defaultlib [current_project]
set_property target_language Verilog [current_project]
set_property board_part xilinx.com:zcu208:part0:2.0 [current_project]
read_verilog -library xil_defaultlib -sv [list $rel $fabric]
read_verilog -library xil_defaultlib [list $mount $wrapper]
synth_design -top design_1_helix_hpm1_control_0_0 -part xczu48dr-fsvg1517-2-e -incremental_mode off -mode out_of_context
rename_ref -prefix_all design_1_helix_hpm1_control_0_0_
write_checkpoint -noxdef ${variant}_hpm1.dcp
set out [open ${variant}_ARM_FANIN.tsv w]
puts $out "pin\tstartpoints"
foreach pin [get_pins -of_objects [get_cells inst/bridge/startup_armed_reg] -filter {REF_PIN_NAME == D || REF_PIN_NAME == CE}] {
    puts $out [join [list [get_property NAME $pin] [lsort -unique [all_fanin -flat -startpoints_only -to $pin]]] "\t"]
}
close $out
set out [open ${variant}_PORTS.tsv w]
foreach p [lsort [get_ports]] {puts $out "$p\t[get_property DIRECTION $p]"}
close $out
report_utilization -file ${variant}_UTIL.rpt
puts PASS_HPM1_IP_SYNTH_${variant}
