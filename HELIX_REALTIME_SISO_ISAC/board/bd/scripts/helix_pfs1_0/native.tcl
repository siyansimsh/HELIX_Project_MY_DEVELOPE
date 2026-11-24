set part xczu48dr-fsvg1517-2-e
set_param general.maxThreads 4
source rf_owner_cone.tcl
source truth.tcl
create_project -in_memory -part $part
set_property XPM_LIBRARIES {XPM_CDC XPM_FIFO XPM_MEMORY} [current_project]
foreach f [lrange $argv 2 end] {
    if {[file extension $f] eq ".sv"} {read_verilog -sv $f} else {read_verilog $f}
}
read_verilog [lindex $argv 1]
synth_design -top design_1_helix_pfs1_0_1 -part $part -mode out_of_context -incremental_mode off
write_checkpoint native_pfs.dcp
set base inst/stop_boundary
set fence $base/fabric_fence
set terminal $fence/udp_terminal_event_reg
set q [pin $terminal/Q]
set cell [get_cells -of_objects $q]
if {[llength $cell]!=1 || [get_property REF_NAME $cell] ne "FDPE" ||
    [get_property INIT $cell] ne {1'b0}} {error "Missing INIT0 UDP terminal storage"}
set map [open STORAGE.tsv w]
puts $map "pin\tdriver\tprimitive\tinverted"
foreach n {C CE D PRE} {
    set src [rf_owner_cone::drivers [pin $terminal/$n]]
    set ref [get_property REF_NAME [get_cells -of_objects $src]]
    set inv [get_property -quiet IS_${n}_INVERTED $cell]
    if {[llength $src]!=1 || $inv ni {{} 0 1'b0}} {error "Wrong pin mapping at $terminal/$n"}
    if {$n ne "PRE" && $ref ne "GND"} {error "UDP storage has an active clock or D input"}
    if {$n eq "PRE"} {
        foreach cousin [list $fence/rf_terminal_event_reg/PRE $base/startup_fault_event_reg/PRE] {
            if {$src ne [rf_owner_cone::drivers [pin $cousin]]} {error "Emergency sources differ at $cousin"}
        }
    }
    puts $map [join [list $terminal/$n $src $ref $inv] "\t"]
}
close $map
set leaves [list $q [pin $fence/reset_launch_reg/Q]]
foreach n {rf rx udp} {lappend leaves [pin $fence/raw_lifetime/${n}_event_reg/Q]}
set boolean [open CLR.tsv w]
puts $boolean "destination\tdriver\ttruth\tprimitive\tinit"
foreach family {ordinary_sample_release udp_release} {
    set mask [expr {$family eq "ordinary_sample_release" ? 1 : 31}]
    set expected 0
    for {set i 0} {$i<64} {incr i} {if {$i & $mask} {set expected [expr {$expected | (1<<$i)}]}}
    foreach i {0 1} {
        set dest [pin [format {%s/%s/release_pipe_reg[%d]/CLR} $fence $family $i]]
        set ff [get_cells -of_objects $dest]
        set init [get_property INIT $ff]
        if {[get_property REF_NAME $ff] ne "FDCE" || $init ne {1'b0} ||
            [get_property -quiet IS_CLR_INVERTED $ff] ni {{} 0 1'b0} ||
            [get_property ASYNC_REG $ff] ni {1 TRUE}} {error "Release storage changed at $dest"}
        set driver [rf_owner_cone::drivers $dest]
        set bits [lut_function $driver $leaves]
        if {$bits!=$expected} {error "Unexpected UDP CLR function at $dest"}
        puts $boolean [join [list $dest $driver [format %016llX $bits] FDCE $init] "\t"]
    }
}
close $boolean
create_clock -name UDP_NOMINAL -period 6.400 [get_ports udp_clk]
set checks [open LOCAL.tsv w]
puts $checks "scope\tdestination\tmode\tsource\trequirement\tslack\tdata"
proc path_pair {out scope source dest} {
    foreach mode {max min} {
        set p [get_timing_paths -quiet -from [pin $source] -to [pin $dest] -delay_type $mode -max_paths 1 -no_report_unconstrained]
        if {[llength $p]!=1} {error "Missing local UDP check $source -> $dest $mode"}
        puts $out [join [list $scope $dest $mode [get_property STARTPOINT_PIN $p] \
            [get_property REQUIREMENT $p] [get_property SLACK $p] [get_property DATAPATH_DELAY $p]] "\t"]
    }
}
foreach family {ordinary_sample_release udp_release} {
    set stage0 [format {%s/%s/release_pipe_reg[0]} $fence $family]
    set stage1 [format {%s/%s/release_pipe_reg[1]} $fence $family]
    path_pair $checks pipe $stage0/C $stage1/D
}
foreach i {0 1} {
    set clr [format {%s/udp_release/release_pipe_reg[%d]/CLR} $fence $i]
    path_pair $checks release $fence/reset_launch_reg/C $clr
}
close $checks
report_utilization -file UTILIZATION.rpt
close_project
puts PASS_NATIVE_UDP_TERMINAL_AND_LOCAL_RELEASE
