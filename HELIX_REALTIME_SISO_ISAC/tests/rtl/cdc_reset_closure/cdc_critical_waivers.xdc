# 18 waivers for the pre-existing CDC Critical rows of reference final.dcp (user-approved 2026-11-24).
# Review: docs/CDC_CRITICAL_REVIEW_001.md. Row 7 (SID1 packetizer legacy trigger) and row 12 (CDC-7, see cdc7_waiver.xdc) are not here.
# Each waiver is limited to the exact source C pin and destination pin reported by report_cdc.
# row 1: CDC-10 clk_pl_0 -> clk_out1_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW1" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (TX native lifetime: PS valid must invalidate even with PS clock stopped)" \
  -from [get_pins {design_1_i/tx_blocks/helix_tx_native_lifetime_0/inst/native_epoch/udp_event_reg/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_native_lifetime_0/inst/ps_release_to_rf/arststages_ff_reg[0]/CLR}]
# row 2: CDC-12 clk_pl_1 -> clk_out1_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-12} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW2" \
  -description "multi-clock stop conditions (PFS permit, CTRL owner fault) into one xpm_cdc_async_rst; either side asserts the DAC block asynchronously; release only when both allow, then the two-edge local guard; worst case: one extra DAC block (stop direction)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/armed_reg/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
# row 3: CDC-12 txoutclk_out[0] -> clk_out1_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-12} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW3" \
  -description "multi-clock stop conditions (PFS permit, CTRL owner fault) into one xpm_cdc_async_rst; ctrl_owner_fault is set-only; worst case: one extra DAC block (stop direction)" \
  -from [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/ctrl_owner_fault_reg/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
# row 4: CDC-11 clk_out3_design_1_clk_wiz_0_0 -> clk_out2_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-11} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW4" \
  -description "one synchronized LDPC reset_n fans out to two SD-FEC internal reset synchronizers (Xilinx IP structure); worst case: the two internal releases differ by one cycle at reset release only; decoded data is CRC-checked" \
  -from [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/vt_single_sync_rst/dff_reg[1]/C}] \
  -to [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/b5_LDPCblock/inst/STD_5G_G.STD_5G_I/SDFEC_5G_IP.CDC_I/CDC_SYNC_RST_I0/syncstages_ff_reg[0]/D}]
# row 5: CDC-11 clk_out3_design_1_clk_wiz_0_0 -> clk_out2_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-11} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW5" \
  -description "one synchronized LDPC reset_n fans out to two SD-FEC internal reset synchronizers (Xilinx IP structure); worst case: the two internal releases differ by one cycle at reset release only; decoded data is CRC-checked" \
  -from [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/vt_single_sync_rst/dff_reg[1]/C}] \
  -to [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/b5_LDPCblock/inst/STD_5G_G.STD_5G_I/SDFEC_5G_IP.CDC_I/CDC_SYNC_RST_I1/syncstages_ff_reg[0]/D}]
# row 6: CDC-10 clk_pl_0 -> clk_out2_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW6" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (FFT native lifetime: PS valid must invalidate even with PS clock stopped)" \
  -from [get_pins {design_1_i/rx_blocks/helix_fft_native_lifetime_0/inst/native_epoch/udp_event_reg/C}] \
  -to [get_pins {design_1_i/rx_blocks/helix_fft_native_lifetime_0/inst/ps_release_to_rf/arststages_ff_reg[0]/CLR}]
# row 8: CDC-10 txoutclk_out[0] -> clk_out2_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW8" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (SID1 adc_raw_release two-stage ASYNC_REG chain; closure section B false_path)" \
  -from [get_pins {design_1_i/reset_block/rst_ps8_0_96M1/U0/ACTIVE_LOW_PR_OUT_DFF[0].FDRE_PER_N/C}] \
  -to [get_pins {design_1_i/sid1_udp_aggregate_0/inst/aggregate/side_session/adc_raw_release_reg[0]/CLR}]
# row 9: CDC-11 clk_out2_design_1_clk_wiz_0_0 -> clk_pl_0
create_waiver -type CDC -id {CDC-11} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW9" \
  -description "LDPC observability flag fans out to several bits of a PS-read diagnostic array, each two-stage synchronized; worst case: one-cycle inconsistent debug snapshot; no data, grant or RF control use" \
  -from [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/observability_lastin_seen_reg/C}] \
  -to [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/observability_status_meta_reg[0][3]/D}]
# row 10: CDC-11 clk_out2_design_1_clk_wiz_0_0 -> clk_pl_0
create_waiver -type CDC -id {CDC-11} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW10" \
  -description "LDPC observability flag fans out to several bits of a PS-read diagnostic array, each two-stage synchronized; worst case: one-cycle inconsistent debug snapshot; no data, grant or RF control use" \
  -from [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/LDPCtop/observability_lastin_seen_reg/C}] \
  -to [get_pins {design_1_i/rx_blocks/LDPCdecoder_v2_0/U0/observability_status_meta_reg[3][0]/D}]
# row 11: CDC-1 txoutclk_out[0] -> clk_pl_0
create_waiver -type CDC -id {CDC-1} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW11" \
  -description "Xilinx SmartConnect XPM memory FIFO data read path; data is read only after gray-coded pointers are synchronized; already False Path; worst case: none beyond the IP's own FIFO protocol" \
  -from [get_pins {design_1_i/eth_dma_internal/axi_smc/inst/s01_nodes/s01_w_node/inst/inst_mi_handler/gen_normal_area.gen_fifo_req.inst_fifo_req/gen_xpm_memory_fifo.inst_fifo/gen_mem_rep[0].inst_xpm_memory/xpm_memory_base_inst/gen_wr_a.gen_word_narrow.mem_reg_0_31_0_13/RAMA/CLK}] \
  -to [get_pins {design_1_i/eth_dma_internal/axi_smc/inst/s01_nodes/s01_w_node/inst/inst_mi_handler/gen_normal_area.gen_fifo_req.inst_fifo_req/gen_xpm_memory_fifo.inst_fifo/gen_mem_rep[0].inst_xpm_memory/xpm_memory_base_inst/gen_rd_b.gen_rd_b_synth_template.gen_rf_narrow_reg.doutb_reg_reg[0]/D}]
# row 13: CDC-10 rxoutclk_out[0] -> clk_pl_1
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW13" \
  -description "verilog-ethernet RX reset request into Xilinx GT Wizard reset_synchronizer (designed for async inputs); worst case: one extra GT RX reset, link re-init and dropped packets detected by Host" \
  -from [get_pins {design_1_i/udp_stack_0/inst/eth_10g_0_inst/inst/phy_inst/eth_phy_10g_rx_inst/eth_phy_10g_rx_if_inst/eth_phy_10g_rx_watchdog_inst/serdes_rx_reset_req_reg_reg/C}] \
  -to [get_pins {design_1_i/udp_stack_0/inst/eth_10g_0_inst/inst/xcvr.eth_xcvr_gt_full_inst/inst/gen_gtwizard_gtye4_top.gtwizard_ultrascale_0_gtwizard_gtye4_inst/gen_gtwizard_gtye4.gen_reset_controller_internal.gen_single_instance.gtwiz_reset_inst/reset_synchronizer_gtwiz_reset_rx_any_inst/rst_in_meta_reg/PRE}]
# row 14: CDC-10 rxoutclk_out[0] -> clk_pl_1
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW14" \
  -description "verilog-ethernet RX reset request into Xilinx GT Wizard reset_synchronizer (designed for async inputs); worst case: one extra GT RX reset, link re-init and dropped packets detected by Host" \
  -from [get_pins {design_1_i/udp_stack_0/inst/eth_10g_0_inst/inst/phy_inst/eth_phy_10g_rx_inst/eth_phy_10g_rx_if_inst/eth_phy_10g_rx_watchdog_inst/serdes_rx_reset_req_reg_reg/C}] \
  -to [get_pins {design_1_i/udp_stack_0/inst/eth_10g_0_inst/inst/xcvr.eth_xcvr_gt_full_inst/inst/gen_gtwizard_gtye4_top.gtwizard_ultrascale_0_gtwizard_gtye4_inst/gen_gtwizard_gtye4.gen_reset_controller_internal.gen_single_instance.gtwiz_reset_inst/reset_synchronizer_gtwiz_reset_rx_datapath_inst/rst_in_meta_reg/PRE}]
# row 15: CDC-10 txoutclk_out[0] -> rxoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW15" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (udp_stack ISAC MAC RX four-stage release; recovery still timed and positive); worst case one extra MAC RX reset and dropped packets detected by Host" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/udp_release/release_pipe_reg[1]/C}] \
  -to [get_pins {design_1_i/udp_stack_0/inst/isac_rx_mac_reset.release_pipe_reg[0]/CLR}]
# row 16: CDC-10 clk_out2_design_1_clk_wiz_0_0 -> txoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW16" \
  -description "sticky/level fault flag OR-ed before xpm_cdc_array_single into the PFS fault fence; worst case: one extra fault report (RF stop direction); a real fault is a held level and cannot be missed" \
  -from [get_pins {design_1_i/rx_blocks/helix_fcg1_0/inst/guard/faults_reg[0]/C}] \
  -to [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/rf_faults_cdc/syncstages_ff_reg[0][8]/D}]
# row 17: CDC-10 clk_out2_design_1_clk_wiz_0_0 -> txoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW17" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (SID1 remote_release xpm_cdc_async_rst on the remote source only)" \
  -from [get_pins {design_1_i/rx_blocks/soft_reset/sync_0/inst/xpm_cdc_single_inst/syncstages_ff_reg[3]/C}] \
  -to [get_pins {design_1_i/sid1_udp_aggregate_0/inst/aggregate/frames/udp_lifetime/remote_source.remote_release/arststages_ff_reg[0]/CLR}]
# row 18: CDC-10 clk_pl_0 -> txoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW18" \
  -description "async-assert/sync-release reset chain with combinational reset logic before it; worst case: one extra reset assertion (stop direction), never an early release (HPM1 target_release four-stage chain, pair_resetn AND; closure section B false_path; target_resetn gates all target AXI valids)" \
  -from [get_pins {design_1_i/reset_block/rst_ps8_0_96M/U0/ACTIVE_LOW_PR_OUT_DFF[0].FDRE_PER_N_replica/C}] \
  -to [get_pins {design_1_i/helix_hpm1_control_0/inst/bridge/target_release_reg[0]/CLR}]
# row 19: CDC-10 clk_pl_0 -> txoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW19" \
  -description "HPM1 fault causes OR-ed (LUT5, masked until startup_armed) before PFS ps_faults_cdc; worst case: one extra PS fault cause (stop direction)" \
  -from [get_pins {design_1_i/helix_hpm1_control_0/inst/bridge/ps_reset_event_reg/C}] \
  -to [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/ps_faults_cdc/syncstages_ff_reg[0][11]/D}]
# row 20: CDC-10 clk_pl_0 -> txoutclk_out[0]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW20" \
  -description "PFS CSR fault flag OR-ed before ps_faults_cdc; worst case: one extra PS fault cause (stop direction)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/csr/faults_reg[3]/C}] \
  -to [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/ps_faults_cdc/syncstages_ff_reg[0][15]/D}]

# Rows 2/3 re-reported as CDC-10 after their CDC-12 waiver (user-approved 2026-11-25, reasoning checked on final.dcp, freeze_check_001).
# row 2 (CDC-10 after CDC-12 waiver): clk_pl_1 -> clk_out1_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW2_CDC10" \
  -description "rows 2/3 re-reported as CDC-10 after the CDC-12 waiver: src_arst = owner_permit && !emergency is a LUT before xpm_cdc_async_rst. A glitch could transiently read 1 (a momentary unblock, the wrong direction), but it only releases the CLR of a reset synchronizer; a release shorter than one dest_clk cycle is re-cleared before a 1 can propagate to the synchronizer output, and the two-edge local guard (legacy_domain_reset_release interface_reset) still follows. Checked on final.dcp 2026-11-25 (freeze_check_001): one LUT2 drives the CLR of both arststages, 2-stage ASYNC_REG chain, output feeds only the interface_reset guard CLR LUT (see docs/CDC_CRITICAL_REVIEW_001.md). Worst case otherwise: one extra DAC block (stop direction)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/armed_reg/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
# row 3 (CDC-10 after CDC-12 waiver): txoutclk_out[0] -> clk_out1_design_1_clk_wiz_0_0
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "CDC_CRITICAL_REVIEW_001_ROW3_CDC10" \
  -description "rows 2/3 re-reported as CDC-10 after the CDC-12 waiver: src_arst = owner_permit && !emergency is a LUT before xpm_cdc_async_rst. A glitch could transiently read 1 (a momentary unblock, the wrong direction), but it only releases the CLR of a reset synchronizer; a release shorter than one dest_clk cycle is re-cleared before a 1 can propagate to the synchronizer output, and the two-edge local guard (legacy_domain_reset_release interface_reset) still follows. Checked on final.dcp 2026-11-25 (freeze_check_001): one LUT2 drives the CLR of both arststages, 2-stage ASYNC_REG chain, output feeds only the interface_reset guard CLR LUT (see docs/CDC_CRITICAL_REVIEW_001.md). Worst case otherwise: one extra DAC block (stop direction)" \
  -from [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/ctrl_owner_fault_reg/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
