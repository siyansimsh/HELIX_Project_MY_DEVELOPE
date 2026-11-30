`timescale 1ps/1ps
// (iii) EMIO RX soft reset vs rf_causes / udp_causes (2026-12-01).
// Real RTL: rx_blocks_helix_fcg1_0, rx_blocks_helix_fft_native_lifetime_0, rx_blocks_helix_fft_event_write_tag_0,
// rx_blocks_helix_ssb_pair_write_tag_0, helix_rxr_path_0 (wiring from the B hwh, gen_rf/).
// The legacy firmware's RX reset (EMIO1 via stream_manager rx_rst_out -> NOT -> sync -> AND 96M3 =
// rx_blocks_soft_reset_util_vector_logic_0_Res) and enable_recv (EMIO6, synced) are driven directly.
// FCG1 is never sealed (legacy flow). PROFILE=0|1 models NET1 unbound/bound.
module tb;
`include "../gen_rf/nets.svh"
  string OUT; integer fd, errors = 0, PROFILE = 0;
  always #5000 zynq_ultra_ps_e_0_pl_clk0 = ~zynq_ultra_ps_e_0_pl_clk0;   // 100 MHz
  always #3200 udp_stack_0_phy_tx_clk = ~udp_stack_0_phy_tx_clk;         // 156.25 MHz
  reg rf_run = 0;
  always #2035 if (rf_run) MTS_Block_clk_wiz_0_clk_out2 = ~MTS_Block_clk_wiz_0_clk_out2;  // 245.76 MHz
  task automatic note(input string k, input string v);
    $display("RESULT %s %s", k, v); $fwrite(fd, "rf_p%0d\t%s\t%s\t%0t\n", PROFILE, k, v, $realtime);
  endtask
  task automatic check(input string k, input bit ok, input string v);
    note(k, {ok ? "PASS " : "FAIL ", v}); if (!ok) errors++;
  endtask
`include "../gen_rf/insts.svh"
`include "../gen_rf/monitors.svh"
  // the OFDM demod core follows the RX soft reset; its observed AXIS is idle and ready
  always @* rx_blocks_OFDM_demod_TOP_v3_wr_0_observed_core_resetn = rx_blocks_soft_reset_util_vector_logic_0_Res;
  task automatic rx_reset_pulse(input realtime w);   // legacy set_gpio(HARD_RESET_RX,1); usleep(w); set_gpio(...,0)
    @(posedge MTS_Block_clk_wiz_0_clk_out2); rx_blocks_soft_reset_util_vector_logic_0_Res = 0;
    #(w);
    @(posedge MTS_Block_clk_wiz_0_clk_out2); rx_blocks_soft_reset_util_vector_logic_0_Res = 1;
    #20us;
  endtask
  initial begin
    if (!$value$plusargs("OUT=%s", OUT)) OUT = "results.tsv";
    if (!$value$plusargs("PROFILE=%d", PROFILE)) PROFILE = 0;
    fd = $fopen(OUT, "a");
    rx_blocks_OFDM_demod_TOP_v3_wr_0_observed_axis_ready = 2'b11;
    rx_blocks_OFDM_demod_TOP_v3_wr_0_s00_axis_tready = 1; rx_blocks_OFDM_demod_TOP_v3_wr_0_s01_axis_tready = 1;
    rx_blocks_axis_interconnect_0_xbar_s_axis_tready = '1;
    helix_ethernet_axis_0_s_rxr_tready = 1;
    #1us reset_block_rst_ps8_0_96M_peripheral_aresetn = 1;
    #9us rf_run = 1;                                        // LMK programmed: RF clock starts
    #1us reset_block_rst_ps8_0_96M3_peripheral_aresetn = 1;   // proc_sys_reset releases on clk_out2
    rx_blocks_soft_reset_util_vector_logic_0_Res = 1;
    #20us helix_pfs1_0_run_rf_resetn = 1;                     // fence armed (tap) after the RF reset release
    #10us helix_hpm1_control_0_target_resetn = 1;             // run_udp_resetn + 4 edges
    if (PROFILE) begin   // B4: NET1 bound with its tuple {peer_mac, peer_ip, local_ip, nonce}
      #5us helix_network_control_0_rxr_net_tuple = {48'h90e2baed09e8, 32'hC0A80501, 32'hC0A80580, 64'h0000_0123_4567_89AB};
      helix_network_control_0_profile_ready = 1;
    end
    #50us report_faults("idle");
    repeat (3) begin
      rx_reset_pulse(2us);                                    // changeRXsplit: 2 us RX hard reset
      rx_reset_pulse(10us);                                   // enableRX(0/1): 10 us RX hard reset
      rx_blocks_enable_recv_sync_0_dest_out = ~rx_blocks_enable_recv_sync_0_dest_out;   // EMIO6 enable/disable
      #20us;
    end
    #50us report_faults("after_rx_resets");
    if (errors == 0) note("DONE", "PASS"); else note("DONE", $sformatf("FAIL errors=%0d", errors));
    $fclose(fd); $finish;
  end
endmodule
