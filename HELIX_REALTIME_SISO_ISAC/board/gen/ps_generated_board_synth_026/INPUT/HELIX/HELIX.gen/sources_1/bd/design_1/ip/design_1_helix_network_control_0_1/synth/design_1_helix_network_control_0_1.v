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


// IP VLNV: xilinx.com:module_ref:helix_network_rxr_control_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_network_rxr_control_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_network_control_0_1,helix_network_rxr_control_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_network_control_0_1,helix_network_rxr_control_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_network_rxr_control_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_network_control_0_1 (
  udp_clk,
  udp_resetn,
  s_net_awaddr,
  s_net_awprot,
  s_net_awvalid,
  s_net_awready,
  s_net_wdata,
  s_net_wstrb,
  s_net_wvalid,
  s_net_wready,
  s_net_bresp,
  s_net_bvalid,
  s_net_bready,
  s_net_araddr,
  s_net_arprot,
  s_net_arvalid,
  s_net_arready,
  s_net_rdata,
  s_net_rresp,
  s_net_rvalid,
  s_net_rready,
  s_hwe_awaddr,
  s_hwe_awprot,
  s_hwe_awvalid,
  s_hwe_awready,
  s_hwe_wdata,
  s_hwe_wstrb,
  s_hwe_wvalid,
  s_hwe_wready,
  s_hwe_bresp,
  s_hwe_bvalid,
  s_hwe_bready,
  s_hwe_araddr,
  s_hwe_arprot,
  s_hwe_arvalid,
  s_hwe_arready,
  s_hwe_rdata,
  s_hwe_rresp,
  s_hwe_rvalid,
  s_hwe_rready,
  s_lwe_awaddr,
  s_lwe_awprot,
  s_lwe_awvalid,
  s_lwe_awready,
  s_lwe_wdata,
  s_lwe_wstrb,
  s_lwe_wvalid,
  s_lwe_wready,
  s_lwe_bresp,
  s_lwe_bvalid,
  s_lwe_bready,
  s_lwe_araddr,
  s_lwe_arprot,
  s_lwe_arvalid,
  s_lwe_arready,
  s_lwe_rdata,
  s_lwe_rresp,
  s_lwe_rvalid,
  s_lwe_rready,
  s_hrc_tdata,
  s_hrc_tkeep,
  s_hrc_tvalid,
  s_hrc_tready,
  s_hrc_tlast,
  s_hrc_tuser,
  s_dma_tdata,
  s_dma_tkeep,
  s_dma_tvalid,
  s_dma_tready,
  s_dma_tlast,
  s_decoded_ps_tdata,
  s_decoded_ps_tkeep,
  s_decoded_ps_tvalid,
  s_decoded_ps_tready,
  s_decoded_ps_tlast,
  s_decoded_ps_tuser,
  m_hre_tdata,
  m_hre_tkeep,
  m_hre_tvalid,
  m_hre_tready,
  m_hre_tlast,
  m_ps_tdata,
  m_ps_tkeep,
  m_ps_tvalid,
  m_ps_tready,
  m_ps_tlast,
  m_ps_tuser,
  m_hrt_tdata,
  m_hrt_tkeep,
  m_hrt_tvalid,
  m_hrt_tready,
  m_hrt_tlast,
  m_hrt_tuser,
  m_legacy_ps_tdata,
  m_legacy_ps_tkeep,
  m_legacy_ps_tvalid,
  m_legacy_ps_tready,
  m_legacy_ps_tlast,
  m_legacy_ps_tuser,
  live_local_ip,
  legacy_header,
  legacy_src_ip,
  legacy_dst_ip,
  legacy_src_port,
  legacy_src_mac,
  external_udp_causes,
  owner_enqueued,
  owner_completed,
  owner_idle,
  ps_enqueued,
  ps_completed,
  ps_completed_ticket,
  mac_faults,
  rxr_egress_fault,
  rxr_net_tuple,
  profile_ready,
  pbm_ps_header,
  ps_ticket,
  ps_tapped,
  event_irq,
  udp_causes
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF s_net:s_hwe:s_lwe:s_hrc:s_dma:s_decoded_ps:m_hre:m_ps:m_hrt:m_legacy_ps, ASSOCIATED_RESET udp_resetn, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
input wire udp_resetn;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net AWADDR" *)
input wire [11 : 0] s_net_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net AWPROT" *)
input wire [2 : 0] s_net_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net AWVALID" *)
input wire s_net_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net AWREADY" *)
output wire s_net_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net WDATA" *)
input wire [31 : 0] s_net_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net WSTRB" *)
input wire [3 : 0] s_net_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net WVALID" *)
input wire s_net_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net WREADY" *)
output wire s_net_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net BRESP" *)
output wire [1 : 0] s_net_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net BVALID" *)
output wire s_net_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net BREADY" *)
input wire s_net_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net ARADDR" *)
input wire [11 : 0] s_net_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net ARPROT" *)
input wire [2 : 0] s_net_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net ARVALID" *)
input wire s_net_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net ARREADY" *)
output wire s_net_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net RDATA" *)
output wire [31 : 0] s_net_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net RRESP" *)
output wire [1 : 0] s_net_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net RVALID" *)
output wire s_net_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_net, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_net RREADY" *)
input wire s_net_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe AWADDR" *)
input wire [11 : 0] s_hwe_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe AWPROT" *)
input wire [2 : 0] s_hwe_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe AWVALID" *)
input wire s_hwe_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe AWREADY" *)
output wire s_hwe_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe WDATA" *)
input wire [31 : 0] s_hwe_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe WSTRB" *)
input wire [3 : 0] s_hwe_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe WVALID" *)
input wire s_hwe_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe WREADY" *)
output wire s_hwe_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe BRESP" *)
output wire [1 : 0] s_hwe_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe BVALID" *)
output wire s_hwe_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe BREADY" *)
input wire s_hwe_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe ARADDR" *)
input wire [11 : 0] s_hwe_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe ARPROT" *)
input wire [2 : 0] s_hwe_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe ARVALID" *)
input wire s_hwe_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe ARREADY" *)
output wire s_hwe_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe RDATA" *)
output wire [31 : 0] s_hwe_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe RRESP" *)
output wire [1 : 0] s_hwe_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe RVALID" *)
output wire s_hwe_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_hwe, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_hwe RREADY" *)
input wire s_hwe_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe AWADDR" *)
input wire [11 : 0] s_lwe_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe AWPROT" *)
input wire [2 : 0] s_lwe_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe AWVALID" *)
input wire s_lwe_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe AWREADY" *)
output wire s_lwe_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe WDATA" *)
input wire [31 : 0] s_lwe_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe WSTRB" *)
input wire [3 : 0] s_lwe_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe WVALID" *)
input wire s_lwe_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe WREADY" *)
output wire s_lwe_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe BRESP" *)
output wire [1 : 0] s_lwe_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe BVALID" *)
output wire s_lwe_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe BREADY" *)
input wire s_lwe_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe ARADDR" *)
input wire [11 : 0] s_lwe_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe ARPROT" *)
input wire [2 : 0] s_lwe_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe ARVALID" *)
input wire s_lwe_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe ARREADY" *)
output wire s_lwe_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe RDATA" *)
output wire [31 : 0] s_lwe_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe RRESP" *)
output wire [1 : 0] s_lwe_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe RVALID" *)
output wire s_lwe_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_lwe, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_lwe RREADY" *)
input wire s_lwe_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TDATA" *)
input wire [63 : 0] s_hrc_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TKEEP" *)
input wire [7 : 0] s_hrc_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TVALID" *)
input wire s_hrc_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TREADY" *)
output wire s_hrc_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TLAST" *)
input wire s_hrc_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_hrc, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrc TUSER" *)
input wire s_hrc_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_dma TDATA" *)
input wire [63 : 0] s_dma_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_dma TKEEP" *)
input wire [7 : 0] s_dma_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_dma TVALID" *)
input wire s_dma_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_dma TREADY" *)
output wire s_dma_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_dma, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_dma TLAST" *)
input wire s_dma_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TDATA" *)
input wire [63 : 0] s_decoded_ps_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TKEEP" *)
input wire [7 : 0] s_decoded_ps_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TVALID" *)
input wire s_decoded_ps_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TREADY" *)
output wire s_decoded_ps_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TLAST" *)
input wire s_decoded_ps_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_decoded_ps, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_decoded_ps TUSER" *)
input wire s_decoded_ps_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hre TDATA" *)
output wire [63 : 0] m_hre_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hre TKEEP" *)
output wire [7 : 0] m_hre_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hre TVALID" *)
output wire m_hre_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hre TREADY" *)
input wire m_hre_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_hre, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hre TLAST" *)
output wire m_hre_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TDATA" *)
output wire [63 : 0] m_ps_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TKEEP" *)
output wire [7 : 0] m_ps_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TVALID" *)
output wire m_ps_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TREADY" *)
input wire m_ps_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TLAST" *)
output wire m_ps_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_ps, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_ps TUSER" *)
output wire m_ps_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TDATA" *)
output wire [63 : 0] m_hrt_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TKEEP" *)
output wire [7 : 0] m_hrt_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TVALID" *)
output wire m_hrt_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TREADY" *)
input wire m_hrt_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TLAST" *)
output wire m_hrt_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_hrt, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrt TUSER" *)
output wire m_hrt_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TDATA" *)
output wire [63 : 0] m_legacy_ps_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TKEEP" *)
output wire [7 : 0] m_legacy_ps_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TVALID" *)
output wire m_legacy_ps_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TREADY" *)
input wire m_legacy_ps_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TLAST" *)
output wire m_legacy_ps_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_legacy_ps, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_legacy_ps TUSER" *)
output wire m_legacy_ps_tuser;
input wire [31 : 0] live_local_ip;
input wire legacy_header;
input wire [31 : 0] legacy_src_ip;
input wire [31 : 0] legacy_dst_ip;
input wire [15 : 0] legacy_src_port;
input wire [47 : 0] legacy_src_mac;
input wire [31 : 0] external_udp_causes;
input wire [191 : 0] owner_enqueued;
input wire [191 : 0] owner_completed;
input wire [2 : 0] owner_idle;
input wire [63 : 0] ps_enqueued;
input wire [63 : 0] ps_completed;
input wire [63 : 0] ps_completed_ticket;
input wire [31 : 0] mac_faults;
input wire rxr_egress_fault;
output wire [175 : 0] rxr_net_tuple;
output wire profile_ready;
output wire pbm_ps_header;
output wire [63 : 0] ps_ticket;
output wire ps_tapped;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME event_irq, SENSITIVITY LEVEL_HIGH, PortWidth 1" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:interrupt:1.0 event_irq INTERRUPT" *)
output wire event_irq;
output wire [31 : 0] udp_causes;

  helix_network_rxr_control_mount inst (
    .udp_clk(udp_clk),
    .udp_resetn(udp_resetn),
    .s_net_awaddr(s_net_awaddr),
    .s_net_awprot(s_net_awprot),
    .s_net_awvalid(s_net_awvalid),
    .s_net_awready(s_net_awready),
    .s_net_wdata(s_net_wdata),
    .s_net_wstrb(s_net_wstrb),
    .s_net_wvalid(s_net_wvalid),
    .s_net_wready(s_net_wready),
    .s_net_bresp(s_net_bresp),
    .s_net_bvalid(s_net_bvalid),
    .s_net_bready(s_net_bready),
    .s_net_araddr(s_net_araddr),
    .s_net_arprot(s_net_arprot),
    .s_net_arvalid(s_net_arvalid),
    .s_net_arready(s_net_arready),
    .s_net_rdata(s_net_rdata),
    .s_net_rresp(s_net_rresp),
    .s_net_rvalid(s_net_rvalid),
    .s_net_rready(s_net_rready),
    .s_hwe_awaddr(s_hwe_awaddr),
    .s_hwe_awprot(s_hwe_awprot),
    .s_hwe_awvalid(s_hwe_awvalid),
    .s_hwe_awready(s_hwe_awready),
    .s_hwe_wdata(s_hwe_wdata),
    .s_hwe_wstrb(s_hwe_wstrb),
    .s_hwe_wvalid(s_hwe_wvalid),
    .s_hwe_wready(s_hwe_wready),
    .s_hwe_bresp(s_hwe_bresp),
    .s_hwe_bvalid(s_hwe_bvalid),
    .s_hwe_bready(s_hwe_bready),
    .s_hwe_araddr(s_hwe_araddr),
    .s_hwe_arprot(s_hwe_arprot),
    .s_hwe_arvalid(s_hwe_arvalid),
    .s_hwe_arready(s_hwe_arready),
    .s_hwe_rdata(s_hwe_rdata),
    .s_hwe_rresp(s_hwe_rresp),
    .s_hwe_rvalid(s_hwe_rvalid),
    .s_hwe_rready(s_hwe_rready),
    .s_lwe_awaddr(s_lwe_awaddr),
    .s_lwe_awprot(s_lwe_awprot),
    .s_lwe_awvalid(s_lwe_awvalid),
    .s_lwe_awready(s_lwe_awready),
    .s_lwe_wdata(s_lwe_wdata),
    .s_lwe_wstrb(s_lwe_wstrb),
    .s_lwe_wvalid(s_lwe_wvalid),
    .s_lwe_wready(s_lwe_wready),
    .s_lwe_bresp(s_lwe_bresp),
    .s_lwe_bvalid(s_lwe_bvalid),
    .s_lwe_bready(s_lwe_bready),
    .s_lwe_araddr(s_lwe_araddr),
    .s_lwe_arprot(s_lwe_arprot),
    .s_lwe_arvalid(s_lwe_arvalid),
    .s_lwe_arready(s_lwe_arready),
    .s_lwe_rdata(s_lwe_rdata),
    .s_lwe_rresp(s_lwe_rresp),
    .s_lwe_rvalid(s_lwe_rvalid),
    .s_lwe_rready(s_lwe_rready),
    .s_hrc_tdata(s_hrc_tdata),
    .s_hrc_tkeep(s_hrc_tkeep),
    .s_hrc_tvalid(s_hrc_tvalid),
    .s_hrc_tready(s_hrc_tready),
    .s_hrc_tlast(s_hrc_tlast),
    .s_hrc_tuser(s_hrc_tuser),
    .s_dma_tdata(s_dma_tdata),
    .s_dma_tkeep(s_dma_tkeep),
    .s_dma_tvalid(s_dma_tvalid),
    .s_dma_tready(s_dma_tready),
    .s_dma_tlast(s_dma_tlast),
    .s_decoded_ps_tdata(s_decoded_ps_tdata),
    .s_decoded_ps_tkeep(s_decoded_ps_tkeep),
    .s_decoded_ps_tvalid(s_decoded_ps_tvalid),
    .s_decoded_ps_tready(s_decoded_ps_tready),
    .s_decoded_ps_tlast(s_decoded_ps_tlast),
    .s_decoded_ps_tuser(s_decoded_ps_tuser),
    .m_hre_tdata(m_hre_tdata),
    .m_hre_tkeep(m_hre_tkeep),
    .m_hre_tvalid(m_hre_tvalid),
    .m_hre_tready(m_hre_tready),
    .m_hre_tlast(m_hre_tlast),
    .m_ps_tdata(m_ps_tdata),
    .m_ps_tkeep(m_ps_tkeep),
    .m_ps_tvalid(m_ps_tvalid),
    .m_ps_tready(m_ps_tready),
    .m_ps_tlast(m_ps_tlast),
    .m_ps_tuser(m_ps_tuser),
    .m_hrt_tdata(m_hrt_tdata),
    .m_hrt_tkeep(m_hrt_tkeep),
    .m_hrt_tvalid(m_hrt_tvalid),
    .m_hrt_tready(m_hrt_tready),
    .m_hrt_tlast(m_hrt_tlast),
    .m_hrt_tuser(m_hrt_tuser),
    .m_legacy_ps_tdata(m_legacy_ps_tdata),
    .m_legacy_ps_tkeep(m_legacy_ps_tkeep),
    .m_legacy_ps_tvalid(m_legacy_ps_tvalid),
    .m_legacy_ps_tready(m_legacy_ps_tready),
    .m_legacy_ps_tlast(m_legacy_ps_tlast),
    .m_legacy_ps_tuser(m_legacy_ps_tuser),
    .live_local_ip(live_local_ip),
    .legacy_header(legacy_header),
    .legacy_src_ip(legacy_src_ip),
    .legacy_dst_ip(legacy_dst_ip),
    .legacy_src_port(legacy_src_port),
    .legacy_src_mac(legacy_src_mac),
    .external_udp_causes(external_udp_causes),
    .owner_enqueued(owner_enqueued),
    .owner_completed(owner_completed),
    .owner_idle(owner_idle),
    .ps_enqueued(ps_enqueued),
    .ps_completed(ps_completed),
    .ps_completed_ticket(ps_completed_ticket),
    .mac_faults(mac_faults),
    .rxr_egress_fault(rxr_egress_fault),
    .rxr_net_tuple(rxr_net_tuple),
    .profile_ready(profile_ready),
    .pbm_ps_header(pbm_ps_header),
    .ps_ticket(ps_ticket),
    .ps_tapped(ps_tapped),
    .event_irq(event_irq),
    .udp_causes(udp_causes)
  );
endmodule
