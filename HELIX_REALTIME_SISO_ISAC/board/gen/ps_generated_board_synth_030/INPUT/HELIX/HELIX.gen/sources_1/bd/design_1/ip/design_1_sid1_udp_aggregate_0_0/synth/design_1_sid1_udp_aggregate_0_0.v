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


// IP VLNV: xilinx.com:module_ref:sid1_udp_bd_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "sid1_udp_bd_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_sid1_udp_aggregate_0_0,sid1_udp_bd_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_sid1_udp_aggregate_0_0,sid1_udp_bd_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=sid1_udp_bd_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_sid1_udp_aggregate_0_0 (
  udp_clk,
  adc_clk,
  legacy_udp_resetn,
  mac_udp_resetn,
  adc_resetn,
  issue_valid,
  cancel_window,
  issue_slot,
  issue_count,
  issue_profile,
  issue_ready,
  consumer_slot,
  consume,
  completion_available,
  window_active,
  side_faults,
  adc_issue_valid,
  adc_packetizer_resetn,
  adc_issue_ready,
  adc_issue_fault,
  adc_issue_slot,
  adc_issue_count,
  adc_issue_profile,
  side_data,
  side_keep,
  side_user,
  side_expected_beats,
  side_valid,
  side_last,
  side_ready,
  s_legacy_axis_tdata,
  s_legacy_axis_tkeep,
  s_legacy_axis_tuser,
  s_legacy_axis_tvalid,
  s_legacy_axis_tlast,
  s_legacy_axis_tready,
  m_axis_tdata,
  m_axis_tkeep,
  m_axis_tuser,
  m_axis_tvalid,
  m_axis_tlast,
  m_axis_tready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_clk, ASSOCIATED_BUSIF S_LEGACY_AXIS:M_AXIS, ASSOCIATED_RESET legacy_udp_resetn, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 udp_clk CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME adc_clk, ASSOCIATED_RESET adc_resetn, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 adc_clk CLK" *)
input wire adc_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME legacy_udp_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 legacy_udp_resetn RST" *)
input wire legacy_udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME mac_udp_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 mac_udp_resetn RST" *)
input wire mac_udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME adc_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 adc_resetn RST" *)
input wire adc_resetn;
input wire issue_valid;
input wire cancel_window;
input wire [63 : 0] issue_slot;
input wire [19 : 0] issue_count;
input wire [2 : 0] issue_profile;
output wire issue_ready;
input wire [63 : 0] consumer_slot;
input wire consume;
output wire completion_available;
output wire window_active;
output wire [7 : 0] side_faults;
output wire adc_issue_valid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME adc_packetizer_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 adc_packetizer_resetn RST" *)
output wire adc_packetizer_resetn;
input wire adc_issue_ready;
input wire adc_issue_fault;
output wire [63 : 0] adc_issue_slot;
output wire [19 : 0] adc_issue_count;
output wire [2 : 0] adc_issue_profile;
input wire [63 : 0] side_data;
input wire [7 : 0] side_keep;
input wire [86 : 0] side_user;
input wire [9 : 0] side_expected_beats;
input wire side_valid;
input wire side_last;
output wire side_ready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TDATA" *)
input wire [63 : 0] s_legacy_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TKEEP" *)
input wire [7 : 0] s_legacy_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TUSER" *)
input wire [1 : 0] s_legacy_axis_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TVALID" *)
input wire s_legacy_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TLAST" *)
input wire s_legacy_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S_LEGACY_AXIS, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 2, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TREADY" *)
output wire s_legacy_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TDATA" *)
output wire [63 : 0] m_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TKEEP" *)
output wire [7 : 0] m_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TUSER" *)
output wire [1 : 0] m_axis_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TVALID" *)
output wire m_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TLAST" *)
output wire m_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME M_AXIS, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 2, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TREADY" *)
input wire m_axis_tready;

  sid1_udp_bd_mount inst (
    .udp_clk(udp_clk),
    .adc_clk(adc_clk),
    .legacy_udp_resetn(legacy_udp_resetn),
    .mac_udp_resetn(mac_udp_resetn),
    .adc_resetn(adc_resetn),
    .issue_valid(issue_valid),
    .cancel_window(cancel_window),
    .issue_slot(issue_slot),
    .issue_count(issue_count),
    .issue_profile(issue_profile),
    .issue_ready(issue_ready),
    .consumer_slot(consumer_slot),
    .consume(consume),
    .completion_available(completion_available),
    .window_active(window_active),
    .side_faults(side_faults),
    .adc_issue_valid(adc_issue_valid),
    .adc_packetizer_resetn(adc_packetizer_resetn),
    .adc_issue_ready(adc_issue_ready),
    .adc_issue_fault(adc_issue_fault),
    .adc_issue_slot(adc_issue_slot),
    .adc_issue_count(adc_issue_count),
    .adc_issue_profile(adc_issue_profile),
    .side_data(side_data),
    .side_keep(side_keep),
    .side_user(side_user),
    .side_expected_beats(side_expected_beats),
    .side_valid(side_valid),
    .side_last(side_last),
    .side_ready(side_ready),
    .s_legacy_axis_tdata(s_legacy_axis_tdata),
    .s_legacy_axis_tkeep(s_legacy_axis_tkeep),
    .s_legacy_axis_tuser(s_legacy_axis_tuser),
    .s_legacy_axis_tvalid(s_legacy_axis_tvalid),
    .s_legacy_axis_tlast(s_legacy_axis_tlast),
    .s_legacy_axis_tready(s_legacy_axis_tready),
    .m_axis_tdata(m_axis_tdata),
    .m_axis_tkeep(m_axis_tkeep),
    .m_axis_tuser(m_axis_tuser),
    .m_axis_tvalid(m_axis_tvalid),
    .m_axis_tlast(m_axis_tlast),
    .m_axis_tready(m_axis_tready)
  );
endmodule
