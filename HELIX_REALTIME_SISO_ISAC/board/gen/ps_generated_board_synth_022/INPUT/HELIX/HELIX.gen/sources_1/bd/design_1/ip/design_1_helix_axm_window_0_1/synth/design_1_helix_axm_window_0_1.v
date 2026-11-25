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


// IP VLNV: xilinx.com:module_ref:helix_axm_tx_window_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_axm_tx_window_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_axm_window_0_1,helix_axm_tx_window_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_axm_window_0_1,helix_axm_tx_window_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_axm_tx_window_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_axm_window_0_1 (
  udp_clk,
  udp_resetn,
  cfg_resetn,
  s_axm_awaddr,
  s_axm_awprot,
  s_axm_awvalid,
  s_axm_awready,
  s_axm_wdata,
  s_axm_wstrb,
  s_axm_wvalid,
  s_axm_wready,
  s_axm_bresp,
  s_axm_bvalid,
  s_axm_bready,
  s_axm_araddr,
  s_axm_arprot,
  s_axm_arvalid,
  s_axm_arready,
  s_axm_rdata,
  s_axm_rresp,
  s_axm_rvalid,
  s_axm_rready,
  m_fcg_awaddr,
  m_fcg_awprot,
  m_fcg_awvalid,
  m_fcg_awready,
  m_fcg_wdata,
  m_fcg_wstrb,
  m_fcg_wvalid,
  m_fcg_wready,
  m_fcg_bresp,
  m_fcg_bvalid,
  m_fcg_bready,
  m_fcg_araddr,
  m_fcg_arprot,
  m_fcg_arvalid,
  m_fcg_arready,
  m_fcg_rdata,
  m_fcg_rresp,
  m_fcg_rvalid,
  m_fcg_rready,
  m_rxs_awaddr,
  m_rxs_awprot,
  m_rxs_awvalid,
  m_rxs_awready,
  m_rxs_wdata,
  m_rxs_wstrb,
  m_rxs_wvalid,
  m_rxs_wready,
  m_rxs_bresp,
  m_rxs_bvalid,
  m_rxs_bready,
  m_rxs_araddr,
  m_rxs_arprot,
  m_rxs_arvalid,
  m_rxs_arready,
  m_rxs_rdata,
  m_rxs_rresp,
  m_rxs_rvalid,
  m_rxs_rready,
  m_isq_awaddr,
  m_isq_awprot,
  m_isq_awvalid,
  m_isq_awready,
  m_isq_wdata,
  m_isq_wstrb,
  m_isq_wvalid,
  m_isq_wready,
  m_isq_bresp,
  m_isq_bvalid,
  m_isq_bready,
  m_isq_araddr,
  m_isq_arprot,
  m_isq_arvalid,
  m_isq_arready,
  m_isq_rdata,
  m_isq_rresp,
  m_isq_rvalid,
  m_isq_rready,
  m_tgp_awaddr,
  m_tgp_awprot,
  m_tgp_awvalid,
  m_tgp_awready,
  m_tgp_wdata,
  m_tgp_wstrb,
  m_tgp_wvalid,
  m_tgp_wready,
  m_tgp_bresp,
  m_tgp_bvalid,
  m_tgp_bready,
  m_tgp_araddr,
  m_tgp_arprot,
  m_tgp_arvalid,
  m_tgp_arready,
  m_tgp_rdata,
  m_tgp_rresp,
  m_tgp_rvalid,
  m_tgp_rready,
  m_tcc_awaddr,
  m_tcc_awprot,
  m_tcc_awvalid,
  m_tcc_awready,
  m_tcc_wdata,
  m_tcc_wstrb,
  m_tcc_wvalid,
  m_tcc_wready,
  m_tcc_bresp,
  m_tcc_bvalid,
  m_tcc_bready,
  m_tcc_araddr,
  m_tcc_arprot,
  m_tcc_arvalid,
  m_tcc_arready,
  m_tcc_rdata,
  m_tcc_rresp,
  m_tcc_rvalid,
  m_tcc_rready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_RESET udp_resetn, ASSOCIATED_BUSIF s_axm:m_fcg:m_rxs:m_isq:m_tgp:m_tcc, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
input wire udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME cfg_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 cfg_resetn RST" *)
input wire cfg_resetn;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm AWADDR" *)
input wire [11 : 0] s_axm_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm AWPROT" *)
input wire [2 : 0] s_axm_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm AWVALID" *)
input wire s_axm_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm AWREADY" *)
output wire s_axm_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm WDATA" *)
input wire [31 : 0] s_axm_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm WSTRB" *)
input wire [3 : 0] s_axm_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm WVALID" *)
input wire s_axm_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm WREADY" *)
output wire s_axm_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm BRESP" *)
output wire [1 : 0] s_axm_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm BVALID" *)
output wire s_axm_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm BREADY" *)
input wire s_axm_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm ARADDR" *)
input wire [11 : 0] s_axm_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm ARPROT" *)
input wire [2 : 0] s_axm_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm ARVALID" *)
input wire s_axm_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm ARREADY" *)
output wire s_axm_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm RDATA" *)
output wire [31 : 0] s_axm_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm RRESP" *)
output wire [1 : 0] s_axm_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm RVALID" *)
output wire s_axm_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axm, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_axm RREADY" *)
input wire s_axm_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg AWADDR" *)
output wire [11 : 0] m_fcg_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg AWPROT" *)
output wire [2 : 0] m_fcg_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg AWVALID" *)
output wire m_fcg_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg AWREADY" *)
input wire m_fcg_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg WDATA" *)
output wire [31 : 0] m_fcg_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg WSTRB" *)
output wire [3 : 0] m_fcg_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg WVALID" *)
output wire m_fcg_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg WREADY" *)
input wire m_fcg_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg BRESP" *)
input wire [1 : 0] m_fcg_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg BVALID" *)
input wire m_fcg_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg BREADY" *)
output wire m_fcg_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg ARADDR" *)
output wire [11 : 0] m_fcg_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg ARPROT" *)
output wire [2 : 0] m_fcg_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg ARVALID" *)
output wire m_fcg_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg ARREADY" *)
input wire m_fcg_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg RDATA" *)
input wire [31 : 0] m_fcg_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg RRESP" *)
input wire [1 : 0] m_fcg_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg RVALID" *)
input wire m_fcg_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_fcg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fcg RREADY" *)
output wire m_fcg_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs AWADDR" *)
output wire [11 : 0] m_rxs_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs AWPROT" *)
output wire [2 : 0] m_rxs_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs AWVALID" *)
output wire m_rxs_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs AWREADY" *)
input wire m_rxs_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs WDATA" *)
output wire [31 : 0] m_rxs_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs WSTRB" *)
output wire [3 : 0] m_rxs_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs WVALID" *)
output wire m_rxs_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs WREADY" *)
input wire m_rxs_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs BRESP" *)
input wire [1 : 0] m_rxs_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs BVALID" *)
input wire m_rxs_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs BREADY" *)
output wire m_rxs_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs ARADDR" *)
output wire [11 : 0] m_rxs_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs ARPROT" *)
output wire [2 : 0] m_rxs_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs ARVALID" *)
output wire m_rxs_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs ARREADY" *)
input wire m_rxs_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs RDATA" *)
input wire [31 : 0] m_rxs_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs RRESP" *)
input wire [1 : 0] m_rxs_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs RVALID" *)
input wire m_rxs_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_rxs, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_rxs RREADY" *)
output wire m_rxs_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq AWADDR" *)
output wire [11 : 0] m_isq_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq AWPROT" *)
output wire [2 : 0] m_isq_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq AWVALID" *)
output wire m_isq_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq AWREADY" *)
input wire m_isq_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq WDATA" *)
output wire [31 : 0] m_isq_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq WSTRB" *)
output wire [3 : 0] m_isq_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq WVALID" *)
output wire m_isq_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq WREADY" *)
input wire m_isq_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq BRESP" *)
input wire [1 : 0] m_isq_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq BVALID" *)
input wire m_isq_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq BREADY" *)
output wire m_isq_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq ARADDR" *)
output wire [11 : 0] m_isq_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq ARPROT" *)
output wire [2 : 0] m_isq_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq ARVALID" *)
output wire m_isq_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq ARREADY" *)
input wire m_isq_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq RDATA" *)
input wire [31 : 0] m_isq_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq RRESP" *)
input wire [1 : 0] m_isq_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq RVALID" *)
input wire m_isq_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_isq, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_isq RREADY" *)
output wire m_isq_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp AWADDR" *)
output wire [11 : 0] m_tgp_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp AWPROT" *)
output wire [2 : 0] m_tgp_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp AWVALID" *)
output wire m_tgp_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp AWREADY" *)
input wire m_tgp_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp WDATA" *)
output wire [31 : 0] m_tgp_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp WSTRB" *)
output wire [3 : 0] m_tgp_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp WVALID" *)
output wire m_tgp_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp WREADY" *)
input wire m_tgp_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp BRESP" *)
input wire [1 : 0] m_tgp_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp BVALID" *)
input wire m_tgp_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp BREADY" *)
output wire m_tgp_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp ARADDR" *)
output wire [11 : 0] m_tgp_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp ARPROT" *)
output wire [2 : 0] m_tgp_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp ARVALID" *)
output wire m_tgp_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp ARREADY" *)
input wire m_tgp_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp RDATA" *)
input wire [31 : 0] m_tgp_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp RRESP" *)
input wire [1 : 0] m_tgp_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp RVALID" *)
input wire m_tgp_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_tgp, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tgp RREADY" *)
output wire m_tgp_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc AWADDR" *)
output wire [11 : 0] m_tcc_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc AWPROT" *)
output wire [2 : 0] m_tcc_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc AWVALID" *)
output wire m_tcc_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc AWREADY" *)
input wire m_tcc_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc WDATA" *)
output wire [31 : 0] m_tcc_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc WSTRB" *)
output wire [3 : 0] m_tcc_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc WVALID" *)
output wire m_tcc_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc WREADY" *)
input wire m_tcc_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc BRESP" *)
input wire [1 : 0] m_tcc_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc BVALID" *)
input wire m_tcc_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc BREADY" *)
output wire m_tcc_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc ARADDR" *)
output wire [11 : 0] m_tcc_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc ARPROT" *)
output wire [2 : 0] m_tcc_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc ARVALID" *)
output wire m_tcc_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc ARREADY" *)
input wire m_tcc_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc RDATA" *)
input wire [31 : 0] m_tcc_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc RRESP" *)
input wire [1 : 0] m_tcc_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc RVALID" *)
input wire m_tcc_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_tcc, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_tcc RREADY" *)
output wire m_tcc_rready;

  helix_axm_tx_window_mount inst (
    .udp_clk(udp_clk),
    .udp_resetn(udp_resetn),
    .cfg_resetn(cfg_resetn),
    .s_axm_awaddr(s_axm_awaddr),
    .s_axm_awprot(s_axm_awprot),
    .s_axm_awvalid(s_axm_awvalid),
    .s_axm_awready(s_axm_awready),
    .s_axm_wdata(s_axm_wdata),
    .s_axm_wstrb(s_axm_wstrb),
    .s_axm_wvalid(s_axm_wvalid),
    .s_axm_wready(s_axm_wready),
    .s_axm_bresp(s_axm_bresp),
    .s_axm_bvalid(s_axm_bvalid),
    .s_axm_bready(s_axm_bready),
    .s_axm_araddr(s_axm_araddr),
    .s_axm_arprot(s_axm_arprot),
    .s_axm_arvalid(s_axm_arvalid),
    .s_axm_arready(s_axm_arready),
    .s_axm_rdata(s_axm_rdata),
    .s_axm_rresp(s_axm_rresp),
    .s_axm_rvalid(s_axm_rvalid),
    .s_axm_rready(s_axm_rready),
    .m_fcg_awaddr(m_fcg_awaddr),
    .m_fcg_awprot(m_fcg_awprot),
    .m_fcg_awvalid(m_fcg_awvalid),
    .m_fcg_awready(m_fcg_awready),
    .m_fcg_wdata(m_fcg_wdata),
    .m_fcg_wstrb(m_fcg_wstrb),
    .m_fcg_wvalid(m_fcg_wvalid),
    .m_fcg_wready(m_fcg_wready),
    .m_fcg_bresp(m_fcg_bresp),
    .m_fcg_bvalid(m_fcg_bvalid),
    .m_fcg_bready(m_fcg_bready),
    .m_fcg_araddr(m_fcg_araddr),
    .m_fcg_arprot(m_fcg_arprot),
    .m_fcg_arvalid(m_fcg_arvalid),
    .m_fcg_arready(m_fcg_arready),
    .m_fcg_rdata(m_fcg_rdata),
    .m_fcg_rresp(m_fcg_rresp),
    .m_fcg_rvalid(m_fcg_rvalid),
    .m_fcg_rready(m_fcg_rready),
    .m_rxs_awaddr(m_rxs_awaddr),
    .m_rxs_awprot(m_rxs_awprot),
    .m_rxs_awvalid(m_rxs_awvalid),
    .m_rxs_awready(m_rxs_awready),
    .m_rxs_wdata(m_rxs_wdata),
    .m_rxs_wstrb(m_rxs_wstrb),
    .m_rxs_wvalid(m_rxs_wvalid),
    .m_rxs_wready(m_rxs_wready),
    .m_rxs_bresp(m_rxs_bresp),
    .m_rxs_bvalid(m_rxs_bvalid),
    .m_rxs_bready(m_rxs_bready),
    .m_rxs_araddr(m_rxs_araddr),
    .m_rxs_arprot(m_rxs_arprot),
    .m_rxs_arvalid(m_rxs_arvalid),
    .m_rxs_arready(m_rxs_arready),
    .m_rxs_rdata(m_rxs_rdata),
    .m_rxs_rresp(m_rxs_rresp),
    .m_rxs_rvalid(m_rxs_rvalid),
    .m_rxs_rready(m_rxs_rready),
    .m_isq_awaddr(m_isq_awaddr),
    .m_isq_awprot(m_isq_awprot),
    .m_isq_awvalid(m_isq_awvalid),
    .m_isq_awready(m_isq_awready),
    .m_isq_wdata(m_isq_wdata),
    .m_isq_wstrb(m_isq_wstrb),
    .m_isq_wvalid(m_isq_wvalid),
    .m_isq_wready(m_isq_wready),
    .m_isq_bresp(m_isq_bresp),
    .m_isq_bvalid(m_isq_bvalid),
    .m_isq_bready(m_isq_bready),
    .m_isq_araddr(m_isq_araddr),
    .m_isq_arprot(m_isq_arprot),
    .m_isq_arvalid(m_isq_arvalid),
    .m_isq_arready(m_isq_arready),
    .m_isq_rdata(m_isq_rdata),
    .m_isq_rresp(m_isq_rresp),
    .m_isq_rvalid(m_isq_rvalid),
    .m_isq_rready(m_isq_rready),
    .m_tgp_awaddr(m_tgp_awaddr),
    .m_tgp_awprot(m_tgp_awprot),
    .m_tgp_awvalid(m_tgp_awvalid),
    .m_tgp_awready(m_tgp_awready),
    .m_tgp_wdata(m_tgp_wdata),
    .m_tgp_wstrb(m_tgp_wstrb),
    .m_tgp_wvalid(m_tgp_wvalid),
    .m_tgp_wready(m_tgp_wready),
    .m_tgp_bresp(m_tgp_bresp),
    .m_tgp_bvalid(m_tgp_bvalid),
    .m_tgp_bready(m_tgp_bready),
    .m_tgp_araddr(m_tgp_araddr),
    .m_tgp_arprot(m_tgp_arprot),
    .m_tgp_arvalid(m_tgp_arvalid),
    .m_tgp_arready(m_tgp_arready),
    .m_tgp_rdata(m_tgp_rdata),
    .m_tgp_rresp(m_tgp_rresp),
    .m_tgp_rvalid(m_tgp_rvalid),
    .m_tgp_rready(m_tgp_rready),
    .m_tcc_awaddr(m_tcc_awaddr),
    .m_tcc_awprot(m_tcc_awprot),
    .m_tcc_awvalid(m_tcc_awvalid),
    .m_tcc_awready(m_tcc_awready),
    .m_tcc_wdata(m_tcc_wdata),
    .m_tcc_wstrb(m_tcc_wstrb),
    .m_tcc_wvalid(m_tcc_wvalid),
    .m_tcc_wready(m_tcc_wready),
    .m_tcc_bresp(m_tcc_bresp),
    .m_tcc_bvalid(m_tcc_bvalid),
    .m_tcc_bready(m_tcc_bready),
    .m_tcc_araddr(m_tcc_araddr),
    .m_tcc_arprot(m_tcc_arprot),
    .m_tcc_arvalid(m_tcc_arvalid),
    .m_tcc_arready(m_tcc_arready),
    .m_tcc_rdata(m_tcc_rdata),
    .m_tcc_rresp(m_tcc_rresp),
    .m_tcc_rvalid(m_tcc_rvalid),
    .m_tcc_rready(m_tcc_rready)
  );
endmodule
