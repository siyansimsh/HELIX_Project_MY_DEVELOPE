# One read-only open of rebuild-A final.dcp c213540a (nothing written back) for the rebuild-B plan (2026-12-01).
# Copy of dcp_survey.tcl bound to A: third waiver file (rebuild_a_cdc_waivers.xdc), thread cap argument,
# and the txoutclkpcs_out[0] candidate in both directions (a07, a08, probe p13).
#  a. TIMING-7: every rxoutclk_out[0] <-> txoutclk_out[0] crossing and whether it is synchronized
#  b. large exceptions: re-evaluate every exception of EFFECTIVE.xdc in its own current_instance scope
#     (objects only; nothing is applied), and the paths each one covers with their clocks
#  c. TIMING-2/4: the MTS clk_wiz clk_in1 primary clock vs pl_clk_122m88
# Phase 1 probes each command form once (required ones stop the batch on ERR); phase 2 runs the batch.
lassign $argv dcp waiver7 waivers20 waivers_a effective only threads
# only: optional comma list of batch step ids (e.g. a03,b02); empty runs the whole batch (survey_002, 2026-11-25)
set ::only [split $only ,]
set_param general.maxThreads $threads
open_checkpoint $dcp
set log [open STEPS.tsv w]
puts $log "phase\tid\tstatus\tdetail"
proc step {phase id script} {
    global log
    if {$phase eq "batch" && [llength $::only] && $id ni $::only} {return 0}
    set rc [catch {uplevel #0 $script} msg]
    regsub -all {[\t\n]} [string range $msg 0 300] { } msg
    puts $log "$phase\t$id\t[expr {$rc ? "ERR" : "OK"}]\t$msg"; flush $log
    return $rc
}
proc stream {file header} {set f [open $file w]; puts $f [join $header "\t"]; return $f}
proc emit {f args} {puts $f [join $args "\t"]}
proc clk1 {name} {
    set c [get_clocks -quiet $name]
    if {[llength $c] != 1} {error "clock $name: [llength $c] matches"}
    return $c
}
proc path_rows {f tag paths} {
    foreach p $paths {
        set ep [get_property ENDPOINT_PIN $p]
        set ec [get_cells -quiet -of_objects [get_pins -quiet $ep]]
        set nxt {}
        if {[llength $ec] == 1 && [get_property -quiet IS_SEQUENTIAL $ec] eq "1"} {
            # second stage: a register on the same clock with ASYNC_REG fed directly by Q
            foreach l [get_pins -quiet -leaf -filter {DIRECTION == IN} -of_objects [get_nets -quiet -of_objects [get_pins -quiet -of_objects $ec -filter {REF_PIN_NAME == Q}]]] {
                set lc [get_cells -of_objects $l]
                if {[get_property -quiet ASYNC_REG $lc] eq "1"} {lappend nxt $lc}
            }
        }
        emit $f $tag [get_property STARTPOINT_PIN $p] $ep [get_property STARTPOINT_CLOCK $p] [get_property ENDPOINT_CLOCK $p] \
            [get_property SLACK $p] [get_property DATAPATH_DELAY $p] [get_property -quiet EXCEPTION $p] \
            [expr {[llength $ec] == 1 ? [get_property REF_NAME $ec] : {}}] [expr {[llength $ec] == 1 ? [get_property -quiet ASYNC_REG $ec] : {}}] [llength $nxt]
    }
}
# Exception recorder: parse the options of one exception command and evaluate its objects only.
proc exc_spec {cmd argl} {
    set spec {}; set flags {}; set value {}
    for {set i 0} {$i < [llength $argl]} {incr i} {
        set a [lindex $argl $i]
        if {$a in {-from -rise_from -fall_from -to -rise_to -fall_to -through -rise_through -fall_through}} {
            lappend spec $a [lindex $argl [incr i]]
        } elseif {[string match -* $a]} {
            lappend flags $a
        } else {
            set value $a
        }
    }
    return [list $spec $flags $value]
}
proc rec_exc {cmd args} {
    global recf pathf excn
    incr excn
    lassign [exc_spec $cmd $args] spec flags value
    set counts {}
    foreach {o objs} $spec {lappend counts "$o=[llength $objs]"}
    set dt max
    if {"-hold" in $flags && "-setup" ni $flags} {set dt min}
    if {$cmd eq "set_min_delay"} {set dt min}
    set extra [expr {$cmd eq "set_false_path" ? {-user_ignored} : {}}]
    set paths [get_timing_paths -quiet {*}$spec -delay_type $dt -max_paths 2000 -nworst 1 {*}$extra]
    set eps [dict create]; set pairs [dict create]; set same 0; set worst {}; set maxdp 0
    foreach p $paths {
        dict set eps [get_property ENDPOINT_PIN $p] 1
        set sc [get_property STARTPOINT_CLOCK $p]; set ec [get_property ENDPOINT_CLOCK $p]
        dict incr pairs "$sc>$ec"
        if {$sc ne "" && $sc eq $ec} {incr same; set d [get_property DATAPATH_DELAY $p]; if {$d ne "" && $d > $maxdp} {set maxdp $d}}
        set s [get_property SLACK $p]
        if {$s ne "" && ($worst eq "" || $s < $worst)} {set worst $s}
    }
    emit $recf $excn [current_instance -quiet .] $cmd [join $flags { }] $value [join $counts { }] [llength $paths] [dict size $eps] \
        $same $maxdp $worst [join [lmap_pairs $pairs] { }]
    if {[dict size $eps] >= 300 || $same > 0} {path_rows $pathf "exc$excn" $paths}
}
proc lmap_pairs {d} {set out {}; foreach {k v} $d {lappend out "$k:$v"}; return $out}

set rx {rxoutclk_out[0]}; set tx {txoutclk_out[0]}; set pcs {txoutclkpcs_out[0]}
set mts design_1_i/MTS_Block/clk_wiz_0/inst
set bad 0
# ---- phase 1: probes (required) ----
incr bad [step probe p01 {llength [list [clk1 $rx] [clk1 $tx] [clk1 pl_clk_122m88]]}]
incr bad [step probe p02 {get_clocks -of_objects [get_pins $mts/clk_in1]}]
incr bad [step probe p03 {llength [get_timing_paths -quiet -from [clk1 $rx] -to [clk1 $tx] -max_paths 5 -nworst 1]}]
incr bad [step probe p04 {llength [get_timing_paths -quiet -from [clk1 $rx] -to [clk1 $tx] -max_paths 5 -nworst 1 -user_ignored]}]
incr bad [step probe p05 {set f [open PROBE_PATHS.tsv w]; path_rows $f probe [get_timing_paths -quiet -from [clk1 $tx] -to [clk1 $rx] -max_paths 50 -nworst 1]; path_rows $f probe_ign [get_timing_paths -quiet -from [clk1 $rx] -to [clk1 $tx] -max_paths 50 -nworst 1 -user_ignored]; close $f}]
incr bad [step probe p06 {report_clock_interaction -delay_type min_max -file PROBE_CLKINT.rpt}]
incr bad [step probe p07 {report_clocks -file PROBE_CLOCKS.rpt}]
incr bad [step probe p08 {llength [all_registers -clock [clk1 pl_clk_122m88]]}]
incr bad [step probe p09 {read_xdc -unmanaged $waiver7; read_xdc -unmanaged $waivers20; read_xdc -unmanaged $waivers_a; llength [get_waivers -quiet]}]
incr bad [step probe p10 {report_cdc -from [clk1 $rx] -to [clk1 $tx] -details -file PROBE_CDC.rpt}]
incr bad [step probe p11 {
    set ::recf [open PROBE_EXC.tsv w]; set ::pathf [open PROBE_EXC_PATHS.tsv w]; set ::excn 0
    current_instance -quiet design_1_i/eth_dma_internal/axi_smc/inst/clk_map/psr_aclk/U0
    rec_exc set_false_path -to [get_pins -hier *cdc_to*/D]
    current_instance -quiet
    close $::recf; close $::pathf; set ::excn}]
incr bad [step probe p13 {llength [list [clk1 $pcs]]}]
incr bad [step probe p12 {llength [get_pins -quiet -of_objects [get_cells -quiet design_1_i/MTS_Block] -filter {DIRECTION == OUT}]}]
# optional forms (logged; do not stop the batch)
step probe o01 {report_exceptions -file PROBE_EXC_DEFAULT.rpt}
step probe o02 {report_exceptions -write_valid_exceptions -file PROBE_EXC_VALID.xdc}
if {$bad} {close $log; close_design; puts FAIL_PROBE_STOPPED_BEFORE_BATCH; exit 1}

# ---- phase 2: batch ----
# (a) TIMING-7
step batch a01 {
    set f [stream CLOCK_PROPS.tsv {clock period is_generated master source_pins registers}]
    foreach c [get_clocks] {
        emit $f $c [get_property PERIOD $c] [get_property IS_GENERATED $c] [get_property -quiet MASTER_CLOCK $c] \
            [join [get_property -quiet SOURCE_PINS $c] { }] [llength [all_registers -quiet -clock $c]]
    }
    close $f
}
step batch a02 {report_clock_interaction -delay_type min_max -file CLKINT.rpt}
step batch a03 {
    set f [stream GT_CROSSINGS.tsv {tag start end start_clock end_clock slack datapath exception end_ref end_async_reg next_async_stages}]
    foreach {a b} [list $rx $tx $tx $rx] {
        path_rows $f "timed:$a>$b" [get_timing_paths -quiet -from [clk1 $a] -to [clk1 $b] -max_paths 5000 -nworst 1]
        path_rows $f "ignored:$a>$b" [get_timing_paths -quiet -from [clk1 $a] -to [clk1 $b] -max_paths 5000 -nworst 1 -user_ignored]
    }
    close $f
}
step batch a04 {report_cdc -from [clk1 $rx] -to [clk1 $tx] -details -file CDC_RX2TX.rpt}
step batch a05 {report_cdc -from [clk1 $tx] -to [clk1 $rx] -details -file CDC_TX2RX.rpt}
step batch a06 {
    set f [stream GT_SOURCES.tsv {clock source_pin cell ref}]
    foreach c [list $rx $tx] {
        foreach s [get_property SOURCE_PINS [clk1 $c]] {
            set cell [get_cells -of_objects [get_pins $s]]
            emit $f $c $s $cell [get_property REF_NAME $cell]
        }
    }
    close $f
}
step batch a07 {
    set f [stream GT_PCS_CROSSINGS.tsv {tag start end start_clock end_clock slack datapath exception end_ref end_async_reg next_async_stages}]
    foreach {a b} [list $rx $pcs $pcs $rx $tx $pcs $pcs $tx] {
        path_rows $f "timed:$a>$b" [get_timing_paths -quiet -from [clk1 $a] -to [clk1 $b] -max_paths 5000 -nworst 1]
        path_rows $f "ignored:$a>$b" [get_timing_paths -quiet -from [clk1 $a] -to [clk1 $b] -max_paths 5000 -nworst 1 -user_ignored]
    }
    close $f
}
step batch a08 {report_cdc -from [clk1 $rx] -to [clk1 $pcs] -details -file CDC_RX2PCS.rpt; report_cdc -from [clk1 $pcs] -to [clk1 $rx] -details -file CDC_PCS2RX.rpt}
# (b) every exception of EFFECTIVE.xdc, re-evaluated in its scope (nothing applied)
step batch b01 {report_exceptions -coverage -file EXC_COVERAGE.rpt}
step batch b02 {
    set ::recf [stream EXC_RECORD.tsv {n scope cmd flags value objects paths endpoints same_clock_paths max_same_clock_datapath worst_slack clock_pairs}]
    set ::pathf [stream EXC_PATHS.tsv {tag start end start_clock end_clock slack datapath exception end_ref end_async_reg next_async_stages}]
    set ::excn 0
    set fd [open $effective r]
    while {[gets $fd line] >= 0} {
        set t [string trim $line]
        if {[string match {current_instance*} $t] || [string match {set _xlnx_shared_*} $t]} {
            uplevel #0 $t
        } elseif {[regexp {^(set_false_path|set_max_delay|set_min_delay|set_multicycle_path)\s} $t -> cmd]} {
            uplevel #0 [string replace $t 0 [expr {[string length $cmd] - 1}] "rec_exc $cmd"]
        }
    }
    close $fd
    current_instance -quiet
    close $::recf; close $::pathf
    set ::excn
}
# (c) TIMING-2/4: MTS clk_wiz
step batch c01 {
    set f [stream MTS_CLOCKS.tsv {item value}]
    emit $f clk_in1_clock [get_clocks -of_objects [get_pins $mts/clk_in1]]
    foreach c [get_clocks -of_objects [get_pins $mts/clk_in1]] {
        emit $f clk_in1_period [get_property PERIOD $c]; emit $f clk_in1_sources [get_property SOURCE_PINS $c]
    }
    foreach c [get_clocks -quiet -filter "MASTER_CLOCK == [get_clocks -of_objects [get_pins $mts/clk_in1]]"] {
        emit $f generated "$c period=[get_property PERIOD $c] source=[get_property SOURCE_PINS $c] registers=[llength [all_registers -quiet -clock $c]]"
    }
    emit $f pl_clk_122m88_registers [llength [all_registers -clock [clk1 pl_clk_122m88]]]
    emit $f pl_clk_122m88_sources [get_property SOURCE_PINS [clk1 pl_clk_122m88]]
    # the network from the board port to clk_in1
    foreach c [lsort -unique [all_fanout -flat -only_cells -from [get_ports pl_clk_clk_p]]] {
        set r [get_property REF_NAME $c]
        if {[string match IBUF* $r] || [string match BUFG* $r] || [string match MMCM* $r] || [string match PLL* $r]} {emit $f port_fanout_cell "$c $r"}
    }
    close $f
}
step batch c02 {report_clock_networks -file CLOCK_NETWORKS.rpt}
step batch c03 {
    set f [stream MTS_PORTS.tsv {pin net loads}]
    foreach p [lsort [get_pins -of_objects [get_cells design_1_i/MTS_Block] -filter {DIRECTION == OUT}]] {
        set loads {}
        foreach l [get_pins -quiet -leaf -filter {DIRECTION == IN} -of_objects [get_nets -quiet -of_objects $p]] {lappend loads "$l([get_property REF_NAME [get_cells -of_objects $l]])"}
        emit $f $p [get_nets -quiet -of_objects $p] [join [lrange $loads 0 20] { }]
    }
    close $f
}
step batch c04 {
    set f [stream MTS_CROSSINGS.tsv {tag start end start_clock end_clock slack datapath exception end_ref end_async_reg next_async_stages}]
    set mc [get_clocks -of_objects [get_pins $mts/clk_in1]]
    set gen [get_clocks -quiet -filter "MASTER_CLOCK == $mc"]
    foreach g [concat $mc $gen] {
        foreach {a b} [list pl_clk_122m88 $g $g pl_clk_122m88] {
            path_rows $f "timed:$a>$b" [get_timing_paths -quiet -from [get_clocks $a] -to [get_clocks $b] -max_paths 200 -nworst 1]
            path_rows $f "ignored:$a>$b" [get_timing_paths -quiet -from [get_clocks $a] -to [get_clocks $b] -max_paths 200 -nworst 1 -user_ignored]
        }
    }
    close $f
}
step batch c05 {report_methodology -checks {TIMING-2 TIMING-4 TIMING-7} -file METHODOLOGY_TIMING.rpt}
close $log
close_design
puts PASS_DCP_SURVEY
