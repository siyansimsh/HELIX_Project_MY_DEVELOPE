`timescale 1ns/1ps
// Configured full FFT plus RXR1/serializer/MAC-owner/deadline composition.
// Data reset release requires actual register readback and a sealed FCG1 profile.
module rx72_configured_context_mac_candidate #(
 parameter [47:0] DEST_MAC=48'h020000000002,SOURCE_MAC=48'h020000000001,
 parameter [31:0] SOURCE_IP=32'hc0000201,DEST_IP=32'hc6336402,
 parameter [15:0] UDP_PORT=16'd10001,parameter OWNER_BITS=6,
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
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire [63:0] serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,
 output wire mac_rx_idle,output wire [31:0] mac_faults,
 output wire [31:0] context_faults,
 output wire context_pending,context_enqueue,context_retire,core_input_fault,window_source,core_input_active,
 output wire [63:0] context_windows,context_source_starts,context_token_ordinal,
 output wire capture_running,capture_in_grid,tap_active,
 output wire [63:0] tap_starts,tap_complete,
 output wire [31:0] tap_faults,session_faults,egress_faults
);
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;wire [1:0] f_bresp,f_rresp;
 fft_config_bridge configuration(.locked(config_locked),.sealed(config_sealed),.*);
 rx72_context_mac_path_candidate #(.DEST_MAC(DEST_MAC),.SOURCE_MAC(SOURCE_MAC),.SOURCE_IP(SOURCE_IP),.DEST_IP(DEST_IP),.UDP_PORT(UDP_PORT),
  .OWNER_BITS(OWNER_BITS),.FRAME_DEADLINE_CYCLES(FRAME_DEADLINE_CYCLES),.WIRE_DEADLINE_CYCLES(WIRE_DEADLINE_CYCLES)) path(.rf_resetn(data_resetn),.profile_ok(profile_ready),.fft_axi_resetn(cfg_rf_resetn),.configuration_faults(config_faults),.*);
endmodule
