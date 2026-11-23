`timescale 1ns/1ps
// Production PS adapter, vendor conversion, AXM three-target island and external HWE lane.
// RX payload and original FFT slave remain external, explicit integration seams.
module ps_context_control_island #(parameter BASE_VALID=0,parameter [39:0] BASE_ADDR=0,parameter ALLOW_USER_DROP=0)(
 input wire ps_clk,ctrl_clk,ps_resetn,ctrl_resetn,
 input wire [15:0] s_axi_awid,
 input wire [39:0] s_axi_awaddr,
 input wire [7:0] s_axi_awlen,
 input wire [2:0] s_axi_awsize,
 input wire [1:0] s_axi_awburst,
 input wire [0:0] s_axi_awlock,
 input wire [3:0] s_axi_awcache,
 input wire [2:0] s_axi_awprot,
 input wire [15:0] s_axi_awuser,
 input wire [3:0] s_axi_awqos,
 input wire s_axi_awvalid,
 output wire s_axi_awready,
 input wire [127:0] s_axi_wdata,
 input wire [15:0] s_axi_wstrb,
 input wire s_axi_wlast,
 input wire s_axi_wvalid,
 output wire s_axi_wready,
 output wire [15:0] s_axi_bid,
 output wire [1:0] s_axi_bresp,
 output wire s_axi_bvalid,
 input wire s_axi_bready,
 input wire [15:0] s_axi_arid,
 input wire [39:0] s_axi_araddr,
 input wire [7:0] s_axi_arlen,
 input wire [2:0] s_axi_arsize,
 input wire [1:0] s_axi_arburst,
 input wire [0:0] s_axi_arlock,
 input wire [3:0] s_axi_arcache,
 input wire [2:0] s_axi_arprot,
 input wire [15:0] s_axi_aruser,
 input wire [3:0] s_axi_arqos,
 input wire s_axi_arvalid,
 output wire s_axi_arready,
 output wire [15:0] s_axi_rid,
 output wire [127:0] s_axi_rdata,
 output wire [1:0] s_axi_rresp,
 output wire s_axi_rlast,
 output wire s_axi_rvalid,
 input wire s_axi_rready,
 output wire target_resetn,
 output wire [11:0] hwe_awaddr,hwe_araddr,output wire [31:0] hwe_wdata,output wire [3:0] hwe_wstrb,
 output wire hwe_awvalid,input wire hwe_awready,output wire hwe_wvalid,input wire hwe_wready,
 input wire [1:0] hwe_bresp,input wire hwe_bvalid,output wire hwe_bready,
 output wire hwe_arvalid,input wire hwe_arready,input wire [31:0] hwe_rdata,
 input wire [1:0] hwe_rresp,input wire hwe_rvalid,output wire hwe_rready,
 input wire event_irq_ctrl,output wire irq_ps,output wire [31:0] bridge_faults,
 input wire cfg_ctrl_resetn,
 input wire rf_clk,cfg_rf_resetn,rx_resetn,axis_resetn,udp_clk,udp_resetn,
 input wire seq_clk,seq_resetn,data_release_request,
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
 wire [23:0] m_awaddr,m_araddr;wire [63:0] m_wdata,m_rdata;wire [7:0] m_wstrb;
 wire [1:0] m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [3:0] m_bresp,m_rresp;
 ps_hpm1_control_entry #(.BASE_VALID(BASE_VALID),.BASE_ADDR(BASE_ADDR),.ALLOW_USER_DROP(ALLOW_USER_DROP)) entry(.*);
 axi_context_control_island island(.axi_resetn(target_resetn),
  .s_awaddr(m_awaddr[0+:12]),.s_awvalid(m_awvalid[0]),.s_awready(m_awready[0]),
  .s_wdata(m_wdata[0+:32]),.s_wstrb(m_wstrb[0+:4]),.s_wvalid(m_wvalid[0]),.s_wready(m_wready[0]),
  .s_bresp(m_bresp[0+:2]),.s_bvalid(m_bvalid[0]),.s_bready(m_bready[0]),
  .s_araddr(m_araddr[0+:12]),.s_arvalid(m_arvalid[0]),.s_arready(m_arready[0]),
  .s_rdata(m_rdata[0+:32]),.s_rresp(m_rresp[0+:2]),.s_rvalid(m_rvalid[0]),.s_rready(m_rready[0]),.*);
 assign hwe_awaddr=m_awaddr[12+:12];assign hwe_araddr=m_araddr[12+:12];assign hwe_wdata=m_wdata[32+:32];assign hwe_wstrb=m_wstrb[4+:4];
 assign hwe_awvalid=m_awvalid[1];assign hwe_wvalid=m_wvalid[1];assign hwe_bready=m_bready[1];assign hwe_arvalid=m_arvalid[1];assign hwe_rready=m_rready[1];
 assign m_awready[1]=hwe_awready;assign m_wready[1]=hwe_wready;assign m_bresp[2+:2]=hwe_bresp;assign m_bvalid[1]=hwe_bvalid;
 assign m_arready[1]=hwe_arready;assign m_rdata[32+:32]=hwe_rdata;assign m_rresp[2+:2]=hwe_rresp;assign m_rvalid[1]=hwe_rvalid;
endmodule
