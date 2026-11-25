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


// IP VLNV: user.org:user:stream_manager_sid1:1.1
// IP Revision: 20

(* X_CORE_INFO = "stream_manager_top_status,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_sid1_replacement_0,stream_manager_top_status,{}" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_sid1_replacement_0 (
  udp_aclk,
  udp_aresetn,
  rf_aclk,
  rf_aresetn,
  s00_axi_awaddr,
  s00_axi_awprot,
  s00_axi_awvalid,
  s00_axi_awready,
  s00_axi_wdata,
  s00_axi_wstrb,
  s00_axi_wvalid,
  s00_axi_wready,
  s00_axi_bresp,
  s00_axi_bvalid,
  s00_axi_bready,
  s00_axi_araddr,
  s00_axi_arprot,
  s00_axi_arvalid,
  s00_axi_arready,
  s00_axi_rdata,
  s00_axi_rresp,
  s00_axi_rvalid,
  s00_axi_rready,
  s00_udp_axis_tready,
  s00_udp_axis_tdata,
  s00_udp_axis_tlast,
  s00_udp_axis_tvalid,
  s01_rf_axis_tready,
  s01_rf_axis_tdata,
  s01_rf_axis_tlast,
  s01_rf_axis_tvalid,
  m00_udp_axis_tvalid,
  m00_udp_axis_tdata,
  m00_udp_axis_tlast,
  m00_udp_axis_tready,
  m00_udp_axis_tuser,
  m01_rf_axis_tvalid,
  m01_rf_axis_tdata,
  m01_rf_axis_tlast,
  m01_rf_axis_tready,
  m01_rf_axis_tuser,
  tx_init,
  rx_init,
  slot_recv,
  tx_rst_out,
  rx_rst_out,
  tx_arst_in,
  rx_arst_in,
  side_info_completed,
  descriptor_issue_valid,
  descriptor_issue_ready,
  descriptor_active_slot,
  descriptor_issue_count,
  descriptor_issue_profile,
  descriptor_completion_available,
  descriptor_side_faults,
  descriptor_consume,
  descriptor_cancel_side,
  descriptor_done,
  descriptor_fault,
  descriptor_completion_pending,
  side_info_take
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_aclk, ASSOCIATED_RESET udp_aresetn, ASSOCIATED_BUSIF M00_UDP_AXIS:S00_UDP_AXIS:S00_AXI, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 udp_aclk CLK" *)
input wire udp_aclk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_aresetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 udp_aresetn RST" *)
input wire udp_aresetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_aclk, ASSOCIATED_RESET rf_aresetn, ASSOCIATED_BUSIF S01_RF_AXIS:M01_RF_AXIS, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 rf_aclk CLK" *)
input wire rf_aclk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_aresetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rf_aresetn RST" *)
input wire rf_aresetn;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI AWADDR" *)
input wire [4 : 0] s00_axi_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI AWPROT" *)
input wire [2 : 0] s00_axi_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI AWVALID" *)
input wire s00_axi_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI AWREADY" *)
output wire s00_axi_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI WDATA" *)
input wire [31 : 0] s00_axi_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI WSTRB" *)
input wire [3 : 0] s00_axi_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI WVALID" *)
input wire s00_axi_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI WREADY" *)
output wire s00_axi_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI BRESP" *)
output wire [1 : 0] s00_axi_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI BVALID" *)
output wire s00_axi_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI BREADY" *)
input wire s00_axi_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI ARADDR" *)
input wire [4 : 0] s00_axi_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI ARPROT" *)
input wire [2 : 0] s00_axi_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI ARVALID" *)
input wire s00_axi_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI ARREADY" *)
output wire s00_axi_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI RDATA" *)
output wire [31 : 0] s00_axi_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI RRESP" *)
output wire [1 : 0] s00_axi_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI RVALID" *)
output wire s00_axi_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S00_AXI, WIZ_DATA_WIDTH 32, WIZ_NUM_REG 7, SUPPORTS_NARROW_BURST 0, DATA_WIDTH 32, PROTOCOL AXI4LITE, FREQ_HZ 156250000, ID_WIDTH 0, ADDR_WIDTH 5, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, NUM_READ_OUTSTANDING 2, NUM_WRITE_OUTSTANDING 2, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_ph\
y_tx_clk, NUM_READ_THREADS 1, NUM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 S00_AXI RREADY" *)
input wire s00_axi_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S00_UDP_AXIS TREADY" *)
output wire s00_udp_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S00_UDP_AXIS TDATA" *)
input wire [63 : 0] s00_udp_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S00_UDP_AXIS TLAST" *)
input wire s00_udp_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S00_UDP_AXIS, WIZ_DATA_WIDTH 32, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S00_UDP_AXIS TVALID" *)
input wire s00_udp_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S01_RF_AXIS TREADY" *)
output wire s01_rf_axis_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S01_RF_AXIS TDATA" *)
input wire [63 : 0] s01_rf_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S01_RF_AXIS TLAST" *)
input wire s01_rf_axis_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME S01_RF_AXIS, WIZ_DATA_WIDTH 32, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 0, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S01_RF_AXIS TVALID" *)
input wire s01_rf_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M00_UDP_AXIS TVALID" *)
output wire m00_udp_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M00_UDP_AXIS TDATA" *)
output wire [63 : 0] m00_udp_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M00_UDP_AXIS TLAST" *)
output wire m00_udp_axis_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M00_UDP_AXIS TREADY" *)
input wire m00_udp_axis_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME M00_UDP_AXIS, WIZ_DATA_WIDTH 32, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M00_UDP_AXIS TUSER" *)
output wire m00_udp_axis_tuser;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M01_RF_AXIS TVALID" *)
output wire m01_rf_axis_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M01_RF_AXIS TDATA" *)
output wire [63 : 0] m01_rf_axis_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M01_RF_AXIS TLAST" *)
output wire m01_rf_axis_tlast;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M01_RF_AXIS TREADY" *)
input wire m01_rf_axis_tready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME M01_RF_AXIS, WIZ_DATA_WIDTH 32, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 0, HAS_TLAST 1, FREQ_HZ 245760000, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M01_RF_AXIS TUSER" *)
output wire m01_rf_axis_tuser;
output wire tx_init;
output wire rx_init;
output wire slot_recv;
output wire tx_rst_out;
output wire rx_rst_out;
input wire tx_arst_in;
input wire rx_arst_in;
input wire side_info_completed;
output wire descriptor_issue_valid;
input wire descriptor_issue_ready;
output wire [63 : 0] descriptor_active_slot;
output wire [19 : 0] descriptor_issue_count;
output wire [2 : 0] descriptor_issue_profile;
input wire descriptor_completion_available;
input wire [7 : 0] descriptor_side_faults;
output wire descriptor_consume;
output wire descriptor_cancel_side;
output wire descriptor_done;
output wire [3 : 0] descriptor_fault;
output wire descriptor_completion_pending;
output wire side_info_take;

  stream_manager_top_status #(
    .C_M01_RF_AXIS_TDATA_WIDTH(64),  // Width of S_AXIS address bus. The slave accepts the read and write addresses of width C_M_AXIS_TDATA_WIDTH.
    .C_S01_RF_AXIS_TDATA_WIDTH(64),  // AXI4Stream sink: Data Width
    .C_M00_UDP_AXIS_TDATA_WIDTH(64),  // Width of S_AXIS address bus. The slave accepts the read and write addresses of width C_M_AXIS_TDATA_WIDTH.
    .C_S00_AXI_DATA_WIDTH(32),  // Width of S_AXI data bus
    .C_S00_AXI_ADDR_WIDTH(5),  // Width of S_AXI address bus
    .C_S00_UDP_AXIS_TDATA_WIDTH(64)  // AXI4Stream sink: Data Width
  ) inst (
    .udp_aclk(udp_aclk),
    .udp_aresetn(udp_aresetn),
    .rf_aclk(rf_aclk),
    .rf_aresetn(rf_aresetn),
    .s00_axi_awaddr(s00_axi_awaddr),
    .s00_axi_awprot(s00_axi_awprot),
    .s00_axi_awvalid(s00_axi_awvalid),
    .s00_axi_awready(s00_axi_awready),
    .s00_axi_wdata(s00_axi_wdata),
    .s00_axi_wstrb(s00_axi_wstrb),
    .s00_axi_wvalid(s00_axi_wvalid),
    .s00_axi_wready(s00_axi_wready),
    .s00_axi_bresp(s00_axi_bresp),
    .s00_axi_bvalid(s00_axi_bvalid),
    .s00_axi_bready(s00_axi_bready),
    .s00_axi_araddr(s00_axi_araddr),
    .s00_axi_arprot(s00_axi_arprot),
    .s00_axi_arvalid(s00_axi_arvalid),
    .s00_axi_arready(s00_axi_arready),
    .s00_axi_rdata(s00_axi_rdata),
    .s00_axi_rresp(s00_axi_rresp),
    .s00_axi_rvalid(s00_axi_rvalid),
    .s00_axi_rready(s00_axi_rready),
    .s00_udp_axis_tready(s00_udp_axis_tready),
    .s00_udp_axis_tdata(s00_udp_axis_tdata),
    .s00_udp_axis_tlast(s00_udp_axis_tlast),
    .s00_udp_axis_tvalid(s00_udp_axis_tvalid),
    .s01_rf_axis_tready(s01_rf_axis_tready),
    .s01_rf_axis_tdata(s01_rf_axis_tdata),
    .s01_rf_axis_tlast(s01_rf_axis_tlast),
    .s01_rf_axis_tvalid(s01_rf_axis_tvalid),
    .m00_udp_axis_tvalid(m00_udp_axis_tvalid),
    .m00_udp_axis_tdata(m00_udp_axis_tdata),
    .m00_udp_axis_tlast(m00_udp_axis_tlast),
    .m00_udp_axis_tready(m00_udp_axis_tready),
    .m00_udp_axis_tuser(m00_udp_axis_tuser),
    .m01_rf_axis_tvalid(m01_rf_axis_tvalid),
    .m01_rf_axis_tdata(m01_rf_axis_tdata),
    .m01_rf_axis_tlast(m01_rf_axis_tlast),
    .m01_rf_axis_tready(m01_rf_axis_tready),
    .m01_rf_axis_tuser(m01_rf_axis_tuser),
    .tx_init(tx_init),
    .rx_init(rx_init),
    .slot_recv(slot_recv),
    .tx_rst_out(tx_rst_out),
    .rx_rst_out(rx_rst_out),
    .tx_arst_in(tx_arst_in),
    .rx_arst_in(rx_arst_in),
    .side_info_completed(side_info_completed),
    .descriptor_issue_valid(descriptor_issue_valid),
    .descriptor_issue_ready(descriptor_issue_ready),
    .descriptor_active_slot(descriptor_active_slot),
    .descriptor_issue_count(descriptor_issue_count),
    .descriptor_issue_profile(descriptor_issue_profile),
    .descriptor_completion_available(descriptor_completion_available),
    .descriptor_side_faults(descriptor_side_faults),
    .descriptor_consume(descriptor_consume),
    .descriptor_cancel_side(descriptor_cancel_side),
    .descriptor_done(descriptor_done),
    .descriptor_fault(descriptor_fault),
    .descriptor_completion_pending(descriptor_completion_pending),
    .side_info_take(side_info_take)
  );
endmodule
