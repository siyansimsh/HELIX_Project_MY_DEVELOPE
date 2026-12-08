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

# Shared by preflight and arm. No hardware or filesystem mutation.
proc p3ila::profile_settings {profile busy} {
    variable probes
    set base design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/
    set expected {}
    set wanted "WAITING FOR TRIGGER"
    switch -exact -- $profile {
        rehearsal_wait {
            set pos 0
            dict set expected u_ila_ofdm_input_s00_axis_tvalid eq1'b1
        }
        rehearsal_full {
            set pos 257
            dict set expected u_ila_ofdm_input_s00_axis_tvalid eq1'b0
            set wanted FULL
        }
        s4_normal - long_narrow {
            set pos 1024
            dict set expected u_ila_ofdm_input_S02_AXIS_ARESETN_1_1 eq1'b1
            dict set expected u_ila_ofdm_input_s00_axis_tdata eq1'b1
            dict set expected u_ila_ofdm_input_s00_axis_tvalid eq1'b1
            if {$profile eq "long_narrow"} {
                set pos 124000
                dict set expected u_ila_ofdm_input_b0_state_reg_0 "eq1'b$busy"
                dict set expected [join [list $base b0_countSym_reg] {}] eq12'b010001000xxx
                dict set expected [join [list $base b0_countOFDMsyms_reg] {}] eq6'b001101
                dict set expected [join [list $base {b0_countOFDMsyms_reg[6]_0}] {}] eq1'b0
            }
        }
        default {error "unknown ILA profile $profile"}
    }
    dict for {name comp} $expected {
        if {![dict exists $probes $name] || ![regexp {^eq([0-9]+)'b} $comp -> width] ||
            [get_property WIDTH [dict get $probes $name]] != $width} {error "probe name/width mismatch: $name"}
    }
    set controls [dict create CONTROL.DATA_DEPTH 131072 CONTROL.WINDOW_COUNT 1 CONTROL.TRIGGER_CONDITION AND \
        CONTROL.CAPTURE_MODE ALWAYS CONTROL.TRIGGER_POSITION $pos]
    dict for {name p} $probes {
        if {![dict exists $expected $name]} {
            set width [get_property WIDTH $p]
            dict set expected $name "eq${width}'b[string repeat x $width]"
        }
    }
    return [list $controls $expected $wanted]
}

proc p3ila::property_rows {profile controls expected display} {
    variable context
    variable probes
    set core [dict get $context core]
    set properties {}
    dict for {key value} $controls {lappend properties [list $core $key $value]}
    dict for {name value} $expected {
        lappend properties [list [dict get $probes $name] TRIGGER_COMPARE_VALUE $value]
    }
    set writes {}
    set mismatches {}
    foreach row $properties {
        lassign $row obj key value
        set report [report_property -return_string -all $obj $key]
        set flags {}
        foreach line [split $report "\n"] {
            if {[regexp -nocase {^\s*(\S+)\s+\S+\s+(true|false)\M} $line -> property flag]
                && $property eq $key} {lappend flags [string tolower $flag]}
        }
        if {[llength $flags]!=1} {error "$profile: no unique Read-only flag for $obj $key: $report"}
        set actual [get_property $key $obj]
        set read_only [lindex $flags 0]
        # This discovered input core rejected CAPTURE_MODE writes on 12/08 (44-156).
        set verify [expr {$read_only || $key eq "CONTROL.CAPTURE_MODE"}]
        if {$display} {
            puts [join [list $profile $obj $key $read_only $actual $value [expr {$verify ? "VERIFY" : "WRITE"}]] "\t"]
        }
        if {!$verify} {
            lappend writes $row
        } else {
            if {$key eq "TRIGGER_COMPARE_VALUE"} {set actual [string tolower [string map {" " ""} $actual]]}
            if {$value eq "eq1'b<PROCESS>"} {
                if {$actual in {"eq1'b0" "eq1'b1"}} {continue}
            }
            if {$actual ne $value} {lappend mismatches "$obj $key is read-only: expected $value, got $actual"}
        }
    }
    if {[llength $mismatches]} {error "$profile: [join $mismatches {; }]"}
    return $writes
}

proc p3ila::dryrun {{profile all} {calibration {}}} {
    variable context
    if {$context eq {}} {error "discover first"}
    if {[info exists ::p3ila::ended] && !$::p3ila::ended} {error "RF runner still active"}
    host_selfcheck
    set profiles [expr {$profile eq "all" ? {rehearsal_wait rehearsal_full s4_normal long_narrow} : [list $profile]}]
    if {$calibration ne {} && "long_narrow" ni $profiles} {error "calibration is only used for long_narrow"}
    puts "profile\tobject\tproperty\treported_read_only\tcurrent\trequired\taction"
    foreach name $profiles {
        set busy <PROCESS>
        if {$name eq "long_narrow"} {
            set root [dict get $context root]
            if {$calibration ne {} || [file isfile [file join $root CALIBRATION.json]]} {
                set mapping {}
                if {$calibration ne {}} {set mapping [list --calibration [file normalize $calibration]]}
                set busy [host verified-busy $root [dict get $context session] {*}$mapping]
                if {$busy ni {0 1}} {error "missing confirmed PROCESS polarity"}
            } else {
                puts "long_narrow: <PROCESS> = 0 or 1 from verified calibration; exact p6 value pending"
            }
        }
        lassign [profile_settings $name $busy] controls expected wanted
        property_rows $name $controls $expected 1
    }
}

proc p3ila::expect_status {stage wanted} {
    set until [expr {[monoms]+5000}]
    while {[set state [status]] ne $wanted && [monoms] < $until} {pause 100}
    if {$state ne $wanted} {error "$stage: expected $wanted, got $state"}
    return $state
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
    set mapping {}
    set busy {}
    if {$calibration ne {}} {
        if {$profile ne "long_narrow"} {error "calibration argument is only used for long_narrow"}
        set mapping [list --calibration [file normalize $calibration]]
    }
    if {$profile eq "rehearsal_full"} {
        puts [host check-e-prearm $root $session [dict get $context manager]]
    }
    if {$profile in {s4_normal long_narrow}} {host verify-rehearsals $root $session [dict get $context manager]}
    if {$profile eq "long_narrow"} {
        set busy [host verified-busy $root $session {*}$mapping]
        if {$busy ni {0 1}} {error "missing confirmed PROCESS polarity"}
    }
    if {[file exists $dir]} {error "capture directory already exists: $dir"}
    lassign [profile_settings $profile $busy] controls expected wanted
    property_rows $profile $controls $expected 0
    if {$profile eq "rehearsal_wait" && [status] ne "IDLE"} {error "A pre-arm snapshot requires an idle input ILA"}
    file mkdir $dir
    set current {}
    reset_hw_ila $core
    # Reset may have changed values. Check all fixed requirements before writing any setting.
    foreach row [property_rows $profile $controls $expected 0] {
        lassign $row obj key value
        set_property $key $value $obj
    }
    if {$profile eq "rehearsal_wait"} {
        # ILA compare readback is configuration. Sample the input on this connection before the WAIT arm.
        run_hw_ila -trigger_now $core
        expect_status "A pre-arm snapshot" FULL
        set data [one [upload_hw_ila_data $core] prearm_capture]
        write_hw_ila_data -csv_file [file join $dir PREARM.csv] $data
        puts [host check-prearm-tvalid $root]
    }
    set arm_ms [clock milliseconds]
    run_hw_ila $core
    set state [expect_status "$profile after arm" $wanted]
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
