`timescale 1ns/1ps
// Reuse the guarded original AXI converter; RF-side target0 OFDM, target1 UPS.
module tx_profile_bridge(
 input wire ctrl_clk,cfg_ctrl_resetn,rf_clk,cfg_rf_resetn,tx_active,
 input wire [11:0] c_awaddr,c_araddr,input wire c_awvalid,c_wvalid,c_arvalid,
 output wire c_awready,c_wready,c_arready,input wire [31:0] c_wdata,input wire [3:0] c_wstrb,
 output wire [1:0] c_bresp,c_rresp,output wire c_bvalid,c_rvalid,output wire [31:0] c_rdata,
 input wire c_bready,c_rready,
 output wire [3:0] f_awaddr,f_araddr,output wire [31:0] f_wdata,output wire [3:0] f_wstrb,
 output wire [1:0] f_awvalid,f_wvalid,f_bready,f_arvalid,f_rready,
 input wire [1:0] f_awready,f_wready,f_bvalid,f_arready,f_rvalid,
 input wire [3:0] f_bresp,f_rresp,input wire [63:0] f_rdata,
 output wire profile_ready,output wire [63:0] profile_version,
 output wire locked,sealed,output wire [31:0] faults
);
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 helix_fft_cfg_cc converter(
  .s_axi_aclk(ctrl_clk),.s_axi_aresetn(cfg_ctrl_resetn),.s_axi_awaddr(c_awaddr),.s_axi_awprot(3'd0),.s_axi_awvalid(c_awvalid),.s_axi_awready(c_awready),
  .s_axi_wdata(c_wdata),.s_axi_wstrb(c_wstrb),.s_axi_wvalid(c_wvalid),.s_axi_wready(c_wready),.s_axi_bresp(c_bresp),.s_axi_bvalid(c_bvalid),.s_axi_bready(c_bready),
  .s_axi_araddr(c_araddr),.s_axi_arprot(3'd0),.s_axi_arvalid(c_arvalid),.s_axi_arready(c_arready),.s_axi_rdata(c_rdata),.s_axi_rresp(c_rresp),.s_axi_rvalid(c_rvalid),.s_axi_rready(c_rready),
  .m_axi_aclk(rf_clk),.m_axi_aresetn(cfg_rf_resetn),.m_axi_awaddr(s_awaddr),.m_axi_awprot(),.m_axi_awvalid(s_awvalid),.m_axi_awready(s_awready),
  .m_axi_wdata(s_wdata),.m_axi_wstrb(s_wstrb),.m_axi_wvalid(s_wvalid),.m_axi_wready(s_wready),.m_axi_bresp(s_bresp),.m_axi_bvalid(s_bvalid),.m_axi_bready(s_bready),
  .m_axi_araddr(s_araddr),.m_axi_arprot(),.m_axi_arvalid(s_arvalid),.m_axi_arready(s_arready),.m_axi_rdata(s_rdata),.m_axi_rresp(s_rresp),.m_axi_rvalid(s_rvalid),.m_axi_rready(s_rready));
 wire m_target,m_awvalid,m_wvalid,m_bready,m_arvalid,m_rready;
 wire m_awready=f_awready[m_target],m_wready=f_wready[m_target],m_bvalid=f_bvalid[m_target],m_arready=f_arready[m_target],m_rvalid=f_rvalid[m_target];
 wire [1:0] m_bresp=f_bresp[m_target*2+:2],m_rresp=f_rresp[m_target*2+:2];
 wire [31:0] m_rdata=f_rdata[m_target*32+:32];
 wire [1:0] select_target=m_target?2'b10:2'b01;
 assign f_awvalid=select_target&{2{m_awvalid}};assign f_wvalid=select_target&{2{m_wvalid}};
 assign f_bready=select_target&{2{m_bready}};assign f_arvalid=select_target&{2{m_arvalid}};assign f_rready=select_target&{2{m_rready}};
 tx_profile_guard guard(.m_awaddr(f_awaddr),.m_araddr(f_araddr),.m_wdata(f_wdata),.m_wstrb(f_wstrb),.*);
endmodule
