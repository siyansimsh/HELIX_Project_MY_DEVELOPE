`timescale 1ns/1ps
// Full reference FFT -> paired passive tap -> RXR1/RXS1 -> frame CDC -> shared
// UDP/IP/Ethernet engines. No controlled-buffer/legacy fragmenter insertion.
// All clocks/profile/binding are model inputs; this is not a deployed design.
module rx72_full_path_candidate (
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,axi_resetn,
 input wire global_start,profile_ok,bind_valid,input wire [63:0] bind_nonce,
 input wire [31:0] configuration_faults,
 input wire [31:0] din_re,din_im,input wire din_valid,din_last,
 output wire in_re_ready,in_im_ready,
 // Reference configuration AXI runs on rf_clk in this candidate. The RXR1
 // control AXI below runs on ctrl_clk. No physical base map is assigned.
 input wire fft_axi_resetn,input wire [3:0] f_awaddr,f_araddr,
 input wire f_awvalid,output wire f_awready,input wire [31:0] f_wdata,input wire [3:0] f_wstrb,
 input wire f_wvalid,output wire f_wready,output wire [1:0] f_bresp,output wire f_bvalid,input wire f_bready,
 input wire f_arvalid,output wire f_arready,output wire [31:0] f_rdata,output wire [1:0] f_rresp,output wire f_rvalid,input wire f_rready,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 output wire capture_running,capture_in_grid,tap_active,
 output wire [63:0] tap_starts,tap_complete,egress_completed,
 output wire [31:0] tap_faults,session_faults,egress_faults
);
 wire clk=rf_clk;
 wire [11:0] awaddr={8'd0,f_awaddr},araddr={8'd0,f_araddr};
 wire awvalid=f_awvalid,wvalid=f_wvalid,bready=f_bready,arvalid=f_arvalid,rready=f_rready;
 wire awready,wready,bvalid,arready,rvalid;wire [31:0] wdata=f_wdata;wire [31:0] rdata;wire [3:0] wstrb=f_wstrb;wire [1:0] bresp,rresp;
 // Explicit aliases keep the pinned VHDL instance's port wiring reviewable.
 wire reference_axi_resetn=fft_axi_resetn;
 assign f_awready=awready;assign f_wready=wready;assign f_bvalid=bvalid;assign f_bresp=bresp;
 assign f_arready=arready;assign f_rvalid=rvalid;assign f_rresp=rresp;assign f_rdata=rdata;
 wire [11:0] count_sc;wire [4:0] count_symbol;
 wire fifo_error,marker,rv,iv,rl,il;wire [31:0] re_data,im_data;wire [3:0] rk,ik;
 OFDM_demod_TOP_v3_wrp reference (
  .GlobalStart(global_start),.countSCOut(count_sc),.countOFDMOut(count_symbol),.fifoErrorOut(fifo_error),.triggerOut(marker),
  .s00_axi_aclk(clk),.s00_axi_aresetn(reference_axi_resetn),.s00_axi_awaddr(awaddr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_axis_aclk(clk),.s00_axis_aresetn(rf_resetn),.s00_axis_tready(in_re_ready),.s00_axis_tdata(din_re),.s00_axis_tkeep(4'hf),.s00_axis_tlast(din_last),.s00_axis_tvalid(din_valid),
  .s01_axis_aclk(clk),.s01_axis_aresetn(rf_resetn),.s01_axis_tready(in_im_ready),.s01_axis_tdata(din_im),.s01_axis_tkeep(4'hf),.s01_axis_tlast(din_last),.s01_axis_tvalid(din_valid),
  .m00_axis_aclk(clk),.m00_axis_aresetn(rf_resetn),.m00_axis_tvalid(rv),.m00_axis_tdata(re_data),.m00_axis_tkeep(rk),.m00_axis_tlast(rl),.m00_axis_tready(1'b1),
  .m01_axis_aclk(clk),.m01_axis_aresetn(rf_resetn),.m01_axis_tvalid(iv),.m01_axis_tdata(im_data),.m01_axis_tkeep(ik),.m01_axis_tlast(il),.m01_axis_tready(1'b1));
 wire event_fire,event_sof,event_last;wire [63:0] event_data;wire [7:0] event_keep;wire [31:0] tap_source_faults;
 rx72_grid_tap tap(.clk(rf_clk),.resetn(rf_resetn),.enable(1'b1),.profile_ok(profile_ok),
  .re_data(re_data),.im_data(im_data),.re_valid(rv),.im_valid(iv),.re_ready(1'b1),.im_ready(1'b1),
  .re_last(rl),.im_last(il),.re_keep(rk),.im_keep(ik),.count_sc(count_sc),.count_symbol(count_symbol),.marker(marker),.fifo_error(fifo_error),
  .event_fire(event_fire),.event_data(event_data),.event_keep(event_keep),.event_sof(event_sof),.event_last(event_last),
  .source_faults(tap_source_faults),.faults(tap_faults),.observed_starts(tap_starts),.observed_complete(tap_complete),.active(tap_active));
 wire [63:0] rx_data;wire [7:0] rx_keep;wire rx_valid,rx_last,rx_user,rx_ready,egress_idle,egress_fatal_level;
 wire [63:0] egress_accepted;
 (* ASYNC_REG="TRUE" *) reg [1:0] egress_fault_sync=0;
 always @(posedge rf_clk)egress_fault_sync<={egress_fault_sync[0],egress_fatal_level};
 wire [31:0] source_faults=tap_source_faults | (configuration_faults!=0 ? 32'h20000000:32'd0) | (egress_fault_sync[1] ? 32'h40000000:32'd0);
 // Word27: existing destination-CDC flags in low bits, selected Ethernet-path
 // flags in upper16. They are local UDP-domain observations, not per-bit CDC.
 wire [31:0] udp_path_faults={egress_faults[15:0],16'd0};
 rxs1_register_candidate receiver(.m_data(rx_data),.m_keep(rx_keep),.m_valid(rx_valid),.m_last(rx_last),.m_user(rx_user),.m_ready(rx_ready),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),
  .meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),.*);
 rxm1_eth_egress egress(.s_data(rx_data),.s_keep(rx_keep),.s_valid(rx_valid),.s_last(rx_last),.s_user(rx_user),.s_ready(rx_ready),
  .accepted_packets(egress_accepted),.completed_packets(egress_completed),.idle(egress_idle),.faults(egress_faults),.fatal_level(egress_fatal_level),.*);
endmodule
