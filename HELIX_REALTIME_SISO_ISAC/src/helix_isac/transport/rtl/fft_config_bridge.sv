`timescale 1ns/1ps
// Generated Xilinx AXI Clock Converter -> RF guard -> original RF AXI slave.
// Configuration reset is separate from ordinary quiet data-path reset.
module fft_config_bridge (
 input wire ctrl_clk,cfg_ctrl_resetn,rf_clk,cfg_rf_resetn,data_release_request,
 input wire [11:0] c_awaddr,c_araddr,
 input wire c_awvalid,output wire c_awready,input wire [31:0] c_wdata,input wire [3:0] c_wstrb,
 input wire c_wvalid,output wire c_wready,output wire [1:0] c_bresp,output wire c_bvalid,input wire c_bready,
 input wire c_arvalid,output wire c_arready,output wire [31:0] c_rdata,output wire [1:0] c_rresp,output wire c_rvalid,input wire c_rready,
 output wire [3:0] f_awaddr,f_araddr,
 output wire f_awvalid,input wire f_awready,output wire [31:0] f_wdata,output wire [3:0] f_wstrb,
 output wire f_wvalid,input wire f_wready,input wire [1:0] f_bresp,input wire f_bvalid,output wire f_bready,
 output wire f_arvalid,input wire f_arready,input wire [31:0] f_rdata,input wire [1:0] f_rresp,input wire f_rvalid,output wire f_rready,
 output wire profile_ready,data_resetn,locked,sealed,output wire [31:0] config_faults
);
 wire [11:0] g_awaddr,g_araddr;wire [31:0] g_wdata,g_rdata;wire [3:0] g_wstrb;
 wire g_awvalid,g_awready,g_wvalid,g_wready,g_bvalid,g_bready,g_arvalid,g_arready,g_rvalid,g_rready;wire [1:0] g_bresp,g_rresp;
 helix_fft_cfg_cc converter(
  .s_axi_aclk(ctrl_clk),.s_axi_aresetn(cfg_ctrl_resetn),.s_axi_awaddr(c_awaddr),.s_axi_awprot(3'd0),.s_axi_awvalid(c_awvalid),.s_axi_awready(c_awready),
  .s_axi_wdata(c_wdata),.s_axi_wstrb(c_wstrb),.s_axi_wvalid(c_wvalid),.s_axi_wready(c_wready),.s_axi_bresp(c_bresp),.s_axi_bvalid(c_bvalid),.s_axi_bready(c_bready),
  .s_axi_araddr(c_araddr),.s_axi_arprot(3'd0),.s_axi_arvalid(c_arvalid),.s_axi_arready(c_arready),.s_axi_rdata(c_rdata),.s_axi_rresp(c_rresp),.s_axi_rvalid(c_rvalid),.s_axi_rready(c_rready),
  .m_axi_aclk(rf_clk),.m_axi_aresetn(cfg_rf_resetn),.m_axi_awaddr(g_awaddr),.m_axi_awprot(),.m_axi_awvalid(g_awvalid),.m_axi_awready(g_awready),
  .m_axi_wdata(g_wdata),.m_axi_wstrb(g_wstrb),.m_axi_wvalid(g_wvalid),.m_axi_wready(g_wready),.m_axi_bresp(g_bresp),.m_axi_bvalid(g_bvalid),.m_axi_bready(g_bready),
  .m_axi_araddr(g_araddr),.m_axi_arprot(),.m_axi_arvalid(g_arvalid),.m_axi_arready(g_arready),.m_axi_rdata(g_rdata),.m_axi_rresp(g_rresp),.m_axi_rvalid(g_rvalid),.m_axi_rready(g_rready));
 fft_config_guard guard(.s_awaddr(g_awaddr),.s_araddr(g_araddr),.s_awvalid(g_awvalid),.s_awready(g_awready),.s_wdata(g_wdata),.s_wstrb(g_wstrb),
  .s_wvalid(g_wvalid),.s_wready(g_wready),.s_bresp(g_bresp),.s_bvalid(g_bvalid),.s_bready(g_bready),.s_arvalid(g_arvalid),.s_arready(g_arready),
  .s_rdata(g_rdata),.s_rresp(g_rresp),.s_rvalid(g_rvalid),.s_rready(g_rready),
  .m_awaddr(f_awaddr),.m_araddr(f_araddr),.m_awvalid(f_awvalid),.m_awready(f_awready),.m_wdata(f_wdata),.m_wstrb(f_wstrb),
  .m_wvalid(f_wvalid),.m_wready(f_wready),.m_bresp(f_bresp),.m_bvalid(f_bvalid),.m_bready(f_bready),.m_arvalid(f_arvalid),.m_arready(f_arready),
  .m_rdata(f_rdata),.m_rresp(f_rresp),.m_rvalid(f_rvalid),.m_rready(f_rready),.faults(config_faults),.*);
 // Async assertion, three RF edges to deassert. This never resets the AXI
 // configuration slave, the frame CDC or the UDP serializers.
 wire hold_data=!data_release_request || !profile_ready;
 (* ASYNC_REG="TRUE" *) reg [2:0] release_sync=0;
 always @(posedge rf_clk or posedge hold_data)if(hold_data)release_sync<=0;else release_sync<={release_sync[1:0],1'b1};
 assign data_resetn=release_sync[2];
endmodule
