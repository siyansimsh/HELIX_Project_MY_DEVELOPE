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


// IP VLNV: xilinx.com:module_ref:helix_ssb_pair_mount_write_tag:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_ssb_pair_mount_write_tag,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_ssb_pair_write_tag_0_0,helix_ssb_pair_mount_write_tag,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_ssb_pair_write_tag_0_0,helix_ssb_pair_mount_write_tag,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_ssb_pair_mount_write_tag,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_ssb_pair_write_tag_0_0 (
  rf_clk,
  rf_resetn,
  rx_enable,
  fft_input_fault,
  ssb_write_tag,
  fft_input_write_tag,
  input_write_tag_fault,
  input_fault,
  overlap_replayed,
  drain_bridge_idle,
  drain_router_admitted,
  drain_pair_retired,
  s00_axis_tdata,
  s00_axis_tkeep,
  s00_axis_tvalid,
  s00_axis_tlast,
  s00_axis_tready,
  s01_axis_tdata,
  s01_axis_tkeep,
  s01_axis_tvalid,
  s01_axis_tlast,
  s01_axis_tready,
  s02_axis_tdata,
  s02_axis_tkeep,
  s02_axis_tvalid,
  s02_axis_tlast,
  s02_axis_tready,
  s03_axis_tdata,
  s03_axis_tkeep,
  s03_axis_tvalid,
  s03_axis_tlast,
  s03_axis_tready,
  m00_axis_tdata,
  m00_axis_tkeep,
  m00_axis_tvalid,
  m00_axis_tlast,
  m00_axis_tready,
  m01_axis_tdata,
  m01_axis_tkeep,
  m01_axis_tvalid,
  m01_axis_tlast,
  m01_axis_tready,
  m02_axis_tdata,
  m02_axis_tkeep,
  m02_axis_tvalid,
  m02_axis_tlast,
  m02_axis_tready,
  m03_axis_tdata,
  m03_axis_tkeep,
  m03_axis_tvalid,
  m03_axis_tlast,
  m03_axis_tready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_BUSIF s00_axis:s01_axis:s02_axis:s03_axis:m00_axis:m01_axis:m02_axis:m03_axis, ASSOCIATED_RESET rf_resetn, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
input wire rf_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 RF_RESETN RST" *)
input wire rf_resetn;
input wire rx_enable;
input wire fft_input_fault;
input wire [128 : 0] ssb_write_tag;
output wire [128 : 0] fft_input_write_tag;
output wire input_write_tag_fault;
output wire input_fault;
output wire overlap_replayed;
output wire drain_bridge_idle;
output wire [1 : 0] drain_router_admitted;
output wire drain_pair_retired;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s00_axis TDATA" *)
input wire [31 : 0] s00_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s00_axis TKEEP" *)
input wire [3 : 0] s00_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s00_axis TVALID" *)
input wire s00_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s00_axis TLAST" *)
input wire s00_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s00_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s00_axis TREADY" *)
output wire s00_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s01_axis TDATA" *)
input wire [31 : 0] s01_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s01_axis TKEEP" *)
input wire [3 : 0] s01_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s01_axis TVALID" *)
input wire s01_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s01_axis TLAST" *)
input wire s01_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s01_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s01_axis TREADY" *)
output wire s01_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s02_axis TDATA" *)
input wire [31 : 0] s02_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s02_axis TKEEP" *)
input wire [3 : 0] s02_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s02_axis TVALID" *)
input wire s02_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s02_axis TLAST" *)
input wire s02_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s02_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s02_axis TREADY" *)
output wire s02_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s03_axis TDATA" *)
input wire [31 : 0] s03_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s03_axis TKEEP" *)
input wire [3 : 0] s03_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s03_axis TVALID" *)
input wire s03_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s03_axis TLAST" *)
input wire s03_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s03_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s03_axis TREADY" *)
output wire s03_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m00_axis TDATA" *)
output wire [31 : 0] m00_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m00_axis TKEEP" *)
output wire [3 : 0] m00_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m00_axis TVALID" *)
output wire m00_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m00_axis TLAST" *)
output wire m00_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m00_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m00_axis TREADY" *)
input wire m00_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m01_axis TDATA" *)
output wire [31 : 0] m01_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m01_axis TKEEP" *)
output wire [3 : 0] m01_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m01_axis TVALID" *)
output wire m01_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m01_axis TLAST" *)
output wire m01_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m01_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m01_axis TREADY" *)
input wire m01_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m02_axis TDATA" *)
output wire [31 : 0] m02_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m02_axis TKEEP" *)
output wire [3 : 0] m02_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m02_axis TVALID" *)
output wire m02_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m02_axis TLAST" *)
output wire m02_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m02_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m02_axis TREADY" *)
input wire m02_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m03_axis TDATA" *)
output wire [31 : 0] m03_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m03_axis TKEEP" *)
output wire [3 : 0] m03_axis_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m03_axis TVALID" *)
output wire m03_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m03_axis TLAST" *)
output wire m03_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m03_axis, TDATA_NUM_BYTES 4, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m03_axis TREADY" *)
input wire m03_axis_tready;

  helix_ssb_pair_mount_write_tag inst (
    .rf_clk(rf_clk),
    .rf_resetn(rf_resetn),
    .rx_enable(rx_enable),
    .fft_input_fault(fft_input_fault),
    .ssb_write_tag(ssb_write_tag),
    .fft_input_write_tag(fft_input_write_tag),
    .input_write_tag_fault(input_write_tag_fault),
    .input_fault(input_fault),
    .overlap_replayed(overlap_replayed),
    .drain_bridge_idle(drain_bridge_idle),
    .drain_router_admitted(drain_router_admitted),
    .drain_pair_retired(drain_pair_retired),
    .s00_axis_tdata(s00_axis_tdata),
    .s00_axis_tkeep(s00_axis_tkeep),
    .s00_axis_tvalid(s00_axis_tvalid),
    .s00_axis_tlast(s00_axis_tlast),
    .s00_axis_tready(s00_axis_tready),
    .s01_axis_tdata(s01_axis_tdata),
    .s01_axis_tkeep(s01_axis_tkeep),
    .s01_axis_tvalid(s01_axis_tvalid),
    .s01_axis_tlast(s01_axis_tlast),
    .s01_axis_tready(s01_axis_tready),
    .s02_axis_tdata(s02_axis_tdata),
    .s02_axis_tkeep(s02_axis_tkeep),
    .s02_axis_tvalid(s02_axis_tvalid),
    .s02_axis_tlast(s02_axis_tlast),
    .s02_axis_tready(s02_axis_tready),
    .s03_axis_tdata(s03_axis_tdata),
    .s03_axis_tkeep(s03_axis_tkeep),
    .s03_axis_tvalid(s03_axis_tvalid),
    .s03_axis_tlast(s03_axis_tlast),
    .s03_axis_tready(s03_axis_tready),
    .m00_axis_tdata(m00_axis_tdata),
    .m00_axis_tkeep(m00_axis_tkeep),
    .m00_axis_tvalid(m00_axis_tvalid),
    .m00_axis_tlast(m00_axis_tlast),
    .m00_axis_tready(m00_axis_tready),
    .m01_axis_tdata(m01_axis_tdata),
    .m01_axis_tkeep(m01_axis_tkeep),
    .m01_axis_tvalid(m01_axis_tvalid),
    .m01_axis_tlast(m01_axis_tlast),
    .m01_axis_tready(m01_axis_tready),
    .m02_axis_tdata(m02_axis_tdata),
    .m02_axis_tkeep(m02_axis_tkeep),
    .m02_axis_tvalid(m02_axis_tvalid),
    .m02_axis_tlast(m02_axis_tlast),
    .m02_axis_tready(m02_axis_tready),
    .m03_axis_tdata(m03_axis_tdata),
    .m03_axis_tkeep(m03_axis_tkeep),
    .m03_axis_tvalid(m03_axis_tvalid),
    .m03_axis_tlast(m03_axis_tlast),
    .m03_axis_tready(m03_axis_tready)
  );
endmodule
