proc p3ila::pause {ms} {
    after $ms [list set ::p3ila::wakeup 1]
    vwait ::p3ila::wakeup
}

proc p3ila::monoms {} {
    set f [open /proc/uptime r]
    gets $f line
    close $f
    return [expr {wide(round(1000*[lindex $line 0]))}]
}

proc p3ila::arm {profile {calibration {}}} {
    if {[info exists ::p3ila::ended] && !$::p3ila::ended} {error "RF runner still active"}
    variable context
    variable current
    variable probes
    variable ltxsha
    set root [dict get $context root]
    set session [dict get $context session]
    set core [dict get $context core]
    set dir [file join $root $profile]
    set base design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/
    set expected [dict create u_ila_ofdm_input_S02_AXIS_ARESETN_1_1 eq1'b1]
    set wanted "WAITING FOR TRIGGER"
    set mapping {}
    if {$calibration ne {}} {
        if {$profile ne "long_narrow"} {error "calibration argument is only used for long_narrow"}
        set mapping [list --calibration [file normalize $calibration]]
    }
    switch -exact -- $profile {
        rehearsal_wait {set pos 0}
        rehearsal_full {
            if {![file isfile [file join $root rehearsal_wait WAIT.json]]} {error "complete A first"}
            set pos 257
            dict set expected u_ila_ofdm_input_S02_AXIS_ARESETN_1_1 eq1'b0
            set wanted FULL
        }
        s4_normal - long_narrow {
            host verify-rehearsals $root $session [dict get $context manager]
            set pos 1024
            dict set expected u_ila_ofdm_input_s00_axis_tdata eq1'b1
            dict set expected u_ila_ofdm_input_s00_axis_tvalid eq1'b1
            if {$profile eq "long_narrow"} {
                set busy [host verified-busy $root $session {*}$mapping]
                if {$busy ni {0 1}} {error "missing confirmed PROCESS polarity"}
                set pos 124000
                dict set expected u_ila_ofdm_input_b0_state_reg_0 "eq1'b$busy"
                dict set expected [join [list $base b0_countSym_reg] {}] eq12'b010001000xxx
                dict set expected [join [list $base b0_countOFDMsyms_reg] {}] eq6'b001101
                dict set expected [join [list $base {b0_countOFDMsyms_reg[6]_0}] {}] eq1'b0
            }
        }
        default {error "unknown ILA profile $profile"}
    }
    if {[file exists $dir]} {error "capture directory already exists: $dir"}
    dict for {name comp} $expected {
        if {![dict exists $probes $name] || ![regexp {^eq([0-9]+)'b} $comp -> width] ||
            [get_property WIDTH [dict get $probes $name]] != $width} {error "probe name/width mismatch: $name"}
    }
    file mkdir $dir
    # Changing profiles is a new arm. An error invalidates the current candidate.
    set current {}
    reset_hw_ila $core
    set controls [dict create CONTROL.DATA_DEPTH 131072 CONTROL.WINDOW_COUNT 1 CONTROL.TRIGGER_CONDITION AND \
        CONTROL.CAPTURE_MODE ALWAYS CONTROL.TRIGGER_POSITION $pos]
    dict for {key value} $controls {set_property $key $value $core}
    dict for {name p} $probes {
        if {![dict exists $expected $name]} {
            set width [get_property WIDTH $p]
            dict set expected $name "eq[set width]'b[string repeat x $width]"
        }
        set_property TRIGGER_COMPARE_VALUE [dict get $expected $name] $p
    }
    set arm_ms [clock milliseconds]
    run_hw_ila $core
    set until [expr {[monoms]+5000}]
    while {[set state [status]] ne $wanted && [monoms] < $until} {pause 100}
    if {$state ne $wanted} {error "$profile after arm: expected $wanted, got $state"}
    dict for {key value} $controls {
        if {[get_property $key $core] ne $value} {error "after arm: $key readback"}
    }
    set fields {}
    dict for {name p} $probes {
        set actual [string tolower [string map {" " ""} [get_property TRIGGER_COMPARE_VALUE $p]]]
        if {$actual ne [dict get $expected $name]} {error "after arm: wrong compare for $name"}
        lappend fields $name [get_property WIDTH $p] $actual
    }
    set core_ids {}
    foreach name {u_ila_ofdm_input u_ila_rx72_s02s03} {
        lappend core_ids [string toupper [get_property CORE_UUID [dict get $context core_handles $name]]]
    }
    host record-arm $root $session $profile [dict get $context manager] [dict get $context target] \
        [dict get $context server_pid] [dict get $context device] $ltxsha {*}$core_ids \
        $arm_ms $state [get_property CONTROL.TRIGGER_POSITION $core] [get_property CONTROL.DATA_DEPTH $core] {*}$fields {*}$mapping
    set current $profile
    puts "$profile $state, [file join $dir ILA_ARM.json]"
}

proc p3ila::observe_wait {} {
    variable current
    variable context
    if {$current ne "rehearsal_wait"} {error "arm rehearsal_wait first"}
    set root [dict get $context root]
    set f [open [file join $root rehearsal_wait STATUS.tsv] {WRONLY CREAT EXCL}]
    set rc [catch {
        puts $f "monotonic_ms\tstatus"
        set start {}
        while {1} {
            set state [status]
            set tick [monoms]
            if {$start eq {}} {set start $tick}
            puts $f "$tick\t$state"
            flush $f
            puts "A [expr {$tick-$start}] ms: $state"
            if {$state ne "WAITING FOR TRIGGER"} {error "A lost WAIT at $tick"}
            if {$tick-$start >= 180000} {break}
            pause [expr {min(20000,max(1,180000-($tick-$start)))}]
        }
    } why opts]
    close $f
    if {$rc} {return -options $opts $why}
    host finish-wait $root
}
