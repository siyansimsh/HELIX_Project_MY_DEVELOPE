# Load once using vivado_host.sh -mode tcl -source .../field.tcl.
foreach file {ila_discover.tcl ila_status.tcl ila_arm.tcl ila_upload.tcl} {
    source [file join [file dirname [info script]] $file]
}

proc p3ila::rehearse {} {
    arm rehearsal_wait
    observe_wait
    arm rehearsal_full
    upload
    variable context
    host verify-rehearsals [dict get $context root] [dict get $context session] [dict get $context manager]
    puts "Zero RF A and E passed on this connection."
}

proc p3ila::read_runner {channel} {
    while {[gets $channel line] >= 0} {puts $line}
    if {[eof $channel]} {
        fileevent $channel readable {}
        set ::p3ila::ended 1
    }
}

proc p3ila::request_stop {root reason} {
    puts stderr "ILA session STOP: $reason"
    set run [file join $root S4]
    file mkdir $run
    set path [file join $run STOP_REQUEST.json]
    if {![file exists $path]} {
        set f [open $path {WRONLY CREAT EXCL}]
        puts $f {{"reason":"ILA_CONNECTION_OR_STATUS_LOST"}}
        close $f
    }
}

proc p3ila::monitor {root} {
    if {$::p3ila::ended} {return}
    # The trigger may legitimately be waiting, collecting post-trigger samples,
    # or full. An empty/stale core is not a valid observation.
    set ok [catch {
        set state [string toupper [status]]
        if {$state ne "WAITING FOR TRIGGER" && $state ne "FULL" &&
            ![string match "*POST*TRIGGER*" $state] && ![string match "*CAPTURING*" $state]} {
            error "unexpected ILA status $state"
        }
        if {![file exists /proc/[dict get $::p3ila::context server_pid]]} {error "private server exited"}
    } why]
    if {$ok} {
        set ::p3ila::lost_reason $why
        request_stop $root $why
        return
    }
    set ::p3ila::poll_timer [after 500 [list p3ila::monitor $root]]
}

proc p3ila::s4 {} {
    variable context
    variable ended
    variable poll_timer
    variable lost_reason
    set root [dict get $context root]
    set session [dict get $context session]
    arm s4_normal
    exec {*}[host_command authorize $root $session] <@stdin >@stdout 2>@stderr
    if {[status] ne "WAITING FOR TRIGGER"} {error "no RF launch: S4 left WAIT during authorization"}
    set channel [open [list | {*}[host_command run $root $session] 2>@1] r]
    fconfigure $channel -blocking 0 -buffering line
    set ended 0
    set lost_reason {}
    set poll_timer {}
    fileevent $channel readable [list p3ila::read_runner $channel]
    set interrupted [catch {
        monitor $root
        if {!$ended} {vwait ::p3ila::ended}
    } wait_error]
    if {$interrupted} {
        request_stop $root $wait_error
        if {!$ended} {vwait ::p3ila::ended}
    }
    if {$poll_timer ne {}} {after cancel $poll_timer}
    fconfigure $channel -blocking 1
    set child_error [catch {close $channel} why]
    # A diagnostic fault is often the desired trace. Verify terminal cleanup
    # before exporting, including when the runner returned a nonzero code.
    if {[catch {host verify-cleanup $root $session} cleanup_error options]} {
        if {$child_error && ![file exists [file join $root RF_AUTH.json.consumed]] &&
            ![file exists [file join $root S4 p3_run AUTHORIZATION_CLAIM.json]]} {
            error "RF runner exited without a consumption marker or native claim. See runner output above. Use a new run-id and authorization."
        }
        return -options $options $cleanup_error
    }
    set until [expr {[monoms]+5000}]
    while {$lost_reason eq {} && [monoms] < $until} {
        if {[catch {status} state]} {set lost_reason $state; break}
        if {![string match -nocase "*POST*TRIGGER*" $state] && ![string match -nocase "*CAPTURING*" $state]} {break}
        pause 100
    }
    upload
    if {$lost_reason ne {}} {error "capture continuity lost: $lost_reason"}
    if {$interrupted} {error $wait_error}
    if {$child_error} {error "RF runner ended with error; capture outcome recorded: $why"}
}

proc p3ila::finish {} {
    variable context
    if {[info exists ::p3ila::ended] && !$::p3ila::ended} {error "RF runner still active"}
    close_hw_target [dict get $context target_handle]
    disconnect_hw_server [dict get $context server_handle]
    close_hw_manager
    set context {}
}
