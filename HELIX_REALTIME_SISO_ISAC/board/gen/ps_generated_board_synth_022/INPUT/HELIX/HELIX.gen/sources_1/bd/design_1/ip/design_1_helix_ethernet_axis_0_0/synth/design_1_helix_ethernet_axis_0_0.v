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


// IP VLNV: xilinx.com:module_ref:helix_ethernet_axis_mount_retained_lifetime:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_ethernet_axis_mount_retained_lifetime,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_ethernet_axis_0_0,helix_ethernet_axis_mount_retained_lifetime,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_ethernet_axis_0_0,helix_ethernet_axis_mount_retained_lifetime,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_ethernet_axis_mount_retained_lifetime,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_ethernet_axis_0_0 (
  udp_clk,
  udp_resetn,
  s_mac_rx_tdata,
  s_mac_rx_tkeep,
  s_mac_rx_tvalid,
  s_mac_rx_tready,
  s_mac_rx_tlast,
  s_mac_rx_tuser,
  m_mac_tx_tdata,
  m_mac_tx_tkeep,
  m_mac_tx_tvalid,
  m_mac_tx_tready,
  m_mac_tx_tlast,
  m_mac_tx_tuser,
  m_udp_rx_tdata,
  m_udp_rx_tkeep,
  m_udp_rx_tvalid,
  m_udp_rx_tready,
  m_udp_rx_tlast,
  m_udp_rx_tuser,
  s_udp_tx_tdata,
  s_udp_tx_tkeep,
  s_udp_tx_tvalid,
  s_udp_tx_tready,
  s_udp_tx_tlast,
  s_udp_tx_tuser,
  m_hrc_tdata,
  m_hrc_tkeep,
  m_hrc_tvalid,
  m_hrc_tready,
  m_hrc_tlast,
  m_hrc_tuser,
  s_hrt_tdata,
  s_hrt_tkeep,
  s_hrt_tvalid,
  s_hrt_tready,
  s_hrt_tlast,
  s_hrt_tuser,
  s_legacy_ps_tdata,
  s_legacy_ps_tkeep,
  s_legacy_ps_tvalid,
  s_legacy_ps_tready,
  s_legacy_ps_tlast,
  s_legacy_ps_tuser,
  s_rxr_tdata,
  s_rxr_tkeep,
  s_rxr_tvalid,
  s_rxr_tready,
  s_rxr_tlast,
  s_rxr_tuser,
  s_rf_payload_tdata,
  s_rf_payload_tkeep,
  s_rf_payload_tvalid,
  s_rf_payload_tready,
  s_rf_payload_tlast,
  s_rf_payload_tuser,
  m_rf_payload_tdata,
  m_rf_payload_tvalid,
  m_rf_payload_tready,
  m_rf_payload_tlast,
  runtime_cancel,
  profile_ready,
  raw_lifetime_valid,
  retained_lifetime_valid,
  pbm_fatal,
  external_udp_causes,
  xgmii_data,
  xgmii_ctrl,
  tx_fifo_bad,
  tx_overflow,
  tx_underflow,
  rx_bad_frame,
  rx_bad_fcs,
  rx_overflow,
  rx_fifo_bad,
  rx_fifo_good,
  ps_ticket,
  ps_tapped,
  rf_header,
  udp_length,
  owner_enqueued,
  owner_completed,
  owner_idle,
  ps_enqueued,
  ps_completed,
  ps_completed_ticket,
  mac_faults,
  udp_causes
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF s_mac_rx:m_mac_tx:m_udp_rx:s_udp_tx:m_hrc:s_hrt:s_legacy_ps:s_rxr:s_rf_payload:m_rf_payload, ASSOCIATED_RESET udp_resetn, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
input wire udp_resetn;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TDATA" *)
input wire [63 : 0] s_mac_rx_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TKEEP" *)
input wire [7 : 0] s_mac_rx_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TVALID" *)
input wire s_mac_rx_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TREADY" *)
output wire s_mac_rx_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TLAST" *)
input wire s_mac_rx_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_mac_rx, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_mac_rx TUSER" *)
input wire s_mac_rx_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TDATA" *)
output wire [63 : 0] m_mac_tx_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TKEEP" *)
output wire [7 : 0] m_mac_tx_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TVALID" *)
output wire m_mac_tx_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TREADY" *)
input wire m_mac_tx_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TLAST" *)
output wire m_mac_tx_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_mac_tx, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_mac_tx TUSER" *)
output wire m_mac_tx_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TDATA" *)
output wire [63 : 0] m_udp_rx_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TKEEP" *)
output wire [7 : 0] m_udp_rx_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TVALID" *)
output wire m_udp_rx_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TREADY" *)
input wire m_udp_rx_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TLAST" *)
output wire m_udp_rx_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_udp_rx, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_udp_rx TUSER" *)
output wire m_udp_rx_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TDATA" *)
input wire [63 : 0] s_udp_tx_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TKEEP" *)
input wire [7 : 0] s_udp_tx_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TVALID" *)
input wire s_udp_tx_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TREADY" *)
output wire s_udp_tx_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TLAST" *)
input wire s_udp_tx_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_udp_tx, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_udp_tx TUSER" *)
input wire s_udp_tx_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TDATA" *)
output wire [63 : 0] m_hrc_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TKEEP" *)
output wire [7 : 0] m_hrc_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TVALID" *)
output wire m_hrc_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TREADY" *)
input wire m_hrc_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TLAST" *)
output wire m_hrc_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_hrc, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_hrc TUSER" *)
output wire m_hrc_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TDATA" *)
input wire [63 : 0] s_hrt_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TKEEP" *)
input wire [7 : 0] s_hrt_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TVALID" *)
input wire s_hrt_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TREADY" *)
output wire s_hrt_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TLAST" *)
input wire s_hrt_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_hrt, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_hrt TUSER" *)
input wire s_hrt_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TDATA" *)
input wire [63 : 0] s_legacy_ps_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TKEEP" *)
input wire [7 : 0] s_legacy_ps_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TVALID" *)
input wire s_legacy_ps_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TREADY" *)
output wire s_legacy_ps_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TLAST" *)
input wire s_legacy_ps_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_legacy_ps, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_legacy_ps TUSER" *)
input wire s_legacy_ps_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TDATA" *)
input wire [63 : 0] s_rxr_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TKEEP" *)
input wire [7 : 0] s_rxr_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TVALID" *)
input wire s_rxr_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TREADY" *)
output wire s_rxr_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TLAST" *)
input wire s_rxr_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_rxr, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rxr TUSER" *)
input wire s_rxr_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TDATA" *)
input wire [63 : 0] s_rf_payload_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TKEEP" *)
input wire [7 : 0] s_rf_payload_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TVALID" *)
input wire s_rf_payload_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TREADY" *)
output wire s_rf_payload_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TLAST" *)
input wire s_rf_payload_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_rf_payload, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_rf_payload TUSER" *)
input wire s_rf_payload_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rf_payload TDATA" *)
output wire [63 : 0] m_rf_payload_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rf_payload TVALID" *)
output wire m_rf_payload_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rf_payload TREADY" *)
input wire m_rf_payload_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_rf_payload, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rf_payload TLAST" *)
output wire m_rf_payload_tlast;
input wire runtime_cancel;
input wire profile_ready;
input wire raw_lifetime_valid;
input wire retained_lifetime_valid;
input wire pbm_fatal;
input wire [31 : 0] external_udp_causes;
input wire [63 : 0] xgmii_data;
input wire [7 : 0] xgmii_ctrl;
input wire tx_fifo_bad;
input wire tx_overflow;
input wire tx_underflow;
input wire rx_bad_frame;
input wire rx_bad_fcs;
input wire rx_overflow;
input wire rx_fifo_bad;
input wire rx_fifo_good;
input wire [63 : 0] ps_ticket;
input wire ps_tapped;
input wire rf_header;
input wire [15 : 0] udp_length;
output wire [191 : 0] owner_enqueued;
output wire [191 : 0] owner_completed;
output wire [2 : 0] owner_idle;
output wire [63 : 0] ps_enqueued;
output wire [63 : 0] ps_completed;
output wire [63 : 0] ps_completed_ticket;
output wire [31 : 0] mac_faults;
output wire [31 : 0] udp_causes;

  helix_ethernet_axis_mount_retained_lifetime inst (
    .udp_clk(udp_clk),
    .udp_resetn(udp_resetn),
    .s_mac_rx_tdata(s_mac_rx_tdata),
    .s_mac_rx_tkeep(s_mac_rx_tkeep),
    .s_mac_rx_tvalid(s_mac_rx_tvalid),
    .s_mac_rx_tready(s_mac_rx_tready),
    .s_mac_rx_tlast(s_mac_rx_tlast),
    .s_mac_rx_tuser(s_mac_rx_tuser),
    .m_mac_tx_tdata(m_mac_tx_tdata),
    .m_mac_tx_tkeep(m_mac_tx_tkeep),
    .m_mac_tx_tvalid(m_mac_tx_tvalid),
    .m_mac_tx_tready(m_mac_tx_tready),
    .m_mac_tx_tlast(m_mac_tx_tlast),
    .m_mac_tx_tuser(m_mac_tx_tuser),
    .m_udp_rx_tdata(m_udp_rx_tdata),
    .m_udp_rx_tkeep(m_udp_rx_tkeep),
    .m_udp_rx_tvalid(m_udp_rx_tvalid),
    .m_udp_rx_tready(m_udp_rx_tready),
    .m_udp_rx_tlast(m_udp_rx_tlast),
    .m_udp_rx_tuser(m_udp_rx_tuser),
    .s_udp_tx_tdata(s_udp_tx_tdata),
    .s_udp_tx_tkeep(s_udp_tx_tkeep),
    .s_udp_tx_tvalid(s_udp_tx_tvalid),
    .s_udp_tx_tready(s_udp_tx_tready),
    .s_udp_tx_tlast(s_udp_tx_tlast),
    .s_udp_tx_tuser(s_udp_tx_tuser),
    .m_hrc_tdata(m_hrc_tdata),
    .m_hrc_tkeep(m_hrc_tkeep),
    .m_hrc_tvalid(m_hrc_tvalid),
    .m_hrc_tready(m_hrc_tready),
    .m_hrc_tlast(m_hrc_tlast),
    .m_hrc_tuser(m_hrc_tuser),
    .s_hrt_tdata(s_hrt_tdata),
    .s_hrt_tkeep(s_hrt_tkeep),
    .s_hrt_tvalid(s_hrt_tvalid),
    .s_hrt_tready(s_hrt_tready),
    .s_hrt_tlast(s_hrt_tlast),
    .s_hrt_tuser(s_hrt_tuser),
    .s_legacy_ps_tdata(s_legacy_ps_tdata),
    .s_legacy_ps_tkeep(s_legacy_ps_tkeep),
    .s_legacy_ps_tvalid(s_legacy_ps_tvalid),
    .s_legacy_ps_tready(s_legacy_ps_tready),
    .s_legacy_ps_tlast(s_legacy_ps_tlast),
    .s_legacy_ps_tuser(s_legacy_ps_tuser),
    .s_rxr_tdata(s_rxr_tdata),
    .s_rxr_tkeep(s_rxr_tkeep),
    .s_rxr_tvalid(s_rxr_tvalid),
    .s_rxr_tready(s_rxr_tready),
    .s_rxr_tlast(s_rxr_tlast),
    .s_rxr_tuser(s_rxr_tuser),
    .s_rf_payload_tdata(s_rf_payload_tdata),
    .s_rf_payload_tkeep(s_rf_payload_tkeep),
    .s_rf_payload_tvalid(s_rf_payload_tvalid),
    .s_rf_payload_tready(s_rf_payload_tready),
    .s_rf_payload_tlast(s_rf_payload_tlast),
    .s_rf_payload_tuser(s_rf_payload_tuser),
    .m_rf_payload_tdata(m_rf_payload_tdata),
    .m_rf_payload_tvalid(m_rf_payload_tvalid),
    .m_rf_payload_tready(m_rf_payload_tready),
    .m_rf_payload_tlast(m_rf_payload_tlast),
    .runtime_cancel(runtime_cancel),
    .profile_ready(profile_ready),
    .raw_lifetime_valid(raw_lifetime_valid),
    .retained_lifetime_valid(retained_lifetime_valid),
    .pbm_fatal(pbm_fatal),
    .external_udp_causes(external_udp_causes),
    .xgmii_data(xgmii_data),
    .xgmii_ctrl(xgmii_ctrl),
    .tx_fifo_bad(tx_fifo_bad),
    .tx_overflow(tx_overflow),
    .tx_underflow(tx_underflow),
    .rx_bad_frame(rx_bad_frame),
    .rx_bad_fcs(rx_bad_fcs),
    .rx_overflow(rx_overflow),
    .rx_fifo_bad(rx_fifo_bad),
    .rx_fifo_good(rx_fifo_good),
    .ps_ticket(ps_ticket),
    .ps_tapped(ps_tapped),
    .rf_header(rf_header),
    .udp_length(udp_length),
    .owner_enqueued(owner_enqueued),
    .owner_completed(owner_completed),
    .owner_idle(owner_idle),
    .ps_enqueued(ps_enqueued),
    .ps_completed(ps_completed),
    .ps_completed_ticket(ps_completed_ticket),
    .mac_faults(mac_faults),
    .udp_causes(udp_causes)
  );
endmodule
