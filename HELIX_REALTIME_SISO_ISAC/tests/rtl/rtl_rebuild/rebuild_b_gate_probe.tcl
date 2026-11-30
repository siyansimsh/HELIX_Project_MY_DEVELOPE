# Added to the routed gate batch after all native reports, before close_design.
proc bwrite {file heading} {
    set chan [open $file w]
    puts $chan [join $heading \t]
    return $chan
}
proc bput {f args} {puts $f [join $args \t]}
proc unique_pin {name} {
    set p [get_pins -quiet $name]
    if {[llength $p] != 1} {error "expected one $name: $p"}
    return $p
}
proc bpaths {f tag args} {
    foreach path [get_timing_paths -quiet {*}$args] {
        bput $f $tag [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property STARTPOINT_CLOCK $path] [get_property ENDPOINT_CLOCK $path] [get_property EXCEPTION $path] [get_property DATAPATH_DELAY $path] [get_property SLACK $path]
    }
}
set fifo design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst
set cp {rxoutclk_out[0]}
set cq {txoutclk_out[0]}
set cs {txoutclkpcs_out[0]}
set bad 0
incr bad [step batch rb01 {
    report_route_status -file ROUTE.rpt
    # TIMING-9 text is an aggregate check. Preserve any actual design objects Vivado associates.
    set mf [open TIMING9_OBJECTS.txt w]
    if {[catch {
        foreach v [get_methodology_violations -quiet] {
            if {![string match *TIMING-9* $v]} {continue}
            puts $mf "VIOLATION $v"
            foreach prop [list_property $v] {puts $mf "$prop=[get_property -quiet $prop $v]"}
        }
    } er]} {puts $mf "ASSOCIATION_UNAVAILABLE $er"}
    close $mf
    set fd [bwrite ROW7.tsv {dest driver drivers startpoints}]
    set ep [unique_pin {design_1_i/rx_blocks/packetizer_RT_0/U0/vt_single_sync_inst_3/dff_reg[0]/D}]
    set drv [get_pins -leaf -of_objects [get_nets -of_objects $ep] -filter {DIRECTION == OUT}]
    bput $fd $ep $drv [llength $drv] [all_fanin -flat -startpoints_only -to $ep]
    close $fd
    set fd [bwrite GPIO.tsv {port pin standard timed_max ignored_max}]
    foreach port [get_ports {GPIO_0_tri_o[*]}] {
        bput $fd $port [get_property PACKAGE_PIN $port] [get_property IOSTANDARD $port] [llength [get_timing_paths -quiet -to $port -max_paths 1]] [llength [get_timing_paths -quiet -user_ignored -to $port -max_paths 1]]
    }
    close $fd
    source rebuild_b_xdc_check.tcl
}]
incr bad [step batch rb02 {
    set f [bwrite GT_ALL.tsv {tag start end src_clock dst_clock exception datapath slack}]
    foreach {s t} [list $cp $cq $cq $cp $cp $cs $cs $cp $cq $cs $cs $cq] {
        foreach {kind opt} {timed {} ignored {-user_ignored}} {
            foreach mode {min max} {
                bpaths $f "$kind:$mode" -from [get_clocks $s] -to [get_clocks $t] -delay_type $mode -nworst 128 -max_paths 2000 {*}$opt
            }
        }
    }
    close $f
    set f [bwrite SYNC_DOWNSTREAM.tsv {tag start end src_clock dst_clock exception datapath slack}]
    foreach {first later width} {bad_frame_sync2 bad_frame_sync3 0 good_frame_sync2 good_frame_sync3 0 overflow_sync2 overflow_sync3 0 m_rst_sync2 m_rst_sync3 0 wr_ptr_update_sync1 wr_ptr_update_sync2 0 wr_ptr_update_sync2 wr_ptr_update_sync3 0 wr_ptr_update_ack_sync1 wr_ptr_update_ack_sync2 0 s_rst_sync2 s_rst_sync3 0 rd_ptr_gray_sync1 rd_ptr_gray_sync2 12} {
        for {set i 0} {$i < max(1,$width)} {incr i} {
            set tail [expr {$width ? [format {[%d]} $i] : ""}]
            foreach mode {max min} {
                bpaths $f $mode -from [unique_pin ${fifo}/${first}_reg_reg${tail}/C] -to [unique_pin ${fifo}/${later}_reg_reg${tail}/D] -delay_type $mode -max_paths 1
            }
        }
    }
    foreach i {0 1} {
        set path design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst
        foreach mode {max min} {
            bpaths $f $mode -from [unique_pin [format {%s/rx_sync_reg_2_reg[%d]/C} $path $i]] -to [unique_pin [format {%s/rx_sync_reg_3_reg[%d]/D} $path $i]] -delay_type $mode -max_paths 1
        }
    }
    foreach i {0 1 2} {
        set base design_1_i/udp_stack_0/inst/isac_rx_mac_reset.release_pipe_reg
        foreach mode {max min} {
            bpaths $f $mode -from [unique_pin [format {%s[%d]/C} $base $i]] -to [unique_pin [format {%s[%d]/D} $base [expr {$i+1}]]] -delay_type $mode -max_paths 1
        }
    }
    close $f
    set f [bwrite FRAME_FIFO_CE.tsv {tag start end src_clock dst_clock exception datapath slack}]
    foreach stage {2 3} {
        for {set i 0} {$i < 12} {incr i} {
            foreach mode {max min} {
                bpaths $f $mode -from [unique_pin ${fifo}/wr_ptr_update_sync${stage}_reg_reg/C] -to [unique_pin [format {%s/wr_ptr_gray_sync1_reg_reg[%d]/CE} $fifo $i]] -delay_type $mode -max_paths 1
            }
        }
    }
    close $f
}]
# Native skew constraints only. For each active timing corner independently.
incr bad [step batch rb03 {
    set f [bwrite FIFO_PATHS.tsv {tag start end src_clock dst_clock exception datapath slack}]
    foreach {corner other} {Slow Fast Fast Slow} {
        config_timing_corners -corner $corner -delay_type min_max
        config_timing_corners -corner $other -delay_type none
        report_bus_skew -cells [get_cells $fifo] -file SKEW_${corner}.rpt
        foreach mode {max min} {
            foreach {src dst n} {wr_ptr_sync_gray wr_ptr_gray_sync1 12 rd_ptr_gray rd_ptr_gray_sync1 12 wr_ptr_update wr_ptr_update_sync1 0} {
                for {set i 0} {$i < max(1,$n)} {incr i} {
                    set suffix [expr {$n ? [format {[%d]} $i] : ""}]
                    bpaths $f "$corner:$mode" -from [unique_pin ${fifo}/${src}_reg_reg${suffix}/C] -to [unique_pin ${fifo}/${dst}_reg_reg${suffix}/D] -user_ignored -max_paths 1 -delay_type $mode
                }
            }
            set tp [get_timing_paths -quiet -from [unique_pin ${fifo}/wr_ptr_update_sync1_reg_reg/C] -to [unique_pin ${fifo}/wr_ptr_update_sync2_reg_reg/D] -delay_type $mode -max_paths 1]
            if {[llength $tp] != 1} {error "missing control intra-clock $corner $mode"}
            report_timing -of_objects $tp -path_type full_clock_expanded -file CONTROL_${corner}_${mode}.rpt
        }
    }
    close $f
}]
# Measurement on the in-memory copy only. Includes data and its update flag on one skew
# constraint, thus bounding even a control reference path that isn't the reported worst pair.
# Vivado relative delay includes C->Q, routing, launch/capture insertion and setup/hold.
incr bad [step batch rb04 {
    set s [concat [get_cells ${fifo}/wr_ptr_sync_gray_reg_reg\[*\]] [get_cells ${fifo}/wr_ptr_update_reg_reg]]
    set t [concat [get_cells ${fifo}/wr_ptr_gray_sync1_reg_reg\[*\]] [get_cells ${fifo}/wr_ptr_update_sync1_reg_reg]]
    if {[llength $s] != 13 || [llength $t] != 13} {error "control + data must be exactly 13x13"}
    set_bus_skew -from $s -to $t 12.800
    foreach {corner other} {Slow Fast Fast Slow} {
        config_timing_corners -corner $corner -delay_type min_max
        config_timing_corners -corner $other -delay_type none
        report_bus_skew -cells [get_cells $fifo] -file CONTROL_RELATIVE_SKEW_${corner}.rpt
    }
}]
config_timing_corners -corner Slow -delay_type min_max
config_timing_corners -corner Fast -delay_type min_max
if {$bad} {puts "B_PROBE_INCOMPLETE $bad"}
