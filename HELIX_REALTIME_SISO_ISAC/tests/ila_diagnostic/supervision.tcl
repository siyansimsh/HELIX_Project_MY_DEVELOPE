# Run the real Tcl supervisor with finite child processes and no connection to any device.
if {[lindex $argv 0] eq "child"} {
    lassign [lrange $argv 1 end] action root scenario
    if {$action eq "authorize"} {
        if {$scenario eq "declined"} {exit 3}
        puts "offline questionnaire"
    } else {
        if {$scenario eq "startup_failure"} {exit 127}
        set f [open [file join $root STARTED] {WRONLY CREAT EXCL}]
        close $f
        if {$scenario eq "lost"} {
            set i 0
            while {![file exists [file join $root S4 STOP_REQUEST.json]] && $i < 40} {after 50; incr i}
            if {$i>=40} {error "missing STOP"}
        }
        if {$scenario in {fault lost}} {exit 2}
    }
    exit
}
set parent [file normalize [lindex $argv 0]]
set self [file normalize [info script]]
source [file join [file dirname $self] ../../runbooks/p3_p0/ila/field.tcl]
foreach command {arm status host_command host upload} {rename p3ila::$command p3ila::actual_$command}
proc p3ila::arm {profile} {if {$profile ne "s4_normal"} {error "unexpected profile"}}
proc p3ila::status {} {
    incr ::reads
    if {$::scenario eq "lost" && $::reads>=2} {error "test disconnected target"}
    return "WAITING FOR TRIGGER"
}
proc p3ila::host_command {action root session} {
    return [list [info nameofexecutable] $::self child $action $root $::scenario]
}
proc p3ila::host {action args} {
    if {$action ne "verify-cleanup"} {error "unexpected host call"}
    set ::cleanup 1
    if {$::scenario in {bad_cleanup startup_failure}} {error "missing terminal cleanup proof"}
}
proc p3ila::upload {} {
    if {!$::cleanup} {error "export before cleanup validation"}
    set ::exported 1
}
foreach scenario {complete fault lost bad_cleanup declined startup_failure} {
    set root [file join $parent $scenario]
    file mkdir [file join $root S4]
    set p3ila::context [dict create root $root session OFFLINE server_pid [pid]]
    set cleanup 0
    set exported 0
    set reads 0
    set errorflag [catch {p3ila::s4} why]
    if {$errorflag!=($scenario ne "complete") ||
        ([file exists [file join $root STARTED]] != ($scenario ni {declined startup_failure})) ||
        ($exported != ($scenario in {complete fault lost})) ||
        ([file exists [file join $root S4 STOP_REQUEST.json]] != ($scenario eq "lost"))} {
        error "$scenario failed: $errorflag $why / exported=$exported"
    }
    if {$scenario eq "startup_failure" && ![string match "*without a consumption marker or native claim*" $why]} {
        error "unclaimed startup failure was masked: $why"
    }
    puts "PASS $scenario"
}
