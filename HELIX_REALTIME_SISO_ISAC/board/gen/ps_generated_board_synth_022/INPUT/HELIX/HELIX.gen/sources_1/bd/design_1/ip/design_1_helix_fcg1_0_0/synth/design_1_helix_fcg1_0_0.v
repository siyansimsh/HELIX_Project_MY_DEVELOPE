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


// IP VLNV: xilinx.com:module_ref:helix_fft_config_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_fft_config_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_fcg1_0_0,helix_fft_config_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_fcg1_0_0,helix_fft_config_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_fft_config_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_fcg1_0_0 (
  rf_clk,
  rf_resetn,
  ctrl_clk,
  ctrl_resetn,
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
  s_fcg_awaddr,
  s_fcg_awprot,
  s_fcg_awvalid,
  s_fcg_awready,
  s_fcg_wdata,
  s_fcg_wstrb,
  s_fcg_wvalid,
  s_fcg_wready,
  s_fcg_bresp,
  s_fcg_bvalid,
  s_fcg_bready,
  s_fcg_araddr,
  s_fcg_arprot,
  s_fcg_arvalid,
  s_fcg_arready,
  s_fcg_rdata,
  s_fcg_rresp,
  s_fcg_rvalid,
  s_fcg_rready,
  m_fft_awaddr,
  m_fft_awprot,
  m_fft_awvalid,
  m_fft_awready,
  m_fft_wdata,
  m_fft_wstrb,
  m_fft_wvalid,
  m_fft_wready,
  m_fft_bresp,
  m_fft_bvalid,
  m_fft_bready,
  m_fft_araddr,
  m_fft_arprot,
  m_fft_arvalid,
  m_fft_arready,
  m_fft_rdata,
  m_fft_rresp,
  m_fft_rvalid,
  m_fft_rready,
  legacy_data_resetn,
  rf_run_resetn,
  external_rf_causes,
  fft_data_resetn,
  profile_ready,
  profile_locked,
  profile_sealed,
  config_faults,
  rf_causes
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_RESET rf_resetn:fft_data_resetn, ASSOCIATED_BUSIF s_legacy:s_fcg:m_fft, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
input wire rf_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 RF_RESETN RST" *)
input wire rf_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_CLK, ASSOCIATED_RESET ctrl_resetn, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 CTRL_CLK CLK" *)
input wire ctrl_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 CTRL_RESETN RST" *)
input wire ctrl_resetn;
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
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_legacy, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 245760000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RREADY" *)
input wire s_legacy_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg AWADDR" *)
input wire [11 : 0] s_fcg_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg AWPROT" *)
input wire [2 : 0] s_fcg_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg AWVALID" *)
input wire s_fcg_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg AWREADY" *)
output wire s_fcg_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg WDATA" *)
input wire [31 : 0] s_fcg_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg WSTRB" *)
input wire [3 : 0] s_fcg_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg WVALID" *)
input wire s_fcg_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg WREADY" *)
output wire s_fcg_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg BRESP" *)
output wire [1 : 0] s_fcg_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg BVALID" *)
output wire s_fcg_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg BREADY" *)
input wire s_fcg_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg ARADDR" *)
input wire [11 : 0] s_fcg_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg ARPROT" *)
input wire [2 : 0] s_fcg_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg ARVALID" *)
input wire s_fcg_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg ARREADY" *)
output wire s_fcg_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg RDATA" *)
output wire [31 : 0] s_fcg_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg RRESP" *)
output wire [1 : 0] s_fcg_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg RVALID" *)
output wire s_fcg_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_fcg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 245760000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, NUM_READ_THREADS 1, NUM_WRIT\
E_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_fcg RREADY" *)
input wire s_fcg_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft AWADDR" *)
output wire [11 : 0] m_fft_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft AWPROT" *)
output wire [2 : 0] m_fft_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft AWVALID" *)
output wire m_fft_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft AWREADY" *)
input wire m_fft_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft WDATA" *)
output wire [31 : 0] m_fft_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft WSTRB" *)
output wire [3 : 0] m_fft_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft WVALID" *)
output wire m_fft_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft WREADY" *)
input wire m_fft_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft BRESP" *)
input wire [1 : 0] m_fft_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft BVALID" *)
input wire m_fft_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft BREADY" *)
output wire m_fft_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft ARADDR" *)
output wire [11 : 0] m_fft_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft ARPROT" *)
output wire [2 : 0] m_fft_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft ARVALID" *)
output wire m_fft_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft ARREADY" *)
input wire m_fft_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft RDATA" *)
input wire [31 : 0] m_fft_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft RRESP" *)
input wire [1 : 0] m_fft_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft RVALID" *)
input wire m_fft_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_fft, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 245760000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, NUM_READ_THREADS 1, NUM_WRIT\
E_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_fft RREADY" *)
output wire m_fft_rready;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME legacy_data_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 legacy_data_resetn RST" *)
input wire legacy_data_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_run_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rf_run_resetn RST" *)
input wire rf_run_resetn;
input wire [31 : 0] external_rf_causes;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME FFT_DATA_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 FFT_DATA_RESETN RST" *)
output wire fft_data_resetn;
output wire profile_ready;
output wire profile_locked;
output wire profile_sealed;
output wire [31 : 0] config_faults;
output wire [31 : 0] rf_causes;

  helix_fft_config_mount inst (
    .rf_clk(rf_clk),
    .rf_resetn(rf_resetn),
    .ctrl_clk(ctrl_clk),
    .ctrl_resetn(ctrl_resetn),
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
    .s_fcg_awaddr(s_fcg_awaddr),
    .s_fcg_awprot(s_fcg_awprot),
    .s_fcg_awvalid(s_fcg_awvalid),
    .s_fcg_awready(s_fcg_awready),
    .s_fcg_wdata(s_fcg_wdata),
    .s_fcg_wstrb(s_fcg_wstrb),
    .s_fcg_wvalid(s_fcg_wvalid),
    .s_fcg_wready(s_fcg_wready),
    .s_fcg_bresp(s_fcg_bresp),
    .s_fcg_bvalid(s_fcg_bvalid),
    .s_fcg_bready(s_fcg_bready),
    .s_fcg_araddr(s_fcg_araddr),
    .s_fcg_arprot(s_fcg_arprot),
    .s_fcg_arvalid(s_fcg_arvalid),
    .s_fcg_arready(s_fcg_arready),
    .s_fcg_rdata(s_fcg_rdata),
    .s_fcg_rresp(s_fcg_rresp),
    .s_fcg_rvalid(s_fcg_rvalid),
    .s_fcg_rready(s_fcg_rready),
    .m_fft_awaddr(m_fft_awaddr),
    .m_fft_awprot(m_fft_awprot),
    .m_fft_awvalid(m_fft_awvalid),
    .m_fft_awready(m_fft_awready),
    .m_fft_wdata(m_fft_wdata),
    .m_fft_wstrb(m_fft_wstrb),
    .m_fft_wvalid(m_fft_wvalid),
    .m_fft_wready(m_fft_wready),
    .m_fft_bresp(m_fft_bresp),
    .m_fft_bvalid(m_fft_bvalid),
    .m_fft_bready(m_fft_bready),
    .m_fft_araddr(m_fft_araddr),
    .m_fft_arprot(m_fft_arprot),
    .m_fft_arvalid(m_fft_arvalid),
    .m_fft_arready(m_fft_arready),
    .m_fft_rdata(m_fft_rdata),
    .m_fft_rresp(m_fft_rresp),
    .m_fft_rvalid(m_fft_rvalid),
    .m_fft_rready(m_fft_rready),
    .legacy_data_resetn(legacy_data_resetn),
    .rf_run_resetn(rf_run_resetn),
    .external_rf_causes(external_rf_causes),
    .fft_data_resetn(fft_data_resetn),
    .profile_ready(profile_ready),
    .profile_locked(profile_locked),
    .profile_sealed(profile_sealed),
    .config_faults(config_faults),
    .rf_causes(rf_causes)
  );
endmodule
