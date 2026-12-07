array set props {}
set prob(in) {im iv rs en bu unused}
set prob(fr) {fm fv qv fs fe fl ql}
proc get_hw_probes {flag obj} {global prob;return $prob($obj)}
proc get_property {key obj} {
    global props
    if {$key eq "WIDTH"} {return [expr {$obj in {fm bus} ? 32 : 1}]}
    if {$key eq "CONTROL.DATA_DEPTH"} {return [expr {$obj eq "in" ? 131072 : 16384}]}
    return $props($obj,$key)
}
proc set_property {key v obj} {global props;set props($obj,$key) $v}
source [file join [file dirname [info script]] configure.tcl]
set d {imarker im ival iv rst rs enable en busy bu fdata fm fival fv fqval qv frst fs fenable fe filast fl fqlast ql}
foreach mode {grid boundaries} {
    p3ila::configure in fr $d $mode
    if {$props(im,TRIGGER_COMPARE_VALUE) ne "eq1'b1" || $props(fm,TRIGGER_COMPARE_VALUE) ne "eq32'bxxxxxxxxxxxxxxx1xxxxxxxxxxxxxxx1"} {error bad-marker}
}
if {![catch {p3ila::configure in fr [dict replace $d imarker fm]}]} {error bad-core-accepted}
lappend prob(in) bus
p3ila::configure in fr [dict replace $d imarker bus]
if {$props(bus,TRIGGER_COMPARE_VALUE) ne "eq32'bxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx1"} {error bad-full-marker}
puts "Tcl mock PASS: grid, boundaries, scalar marker, double marker, cross-core rejection"
