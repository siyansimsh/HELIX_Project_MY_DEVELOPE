`timescale 1ns/1ps
// Vendor IP -> full-address guard -> PS aperture/CDC. No default mapping.
// AWUSER/ARUSER are absent from the converter's CSR interface; this module
// does not use transaction sidebands as authentication or BOOT identity.
module ps_axi128_entry #(parameter BASE_VALID=0,parameter [39:0] BASE_ADDR=0)(
 input wire ps_clk,ctrl_clk,ps_resetn,ctrl_resetn,
 input wire [15:0] s_axi_awid,
 input wire [39:0] s_axi_awaddr,
 input wire [7:0] s_axi_awlen,
 input wire [2:0] s_axi_awsize,
 input wire [1:0] s_axi_awburst,
 input wire [0:0] s_axi_awlock,
 input wire [3:0] s_axi_awcache,
 input wire [2:0] s_axi_awprot,
 input wire [3:0] s_axi_awregion,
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
 input wire [3:0] s_axi_arregion,
 input wire [3:0] s_axi_arqos,
 input wire s_axi_arvalid,
 output wire s_axi_arready,
 output wire [15:0] s_axi_rid,
 output wire [127:0] s_axi_rdata,
 output wire [1:0] s_axi_rresp,
 output wire s_axi_rlast,
 output wire s_axi_rvalid,
 input wire s_axi_rready,
 output wire target_resetn,output wire [23:0] m_awaddr,m_araddr,
 output wire [63:0] m_wdata,output wire [7:0] m_wstrb,
 output wire [1:0] m_awvalid,input wire [1:0] m_awready,output wire [1:0] m_wvalid,input wire [1:0] m_wready,
 input wire [3:0] m_bresp,input wire [1:0] m_bvalid,output wire [1:0] m_bready,
 output wire [1:0] m_arvalid,input wire [1:0] m_arready,input wire [63:0] m_rdata,
 input wire [3:0] m_rresp,input wire [1:0] m_rvalid,output wire [1:0] m_rready,
 input wire event_irq_ctrl,output wire irq_ps,output wire [31:0] bridge_faults
);
 // Capture a short reset even with PS clock stopped; the converters remain
 // in reset for sixteen PS edges after external deassertion.
 (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [15:0] converter_release=0;
 always @(posedge ps_clk or negedge ps_resetn)
  if(!ps_resetn)converter_release<=0;else converter_release<={converter_release[14:0],1'b1};
 wire converter_resetn=converter_release[15];
 wire [39:0] d_awaddr;
 wire [7:0] d_awlen;
 wire [2:0] d_awsize;
 wire [1:0] d_awburst;
 wire [0:0] d_awlock;
 wire [3:0] d_awcache;
 wire [2:0] d_awprot;
 wire [3:0] d_awregion;
 wire [3:0] d_awqos;
 wire d_awvalid;
 wire d_awready;
 wire [31:0] d_wdata;
 wire [3:0] d_wstrb;
 wire d_wlast;
 wire d_wvalid;
 wire d_wready;
 wire [1:0] d_bresp;
 wire d_bvalid;
 wire d_bready;
 wire [39:0] d_araddr;
 wire [7:0] d_arlen;
 wire [2:0] d_arsize;
 wire [1:0] d_arburst;
 wire [0:0] d_arlock;
 wire [3:0] d_arcache;
 wire [2:0] d_arprot;
 wire [3:0] d_arregion;
 wire [3:0] d_arqos;
 wire d_arvalid;
 wire d_arready;
 wire [31:0] d_rdata;
 wire [1:0] d_rresp;
 wire d_rlast;
 wire d_rvalid;
 wire d_rready;
 wire [39:0] l_awaddr;
 wire [2:0] l_awprot;
 wire l_awvalid;
 wire l_awready;
 wire [31:0] l_wdata;
 wire [3:0] l_wstrb;
 wire l_wvalid;
 wire l_wready;
 wire [1:0] l_bresp;
 wire l_bvalid;
 wire l_bready;
 wire [39:0] l_araddr;
 wire [2:0] l_arprot;
 wire l_arvalid;
 wire l_arready;
 wire [31:0] l_rdata;
 wire [1:0] l_rresp;
 wire l_rvalid;
 wire l_rready;
 helix_ps128_dw downsizer(
  .s_axi_aclk(ps_clk),
  .s_axi_aresetn(converter_resetn),
  .s_axi_awid(s_axi_awid),
  .s_axi_awaddr(s_axi_awaddr),
  .s_axi_awlen(s_axi_awlen),
  .s_axi_awsize(s_axi_awsize),
  .s_axi_awburst(s_axi_awburst),
  .s_axi_awlock(s_axi_awlock),
  .s_axi_awcache(s_axi_awcache),
  .s_axi_awprot(s_axi_awprot),
  .s_axi_awregion(s_axi_awregion),
  .s_axi_awqos(s_axi_awqos),
  .s_axi_awvalid(s_axi_awvalid),
  .s_axi_awready(s_axi_awready),
  .s_axi_wdata(s_axi_wdata),
  .s_axi_wstrb(s_axi_wstrb),
  .s_axi_wlast(s_axi_wlast),
  .s_axi_wvalid(s_axi_wvalid),
  .s_axi_wready(s_axi_wready),
  .s_axi_bid(s_axi_bid),
  .s_axi_bresp(s_axi_bresp),
  .s_axi_bvalid(s_axi_bvalid),
  .s_axi_bready(s_axi_bready),
  .s_axi_arid(s_axi_arid),
  .s_axi_araddr(s_axi_araddr),
  .s_axi_arlen(s_axi_arlen),
  .s_axi_arsize(s_axi_arsize),
  .s_axi_arburst(s_axi_arburst),
  .s_axi_arlock(s_axi_arlock),
  .s_axi_arcache(s_axi_arcache),
  .s_axi_arprot(s_axi_arprot),
  .s_axi_arregion(s_axi_arregion),
  .s_axi_arqos(s_axi_arqos),
  .s_axi_arvalid(s_axi_arvalid),
  .s_axi_arready(s_axi_arready),
  .s_axi_rid(s_axi_rid),
  .s_axi_rdata(s_axi_rdata),
  .s_axi_rresp(s_axi_rresp),
  .s_axi_rlast(s_axi_rlast),
  .s_axi_rvalid(s_axi_rvalid),
  .s_axi_rready(s_axi_rready),
  .m_axi_awaddr(d_awaddr),
  .m_axi_awlen(d_awlen),
  .m_axi_awsize(d_awsize),
  .m_axi_awburst(d_awburst),
  .m_axi_awlock(d_awlock),
  .m_axi_awcache(d_awcache),
  .m_axi_awprot(d_awprot),
  .m_axi_awregion(d_awregion),
  .m_axi_awqos(d_awqos),
  .m_axi_awvalid(d_awvalid),
  .m_axi_awready(d_awready),
  .m_axi_wdata(d_wdata),
  .m_axi_wstrb(d_wstrb),
  .m_axi_wlast(d_wlast),
  .m_axi_wvalid(d_wvalid),
  .m_axi_wready(d_wready),
  .m_axi_bresp(d_bresp),
  .m_axi_bvalid(d_bvalid),
  .m_axi_bready(d_bready),
  .m_axi_araddr(d_araddr),
  .m_axi_arlen(d_arlen),
  .m_axi_arsize(d_arsize),
  .m_axi_arburst(d_arburst),
  .m_axi_arlock(d_arlock),
  .m_axi_arcache(d_arcache),
  .m_axi_arprot(d_arprot),
  .m_axi_arregion(d_arregion),
  .m_axi_arqos(d_arqos),
  .m_axi_arvalid(d_arvalid),
  .m_axi_arready(d_arready),
  .m_axi_rdata(d_rdata),
  .m_axi_rresp(d_rresp),
  .m_axi_rlast(d_rlast),
  .m_axi_rvalid(d_rvalid),
  .m_axi_rready(d_rready));
 helix_ps128_pc protocol_converter(
  .aclk(ps_clk),
  .aresetn(converter_resetn),
  .s_axi_awaddr(d_awaddr),
  .s_axi_awlen(d_awlen),
  .s_axi_awsize(d_awsize),
  .s_axi_awburst(d_awburst),
  .s_axi_awlock(d_awlock),
  .s_axi_awcache(d_awcache),
  .s_axi_awprot(d_awprot),
  .s_axi_awregion(d_awregion),
  .s_axi_awqos(d_awqos),
  .s_axi_awvalid(d_awvalid),
  .s_axi_awready(d_awready),
  .s_axi_wdata(d_wdata),
  .s_axi_wstrb(d_wstrb),
  .s_axi_wlast(d_wlast),
  .s_axi_wvalid(d_wvalid),
  .s_axi_wready(d_wready),
  .s_axi_bresp(d_bresp),
  .s_axi_bvalid(d_bvalid),
  .s_axi_bready(d_bready),
  .s_axi_araddr(d_araddr),
  .s_axi_arlen(d_arlen),
  .s_axi_arsize(d_arsize),
  .s_axi_arburst(d_arburst),
  .s_axi_arlock(d_arlock),
  .s_axi_arcache(d_arcache),
  .s_axi_arprot(d_arprot),
  .s_axi_arregion(d_arregion),
  .s_axi_arqos(d_arqos),
  .s_axi_arvalid(d_arvalid),
  .s_axi_arready(d_arready),
  .s_axi_rdata(d_rdata),
  .s_axi_rresp(d_rresp),
  .s_axi_rlast(d_rlast),
  .s_axi_rvalid(d_rvalid),
  .s_axi_rready(d_rready),
  .m_axi_awaddr(l_awaddr),
  .m_axi_awprot(l_awprot),
  .m_axi_awvalid(l_awvalid),
  .m_axi_awready(l_awready),
  .m_axi_wdata(l_wdata),
  .m_axi_wstrb(l_wstrb),
  .m_axi_wvalid(l_wvalid),
  .m_axi_wready(l_wready),
  .m_axi_bresp(l_bresp),
  .m_axi_bvalid(l_bvalid),
  .m_axi_bready(l_bready),
  .m_axi_araddr(l_araddr),
  .m_axi_arprot(l_arprot),
  .m_axi_arvalid(l_arvalid),
  .m_axi_arready(l_arready),
  .m_axi_rdata(l_rdata),
  .m_axi_rresp(l_rresp),
  .m_axi_rvalid(l_rvalid),
  .m_axi_rready(l_rready));
 wire [15:0] a_awaddr,a_araddr;wire [31:0] a_wdata,a_rdata;wire [3:0] a_wstrb;
 wire a_awvalid,a_awready,a_wvalid,a_wready,a_bvalid,a_bready,a_arvalid,a_arready,a_rvalid,a_rready;wire [1:0] a_bresp,a_rresp;
 axi_aperture_guard #(.BASE_VALID(BASE_VALID),.BASE_ADDR(BASE_ADDR)) address_guard(
  .clk(ps_clk),.resetn(converter_resetn),
  .s_awaddr(l_awaddr),.m_awaddr(a_awaddr),
  .s_awvalid(l_awvalid),.m_awvalid(a_awvalid),
  .s_awready(l_awready),.m_awready(a_awready),
  .s_wdata(l_wdata),.m_wdata(a_wdata),
  .s_wstrb(l_wstrb),.m_wstrb(a_wstrb),
  .s_wvalid(l_wvalid),.m_wvalid(a_wvalid),
  .s_wready(l_wready),.m_wready(a_wready),
  .s_bresp(l_bresp),.m_bresp(a_bresp),
  .s_bvalid(l_bvalid),.m_bvalid(a_bvalid),
  .s_bready(l_bready),.m_bready(a_bready),
  .s_araddr(l_araddr),.m_araddr(a_araddr),
  .s_arvalid(l_arvalid),.m_arvalid(a_arvalid),
  .s_arready(l_arready),.m_arready(a_arready),
  .s_rdata(l_rdata),.m_rdata(a_rdata),
  .s_rresp(l_rresp),.m_rresp(a_rresp),
  .s_rvalid(l_rvalid),.m_rvalid(a_rvalid),
  .s_rready(l_rready),.m_rready(a_rready));
 ps_control_fabric fabric(.ps_clk(ps_clk),.ctrl_clk(ctrl_clk),.ps_resetn(ps_resetn),.ctrl_resetn(ctrl_resetn),
  .s_awaddr(a_awaddr),
  .s_awvalid(a_awvalid),
  .s_awready(a_awready),
  .s_wdata(a_wdata),
  .s_wstrb(a_wstrb),
  .s_wvalid(a_wvalid),
  .s_wready(a_wready),
  .s_bresp(a_bresp),
  .s_bvalid(a_bvalid),
  .s_bready(a_bready),
  .s_araddr(a_araddr),
  .s_arvalid(a_arvalid),
  .s_arready(a_arready),
  .s_rdata(a_rdata),
  .s_rresp(a_rresp),
  .s_rvalid(a_rvalid),
  .s_rready(a_rready),
  .target_resetn(target_resetn),.m_awaddr(m_awaddr),.m_araddr(m_araddr),.m_wdata(m_wdata),.m_wstrb(m_wstrb),
  .m_awvalid(m_awvalid),.m_awready(m_awready),.m_wvalid(m_wvalid),.m_wready(m_wready),.m_bresp(m_bresp),.m_bvalid(m_bvalid),.m_bready(m_bready),
  .m_arvalid(m_arvalid),.m_arready(m_arready),.m_rdata(m_rdata),.m_rresp(m_rresp),.m_rvalid(m_rvalid),.m_rready(m_rready),
  .event_irq_ctrl(event_irq_ctrl),.irq_ps(irq_ps),.bridge_faults(bridge_faults));
endmodule
