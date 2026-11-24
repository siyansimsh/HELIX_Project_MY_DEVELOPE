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


// IP VLNV: xilinx.com:module_ref:ps_hpm1_control_bd_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "ps_hpm1_control_bd_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_hpm1_control_0_0,ps_hpm1_control_bd_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_hpm1_control_0_0,ps_hpm1_control_bd_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=ps_hpm1_control_bd_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_hpm1_control_0_0 (
  ps_clk,
  ps_axi_aresetn,
  ps_resetn,
  ctrl_clk,
  ctrl_resetn,
  target_resetn,
  event_irq_ctrl,
  irq_ps,
  external_ps_causes,
  combined_ps_causes,
  ctrl_awaddr,
  ctrl_awprot,
  ctrl_awvalid,
  ctrl_awready,
  ctrl_wdata,
  ctrl_wstrb,
  ctrl_wvalid,
  ctrl_wready,
  ctrl_bresp,
  ctrl_bvalid,
  ctrl_bready,
  ctrl_araddr,
  ctrl_arprot,
  ctrl_arvalid,
  ctrl_arready,
  ctrl_rdata,
  ctrl_rresp,
  ctrl_rvalid,
  ctrl_rready,
  axm_awaddr,
  axm_awprot,
  axm_awvalid,
  axm_awready,
  axm_wdata,
  axm_wstrb,
  axm_wvalid,
  axm_wready,
  axm_bresp,
  axm_bvalid,
  axm_bready,
  axm_araddr,
  axm_arprot,
  axm_arvalid,
  axm_arready,
  axm_rdata,
  axm_rresp,
  axm_rvalid,
  axm_rready,
  hwe_awaddr,
  hwe_awprot,
  hwe_awvalid,
  hwe_awready,
  hwe_wdata,
  hwe_wstrb,
  hwe_wvalid,
  hwe_wready,
  hwe_bresp,
  hwe_bvalid,
  hwe_bready,
  hwe_araddr,
  hwe_arprot,
  hwe_arvalid,
  hwe_arready,
  hwe_rdata,
  hwe_rresp,
  hwe_rvalid,
  hwe_rready,
  lwe_awaddr,
  lwe_awprot,
  lwe_awvalid,
  lwe_awready,
  lwe_wdata,
  lwe_wstrb,
  lwe_wvalid,
  lwe_wready,
  lwe_bresp,
  lwe_bvalid,
  lwe_bready,
  lwe_araddr,
  lwe_arprot,
  lwe_arvalid,
  lwe_arready,
  lwe_rdata,
  lwe_rresp,
  lwe_rvalid,
  lwe_rready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_RESET ps_axi_aresetn, ASSOCIATED_BUSIF CTRL_AXI, FREQ_HZ 99999001, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
input wire ps_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_AXI_RESET, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PS_AXI_RESET RST" *)
input wire ps_axi_aresetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME ps_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 ps_resetn RST" *)
input wire ps_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_RESET target_resetn, ASSOCIATED_BUSIF AXM_AXI:HWE_AXI:LWE_AXI, FREQ_HZ 100000000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
input wire ctrl_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME ctrl_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 ctrl_resetn RST" *)
input wire ctrl_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME TARGET_RESET, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 TARGET_RESET RST" *)
output wire target_resetn;
input wire event_irq_ctrl;
output wire irq_ps;
input wire [31 : 0] external_ps_causes;
output wire [31 : 0] combined_ps_causes;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWADDR" *)
input wire [13 : 0] ctrl_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWPROT" *)
input wire [2 : 0] ctrl_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWVALID" *)
input wire ctrl_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWREADY" *)
output wire ctrl_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WDATA" *)
input wire [31 : 0] ctrl_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WSTRB" *)
input wire [3 : 0] ctrl_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WVALID" *)
input wire ctrl_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WREADY" *)
output wire ctrl_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BRESP" *)
output wire [1 : 0] ctrl_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BVALID" *)
output wire ctrl_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BREADY" *)
input wire ctrl_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARADDR" *)
input wire [13 : 0] ctrl_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARPROT" *)
input wire [2 : 0] ctrl_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARVALID" *)
input wire ctrl_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARREADY" *)
output wire ctrl_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RDATA" *)
output wire [31 : 0] ctrl_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RRESP" *)
output wire [1 : 0] ctrl_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RVALID" *)
output wire ctrl_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 14, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 99999001, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, NUM_READ_THREADS 1, \
NUM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RREADY" *)
input wire ctrl_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWADDR" *)
output wire [11 : 0] axm_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWPROT" *)
output wire [2 : 0] axm_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWVALID" *)
output wire axm_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWREADY" *)
input wire axm_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WDATA" *)
output wire [31 : 0] axm_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WSTRB" *)
output wire [3 : 0] axm_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WVALID" *)
output wire axm_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WREADY" *)
input wire axm_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BRESP" *)
input wire [1 : 0] axm_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BVALID" *)
input wire axm_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BREADY" *)
output wire axm_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARADDR" *)
output wire [11 : 0] axm_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARPROT" *)
output wire [2 : 0] axm_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARVALID" *)
output wire axm_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARREADY" *)
input wire axm_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RDATA" *)
input wire [31 : 0] axm_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RRESP" *)
input wire [1 : 0] axm_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RVALID" *)
input wire axm_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME AXM_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 100000000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM\
_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RREADY" *)
output wire axm_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWADDR" *)
output wire [11 : 0] hwe_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWPROT" *)
output wire [2 : 0] hwe_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWVALID" *)
output wire hwe_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWREADY" *)
input wire hwe_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WDATA" *)
output wire [31 : 0] hwe_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WSTRB" *)
output wire [3 : 0] hwe_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WVALID" *)
output wire hwe_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WREADY" *)
input wire hwe_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BRESP" *)
input wire [1 : 0] hwe_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BVALID" *)
input wire hwe_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BREADY" *)
output wire hwe_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARADDR" *)
output wire [11 : 0] hwe_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARPROT" *)
output wire [2 : 0] hwe_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARVALID" *)
output wire hwe_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARREADY" *)
input wire hwe_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RDATA" *)
input wire [31 : 0] hwe_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RRESP" *)
input wire [1 : 0] hwe_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RVALID" *)
input wire hwe_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME HWE_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 100000000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM\
_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RREADY" *)
output wire hwe_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWADDR" *)
output wire [11 : 0] lwe_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWPROT" *)
output wire [2 : 0] lwe_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWVALID" *)
output wire lwe_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWREADY" *)
input wire lwe_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WDATA" *)
output wire [31 : 0] lwe_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WSTRB" *)
output wire [3 : 0] lwe_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WVALID" *)
output wire lwe_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WREADY" *)
input wire lwe_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BRESP" *)
input wire [1 : 0] lwe_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BVALID" *)
input wire lwe_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BREADY" *)
output wire lwe_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARADDR" *)
output wire [11 : 0] lwe_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARPROT" *)
output wire [2 : 0] lwe_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARVALID" *)
output wire lwe_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARREADY" *)
input wire lwe_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RDATA" *)
input wire [31 : 0] lwe_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RRESP" *)
input wire [1 : 0] lwe_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RVALID" *)
input wire lwe_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME LWE_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 100000000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM\
_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RREADY" *)
output wire lwe_rready;

  ps_hpm1_control_bd_mount inst (
    .ps_clk(ps_clk),
    .ps_axi_aresetn(ps_axi_aresetn),
    .ps_resetn(ps_resetn),
    .ctrl_clk(ctrl_clk),
    .ctrl_resetn(ctrl_resetn),
    .target_resetn(target_resetn),
    .event_irq_ctrl(event_irq_ctrl),
    .irq_ps(irq_ps),
    .external_ps_causes(external_ps_causes),
    .combined_ps_causes(combined_ps_causes),
    .ctrl_awaddr(ctrl_awaddr),
    .ctrl_awprot(ctrl_awprot),
    .ctrl_awvalid(ctrl_awvalid),
    .ctrl_awready(ctrl_awready),
    .ctrl_wdata(ctrl_wdata),
    .ctrl_wstrb(ctrl_wstrb),
    .ctrl_wvalid(ctrl_wvalid),
    .ctrl_wready(ctrl_wready),
    .ctrl_bresp(ctrl_bresp),
    .ctrl_bvalid(ctrl_bvalid),
    .ctrl_bready(ctrl_bready),
    .ctrl_araddr(ctrl_araddr),
    .ctrl_arprot(ctrl_arprot),
    .ctrl_arvalid(ctrl_arvalid),
    .ctrl_arready(ctrl_arready),
    .ctrl_rdata(ctrl_rdata),
    .ctrl_rresp(ctrl_rresp),
    .ctrl_rvalid(ctrl_rvalid),
    .ctrl_rready(ctrl_rready),
    .axm_awaddr(axm_awaddr),
    .axm_awprot(axm_awprot),
    .axm_awvalid(axm_awvalid),
    .axm_awready(axm_awready),
    .axm_wdata(axm_wdata),
    .axm_wstrb(axm_wstrb),
    .axm_wvalid(axm_wvalid),
    .axm_wready(axm_wready),
    .axm_bresp(axm_bresp),
    .axm_bvalid(axm_bvalid),
    .axm_bready(axm_bready),
    .axm_araddr(axm_araddr),
    .axm_arprot(axm_arprot),
    .axm_arvalid(axm_arvalid),
    .axm_arready(axm_arready),
    .axm_rdata(axm_rdata),
    .axm_rresp(axm_rresp),
    .axm_rvalid(axm_rvalid),
    .axm_rready(axm_rready),
    .hwe_awaddr(hwe_awaddr),
    .hwe_awprot(hwe_awprot),
    .hwe_awvalid(hwe_awvalid),
    .hwe_awready(hwe_awready),
    .hwe_wdata(hwe_wdata),
    .hwe_wstrb(hwe_wstrb),
    .hwe_wvalid(hwe_wvalid),
    .hwe_wready(hwe_wready),
    .hwe_bresp(hwe_bresp),
    .hwe_bvalid(hwe_bvalid),
    .hwe_bready(hwe_bready),
    .hwe_araddr(hwe_araddr),
    .hwe_arprot(hwe_arprot),
    .hwe_arvalid(hwe_arvalid),
    .hwe_arready(hwe_arready),
    .hwe_rdata(hwe_rdata),
    .hwe_rresp(hwe_rresp),
    .hwe_rvalid(hwe_rvalid),
    .hwe_rready(hwe_rready),
    .lwe_awaddr(lwe_awaddr),
    .lwe_awprot(lwe_awprot),
    .lwe_awvalid(lwe_awvalid),
    .lwe_awready(lwe_awready),
    .lwe_wdata(lwe_wdata),
    .lwe_wstrb(lwe_wstrb),
    .lwe_wvalid(lwe_wvalid),
    .lwe_wready(lwe_wready),
    .lwe_bresp(lwe_bresp),
    .lwe_bvalid(lwe_bvalid),
    .lwe_bready(lwe_bready),
    .lwe_araddr(lwe_araddr),
    .lwe_arprot(lwe_arprot),
    .lwe_arvalid(lwe_arvalid),
    .lwe_arready(lwe_arready),
    .lwe_rdata(lwe_rdata),
    .lwe_rresp(lwe_rresp),
    .lwe_rvalid(lwe_rvalid),
    .lwe_rready(lwe_rready)
  );
endmodule
