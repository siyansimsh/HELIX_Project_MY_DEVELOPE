`timescale 1ns/1ps
// Isolated AXI frontend + unchanged RXS1 session. RF binding/reset remain external.
module rxs1_pfs_register_001 (
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,axi_resetn,
 input wire bind_valid,input wire [63:0] bind_nonce,
 input wire event_fire,input wire [63:0] event_data,input wire [7:0] event_keep,
 input wire event_sof,event_last,input wire [31:0] source_faults,
 input wire source_admission_fault,
 output wire rx_commit_last_rf,recorded_last_rf,publication_decision_udp,publication_allow_udp,
 input wire [31:0] meta_flags,
 input wire [63:0] meta_tick,meta_sync_epoch,meta_cfo_epoch,meta_cpe_epoch,meta_nco_epoch,meta_clock_epoch,
 input wire [31:0] meta_tick_num,meta_tick_den,meta_tick_domain,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] egress_completed,input wire egress_idle,
 input wire [31:0] udp_path_faults,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output wire capture_running,capture_in_grid,output wire [31:0] session_faults
);
 wire command_valid,cancel_valid,command_ready,release_valid,bank_valid,command_fault;
 wire [7:0] command_op;wire [63:0] command_cookie,command_nonce,ticket_cookie,release_cookie;
 wire [1023:0] bank_words;
 rxs1_pfs_session_001 session(.*);
 rxs1_register_frontend registers(.axi_clk(ctrl_clk),.*);
endmodule
