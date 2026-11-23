`timescale 1ns/1ps
// One AXM/AXT1 actor, three symbolic targets. Configuration owns lifetime;
// axi_resetn only resets frontend channels and poisons existing ownership.
// RX and TX observer clocks are separate inputs. No physical base is assigned.
module axi_context_control_island #(parameter [31:0] MAX_CYCLES=4096)(
 input wire ctrl_clk,cfg_ctrl_resetn,axi_resetn,
 input wire rf_clk,cfg_rf_resetn,rx_resetn,axis_resetn,udp_clk,udp_resetn,
 input wire seq_clk,seq_resetn,data_release_request,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 // Connect these RF-clock ports to the original FFT's configuration slave.
 output wire [3:0] f_awaddr,f_araddr,
 output wire f_awvalid,input wire f_awready,output wire [31:0] f_wdata,output wire [3:0] f_wstrb,
 output wire f_wvalid,input wire f_wready,input wire [1:0] f_bresp,input wire f_bvalid,output wire f_bready,
 output wire f_arvalid,input wire f_arready,input wire [31:0] f_rdata,input wire [1:0] f_rresp,input wire f_rvalid,output wire f_rready,
 output wire profile_ready,data_resetn,config_locked,config_sealed,output wire [31:0] config_faults,
 // RX tap events, binding and metadata already belong to rf_clk.
 input wire rx_bind_valid,input wire [63:0] rx_bind_nonce,
 input wire event_fire,input wire [63:0] event_data,input wire [7:0] event_keep,
 input wire event_sof,event_last,input wire [31:0] source_faults,meta_flags,
 input wire source_admission_fault,
 input wire [63:0] meta_tick,meta_sync_epoch,meta_cfo_epoch,meta_cpe_epoch,meta_nco_epoch,meta_clock_epoch,
 input wire [31:0] meta_tick_num,meta_tick_den,meta_tick_domain,
 output wire [63:0] rx_payload_data,output wire [7:0] rx_payload_keep,
 output wire rx_payload_valid,rx_payload_last,rx_payload_user,input wire rx_payload_ready,
 input wire [63:0] egress_completed,input wire egress_idle,input wire [31:0] udp_path_faults,
 output wire capture_running,capture_in_grid,output wire [31:0] session_faults,
 // These are TX-domain accepted events, not RX grid or software timestamps.
 input wire commit_event,release_event,start_event,complete_event,input wire [31:0] p3_status_rf
);
 wire [31:0] m_window,m_wdata,m_rdata;wire [11:0] m_awaddr,m_araddr;wire [3:0] m_wstrb;
 wire m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [1:0] m_bresp,m_rresp;
 axi_transaction_mailbox #(.MAX_CYCLES(MAX_CYCLES)) mailbox(.clk(ctrl_clk),.cfg_resetn(cfg_ctrl_resetn),.s_resetn(axi_resetn),.*);
 wire [2:0] selected={m_window==3,m_window==2,m_window==1};
 wire [2:0] t_awready,t_wready,t_bvalid,t_arready,t_rvalid;
 wire [5:0] t_bresp,t_rresp;wire [95:0] t_rdata;
 assign m_awready=|(selected&t_awready);assign m_wready=|(selected&t_wready);
 assign m_bvalid=|(selected&t_bvalid);assign m_arready=|(selected&t_arready);assign m_rvalid=|(selected&t_rvalid);
 assign m_bresp=({2{selected[0]}}&t_bresp[0+:2])|({2{selected[1]}}&t_bresp[2+:2])|({2{selected[2]}}&t_bresp[4+:2]);
 assign m_rresp=({2{selected[0]}}&t_rresp[0+:2])|({2{selected[1]}}&t_rresp[2+:2])|({2{selected[2]}}&t_rresp[4+:2]);
 assign m_rdata=({32{selected[0]}}&t_rdata[0+:32])|({32{selected[1]}}&t_rdata[32+:32])|({32{selected[2]}}&t_rdata[64+:32]);
 fft_config_bridge configuration(
  .c_awaddr(m_awaddr),.c_araddr(m_araddr),.c_awvalid(m_awvalid&&selected[0]),.c_awready(t_awready[0]),
  .c_wdata(m_wdata),.c_wstrb(m_wstrb),.c_wvalid(m_wvalid&&selected[0]),.c_wready(t_wready[0]),
  .c_bresp(t_bresp[0+:2]),.c_bvalid(t_bvalid[0]),.c_bready(m_bready&&selected[0]),
  .c_arvalid(m_arvalid&&selected[0]),.c_arready(t_arready[0]),.c_rdata(t_rdata[0+:32]),
  .c_rresp(t_rresp[0+:2]),.c_rvalid(t_rvalid[0]),.c_rready(m_rready&&selected[0]),
  .locked(config_locked),.sealed(config_sealed),.*);
 rxs1_admission_register_candidate receiver(
  .rf_resetn(rx_resetn),.bind_valid(rx_bind_valid),.bind_nonce(rx_bind_nonce),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&selected[1]),.s_awready(t_awready[1]),
  .s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&selected[1]),.s_wready(t_wready[1]),
  .s_bresp(t_bresp[2+:2]),.s_bvalid(t_bvalid[1]),.s_bready(m_bready&&selected[1]),
  .s_arvalid(m_arvalid&&selected[1]),.s_arready(t_arready[1]),.s_rdata(t_rdata[32+:32]),
  .s_rresp(t_rresp[2+:2]),.s_rvalid(t_rvalid[1]),.s_rready(m_rready&&selected[1]),
  .m_data(rx_payload_data),.m_keep(rx_payload_keep),.m_valid(rx_payload_valid),.m_last(rx_payload_last),.m_user(rx_payload_user),.m_ready(rx_payload_ready),.*);
 isac_register_candidate observer(.rf_clk(seq_clk),.rf_resetn(seq_resetn),.axi_clk(ctrl_clk),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&selected[2]),.s_awready(t_awready[2]),
  .s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&selected[2]),.s_wready(t_wready[2]),
  .s_bresp(t_bresp[4+:2]),.s_bvalid(t_bvalid[2]),.s_bready(m_bready&&selected[2]),
  .s_arvalid(m_arvalid&&selected[2]),.s_arready(t_arready[2]),.s_rdata(t_rdata[64+:32]),
  .s_rresp(t_rresp[4+:2]),.s_rvalid(t_rvalid[2]),.s_rready(m_rready&&selected[2]),.*);
endmodule
