# Rebuild B: assert the objects of rebuild_b_closure.xdc (sourced by impl.tcl right after read_xdc).
# Any count other than the expected one stops the implementation (no silent partial constraint).
set f [open REBUILD_B_XDC_CHECK.tsv w]
puts $f "item\tactual\texpected"
proc expect_n {f item actual expected} {
    puts $f "$item\t$actual\t$expected"; flush $f
    if {$actual != $expected} {error "REBUILD_B_XDC_CHECK $item: $actual != $expected"}
}
set fifo design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst
expect_n $f clock_rx [llength [get_clocks -quiet {rxoutclk_out[0]}]] 1
expect_n $f clock_tx [llength [get_clocks -quiet {txoutclk_out[0]}]] 1
expect_n $f clock_txpcs [llength [get_clocks -quiet {txoutclkpcs_out[0]}]] 1
foreach {n pat} [list wr_src ${fifo}/wr_ptr_sync_gray_reg_reg\[*\] wr_dst ${fifo}/wr_ptr_gray_sync1_reg_reg\[*\] \
                      rd_src ${fifo}/rd_ptr_gray_reg_reg\[*\] rd_dst ${fifo}/rd_ptr_gray_sync1_reg_reg\[*\]] {
    expect_n $f bus_$n [llength [get_cells -quiet $pat]] 12
}
# List every destination cell explicitly. A total count cannot detect exchanges between chains.
set mac design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst
set expected {}
foreach name {bad_frame_sync2 bad_frame_sync3 good_frame_sync2 good_frame_sync3 overflow_sync2 overflow_sync3 m_rst_sync2 m_rst_sync3 wr_ptr_update_sync1 wr_ptr_update_sync2 wr_ptr_update_sync3 wr_ptr_update_ack_sync1 wr_ptr_update_ack_sync2 s_rst_sync2 s_rst_sync3} {
    lappend expected ${fifo}/${name}_reg_reg
}
for {set j 0} {$j < 12} {incr j} {
    foreach stage {1 2} {
        lappend expected [format {%s/rd_ptr_gray_sync%d_reg_reg[%d]} $fifo $stage $j]
    }
}
foreach stage {2 3} {
    foreach j {0 1} {
        lappend expected [format {%s/rx_sync_reg_%d_reg[%d]} $mac $stage $j]
    }
}
expect_n $f reviewed_destinations [llength [lsort -unique $expected]] 43
foreach full $expected {
    set cells [get_cells -quiet $full]
    expect_n $f $full [llength $cells] 1
    expect_n $f ${full}_ASYNC_REG [expr {[get_property ASYNC_REG $cells] eq "1" || [get_property ASYNC_REG $cells] eq "TRUE"}] 1
}
foreach c [get_cells -quiet ${fifo}/wr_ptr_gray_sync1_reg_reg\[*\]] {
    expect_n $f ${c}_bundled_data [expr {[get_property ASYNC_REG $c] eq "1" || [get_property ASYNC_REG $c] eq "TRUE"}] 0
}
expect_n $f gpio_ports [llength [get_ports -quiet {GPIO_0_tri_o[*]}]] 2
# The clock group itself is checked in the gates step (report_clock_interaction: rx<->tx Asynchronous Groups).
close $f
puts PASS_REBUILD_B_XDC_CHECK
