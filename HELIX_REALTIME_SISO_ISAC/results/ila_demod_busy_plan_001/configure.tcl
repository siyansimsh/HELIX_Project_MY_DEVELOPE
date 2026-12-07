# Source only defines procedures. The operator supplies scoped hw_ila / hw_probe handles
# after comparing UUIDs, names, widths and MAP with PROBES.tsv on the dedicated target.
namespace eval p3ila {
    proc set_checked {obj key value} {
        set_property $key $value $obj
        set got [get_property $key $obj]
        if {![string equal -nocase [string map {" " ""} $got] [string map {" " ""} $value]]} {
            error "$key readback on $obj: $got (requested $value)"
        }
    }
    proc bits {probe key expected} {
        set w [get_property WIDTH $probe]
        if {$w != [string length $expected]} {error "unexpected width of $probe"}
        set_checked $probe $key "eq${w}'b$expected"
    }
    proc reset_compares {core key} {
        foreach p [get_hw_probes -of_objects $core] {bits $p $key [string repeat x [get_property WIDTH $p]]}
    }
    proc configure {input freq signals {frequency_mode boundaries}} {
        foreach {c depth} [list $input 131072 $freq 16384] {
            if {[get_property CONTROL.DATA_DEPTH $c] != $depth} {error "unexpected depth $c"}
            set_checked $c CONTROL.TRIGGER_CONDITION AND
            reset_compares $c TRIGGER_COMPARE_VALUE
        }
        foreach {c keys} [list $input {ival rst enable busy} $freq {fival fqval frst fenable}] {
            set members [get_hw_probes -of_objects $c]
            foreach k $keys {
                set p [dict get $signals $k]
                if {$p ni $members} {error "$k outside selected core"}
                bits $p TRIGGER_COMPARE_VALUE 1
            }
        }
        set im [dict get $signals imarker]
        set fm [dict get $signals fdata]
        if {$im ni [get_hw_probes -of_objects $input] || $fm ni [get_hw_probes -of_objects $freq]} {
            error "marker outside selected core"
        }
        switch -- [get_property WIDTH $im] {
            1 {bits $im TRIGGER_COMPARE_VALUE 1}
            32 {bits $im TRIGGER_COMPARE_VALUE "[string repeat x 31]1"}
            default {error "identify physical port 0 bit 0"}
        }
        set marker "[string repeat x 15]1[string repeat x 15]1"
        bits $fm TRIGGER_COMPARE_VALUE $marker
        set_checked $input CONTROL.CAPTURE_MODE ALWAYS
        set_checked $input CONTROL.TRIGGER_POSITION 124000
        set_checked $freq CONTROL.TRIGGER_POSITION 0
        set_checked $freq CONTROL.CAPTURE_MODE BASIC
        set_checked $freq CONTROL.CAPTURE_CONDITION OR
        reset_compares $freq CAPTURE_COMPARE_VALUE
        if {$frequency_mode eq "boundaries"} {
            bits $fm CAPTURE_COMPARE_VALUE $marker
            set list_keys {filast fqlast}
        } elseif {$frequency_mode eq "grid"} {
            set list_keys {fival fqval}
        } else {error "choose boundaries or grid"}
        foreach k $list_keys {
            set p [dict get $signals $k]
            if {$p ni [get_hw_probes -of_objects $freq]} {error "$k outside frequency core"}
            bits $p CAPTURE_COMPARE_VALUE 1
        }
    }
}
