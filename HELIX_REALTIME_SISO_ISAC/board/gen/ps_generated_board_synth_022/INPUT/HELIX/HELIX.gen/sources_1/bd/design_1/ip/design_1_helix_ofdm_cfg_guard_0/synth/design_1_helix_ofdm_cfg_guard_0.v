// (c) Copyright 1995-2026 Xilinx, Inc. All rights reserved.
// 
// This file contains confidential and proprietary information
// of Xilinx, Inc. and is protected under U.S. and
// international copyright and other intellectual property
// laws.
// 
// DISCLAIMER
// This disclaimer is not a license and does not grant any
// rights to the materials distributed herewith. Except as
// otherwise provided in a valid license issued to you by
// Xilinx, and to the maximum extent permitted by applicable
// law: (1) THESE MATERIALS ARE MADE AVAILABLE "AS IS" AND
// WITH ALL FAULTS, AND XILINX HEREBY DISCLAIMS ALL WARRANTIES
// AND CONDITIONS, EXPRESS, IMPLIED, OR STATUTORY, INCLUDING
// BUT NOT LIMITED TO WARRANTIES OF MERCHANTABILITY, NON-
// INFRINGEMENT, OR FITNESS FOR ANY PARTICULAR PURPOSE; and
// (2) Xilinx shall not be liable (whether in contract or tort,
// including negligence, or under any other theory of
// liability) for any loss or damage of any kind or nature
// related to, arising under or in connection with these
// materials, including for any direct, or any indirect,
// special, incidental, or consequential loss or damage
// (including loss of data, profits, goodwill, or any type of
// loss or damage suffered as a result of any action brought
// by a third party) even if such damage or loss was
// reasonably foreseeable or Xilinx had been advised of the
// possibility of the same.
// 
// CRITICAL APPLICATIONS
// Xilinx products are not designed or intended to be fail-
// safe, or for use in any application requiring fail-safe
// performance, such as life-support or safety devices or
// systems, Class III medical devices, nuclear facilities,
// applications related to the deployment of airbags, or any
// other applications that could lead to death, personal
// injury, or severe property or environmental damage
// (individually and collectively, "Critical
// Applications"). Customer assumes the sole risk and
// liability of any use of Xilinx products in Critical
// Applications, subject only to applicable laws and
// regulations governing limitations on product liability.
// 
// THIS COPYRIGHT NOTICE AND DISCLAIMER MUST BE RETAINED AS
// PART OF THIS FILE AT ALL TIMES.
// 
// DO NOT MODIFY THIS FILE.


// IP VLNV: xilinx.com:module_ref:helix_tx_cfg_guard:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_tx_cfg_guard,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_ofdm_cfg_guard_0,helix_tx_cfg_guard,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_ofdm_cfg_guard_0,helix_tx_cfg_guard,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_tx_cfg_guard,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_ofdm_cfg_guard_0 (
  ps_clk,
  ps_resetn,
  s_legacy_awaddr,
  s_legacy_awprot,
  s_legacy_awvalid,
  s_legacy_awready,
  s_legacy_wdata,
  s_legacy_wstrb,
  s_legacy_wvalid,
  s_legacy_wready,
  s_legacy_bresp,
  s_legacy_bvalid,
  s_legacy_bready,
  s_legacy_araddr,
  s_legacy_arprot,
  s_legacy_arvalid,
  s_legacy_arready,
  s_legacy_rdata,
  s_legacy_rresp,
  s_legacy_rvalid,
  s_legacy_rready,
  s_owner_awaddr,
  s_owner_awprot,
  s_owner_awvalid,
  s_owner_awready,
  s_owner_wdata,
  s_owner_wstrb,
  s_owner_wvalid,
  s_owner_wready,
  s_owner_bresp,
  s_owner_bvalid,
  s_owner_bready,
  s_owner_araddr,
  s_owner_arprot,
  s_owner_arvalid,
  s_owner_arready,
  s_owner_rdata,
  s_owner_rresp,
  s_owner_rvalid,
  s_owner_rready,
  m_native_awaddr,
  m_native_awprot,
  m_native_awvalid,
  m_native_awready,
  m_native_wdata,
  m_native_wstrb,
  m_native_wvalid,
  m_native_wready,
  m_native_bresp,
  m_native_bvalid,
  m_native_bready,
  m_native_araddr,
  m_native_arprot,
  m_native_arvalid,
  m_native_arready,
  m_native_rdata,
  m_native_rresp,
  m_native_rvalid,
  m_native_rready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_BUSIF s_legacy:s_owner:m_native, ASSOCIATED_RESET ps_resetn, FREQ_HZ 99999001, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
input wire ps_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PS_RESETN RST" *)
input wire ps_resetn;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWADDR" *)
input wire [11 : 0] s_legacy_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWPROT" *)
input wire [2 : 0] s_legacy_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWVALID" *)
input wire s_legacy_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWREADY" *)
output wire s_legacy_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WDATA" *)
input wire [31 : 0] s_legacy_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WSTRB" *)
input wire [3 : 0] s_legacy_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WVALID" *)
input wire s_legacy_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WREADY" *)
output wire s_legacy_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BRESP" *)
output wire [1 : 0] s_legacy_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BVALID" *)
output wire s_legacy_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BREADY" *)
input wire s_legacy_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARADDR" *)
input wire [11 : 0] s_legacy_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARPROT" *)
input wire [2 : 0] s_legacy_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARVALID" *)
input wire s_legacy_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARREADY" *)
output wire s_legacy_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RDATA" *)
output wire [31 : 0] s_legacy_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RRESP" *)
output wire [1 : 0] s_legacy_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RVALID" *)
output wire s_legacy_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_legacy, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 99999001, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, NUM_READ_THREADS 1, \
NUM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RREADY" *)
input wire s_legacy_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWADDR" *)
input wire [11 : 0] s_owner_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWPROT" *)
input wire [2 : 0] s_owner_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWVALID" *)
input wire s_owner_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWREADY" *)
output wire s_owner_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WDATA" *)
input wire [31 : 0] s_owner_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WSTRB" *)
input wire [3 : 0] s_owner_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WVALID" *)
input wire s_owner_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WREADY" *)
output wire s_owner_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BRESP" *)
output wire [1 : 0] s_owner_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BVALID" *)
output wire s_owner_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BREADY" *)
input wire s_owner_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARADDR" *)
input wire [11 : 0] s_owner_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARPROT" *)
input wire [2 : 0] s_owner_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARVALID" *)
input wire s_owner_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARREADY" *)
output wire s_owner_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RDATA" *)
output wire [31 : 0] s_owner_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RRESP" *)
output wire [1 : 0] s_owner_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RVALID" *)
output wire s_owner_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_owner, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 99999001, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, NUM_READ_THREADS 1, N\
UM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RREADY" *)
input wire s_owner_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWADDR" *)
output wire [11 : 0] m_native_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWPROT" *)
output wire [2 : 0] m_native_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWVALID" *)
output wire m_native_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWREADY" *)
input wire m_native_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WDATA" *)
output wire [31 : 0] m_native_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WSTRB" *)
output wire [3 : 0] m_native_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WVALID" *)
output wire m_native_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WREADY" *)
input wire m_native_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BRESP" *)
input wire [1 : 0] m_native_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BVALID" *)
input wire m_native_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BREADY" *)
output wire m_native_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARADDR" *)
output wire [11 : 0] m_native_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARPROT" *)
output wire [2 : 0] m_native_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARVALID" *)
output wire m_native_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARREADY" *)
input wire m_native_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RDATA" *)
input wire [31 : 0] m_native_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RRESP" *)
input wire [1 : 0] m_native_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RVALID" *)
input wire m_native_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_native, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 99999001, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, NUM_READ_THREADS 1, \
NUM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RREADY" *)
output wire m_native_rready;

  helix_tx_cfg_guard inst (
    .ps_clk(ps_clk),
    .ps_resetn(ps_resetn),
    .s_legacy_awaddr(s_legacy_awaddr),
    .s_legacy_awprot(s_legacy_awprot),
    .s_legacy_awvalid(s_legacy_awvalid),
    .s_legacy_awready(s_legacy_awready),
    .s_legacy_wdata(s_legacy_wdata),
    .s_legacy_wstrb(s_legacy_wstrb),
    .s_legacy_wvalid(s_legacy_wvalid),
    .s_legacy_wready(s_legacy_wready),
    .s_legacy_bresp(s_legacy_bresp),
    .s_legacy_bvalid(s_legacy_bvalid),
    .s_legacy_bready(s_legacy_bready),
    .s_legacy_araddr(s_legacy_araddr),
    .s_legacy_arprot(s_legacy_arprot),
    .s_legacy_arvalid(s_legacy_arvalid),
    .s_legacy_arready(s_legacy_arready),
    .s_legacy_rdata(s_legacy_rdata),
    .s_legacy_rresp(s_legacy_rresp),
    .s_legacy_rvalid(s_legacy_rvalid),
    .s_legacy_rready(s_legacy_rready),
    .s_owner_awaddr(s_owner_awaddr),
    .s_owner_awprot(s_owner_awprot),
    .s_owner_awvalid(s_owner_awvalid),
    .s_owner_awready(s_owner_awready),
    .s_owner_wdata(s_owner_wdata),
    .s_owner_wstrb(s_owner_wstrb),
    .s_owner_wvalid(s_owner_wvalid),
    .s_owner_wready(s_owner_wready),
    .s_owner_bresp(s_owner_bresp),
    .s_owner_bvalid(s_owner_bvalid),
    .s_owner_bready(s_owner_bready),
    .s_owner_araddr(s_owner_araddr),
    .s_owner_arprot(s_owner_arprot),
    .s_owner_arvalid(s_owner_arvalid),
    .s_owner_arready(s_owner_arready),
    .s_owner_rdata(s_owner_rdata),
    .s_owner_rresp(s_owner_rresp),
    .s_owner_rvalid(s_owner_rvalid),
    .s_owner_rready(s_owner_rready),
    .m_native_awaddr(m_native_awaddr),
    .m_native_awprot(m_native_awprot),
    .m_native_awvalid(m_native_awvalid),
    .m_native_awready(m_native_awready),
    .m_native_wdata(m_native_wdata),
    .m_native_wstrb(m_native_wstrb),
    .m_native_wvalid(m_native_wvalid),
    .m_native_wready(m_native_wready),
    .m_native_bresp(m_native_bresp),
    .m_native_bvalid(m_native_bvalid),
    .m_native_bready(m_native_bready),
    .m_native_araddr(m_native_araddr),
    .m_native_arprot(m_native_arprot),
    .m_native_arvalid(m_native_arvalid),
    .m_native_arready(m_native_arready),
    .m_native_rdata(m_native_rdata),
    .m_native_rresp(m_native_rresp),
    .m_native_rvalid(m_native_rvalid),
    .m_native_rready(m_native_rready)
  );
endmodule
