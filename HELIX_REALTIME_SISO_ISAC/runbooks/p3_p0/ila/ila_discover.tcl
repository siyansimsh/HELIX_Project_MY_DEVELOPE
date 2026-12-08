# Source in one Vivado 2022.2 Tcl interpreter for the entire observation.
namespace eval p3ila {
    variable project [file normalize [file join [file dirname [info script]] ../../..]]
    variable python /home/lab609/.venv/bin/python3
    variable uuids [dict create u_ila_ofdm_input DD8886AE9AB355ACBFAC2AFA1DE3C9DF u_ila_rx72_s02s03 B4C0FE667DFC58F39538D3022463CEEF]
    variable ltxsha 0648ec42653dd6fbde5bcd8b589f2685e7e3506552fda2bfd172c1808a30febe
    variable context {}
    variable probes {}
    variable current {}
}

proc p3ila::host_program {args} {
    variable project
    if {![info exists ::env(P3_ILA_HOST_ENV)] || ![file isfile $::env(P3_ILA_HOST_ENV)]} {
        error "Missing private Host environment snapshot. Start Vivado with runbooks/p3_p0/ila/vivado_host.sh"
    }
    return [list /usr/bin/env -i /usr/bin/python3 -I -S -B [file join $project runbooks p3_p0 ila host_exec.py] \
        $::env(P3_ILA_HOST_ENV) {*}$args]
}

proc p3ila::host_command {args} {
    variable project
    variable python
    return [host_program $python -B [file join $project scripts p3-session-ila] {*}$args]
}

proc p3ila::host {args} {exec {*}[host_command {*}$args]}

proc p3ila::host_selfcheck {} {
    set result [host env-check [pid]]
    puts $result
    return $result
}

proc p3ila::one {objects label} {
    if {[llength $objects] != 1} {error "expected one $label, got [llength $objects]"}
    return [lindex $objects 0]
}

proc p3ila::discover {root session port serial} {
    variable context
    variable probes
    variable project
    variable uuids
    variable ltxsha
    if {$context ne {}} {error "manager already connected"}
    if {$serial ne "582512176741A"} {error "unexpected target serial"}
    host_selfcheck
    set root [file normalize $root]
    set server_pid [host prepare $root $session $port]
    set endpoint 127.0.0.1:$port
    set expected "$endpoint/xilinx_tcf/Xilinx/$serial"
    set ltx [file join $project results p3pduA_agc_fix_001 p3pdua.ltx]
    if {[lindex [exec {*}[host_program /usr/bin/sha256sum -- $ltx]] 0] ne $ltxsha} {error "LTX SHA mismatch"}
    open_hw_manager
    connect_hw_server -url $endpoint
    set server [current_hw_server]
    set target [one [get_hw_targets -of_objects $server] target]
    if {[get_property NAME $target] ne $expected} {error "private target identity mismatch"}
    open_hw_target $target
    set dev [one [get_hw_devices -of_objects $target -filter {PART == xczu48dr}] xczu48dr]
    if {[get_property NAME $dev] ne "xczu48dr_0" || [get_property PART $dev] ne "xczu48dr"} {error "device identity mismatch"}
    current_hw_device $dev
    set_property PROBES.FILE $ltx $dev
    if {"FULL_PROBES.FILE" in [list_property $dev]} {set_property FULL_PROBES.FILE $ltx $dev}
    refresh_hw_device $dev
    if {[file normalize [get_property PROBES.FILE $dev]] ne $ltx} {error "LTX association mismatch"}
    set found {}
    foreach c [get_hw_ilas -of_objects $dev] {
        set name [get_property CELL_NAME $c]
        if {![dict exists $uuids $name] || [dict exists $found $name]} {error "unexpected core $name"}
        if {![string equal -nocase [get_property CORE_UUID $c] [dict get $uuids $name]] ||
            [get_property CONTROL.TRIGGER_MODE $c] ne "BASIC_ONLY"} {error "ILA identity $name"}
        set depth [expr {$name eq "u_ila_ofdm_input" ? 131072 : 16384}]
        if {[get_property STATIC.MAX_DATA_DEPTH $c] != $depth} {error "ILA depth $name"}
        dict set found $name $c
    }
    if {[dict size $found] != 2} {error "expected both ILAs"}
    set core [dict get $found u_ila_ofdm_input]
    set refresh_ms [get_property CORE_REFRESH_RATE_MS $core]
    if {$refresh_ms < 1 || $refresh_ms > 30000} {error "input ILA status polling disabled or too slow"}
    set probes {}
    foreach p [get_hw_probes -of_objects $core] {
        set name [get_property NAME $p]
        if {[dict exists $probes $name]} {error "duplicate input probe $name"}
        dict set probes $name $p
    }
    if {[dict size $probes] != 21} {error "input probe count"}
    set context [dict create root $root session $session target $expected server_pid $server_pid \
        target_handle $target server_handle $server device [get_property NAME $dev] \
        manager "[pid]-[clock microseconds]" core $core core_handles $found]
    puts "Matched $expected, $dev, [dict keys $found]"
    return $context
}
