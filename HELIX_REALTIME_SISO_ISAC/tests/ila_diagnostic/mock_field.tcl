# Hardware Manager API doubles. All traces and captures here are offline.
lassign $argv root session wait_mode
set here [file dirname [info script]]
set sub [file normalize [file join $here ../..]]
source [file join $sub runbooks p3_p0 ila field.tcl]
set api {}
set selected {}
set reset_calls 0
set uploads 0
set prearm_uploads 0
set prearm_csv [file join [file dirname $root] mock_a.csv]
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
    set signals($name) [string repeat 0 $props($name,WIDTH)]
    set props($name,TRIGGER_COMPARE_VALUE) "eq$props($name,WIDTH)'b[string repeat x $props($name,WIDTH)]"
    lappend selected $name
}
close $f
set rst u_ila_ofdm_input_S02_AXIS_ARESETN_1_1
set valid u_ila_ofdm_input_s00_axis_tvalid
set marker u_ila_ofdm_input_s00_axis_tdata
set signals($rst) 1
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
array set props {in,CONTROL.DATA_DEPTH 131072 in,CONTROL.WINDOW_COUNT 1 in,CONTROL.TRIGGER_CONDITION AND
                 in,CONTROL.CAPTURE_MODE ALWAYS in,CONTROL.TRIGGER_POSITION 0}
set flags(in,CONTROL.CAPTURE_MODE) true
set writes {}
proc report_property {return_string all obj key} {
    if {$return_string ne "-return_string" || $all ne "-all"} {error "invalid report arguments"}
    set ro [expr {[info exists ::flags($obj,$key)] ? $::flags($obj,$key) : "false"}]
    return "Property               Type     Read-only  Value\n$key   string   $ro   [get_property $key $obj]\n"
}
proc set_property {key val obj} {
    if {[info exists ::flags($obj,$key)] && $::flags($obj,$key)} {error "attempt to set read-only $obj $key"}
    lappend ::writes [list $obj $key $val]
    set ::props($obj,$key) $val
}
proc reset_hw_ila {obj} {incr ::reset_calls}
proc trigger_matches {} {
    foreach p $::selected {
        set compare $::props($p,TRIGGER_COMPARE_VALUE)
        if {![regexp -nocase {^eq[0-9]+'b([01x]+)$} $compare -> bits]} {error "bad compare $compare"}
        set mask [string map {x ?} [string tolower $bits]]
        if {![string match $mask $::signals($p)]} {return 0}
    }
    return 1
}
proc run_hw_ila {args} {
    if {$args eq {-trigger_now in}} {
        lappend ::api snapshot
        set ::hw_state FULL
        return
    }
    if {$args ne {in}} {error "unexpected ILA arm $args"}
    lappend ::api arm
    set ::hw_state [expr {[trigger_matches] ? "FULL" : "WAITING FOR TRIGGER"}]
}
proc upload_hw_ila_data {c} {
    if {$::hw_state ne "FULL"} {error "test saw a forced upload"}
    set ::hw_state IDLE
    if {[lindex $::api end] eq "snapshot"} {
        incr ::prearm_uploads
        return prearm_data
    }
    incr ::uploads
    return hw_data
}
proc write_hw_ila_data {args} {
    set path [lindex $args end-1]
    if {[lindex $args end] eq "prearm_data"} {
        if {[lindex $args 0] ne "-csv_file" || [file tail $path] ne "PREARM.csv"} {error "bad pre-arm export"}
        file copy $::prearm_csv $path
        return
    }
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
set snapshot $::env(P3_ILA_HOST_ENV)
unset ::env(P3_ILA_HOST_ENV)
assert {[catch {p3ila::discover $root $session 43121 582512176741A} why] && [string match "*Missing private Host environment*" $why]}
set ::env(P3_ILA_HOST_ENV) $snapshot
assert {$api eq {}}
set props(in,CORE_UUID) BAD
assert {[catch {p3ila::discover $root $session 43121 582512176741A}]}
assert {$reset_calls==0}
set props(in,CORE_UUID) [dict get $p3ila::uuids u_ila_ofdm_input]
p3ila::discover $root $session 43121 582512176741A
set before [list $api $writes [glob -nocomplain -directory $root *]]
unset ::env(P3_ILA_HOST_ENV)
assert {[catch {p3ila::dryrun} why] && [string match "*Missing private Host environment*" $why]}
set ::env(P3_ILA_HOST_ENV) $snapshot
puts BEGIN_DRYRUN
p3ila::dryrun
puts END_DRYRUN
assert {$before eq [list $api $writes [glob -nocomplain -directory $root *]] && $reset_calls==0 && $uploads==0}
set props(in,CONTROL.CAPTURE_MODE) BASIC
foreach command {{p3ila::dryrun rehearsal_wait} {p3ila::arm rehearsal_wait}} {
    assert {[catch $command why] && [string match {*CONTROL.CAPTURE_MODE*expected ALWAYS*} $why]}
}
set props(in,CONTROL.CAPTURE_MODE) ALWAYS
set flags($valid,TRIGGER_COMPARE_VALUE) true
assert {[catch {p3ila::arm rehearsal_wait} why] && [string match {*TRIGGER_COMPARE_VALUE is read-only*} $why]}
set flags($valid,TRIGGER_COMPARE_VALUE) unknown
assert {[catch {p3ila::dryrun rehearsal_wait} why] && [string match {*no unique Read-only flag*} $why]}
unset flags($valid,TRIGGER_COMPARE_VALUE)
assert {$before eq [list $api $writes [glob -nocomplain -directory $root *]] && $reset_calls==0}

# Use the same command builder as both exec (authorization) and the runner pipe.
set saved_home [array get ::env PYTHONHOME]
set saved_path [array get ::env PYTHONPATH]
set ::env(PYTHONHOME) /nonexistent/vivado/python3.8
set ::env(PYTHONPATH) /nonexistent/vivado/modules
set prefix [p3ila::host_command --help]
assert {[string match {*usage:*} [exec {*}$prefix]]}
set python [p3ila::host_program $p3ila::python -B]
set inspect [list {*}$python -c {import os,sys; assert 'PYTHONHOME' not in os.environ and 'PYTHONPATH' not in os.environ; print(os.getppid(), sys.argv[1])} {two words}]
assert {[exec {*}$inspect] eq "[pid] two words"}
set pipe [open [list | {*}$inspect] r]
set from_pipe [string trim [read $pipe]]
close $pipe
assert {$from_pipe eq "[pid] two words"}
assert {$::env(PYTHONHOME) eq "/nonexistent/vivado/python3.8" && $::env(PYTHONPATH) eq "/nonexistent/vivado/modules"}
unset ::env(PYTHONHOME) ::env(PYTHONPATH)
array set ::env $saved_home
array set ::env $saved_path

# Exercise another fixed control and a fixed inactive probe across all four profiles.
set flags(in,CONTROL.WINDOW_COUNT) true
set flags(u_ila_ofdm_input_srst,TRIGGER_COMPARE_VALUE) true
assert {[catch {p3ila::arm s4_normal}] && $reset_calls==0}
p3ila::arm rehearsal_wait
assert {$prearm_uploads==1 && $signals($rst)==1 && [lrange $api end-1 end] eq {snapshot arm}}
assert {$props($rst,TRIGGER_COMPARE_VALUE) eq "eq1'bx" && $props($valid,TRIGGER_COMPARE_VALUE) eq "eq1'b1"}
set signals($rst) 0
assert {![trigger_matches]}
set signals($valid) 1
assert {[trigger_matches]}
set signals($valid) 0
p3ila::upload
assert {$uploads==0}
p3ila::observe_wait
# Only the capture A validated may be reused, even if a replacement also has all zero samples.
set sample [file join $root rehearsal_wait PREARM.csv]
set before [list $api $writes $reset_calls $prearm_uploads]
file rename $sample $sample.saved
assert {[catch {p3ila::arm rehearsal_full}]}
file copy [file join [file dirname $root] mock_a_high.csv] $sample
assert {[catch {p3ila::arm rehearsal_full} why] && [string match {*A pre-arm tvalid at sample 1*} $why]}
file copy -force $sample.saved $sample
set f [open $sample a]
puts $f {}
close $f
assert {[catch {p3ila::arm rehearsal_full} why] && [string match {*E pre-arm snapshot differs from A*} $why]}
assert {$before eq [list $api $writes $reset_calls $prearm_uploads] && ![file exists [file join $root rehearsal_full]]}
file rename -force $sample.saved $sample
set signals($rst) 1
p3ila::arm rehearsal_full
assert {$hw_state eq "FULL" && $prearm_uploads==1 && $props(in,CONTROL.TRIGGER_POSITION)==257}
assert {$props($rst,TRIGGER_COMPARE_VALUE) eq "eq1'bx" && $props($valid,TRIGGER_COMPARE_VALUE) eq "eq1'b0"}
foreach reset_level {0 1} {
    set signals($rst) $reset_level
    set signals($valid) 0
    assert {[trigger_matches]}
    set signals($valid) 1
    assert {![trigger_matches]}
}
set signals($valid) 0
p3ila::upload
assert {$uploads==1}
set signals($rst) 1
p3ila::arm s4_normal
set signals($valid) 1
assert {![trigger_matches]}
set signals($marker) 1
assert {[trigger_matches]}
set signals($rst) 0
assert {![trigger_matches]}
set signals($rst) 1
set signals($valid) 0
assert {![trigger_matches]}
set signals($marker) 0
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
set before [list $api $writes $reset_calls $uploads $p3ila::current]
p3ila::dryrun long_narrow [file join $root CALIBRATION.json]
assert {$before eq [list $api $writes $reset_calls $uploads $p3ila::current]}
set base design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/
assert {$props(u_ila_ofdm_input_b0_state_reg_0,TRIGGER_COMPARE_VALUE) eq "eq1'b1"}
assert {$props(${base}b0_countSym_reg,TRIGGER_COMPARE_VALUE) eq "eq12'b010001000xxx"}
assert {$props(in,CONTROL.TRIGGER_POSITION)==124000 && $reset_calls==4}
set signals($valid) 1
set signals($marker) 1
assert {![trigger_matches]}
set signals(u_ila_ofdm_input_b0_state_reg_0) 1
set signals(${base}b0_countSym_reg) 010001000011
set signals(${base}b0_countOFDMsyms_reg) 001101
assert {[trigger_matches]}
set signals($valid) 0
assert {![trigger_matches]}
set signals($valid) 1
set signals($rst) 0
assert {![trigger_matches]}
set signals($rst) 1
set signals($marker) 0
assert {![trigger_matches]}

# A high sample must stop before the ordinary WAIT arm, leaving the sample for inspection.
set hw_state IDLE
set badroot [file join [file dirname $root] ACTIVE_TVALID]
dict set p3ila::context root $badroot
set prearm_csv [file join [file dirname $root] mock_a_high.csv]
set before $api
assert {[catch {p3ila::arm rehearsal_wait} why] && [string match {*A pre-arm tvalid at sample 1*got '1'*} $why]}
assert {$api eq [concat $before snapshot] && $prearm_uploads==2 && $p3ila::current eq {}}
assert {[file isfile [file join $badroot rehearsal_wait PREARM.csv]] && ![file exists [file join $badroot rehearsal_wait ILA_ARM.json]]}
set props(target,IS_OPENED) 0
assert {[catch {p3ila::status}]}
source [file join $sub runbooks p3_p0 ila field.tcl]
assert {$p3ila::context eq {} && $p3ila::probes eq {} && $p3ila::current eq {}}
puts "MOCK A/E/S4 PASS: no refresh or reconnect between arms, no inactive-buffer upload"
