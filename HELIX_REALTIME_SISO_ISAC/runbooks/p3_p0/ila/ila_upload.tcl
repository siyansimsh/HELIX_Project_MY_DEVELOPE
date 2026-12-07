proc p3ila::upload {} {
    if {[info exists ::p3ila::ended] && !$::p3ila::ended} {error "RF runner still active"}
    variable current
    variable context
    if {$current eq {}} {error "no verified arm in this interpreter"}
    set root [dict get $context root]
    set dir [file join $root $current]
    if {$current eq "s4_normal"} {host verify-cleanup $root [dict get $context session]}
    foreach name {UPLOAD.json CAPTURE.csv CAPTURE.ila} {
        if {[file exists [file join $dir $name]]} {error "capture output already exists: $name"}
    }
    if {$current eq "s4_normal" && [info exists ::p3ila::lost_reason] && $::p3ila::lost_reason ne {}} {
        host record-upload $root $current CONNECTION_LOST $::p3ila::lost_reason
        return
    }
    if {[catch {status} state]} {
        host record-upload $root $current STATUS_UNAVAILABLE $state
        error $state
    }
    if {$state eq "FULL"} {
        set data [one [upload_hw_ila_data [dict get $context core]] capture]
        write_hw_ila_data -csv_file [file join $dir CAPTURE.csv] $data
        write_hw_ila_data [file join $dir CAPTURE.ila] $data
    }
    host record-upload $root $current $state
    puts "$current $state, [file join $dir UPLOAD.json]"
}
