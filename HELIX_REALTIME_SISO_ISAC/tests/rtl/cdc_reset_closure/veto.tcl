# Sourced by eco.tcl on the selected routed design.
set owner design_1_i/tx_blocks/helix_tx_owner_0/inst
config_timing_analysis -enable_preset_clear_arcs true

# ---- Item 5: CTRL owner fault -> veto latch PRE->Q -> 44 TX RAM enables and published_reg D/CE/R ----
set src [pin1 $owner/ctrl_owner_fault_reg/C]
set latchq [pin1 $owner/ctrl_write_veto_latch/Q]
set mems [get_cells -hier -filter {REF_NAME =~ RAMB* && NAME =~ */helix_tx_owner_0/inst/buffer/*}]
set ram {}
foreach mem $mems {
    foreach pin [get_pins -quiet -of_objects $mem -filter {REF_PIN_NAME =~ WEA* || REF_PIN_NAME == ENARDEN}] {
        set d [netends $pin OUT]
        if {![llength $d]} continue
        if {[get_property -quiet REF_NAME [get_cells -quiet -of_objects $d]] in {GND VCC}} continue
        lappend ram $pin
    }
}
set pub {}
foreach index {0 1} {foreach role {D CE R} {lappend pub [pin1 [format {%s/buffer/published_reg[%d]/%s} $owner $index $role]]}}
set f [stream VETO_RAM.tsv {corner mode group target timed_paths kind slack data_ps start}]
set s [stream VETO_SCOPE.tsv {item value}]
emit $s rams [llength $mems]
emit $s ram_enable_pins [llength $ram]
emit $s latch_pre_driver [netends [pin1 $owner/ctrl_write_veto_latch/PRE] OUT]
emit $s latch_c_driver [netends [pin1 $owner/ctrl_write_veto_latch/C] OUT]
close $s
foreach corner {Slow Fast} {
    set other [expr {$corner eq "Slow" ? "Fast" : "Slow"}]
    config_timing_corners -corner $corner -delay_type min_max
    config_timing_corners -corner $other -delay_type none
    foreach mode {max min} {
        foreach {group pins} [list ram $ram publish $pub] {
            set n [llength $pins]
            set found [dict create]
            # Vivado 2022.2 get_timing_paths has no -unconstrained option (rtl_rebuild_004 failure).
            foreach {kind extra} {timed {} user_ignored -user_ignored} {
                foreach p [get_timing_paths -quiet -from $src -through $latchq -to [get_pins $pins] -delay_type $mode -max_paths $n -nworst 1 {*}$extra] {
                    set e [get_property ENDPOINT_PIN $p]
                    if {[dict exists $found $e]} continue
                    dict set found $e 1
                    emit $f $corner $mode $group $e 1 $kind [get_property SLACK $p] [expr {round(1000*[get_property DATAPATH_DELAY $p])}] [get_property STARTPOINT_PIN $p]
                }
            }
            foreach t $pins {if {![dict exists $found $t]} {emit $f $corner $mode $group $t 0 none {} {} {}}}
        }
    }
}
close $f
# Full reports of the slow-corner worst max and fast-corner best min (timed, else user_ignored).
foreach {corner other mode file} {Slow Fast max VETO_RAM_slow_max.rpt Fast Slow min VETO_RAM_fast_min.rpt} {
    config_timing_corners -corner $corner -delay_type min_max
    config_timing_corners -corner $other -delay_type none
    set p [get_timing_paths -quiet -from $src -through $latchq -to [get_pins $ram] -delay_type $mode -max_paths 1]
    if {![llength $p]} {set p [get_timing_paths -quiet -from $src -through $latchq -to [get_pins $ram] -delay_type $mode -max_paths 1 -user_ignored]}
    if {[llength $p]} {report_timing -of_objects $p -input_pins -path_type full_clock_expanded -file $file}
}
config_timing_corners -corner Slow -delay_type min_max
config_timing_corners -corner Fast -delay_type min_max
config_timing_analysis -enable_preset_clear_arcs false

# ---- Item 6a: polarity of section C (and E) ----
set f [stream EXCEPTION_CHECKS.tsv {check direction mode timed ignored}]
set fault [get_cells $owner/ctrl_owner_fault_reg]
set pfs [list [pin1 design_1_i/helix_pfs1_0/inst/stop_boundary/startup_fault_event_reg/PRE] [pin1 design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/request_event_reg/PRE]]
foreach t $pfs {
    foreach dir {rise fall} {
        foreach mode {max min} {
            set a [list -from $fault -${dir}_to $t -delay_type $mode -max_paths 4 -nworst 4]
            emit $f "C:$t" $dir $mode [llength [get_timing_paths -quiet {*}$a]] [llength [get_timing_paths -quiet {*}$a -user_ignored]]
        }
    }
}
foreach t [list [pin1 design_1_i/helix_hpm1_control_0/inst/bridge/ctrl_reset_event_reg/PRE] \
                [pin1 design_1_i/stream_manager_0/inst/rx_fifo_restart/stop/rf_stop_latch/PRE]] {
    foreach mode {max min} {
        set a [list -to $t -delay_type $mode -max_paths 4 -nworst 4]
        emit $f "PRE:$t" any $mode [llength [get_timing_paths -quiet {*}$a]] [llength [get_timing_paths -quiet {*}$a -user_ignored]]
    }
}
close $f
set f [open C_LOGIC.tsv w]
foreach p [get_timing_paths -quiet -from $fault -to $pfs -max_paths 4 -nworst 2 -user_ignored] {
    puts $f "[get_property STARTPOINT_PIN $p]\t[get_property ENDPOINT_PIN $p]\t[get_property LOGIC_LEVELS $p]"
}
foreach t $pfs {
    foreach c [all_fanin -flat -only_cells -to $t] {
        if {[string match LUT* [get_property REF_NAME $c]]} {puts $f "lut\t$t\t$c\t[get_property REF_NAME $c]\t[get_property INIT $c]"}
    }
}
close $f

# ---- Item 6b: manager fifo_restart variant actually mounted ----
set f [open MANAGER_RESTART_CELLS.tsv w]
foreach c [lsort [get_cells -hier -filter {NAME =~ design_1_i/stream_manager_0/inst/rx_fifo_restart/stop/* && IS_PRIMITIVE}]] {
    puts $f [join [list $c [get_property REF_NAME $c]] "\t"]
}
close $f

# ---- Item 6c / 8: actual clocks of every CDC endpoint listed in CDC.rpt ----
set fd [open CDC.rpt r]; set text [read $fd]; close $fd
set f [stream CDC_ENDPOINT_CLOCKS.tsv {pin clock}]
set seen [dict create]
foreach tok [regexp -all -inline {design_1_i/\S+/[A-Z]+[A-Z0-9]*(?:\[\d+\])?} $text] {
    if {[dict exists $seen $tok]} continue
    dict set seen $tok 1
    set p [get_pins -quiet $tok]
    if {[llength $p]!=1 || [get_property DIRECTION $p] ne "IN"} continue
    set cell [get_cells -of_objects $p]
    set ck [get_pins -quiet -of_objects $cell -filter {IS_CLOCK}]
    emit $f $tok [lsort -unique [get_clocks -quiet -of_objects $ck]]
}
close $f
