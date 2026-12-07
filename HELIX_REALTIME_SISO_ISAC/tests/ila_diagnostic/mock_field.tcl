# Hardware Manager API doubles. All traces and captures here are offline.
lassign $argv root session wait_mode
set here [file dirname [info script]]
set sub [file normalize [file join $here ../..]]
source [file join $sub runbooks p3_p0 ila field.tcl]
set api {}
set selected {}
set reset_calls 0
set uploads 0
set hw_state IDLE
set pos 0
set target 127.0.0.1:43121/xilinx_tcf/Xilinx/582512176741A
set props(target,NAME) $target
set props(target,IS_OPENED) 1
set props(dev,NAME) xczu48dr_0
set props(dev,PART) xczu48dr
foreach {c name depth} {in u_ila_ofdm_input 131072 fr u_ila_rx72_s02s03 16384} {
    set props($c,CELL_NAME) $name
    set props($c,STATIC.MAX_DATA_DEPTH) $depth
    set props($c,CONTROL.TRIGGER_MODE) BASIC_ONLY
    set props($c,CORE_REFRESH_RATE_MS) 500
    set props($c,CORE_UUID) [dict get $p3ila::uuids $name]
}
set f [open [file join $sub results ila_demod_busy_plan_001 PROBES.tsv]]
gets $f
while {[gets $f line]>=0} {
    lassign [split $line "\t"] core uuid port bits cap name
    if {$core ne "u_ila_ofdm_input"} {continue}
    if {$port==0 && $bits eq "0..0"} {set name u_ila_ofdm_input_s00_axis_tdata}
    regexp {^([0-9]+)\.\.([0-9]+)$} $bits -> lo hi
    set props($name,NAME) $name
    set props($name,WIDTH) [expr {$hi-$lo+1}]
    lappend selected $name
}
close $f
proc open_hw_manager {} {lappend ::api manager}
proc connect_hw_server {flag url} {lappend ::api connect}
proc current_hw_server {} {return server}
proc get_hw_targets {args} {return target}
proc open_hw_target {obj} {lappend ::api open}
proc get_hw_devices {args} {return dev}
proc current_hw_device {dev} {return $dev}
proc list_property {dev} {return {NAME PART PROBES.FILE FULL_PROBES.FILE}}
proc refresh_hw_device {dev} {lappend ::api refresh}
proc get_hw_ilas {args} {return {in fr}}
proc get_hw_probes {args} {return $::selected}
proc get_property {key obj} {
    if {$key eq "STATUS.CORE_STATUS"} {return $::hw_state}
    return $::props($obj,$key)
}
proc set_property {key val obj} {set ::props($obj,$key) $val}
proc reset_hw_ila {obj} {incr ::reset_calls}
proc run_hw_ila {obj} {
    lappend ::api arm
    set ::hw_state [expr {$::props(u_ila_ofdm_input_S02_AXIS_ARESETN_1_1,TRIGGER_COMPARE_VALUE) eq "eq1'b0" ?
                          "FULL" : "WAITING FOR TRIGGER"}]
}
proc upload_hw_ila_data {c} {
    if {$::hw_state ne "FULL"} {error "test saw a forced upload"}
    incr ::uploads
    return hw_data
}
proc write_hw_ila_data {args} {
    set path [lindex $args end-1]
    if {[file extension $path] eq ".csv"} {
        file copy [file join [file dirname $::root] mock_e.csv] $path
    } else {
        set f [open $path {WRONLY CREAT EXCL}]; puts $f "OFFLINE MOCK DATA"; close $f
    }
}
rename p3ila::host p3ila::real_host
proc p3ila::host {action args} {
    if {$action eq "prepare"} {
        file mkdir [lindex $args 0]
        return [pid]
    }
    return [real_host $action {*}$args]
}
if {$wait_mode eq "virtual"} {
    rename p3ila::monoms p3ila::system_ms
    rename p3ila::pause p3ila::system_pause
    set fake_ms 1000
    proc p3ila::monoms {} {return $::fake_ms}
    proc p3ila::pause {ms} {incr ::fake_ms $ms}
}
proc assert {condition} {
    if {![uplevel 1 [list expr $condition]]} {error "mock assertion: $condition"}
}
if {[catch {p3ila::discover $root $session 43121 000} why]==0} {error "wrong serial passed"}
assert {$api eq {}}
set props(in,CORE_UUID) BAD
assert {[catch {p3ila::discover $root $session 43121 582512176741A}]}
assert {$reset_calls==0}
set props(in,CORE_UUID) [dict get $p3ila::uuids u_ila_ofdm_input]
p3ila::discover $root $session 43121 582512176741A
assert {[catch {p3ila::arm s4_normal}] && $reset_calls==0}
p3ila::arm rehearsal_wait
p3ila::upload
assert {$uploads==0}
p3ila::observe_wait
p3ila::arm rehearsal_full
p3ila::upload
assert {$uploads==1}
p3ila::arm s4_normal
set before $api
assert {[p3ila::status] eq "WAITING FOR TRIGGER" && $before eq $api}
assert {[catch {p3ila::arm long_narrow}] && $reset_calls==3}
assert {$props(u_ila_ofdm_input_b0_state_reg_0,TRIGGER_COMPARE_VALUE) eq "eq1'bx"}
assert {[lrange $api end-2 end] eq {arm arm arm}}
set ::p3ila::ended 0
foreach command {{p3ila::arm s4_normal} {p3ila::upload} {p3ila::finish}} {
    assert {[catch $command why] && $why eq "RF runner still active"}
}
unset ::p3ila::ended
exec $p3ila::python -B [file join $here field_checks.py] --calibration-fixture $root
p3ila::arm long_narrow [file join $root CALIBRATION.json]
set base design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/
assert {$props(u_ila_ofdm_input_b0_state_reg_0,TRIGGER_COMPARE_VALUE) eq "eq1'b1"}
assert {$props(${base}b0_countSym_reg,TRIGGER_COMPARE_VALUE) eq "eq12'b010001000xxx"}
assert {$props(in,CONTROL.TRIGGER_POSITION)==124000 && $reset_calls==4}
set props(target,IS_OPENED) 0
assert {[catch {p3ila::status}]}
puts "MOCK A/E/S4 PASS: no refresh or reconnect between arms, no inactive-buffer upload"
