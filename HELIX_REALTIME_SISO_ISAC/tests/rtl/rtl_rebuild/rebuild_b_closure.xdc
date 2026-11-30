############ Rebuild B (2026-12-01): docs/VIVADO_REBUILD_B_PLAN_001.md, final section, items 2 and 3.
# Basis: read-only survey of A (results/ps_board_113_integrated_rtl_rebuild_a_003_dcp_survey_001).
# Object counts are asserted by rebuild_b_xdc_check.tcl right after this file is read.

# --- Item 2: TIMING-7 / CDC row 15 ---------------------------------------------------------------
# The 10G GT recovered RX clock and TX clock have no common node. On A all 37 timed crossings end at
# synchronizer first stages or at isac_rx_mac_reset.release_pipe (row 15, already CDC-waived); there are
# no Critical/Unsafe CDC rows; txoutclkpcs_out[0] has no crossing with either (grouped with the TX side).
set_clock_groups -name gt_rx_tx_async -asynchronous \
    -group [get_clocks {rxoutclk_out[0]}] \
    -group [get_clocks {txoutclk_out[0] txoutclkpcs_out[0]}]

# Gray-coded FIFO pointers (12 bits each): bound the source-to-first-stage skew to one 6.4 ns period.
# (set_bus_skew is not overridden by clock groups.)
set_bus_skew -from [get_cells {design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_sync_gray_reg_reg[*]}] \
    -to [get_cells {design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_gray_sync1_reg_reg[*]}] 6.400
set_bus_skew -from [get_cells {design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/rd_ptr_gray_reg_reg[*]}] \
    -to [get_cells {design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/rd_ptr_gray_sync1_reg_reg[*]}] 6.400

# ASYNC_REG marks only destination synchronizers. FRAME_FIFO captures the bundled write pointer
# on update_sync2 xor update_sync3. Its CE-gated data register feeds empty directly.
set_property ASYNC_REG TRUE [get_cells -quiet {
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/bad_frame_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/bad_frame_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/good_frame_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/good_frame_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/overflow_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/overflow_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/m_rst_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/m_rst_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_update_sync1_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_update_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_update_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_update_ack_sync1_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/wr_ptr_update_ack_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/s_rst_sync2_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/s_rst_sync3_reg_reg
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/rd_ptr_gray_sync1_reg_reg[*]
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/rd_ptr_gray_sync2_reg_reg[*]
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_sync_reg_2_reg[*]
    design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_sync_reg_3_reg[*]
}]

# --- Item 3: GPIO (B1) ---------------------------------------------------------------------------
# GPIO_0_tri_o[0..1] (spi_mux.xdc, C11/B12) are static SPI mux selects: firmware sets them before an
# SPI transaction and they do not change during it (user confirmed, 2026-12-01). No board delay is used.
set_false_path -to [get_ports {GPIO_0_tri_o[*]}]
