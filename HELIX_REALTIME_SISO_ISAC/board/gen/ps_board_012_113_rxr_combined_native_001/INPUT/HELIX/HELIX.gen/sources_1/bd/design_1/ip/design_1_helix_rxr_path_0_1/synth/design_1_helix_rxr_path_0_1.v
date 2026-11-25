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


// IP VLNV: xilinx.com:module_ref:helix_rxr_drain_path_mount:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_rxr_drain_path_mount,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_rxr_path_0_1,helix_rxr_drain_path_mount,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_rxr_path_0_1,helix_rxr_drain_path_mount,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_rxr_drain_path_mount,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_rxr_path_0_1 (
  udp_clk,
  udp_resetn,
  rf_clk,
  rf_run_resetn,
  fft_data_resetn,
  event_data,
  event_keep,
  event_fire,
  event_sof,
  event_last,
  event_context,
  source_faults,
  source_admission_fault,
  capture_ready_rf,
  capture_running,
  capture_in_grid,
  rx_commit_last_rf,
  session_faults,
  profile_ready,
  net_tuple,
  owner_enqueued,
  owner_completed,
  owner_idle,
  mac_faults,
  egress_fault_udp,
  route_drain_causes_udp,
  s_rxs_awaddr,
  s_rxs_awprot,
  s_rxs_awvalid,
  s_rxs_awready,
  s_rxs_wdata,
  s_rxs_wstrb,
  s_rxs_wvalid,
  s_rxs_wready,
  s_rxs_bresp,
  s_rxs_bvalid,
  s_rxs_bready,
  s_rxs_araddr,
  s_rxs_arprot,
  s_rxs_arvalid,
  s_rxs_arready,
  s_rxs_rdata,
  s_rxs_rresp,
  s_rxs_rvalid,
  s_rxs_rready,
  m_rxr_tdata,
  m_rxr_tkeep,
  m_rxr_tvalid,
  m_rxr_tready,
  m_rxr_tlast,
  m_rxr_tuser
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_RESET udp_resetn, ASSOCIATED_BUSIF s_rxs:m_rxr, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
input wire udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_RESET rf_run_resetn, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
input wire rf_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_run_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rf_run_resetn RST" *)
input wire rf_run_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME fft_data_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 fft_data_resetn RST" *)
input wire fft_data_resetn;
input wire [63 : 0] event_data;
input wire [7 : 0] event_keep;
input wire event_fire;
input wire event_sof;
input wire event_last;
input wire [511 : 0] event_context;
input wire [31 : 0] source_faults;
input wire source_admission_fault;
output wire capture_ready_rf;
output wire capture_running;
output wire capture_in_grid;
output wire rx_commit_last_rf;
output wire [31 : 0] session_faults;
input wire profile_ready;
input wire [175 : 0] net_tuple;
input wire [191 : 0] owner_enqueued;
input wire [191 : 0] owner_completed;
input wire [2 : 0] owner_idle;
input wire [31 : 0] mac_faults;
output wire egress_fault_udp;
output wire [31 : 0] route_drain_causes_udp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs AWADDR" *)
input wire [11 : 0] s_rxs_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs AWPROT" *)
input wire [2 : 0] s_rxs_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs AWVALID" *)
input wire s_rxs_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs AWREADY" *)
output wire s_rxs_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs WDATA" *)
input wire [31 : 0] s_rxs_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs WSTRB" *)
input wire [3 : 0] s_rxs_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs WVALID" *)
input wire s_rxs_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs WREADY" *)
output wire s_rxs_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs BRESP" *)
output wire [1 : 0] s_rxs_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs BVALID" *)
output wire s_rxs_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs BREADY" *)
input wire s_rxs_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs ARADDR" *)
input wire [11 : 0] s_rxs_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs ARPROT" *)
input wire [2 : 0] s_rxs_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs ARVALID" *)
input wire s_rxs_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs ARREADY" *)
output wire s_rxs_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs RDATA" *)
output wire [31 : 0] s_rxs_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs RRESP" *)
output wire [1 : 0] s_rxs_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs RVALID" *)
output wire s_rxs_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_rxs, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 156250000, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_BURST 0, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, NUM_READ_THREADS 1, NUM_W\
RITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_rxs RREADY" *)
input wire s_rxs_rready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TDATA" *)
output wire [63 : 0] m_rxr_tdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TKEEP" *)
output wire [7 : 0] m_rxr_tkeep;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TVALID" *)
output wire m_rxr_tvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TREADY" *)
input wire m_rxr_tready;
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TLAST" *)
output wire m_rxr_tlast;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_rxr, TDATA_NUM_BYTES 8, TDEST_WIDTH 0, TID_WIDTH 0, TUSER_WIDTH 1, HAS_TREADY 1, HAS_TSTRB 0, HAS_TKEEP 1, HAS_TLAST 1, FREQ_HZ 156250000, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, LAYERED_METADATA undef, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_rxr TUSER" *)
output wire m_rxr_tuser;

  helix_rxr_drain_path_mount inst (
    .udp_clk(udp_clk),
    .udp_resetn(udp_resetn),
    .rf_clk(rf_clk),
    .rf_run_resetn(rf_run_resetn),
    .fft_data_resetn(fft_data_resetn),
    .event_data(event_data),
    .event_keep(event_keep),
    .event_fire(event_fire),
    .event_sof(event_sof),
    .event_last(event_last),
    .event_context(event_context),
    .source_faults(source_faults),
    .source_admission_fault(source_admission_fault),
    .capture_ready_rf(capture_ready_rf),
    .capture_running(capture_running),
    .capture_in_grid(capture_in_grid),
    .rx_commit_last_rf(rx_commit_last_rf),
    .session_faults(session_faults),
    .profile_ready(profile_ready),
    .net_tuple(net_tuple),
    .owner_enqueued(owner_enqueued),
    .owner_completed(owner_completed),
    .owner_idle(owner_idle),
    .mac_faults(mac_faults),
    .egress_fault_udp(egress_fault_udp),
    .route_drain_causes_udp(route_drain_causes_udp),
    .s_rxs_awaddr(s_rxs_awaddr),
    .s_rxs_awprot(s_rxs_awprot),
    .s_rxs_awvalid(s_rxs_awvalid),
    .s_rxs_awready(s_rxs_awready),
    .s_rxs_wdata(s_rxs_wdata),
    .s_rxs_wstrb(s_rxs_wstrb),
    .s_rxs_wvalid(s_rxs_wvalid),
    .s_rxs_wready(s_rxs_wready),
    .s_rxs_bresp(s_rxs_bresp),
    .s_rxs_bvalid(s_rxs_bvalid),
    .s_rxs_bready(s_rxs_bready),
    .s_rxs_araddr(s_rxs_araddr),
    .s_rxs_arprot(s_rxs_arprot),
    .s_rxs_arvalid(s_rxs_arvalid),
    .s_rxs_arready(s_rxs_arready),
    .s_rxs_rdata(s_rxs_rdata),
    .s_rxs_rresp(s_rxs_rresp),
    .s_rxs_rvalid(s_rxs_rvalid),
    .s_rxs_rready(s_rxs_rready),
    .m_rxr_tdata(m_rxr_tdata),
    .m_rxr_tkeep(m_rxr_tkeep),
    .m_rxr_tvalid(m_rxr_tvalid),
    .m_rxr_tready(m_rxr_tready),
    .m_rxr_tlast(m_rxr_tlast),
    .m_rxr_tuser(m_rxr_tuser)
  );
endmodule
