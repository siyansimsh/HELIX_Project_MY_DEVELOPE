# Compare the proposed observation point at the integration step and after route.
set_param general.maxThreads 2
lassign $argv linked routed out
set tx design_1_i/tx_blocks/TxUpsampleIFS_5G_IP_0
proc audit_pin {f p} {
    set pin [get_pins -quiet $p]
    if {[llength $pin] != 1} {puts $f [join [list $p ABSENT {} {} {}] "\t"]; return}
    foreach side {upper lower both} {
        set nets [get_nets -quiet -boundary_type $side -of_objects $pin]
        set segs {}
        if {[llength $nets]} {set segs [get_nets -segments $nets]}
        set drivers {}
        if {[llength $segs]} {set drivers [get_pins -quiet -leaf -of_objects $segs -filter {DIRECTION == OUT}]}
        set leaves {}
        foreach driver $drivers {
            lappend leaves [list [get_property REF_NAME [get_cells -of_objects $driver]] $driver]
        }
        puts $f [join [list $p $side $nets $leaves $segs] "\t"]
    }
}
foreach {tag checkpoint} [list linked $linked routed $routed] {
    open_checkpoint $checkpoint
    set f [open [file join $out ${tag}_valid.tsv] {WRONLY CREAT EXCL}]
    puts $f "pin\tboundary_side\tlocal_nets\tleaf_drivers\tsegments"
    foreach rel {m00_axis_tvalid U0/m00_axis_tvalid U0/B2/validOut U0/p3_events/out_valid U0/B2/FIR_BLOCK_REAL/m_axis_data_tvalid} {
        audit_pin $f $tx/$rel
    }
    audit_pin $f design_1_i/usp_rf_data_converter_0/s00_axis_tvalid
    close $f
    close_design
}
