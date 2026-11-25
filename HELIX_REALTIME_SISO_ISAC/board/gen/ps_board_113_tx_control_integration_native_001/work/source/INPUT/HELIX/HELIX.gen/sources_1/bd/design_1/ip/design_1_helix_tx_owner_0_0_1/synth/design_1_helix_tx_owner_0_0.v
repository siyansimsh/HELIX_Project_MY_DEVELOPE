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


// IP VLNV: xilinx.com:module_ref:helix_tx_owner_mount_board:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_tx_owner_mount_board,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_tx_owner_0_0,helix_tx_owner_mount_board,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_tx_owner_0_0,helix_tx_owner_mount_board,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_tx_owner_mount_board,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_tx_owner_0_0 (
  ctrl_clk,
  ctrl_resetn,
  dac_clk,
  rf_cfg_resetn,
  raw_axis_resetn,
  raw_producer_resetn,
  owner_permit,
  run_rf_resetn,
  emergency,
  ofdm_busy,
  ups_starvation,
  s_tgp_awaddr,
  s_tgp_awprot,
  s_tgp_awvalid,
  s_tgp_awready,
  s_tgp_wdata,
  s_tgp_wstrb,
  s_tgp_wvalid,
  s_tgp_wready,
  s_tgp_bresp,
  s_tgp_bvalid,
  s_tgp_bready,
  s_tgp_araddr,
  s_tgp_arprot,
  s_tgp_arvalid,
  s_tgp_arready,
  s_tgp_rdata,
  s_tgp_rresp,
  s_tgp_rvalid,
  s_tgp_rready,
  s_tcc_awaddr,
  s_tcc_awprot,
  s_tcc_awvalid,
  s_tcc_awready,
  s_tcc_wdata,
  s_tcc_wstrb,
  s_tcc_wvalid,
  s_tcc_wready,
  s_tcc_bresp,
  s_tcc_bvalid,
  s_tcc_bready,
  s_tcc_araddr,
  s_tcc_arprot,
  s_tcc_arvalid,
  s_tcc_arready,
  s_tcc_rdata,
  s_tcc_rresp,
  s_tcc_rvalid,
  s_tcc_rready,
  m_ofdm_cfg_awaddr,
  m_ofdm_cfg_awprot,
  m_ofdm_cfg_awvalid,
  m_ofdm_cfg_awready,
  m_ofdm_cfg_wdata,
  m_ofdm_cfg_wstrb,
  m_ofdm_cfg_wvalid,
  m_ofdm_cfg_wready,
  m_ofdm_cfg_bresp,
  m_ofdm_cfg_bvalid,
  m_ofdm_cfg_bready,
  m_ofdm_cfg_araddr,
  m_ofdm_cfg_arprot,
  m_ofdm_cfg_arvalid,
  m_ofdm_cfg_arready,
  m_ofdm_cfg_rdata,
  m_ofdm_cfg_rresp,
  m_ofdm_cfg_rvalid,
  m_ofdm_cfg_rready,
  m_ups_cfg_awaddr,
  m_ups_cfg_awprot,
  m_ups_cfg_awvalid,
  m_ups_cfg_awready,
  m_ups_cfg_wdata,
  m_ups_cfg_wstrb,
  m_ups_cfg_wvalid,
  m_ups_cfg_wready,
  m_ups_cfg_bresp,
  m_ups_cfg_bvalid,
  m_ups_cfg_bready,
  m_ups_cfg_araddr,
  m_ups_cfg_arprot,
  m_ups_cfg_arvalid,
  m_ups_cfg_arready,
  m_ups_cfg_rdata,
  m_ups_cfg_rresp,
  m_ups_cfg_rvalid,
  m_ups_cfg_rready,
  s_stream_tdata,
  s_stream_tlast,
  s_stream_tvalid,
  s_stream_tready,
  m_grid_tdata,
  m_grid_tkeep,
  m_grid_tlast,
  m_grid_tvalid,
  m_grid_tready,
  s_cp_tdata,
  s_cp_tkeep,
  s_cp_tlast,
  s_cp_tvalid,
  s_cp_tready,
  m_cp_tdata,
  m_cp_tkeep,
  m_cp_tlast,
  m_cp_tvalid,
  m_cp_tready,
  s_raw_tdata,
  s_raw_tkeep,
  s_raw_tlast,
  s_raw_tvalid,
  s_raw_tready,
  m_dac_tdata,
  m_dac_tkeep,
  m_dac_tlast,
  m_dac_tvalid,
  m_dac_tready,
  dac_axis_resetn,
  rf_dac_clock_valid,
  ups_trigger,
  ready_violation,
  reset_violation,
  profile_ready,
  profile_version,
  profile_faults,
  frontend_faults,
  command_fault,
  owner_fault
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_CLK, ASSOCIATED_RESET ctrl_resetn, ASSOCIATED_BUSIF s_tgp:s_tcc, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 CTRL_CLK CLK" *)
input wire ctrl_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME ctrl_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 ctrl_resetn RST" *)
input wire ctrl_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME DAC_CLK, ASSOCIATED_BUSIF s_stream:m_grid:s_cp:m_cp:s_raw:m_dac:m_ofdm_cfg:m_ups_cfg, ASSOCIATED_RESET dac_axis_resetn, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 DAC_CLK CLK" *)
input wire dac_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_cfg_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rf_cfg_resetn RST" *)
input wire rf_cfg_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME raw_axis_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 raw_axis_resetn RST" *)
input wire raw_axis_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME raw_producer_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 raw_producer_resetn RST" *)
input wire raw_producer_resetn;
input wire owner_permit;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME run_rf_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 run_rf_resetn RST" *)
input wire run_rf_resetn;
input wire emergency;
input wire ofdm_busy;
input wire ups_starvation;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWADDR" *)
input wire [11 : 0] s_tgp_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWPROT" *)
input wire [2 : 0] s_tgp_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWVALID" *)
input wire s_tgp_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWREADY" *)
output wire s_tgp_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WDATA" *)
input wire [31 : 0] s_tgp_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WSTRB" *)
input wire [3 : 0] s_tgp_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WVALID" *)
input wire s_tgp_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WREADY" *)
output wire s_tgp_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BRESP" *)
output wire [1 : 0] s_tgp_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BVALID" *)
output wire s_tgp_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BREADY" *)
input wire s_tgp_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARADDR" *)
input wire [11 : 0] s_tgp_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARPROT" *)
input wire [2 : 0] s_tgp_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARVALID" *)
input wire s_tgp_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARREADY" *)
output wire s_tgp_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RDATA" *)
output wire [31 : 0] s_tgp_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RRESP" *)
output wire [1 : 0] s_tgp_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RVALID" *)
output wire s_tgp_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_tgp, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RREADY" *)
input wire s_tgp_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWADDR" *)
input wire [11 : 0] s_tcc_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWPROT" *)
input wire [2 : 0] s_tcc_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWVALID" *)
input wire s_tcc_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWREADY" *)
output wire s_tcc_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WDATA" *)
input wire [31 : 0] s_tcc_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WSTRB" *)
input wire [3 : 0] s_tcc_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WVALID" *)
input wire s_tcc_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WREADY" *)
output wire s_tcc_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BRESP" *)
output wire [1 : 0] s_tcc_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BVALID" *)
output wire s_tcc_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BREADY" *)
input wire s_tcc_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARADDR" *)
input wire [11 : 0] s_tcc_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARPROT" *)
input wire [2 : 0] s_tcc_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARVALID" *)
input wire s_tcc_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARREADY" *)
output wire s_tcc_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RDATA" *)
output wire [31 : 0] s_tcc_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RRESP" *)
output wire [1 : 0] s_tcc_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RVALID" *)
output wire s_tcc_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_tcc, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RREADY" *)
input wire s_tcc_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWADDR" *)
output wire [11 : 0] m_ofdm_cfg_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWPROT" *)
output wire [2 : 0] m_ofdm_cfg_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWVALID" *)
output wire m_ofdm_cfg_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWREADY" *)
input wire m_ofdm_cfg_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WDATA" *)
output wire [31 : 0] m_ofdm_cfg_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WSTRB" *)
output wire [3 : 0] m_ofdm_cfg_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WVALID" *)
output wire m_ofdm_cfg_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WREADY" *)
input wire m_ofdm_cfg_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BRESP" *)
input wire [1 : 0] m_ofdm_cfg_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BVALID" *)
input wire m_ofdm_cfg_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BREADY" *)
output wire m_ofdm_cfg_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARADDR" *)
output wire [11 : 0] m_ofdm_cfg_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARPROT" *)
output wire [2 : 0] m_ofdm_cfg_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARVALID" *)
output wire m_ofdm_cfg_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARREADY" *)
input wire m_ofdm_cfg_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RDATA" *)
input wire [31 : 0] m_ofdm_cfg_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RRESP" *)
input wire [1 : 0] m_ofdm_cfg_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RVALID" *)
input wire m_ofdm_cfg_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_ofdm_cfg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 245760000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, NUM_READ_THREADS 1, NUM\
_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RREADY" *)
output wire m_ofdm_cfg_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWADDR" *)
output wire [11 : 0] m_ups_cfg_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWPROT" *)
output wire [2 : 0] m_ups_cfg_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWVALID" *)
output wire m_ups_cfg_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWREADY" *)
input wire m_ups_cfg_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WDATA" *)
output wire [31 : 0] m_ups_cfg_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WSTRB" *)
output wire [3 : 0] m_ups_cfg_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WVALID" *)
output wire m_ups_cfg_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WREADY" *)
input wire m_ups_cfg_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BRESP" *)
input wire [1 : 0] m_ups_cfg_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BVALID" *)
input wire m_ups_cfg_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BREADY" *)
output wire m_ups_cfg_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARADDR" *)
output wire [11 : 0] m_ups_cfg_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARPROT" *)
output wire [2 : 0] m_ups_cfg_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARVALID" *)
output wire m_ups_cfg_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARREADY" *)
input wire m_ups_cfg_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RDATA" *)
input wire [31 : 0] m_ups_cfg_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RRESP" *)
input wire [1 : 0] m_ups_cfg_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RVALID" *)
input wire m_ups_cfg_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_ups_cfg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 245760000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, NUM_READ_THREADS 1, NUM_\
WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RREADY" *)
output wire m_ups_cfg_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TDATA" *)
input wire [63 : 0] s_stream_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TLAST" *)
input wire s_stream_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TVALID" *)
input wire s_stream_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_stream, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TREADY" *)
output wire s_stream_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TDATA" *)
output wire [63 : 0] m_grid_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TKEEP" *)
output wire [7 : 0] m_grid_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TLAST" *)
output wire m_grid_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TVALID" *)
output wire m_grid_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_grid, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TREADY" *)
input wire m_grid_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TDATA" *)
input wire [63 : 0] s_cp_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TKEEP" *)
input wire [7 : 0] s_cp_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TLAST" *)
input wire s_cp_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TVALID" *)
input wire s_cp_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_cp, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TREADY" *)
output wire s_cp_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TDATA" *)
output wire [63 : 0] m_cp_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TKEEP" *)
output wire [7 : 0] m_cp_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TLAST" *)
output wire m_cp_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TVALID" *)
output wire m_cp_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_cp, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TREADY" *)
input wire m_cp_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TDATA" *)
input wire [63 : 0] s_raw_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TKEEP" *)
input wire [7 : 0] s_raw_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TLAST" *)
input wire s_raw_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TVALID" *)
input wire s_raw_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_raw, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TREADY" *)
output wire s_raw_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TDATA" *)
output wire [63 : 0] m_dac_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TKEEP" *)
output wire [7 : 0] m_dac_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TLAST" *)
output wire m_dac_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TVALID" *)
output wire m_dac_tvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_dac, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TREADY" *)
input wire m_dac_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME dac_axis_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 dac_axis_resetn RST" *)
output wire dac_axis_resetn;
output wire rf_dac_clock_valid;
output wire ups_trigger;
output wire ready_violation;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME reset_violation, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 reset_violation RST" *)
output wire reset_violation;
output wire profile_ready;
output wire [63 : 0] profile_version;
output wire [31 : 0] profile_faults;
output wire [31 : 0] frontend_faults;
output wire command_fault;
output wire owner_fault;

  helix_tx_owner_mount_board inst (
    .ctrl_clk(ctrl_clk),
    .ctrl_resetn(ctrl_resetn),
    .dac_clk(dac_clk),
    .rf_cfg_resetn(rf_cfg_resetn),
    .raw_axis_resetn(raw_axis_resetn),
    .raw_producer_resetn(raw_producer_resetn),
    .owner_permit(owner_permit),
    .run_rf_resetn(run_rf_resetn),
    .emergency(emergency),
    .ofdm_busy(ofdm_busy),
    .ups_starvation(ups_starvation),
    .s_tgp_awaddr(s_tgp_awaddr),
    .s_tgp_awprot(s_tgp_awprot),
    .s_tgp_awvalid(s_tgp_awvalid),
    .s_tgp_awready(s_tgp_awready),
    .s_tgp_wdata(s_tgp_wdata),
    .s_tgp_wstrb(s_tgp_wstrb),
    .s_tgp_wvalid(s_tgp_wvalid),
    .s_tgp_wready(s_tgp_wready),
    .s_tgp_bresp(s_tgp_bresp),
    .s_tgp_bvalid(s_tgp_bvalid),
    .s_tgp_bready(s_tgp_bready),
    .s_tgp_araddr(s_tgp_araddr),
    .s_tgp_arprot(s_tgp_arprot),
    .s_tgp_arvalid(s_tgp_arvalid),
    .s_tgp_arready(s_tgp_arready),
    .s_tgp_rdata(s_tgp_rdata),
    .s_tgp_rresp(s_tgp_rresp),
    .s_tgp_rvalid(s_tgp_rvalid),
    .s_tgp_rready(s_tgp_rready),
    .s_tcc_awaddr(s_tcc_awaddr),
    .s_tcc_awprot(s_tcc_awprot),
    .s_tcc_awvalid(s_tcc_awvalid),
    .s_tcc_awready(s_tcc_awready),
    .s_tcc_wdata(s_tcc_wdata),
    .s_tcc_wstrb(s_tcc_wstrb),
    .s_tcc_wvalid(s_tcc_wvalid),
    .s_tcc_wready(s_tcc_wready),
    .s_tcc_bresp(s_tcc_bresp),
    .s_tcc_bvalid(s_tcc_bvalid),
    .s_tcc_bready(s_tcc_bready),
    .s_tcc_araddr(s_tcc_araddr),
    .s_tcc_arprot(s_tcc_arprot),
    .s_tcc_arvalid(s_tcc_arvalid),
    .s_tcc_arready(s_tcc_arready),
    .s_tcc_rdata(s_tcc_rdata),
    .s_tcc_rresp(s_tcc_rresp),
    .s_tcc_rvalid(s_tcc_rvalid),
    .s_tcc_rready(s_tcc_rready),
    .m_ofdm_cfg_awaddr(m_ofdm_cfg_awaddr),
    .m_ofdm_cfg_awprot(m_ofdm_cfg_awprot),
    .m_ofdm_cfg_awvalid(m_ofdm_cfg_awvalid),
    .m_ofdm_cfg_awready(m_ofdm_cfg_awready),
    .m_ofdm_cfg_wdata(m_ofdm_cfg_wdata),
    .m_ofdm_cfg_wstrb(m_ofdm_cfg_wstrb),
    .m_ofdm_cfg_wvalid(m_ofdm_cfg_wvalid),
    .m_ofdm_cfg_wready(m_ofdm_cfg_wready),
    .m_ofdm_cfg_bresp(m_ofdm_cfg_bresp),
    .m_ofdm_cfg_bvalid(m_ofdm_cfg_bvalid),
    .m_ofdm_cfg_bready(m_ofdm_cfg_bready),
    .m_ofdm_cfg_araddr(m_ofdm_cfg_araddr),
    .m_ofdm_cfg_arprot(m_ofdm_cfg_arprot),
    .m_ofdm_cfg_arvalid(m_ofdm_cfg_arvalid),
    .m_ofdm_cfg_arready(m_ofdm_cfg_arready),
    .m_ofdm_cfg_rdata(m_ofdm_cfg_rdata),
    .m_ofdm_cfg_rresp(m_ofdm_cfg_rresp),
    .m_ofdm_cfg_rvalid(m_ofdm_cfg_rvalid),
    .m_ofdm_cfg_rready(m_ofdm_cfg_rready),
    .m_ups_cfg_awaddr(m_ups_cfg_awaddr),
    .m_ups_cfg_awprot(m_ups_cfg_awprot),
    .m_ups_cfg_awvalid(m_ups_cfg_awvalid),
    .m_ups_cfg_awready(m_ups_cfg_awready),
    .m_ups_cfg_wdata(m_ups_cfg_wdata),
    .m_ups_cfg_wstrb(m_ups_cfg_wstrb),
    .m_ups_cfg_wvalid(m_ups_cfg_wvalid),
    .m_ups_cfg_wready(m_ups_cfg_wready),
    .m_ups_cfg_bresp(m_ups_cfg_bresp),
    .m_ups_cfg_bvalid(m_ups_cfg_bvalid),
    .m_ups_cfg_bready(m_ups_cfg_bready),
    .m_ups_cfg_araddr(m_ups_cfg_araddr),
    .m_ups_cfg_arprot(m_ups_cfg_arprot),
    .m_ups_cfg_arvalid(m_ups_cfg_arvalid),
    .m_ups_cfg_arready(m_ups_cfg_arready),
    .m_ups_cfg_rdata(m_ups_cfg_rdata),
    .m_ups_cfg_rresp(m_ups_cfg_rresp),
    .m_ups_cfg_rvalid(m_ups_cfg_rvalid),
    .m_ups_cfg_rready(m_ups_cfg_rready),
    .s_stream_tdata(s_stream_tdata),
    .s_stream_tlast(s_stream_tlast),
    .s_stream_tvalid(s_stream_tvalid),
    .s_stream_tready(s_stream_tready),
    .m_grid_tdata(m_grid_tdata),
    .m_grid_tkeep(m_grid_tkeep),
    .m_grid_tlast(m_grid_tlast),
    .m_grid_tvalid(m_grid_tvalid),
    .m_grid_tready(m_grid_tready),
    .s_cp_tdata(s_cp_tdata),
    .s_cp_tkeep(s_cp_tkeep),
    .s_cp_tlast(s_cp_tlast),
    .s_cp_tvalid(s_cp_tvalid),
    .s_cp_tready(s_cp_tready),
    .m_cp_tdata(m_cp_tdata),
    .m_cp_tkeep(m_cp_tkeep),
    .m_cp_tlast(m_cp_tlast),
    .m_cp_tvalid(m_cp_tvalid),
    .m_cp_tready(m_cp_tready),
    .s_raw_tdata(s_raw_tdata),
    .s_raw_tkeep(s_raw_tkeep),
    .s_raw_tlast(s_raw_tlast),
    .s_raw_tvalid(s_raw_tvalid),
    .s_raw_tready(s_raw_tready),
    .m_dac_tdata(m_dac_tdata),
    .m_dac_tkeep(m_dac_tkeep),
    .m_dac_tlast(m_dac_tlast),
    .m_dac_tvalid(m_dac_tvalid),
    .m_dac_tready(m_dac_tready),
    .dac_axis_resetn(dac_axis_resetn),
    .rf_dac_clock_valid(rf_dac_clock_valid),
    .ups_trigger(ups_trigger),
    .ready_violation(ready_violation),
    .reset_violation(reset_violation),
    .profile_ready(profile_ready),
    .profile_version(profile_version),
    .profile_faults(profile_faults),
    .frontend_faults(frontend_faults),
    .command_fault(command_fault),
    .owner_fault(owner_fault)
  );
endmodule
