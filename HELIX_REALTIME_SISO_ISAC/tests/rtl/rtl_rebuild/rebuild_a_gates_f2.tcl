# g09 (rebuild A, 2026-11-25): F2 synchronizer constraints actually applied. Inserted by rebuild_a_gates.py
# before the end of rebuild_a_gates.tcl in the work copy.
step batch g09 {
    set f [open F2_CONSTRAINTS.tsv w]
    foreach pin [list $::b/pre_qual_sync0_reg[0]/D $::b/pre_qual_sync0_reg[1]/D $::b/watchdog/ps_qual_release/release_pipe_reg[0]/CLR $::b/watchdog/ps_qual_release/release_pipe_reg[1]/CLR] {
        set p [get_pins -quiet $pin]
        set tp [get_timing_paths -quiet -to $p -max_paths 1 -nworst 1]
        set ig [get_timing_paths -quiet -to $p -max_paths 1 -nworst 1 -user_ignored]
        set use [expr {[llength $tp] ? $tp : $ig}]
        puts $f [join [list $pin [llength $p] [llength $tp] [llength $ig] [get_property -quiet EXCEPTION $use] [get_property -quiet REQUIREMENT $use] [get_property -quiet SLACK $use]] "\t"]
    }
    close $f
}
