set w [pwd]
set ipname design_1_udp_stack_0_0
set part xczu48dr-fsvg1517-2-e
proc inventory {label} {
    set fp [open ${label}_ports.tsv w]
    foreach port [lsort [get_ports]] {
        puts $fp "$port\t[get_property DIRECTION $port]"
    }
    close $fp
    set fp [open ${label}_address_cells.tsv w]
    foreach cell [lsort [get_cells -hier -filter {IS_PRIMITIVE && (NAME =~ *coherent_address* || NAME =~ *vt_single_sync_0* || NAME =~ *vt_single_sync_1*)}]] {
        puts $fp [join [list $cell [get_property REF_NAME $cell] [get_property -quiet ASYNC_REG $cell] [get_property -quiet INIT $cell]] "\t"]
    }
    close $fp
    report_utilization -file ${label}_utilization.rpt
}
set_param general.maxThreads 4
open_checkpoint native_udp_child.dcp
inventory native
close_project

set pkg [file normalize private/IP_REPO/udp_stack_isac_1_3]
file mkdir [file dirname $pkg]
file copy seed_package $pkg
file copy seed_eth [file join [file dirname $pkg] eth_10g_1.0]
foreach name {udp_stack_64b_top.v udp_stack_64b_v1_0_S00_AXI.v} {
    file copy -force overlay/$name $pkg/hdl/$name
}
set rel HELIX.srcs/sources_1/bd/design_1/ip/$ipname/${ipname}.xci
set xci [file normalize private/HELIX/$rel]
file mkdir [file dirname $xci]
file copy original.xci $xci
create_project -in_memory -part $part
set_property board_part xilinx.com:zcu208:part0:2.0 [current_project]
set_property target_language Verilog [current_project]
set_property default_lib xil_defaultlib [current_project]
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
set_property ip_repo_paths [file dirname $pkg] [current_project]
set_property ip_output_repo $w/private/ipcache [current_project]
update_ip_catalog
read_ip $xci
set ip [get_ips $ipname]
if {[llength $ip] != 1 || [get_property CONFIG.ISAC_RAW_MODE $ip] ne "2"} {error "missing split-MAC IP"}
report_ip_status -file ip_status.rpt
generate_target synthesis $ip
set fi [open generated_files.txt w]
foreach f [lsort [get_files -all -quiet]] {puts $fi $f}
close $fi
foreach name {gtwizard_ultrascale_0_ooc.xdc gtwizard_ultrascale_0.xdc ila.xdc ila_0_ooc.xdc} {
    foreach f [get_files -quiet -all */$name] {set_property used_in_implementation false $f}
}
foreach dcp [get_files -quiet -all -filter {FILE_TYPE == "Design Checkpoint"}] {
    set_property used_in_implementation false $dcp
}
read_xdc dont_touch.xdc
set_property used_in_implementation false [get_files dont_touch.xdc]
set_param project.vivado.isBlockSynthRun true
set_param synth.vivado.isSynthRun true
synth_design -top $ipname -part $part -mode out_of_context -incremental_mode off
set_param constraints.enableBinaryConstraints false
write_checkpoint -noxdef candidate_udp_child.dcp
inventory candidate
report_clocks -file candidate_clocks.rpt
write_xdc -force candidate_effective.xdc
puts "UDP_CHILD_COHERENT_OOC_FINISHED"
