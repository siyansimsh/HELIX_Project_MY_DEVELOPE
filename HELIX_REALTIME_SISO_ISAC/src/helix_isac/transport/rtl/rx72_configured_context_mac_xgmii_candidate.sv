`timescale 1ns/1ps
// Complete model-clock digital composition, including original TX/RX MAC.
// No PHY/PCS/PMA, ARP parser, board clocks or physical AXI addresses assigned.
module rx72_configured_context_mac_xgmii_candidate #(
 parameter [47:0] DEST_MAC=48'h02aabbccdd02,SOURCE_MAC=48'h02aabbccdd01,
 parameter [31:0] SOURCE_IP=32'hc000020a,DEST_IP=32'hc6336414,
 parameter [15:0] UDP_PORT=16'd10011,parameter OWNER_BITS=6,
 parameter [31:0] FRAME_DEADLINE_CYCLES=32'd1048576,WIRE_DEADLINE_CYCLES=32'd1048576
)(
 input wire rf_clk,data_release_request,axis_resetn,udp_clk,udp_resetn,ctrl_clk,axi_resetn,
 input wire global_start,bind_valid,input wire [63:0] bind_nonce,
 input wire [31:0] din_re,din_im,input wire din_valid,din_qvalid,din_last,
 input wire [511:0] source_context,
 output wire in_re_ready,in_im_ready,
 // Separate symbolic FCG1 control port at ctrl_clk; no physical base map.
 input wire cfg_ctrl_resetn,cfg_rf_resetn,input wire [11:0] c_awaddr,c_araddr,
 input wire c_awvalid,output wire c_awready,input wire [31:0] c_wdata,input wire [3:0] c_wstrb,
 input wire c_wvalid,output wire c_wready,output wire [1:0] c_bresp,output wire c_bvalid,input wire c_bready,
 input wire c_arvalid,output wire c_arready,output wire [31:0] c_rdata,output wire [1:0] c_rresp,output wire c_rvalid,input wire c_rready,
 output wire profile_ready,data_resetn,config_locked,config_sealed,output wire [31:0] config_faults,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 output wire [63:0] xgmii_data,output wire [7:0] xgmii_ctrl,
 input wire [63:0] xgmii_rx_data,input wire [7:0] xgmii_rx_ctrl,
 output wire [63:0] rx_mac_data,output wire [7:0] rx_mac_keep,
 output wire rx_mac_valid,rx_mac_last,rx_mac_user,input wire rx_mac_ready,
 output wire mac_bad_frame,mac_overflow,mac_underflow,mac_good_frame,
 output wire rx_mac_bad_frame,rx_mac_bad_fcs,rx_mac_overflow,rx_mac_fifo_bad,rx_mac_fifo_good,
 output wire [63:0] serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,
 output wire mac_rx_idle,output wire [31:0] mac_faults,
 output wire [31:0] context_faults,
 output wire context_pending,context_enqueue,context_retire,core_input_fault,window_source,core_input_active,
 output wire [63:0] context_windows,context_source_starts,context_token_ordinal,
 output wire capture_running,capture_in_grid,tap_active,
 output wire [63:0] tap_starts,tap_complete,
 output wire [31:0] tap_faults,session_faults,egress_faults
);
 wire [63:0] m_data;wire [7:0] m_keep;wire m_valid,m_last,m_user,m_ready;
 rx72_configured_context_mac_candidate #(.DEST_MAC(DEST_MAC),.SOURCE_MAC(SOURCE_MAC),.SOURCE_IP(SOURCE_IP),.DEST_IP(DEST_IP),.UDP_PORT(UDP_PORT),
  .OWNER_BITS(OWNER_BITS),.FRAME_DEADLINE_CYCLES(FRAME_DEADLINE_CYCLES),.WIRE_DEADLINE_CYCLES(WIRE_DEADLINE_CYCLES)) configured(.*);
 // Same-width/PTP-off original MAC parameters. Physical reference uses
 // separate PHY RX/TX clocks; this isolated top requires one udp_clk domain.
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(udp_clk),.rx_rst(!udp_resetn),.tx_clk(udp_clk),.tx_rst(!udp_resetn),.logic_clk(udp_clk),.logic_rst(!udp_resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid),.tx_axis_tready(m_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .rx_axis_tdata(rx_mac_data),.rx_axis_tkeep(rx_mac_keep),.rx_axis_tvalid(rx_mac_valid),.rx_axis_tready(rx_mac_ready),.rx_axis_tlast(rx_mac_last),.rx_axis_tuser(rx_mac_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.xgmii_rxd(xgmii_rx_data),.xgmii_rxc(xgmii_rx_ctrl),.xgmii_txd(xgmii_data),.xgmii_txc(xgmii_ctrl),
  .tx_error_underflow(mac_underflow),.tx_fifo_overflow(mac_overflow),.tx_fifo_bad_frame(mac_bad_frame),.tx_fifo_good_frame(mac_good_frame),
  .rx_error_bad_frame(rx_mac_bad_frame),.rx_error_bad_fcs(rx_mac_bad_fcs),.rx_fifo_overflow(rx_mac_overflow),.rx_fifo_bad_frame(rx_mac_fifo_bad),.rx_fifo_good_frame(rx_mac_fifo_good),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
endmodule
