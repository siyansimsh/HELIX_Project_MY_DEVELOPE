# Prove D remains high when Q is high. Unknown inputs are treated independently,
# so a favorable result cannot depend on unverified correlations or faults.
namespace eval rf_owner_cone {
    proc pin {name} {
        set p [get_pins -quiet $name]
        if {[llength $p]!=1 || [get_property NAME $p] ne $name} {error "Missing RF owner pin $name"}
        return $p
    }

    proc drivers {pin} {
        return [get_pins -quiet -leaf -of_objects [get_nets -segments -of_objects $pin] -filter {DIRECTION == OUT}]
    }

    proc driver_ref {pin} {
        set driver [drivers $pin]
        if {[llength $driver]!=1} {error "Expected a unique driver on $pin"}
        return [get_property REF_NAME [get_cells -of_objects $driver]]
    }

    proc bit {driver forced_q remaining report} {
        if {[llength $driver]!=1} {return X}
        set name [get_property NAME $driver]
        if {$name eq $forced_q} {return 1}
        set cell [get_cells -of_objects $driver]
        set ref [get_property REF_NAME $cell]
        if {$ref eq "VCC"} {return 1}
        if {$ref eq "GND"} {return 0}
        if {$remaining==0 || ![regexp {^LUT([1-6])$} $ref -> width] ||
            [get_property REF_PIN_NAME $driver] ne "O"} {return X}
        set init [get_property INIT $cell]
        if {![regexp {^([0-9]+)'[hH]([0-9A-Fa-f]+)$} $init -> length hex] || $length != (1<<$width)} {
            error "Unrecognized LUT truth table on $driver: $init"
        }
        set next [expr {$remaining-1}]
        set values {}
        for {set i 0} {$i<$width} {incr i} {
            set tap [drivers [pin $cell/I$i]]
            set value [bit $tap $forced_q $next $report]
            puts $report [join [list input $cell I$i $tap $value] "\t"]
            lappend values $value
        }
        set truth 0x$hex
        set outcomes [dict create]
        for {set address 0} {$address<$length} {incr address} {
            set allowed 1
            for {set i 0} {$i<$width} {incr i} {
                set input [lindex $values $i]
                if {$input ne "X" && (($address>>$i)&1)!=$input} {set allowed 0;break}
            }
            if {$allowed} {dict set outcomes [expr {($truth>>$address)&1}] 1}
        }
        set result [expr {[dict size $outcomes]==1 ? [lindex [dict keys $outcomes] 0] : "X"}]
        puts $report [join [list lut $cell $ref $init $result] "\t"]
        return $result
    }

    proc verify {source expected_clock report} {
        set clk_pin [pin $source/C]
        set ff [get_cells -of_objects $clk_pin]
        set clock [get_clocks -quiet -of_objects $clk_pin]
        if {[llength $ff]!=1 || [get_property REF_NAME $ff] ne "FDRE" ||
            [get_property INIT $ff] ni {0 1'b0 1'h0} || [llength $clock]!=1 ||
            [get_property NAME $clock] ne $expected_clock} {error "RF owner storage or clock changed"}
        foreach property {IS_D_INVERTED IS_R_INVERTED IS_C_INVERTED} {
            if {[get_property -quiet $property $ff] ni {{} 0 false FALSE 1'b0}} {error "RF owner $property changed"}
        }
        set ce [driver_ref [pin $source/CE]]
        set reset [driver_ref [pin $source/R]]
        if {$reset ne "GND" || $ce eq "GND"} {error "RF owner reset/enable changed: $reset/$ce"}
        puts $report [join [list storage $source FDRE INIT0 $expected_clock $reset $ce] "\t"]
        set d [drivers [pin $source/D]]
        set transition [bit $d $source/Q 4 $report]
        puts $report [join [list q_high_implies_d $source/Q $d $transition] "\t"]
        flush $report
        if {$transition ne "1"} {error "Mapped cone did not establish that RF owner D stays high"}
        return [list $ff [pin $source/Q]]
    }
}
