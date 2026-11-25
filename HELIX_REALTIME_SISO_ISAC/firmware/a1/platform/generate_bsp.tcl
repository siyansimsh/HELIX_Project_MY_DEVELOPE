# A1 BSP: FreeRTOS BSP for psu_cortexa53_0 generated with hsi from the promoted reference XSA (c213540a).
# Usage: xsct generate_bsp.tcl <xsa> <out_dir> <cmake_compat_dir>
#
# Settings follow the Direct-RF freertos_domain system.mss: freertos10_xilinx with default kernel parameters
# (tick 100 Hz, 8 priorities), stdin/stdout psu_uart_0, library xilffs with use_strfunc=2.
# No FSBL/PMUFW: A1 reuses the Direct-RF binaries byte for byte.
#
# Vitis 2022.2 ships CMake 3.3.2, which needs libidn.so.11 (missing on this host). The rfdc driver runs CMake
# for libmetal, so HDI_APPROOT points at an overlay whose cmake wrapper calls the system CMake. The overlay is
# set only inside this process (same approach as results/ps_config009_bsp_002/generate_bsp.tcl).
# A first attempt with "platform create" failed on exactly this CMake problem (log kept in HELIX_fw/logs).
if {[llength $argv] != 3} { error "usage: generate_bsp.tcl <xsa> <out_dir> <cmake_compat_dir>" }
lassign $argv xsa out compat
# hsi::open_hw_design extracts the XSA (.bit, psu_init.*, drivers/) next to the XSA file and overwrites files there.
# Only open a private copy, never an XSA inside a results/ directory.
if {[string match "*/results/*" [file normalize $xsa]]} { error "copy the XSA to a private work directory first: $xsa" }
if {[file exists $out]} { error "refuse to reuse output: $out" }
proc run {xsa out compat} {
    hsi::open_hw_design $xsa
    set pfs [hsi::get_cells -hierarchical -filter {NAME == "helix_pfs1_0"}]
    if {[llength $pfs] != 1} { error "missing helix_pfs1_0" }
    hsi::create_sw_design a1_bsp -proc psu_cortexa53_0 -os freertos10_xilinx
    common::set_property CONFIG.stdin psu_uart_0 [hsi::get_os]
    common::set_property CONFIG.stdout psu_uart_0 [hsi::get_os]
    hsi::add_library xilffs
    common::set_property CONFIG.use_strfunc 2 [hsi::get_libs xilffs]
    puts "OS [common::get_property NAME [hsi::get_os]] [common::get_property VERSION [hsi::get_os]]"
    foreach d [hsi::get_drivers] {
        puts "DRIVER [common::get_property HW_INSTANCE $d] [common::get_property NAME $d] [common::get_property VERSION $d]"
    }
    set ::env(HDI_APPROOT) $compat
    hsi::generate_bsp -dir $out -compile
    hsi::close_hw_design [hsi::current_hw_design]
}
if {[catch {run $xsa $out $compat} reason info]} {
    puts stderr [dict get $info -errorinfo]
    exit 1
}
puts "PASS_A1_BSP"
exit 0
