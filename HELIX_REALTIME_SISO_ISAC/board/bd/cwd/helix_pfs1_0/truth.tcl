proc pin {s} {return [rf_owner_cone::pin $s]}
proc save {f txt} {set fd [open $f w];puts $fd $txt;close $fd}
proc lut_function {out names} {
    set i [lsearch -exact $names $out]
    if {$i>=0} {
        set bits 0
        for {set x 0} {$x<64} {incr x} {if {($x>>$i)&1} {set bits [expr {$bits | (1<<$x)}]}}
        return $bits
    }
    set c [get_cells -of_objects $out];set ref [get_property REF_NAME $c]
    if {![regexp {^LUT([1-6])$} $ref -> w] || [get_property REF_PIN_NAME $out] ne {O}} {error "Unmodeled CLR input $out ($ref)"}
    set init [get_property INIT $c];regexp {'h([a-fA-F0-9]+)$} $init -> h;set truth 0x$h
    set inputs {}
    for {set k 0} {$k<$w} {incr k} {
        if {[get_property -quiet IS_I${k}_INVERTED $c] ni {{} 0 1'b0}} {error "Inverted LUT pin $c/I$k"}
        lappend inputs [lut_function [rf_owner_cone::drivers [pin $c/I$k]] $names]
    }
    set bits 0
    for {set x 0} {$x<64} {incr x} {
        set addr 0;set j 0;foreach b $inputs {set addr [expr {$addr | ((($b>>$x)&1)<<$j)}];incr j}
        set bits [expr {$bits | ((($truth>>$addr)&1)<<$x)}]
    }
    return $bits
}
