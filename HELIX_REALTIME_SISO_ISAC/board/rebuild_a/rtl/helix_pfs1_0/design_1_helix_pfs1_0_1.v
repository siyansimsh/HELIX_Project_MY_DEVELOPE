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


// IP VLNV: xilinx.com:module_ref:ps_pfs1_bd_mount_shared_s02:1.0
// IP Revision: 1

(* X_CORE_INFO = "ps_pfs1_bd_mount_shared_s02,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_pfs1_0_1,ps_pfs1_bd_mount_shared_s02,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_pfs1_0_1,ps_pfs1_bd_mount_shared_s02,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=ps_pfs1_bd_mount_shared_s02,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED,WATCHDOG_TIMEOUT_CYCLES=12500000}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_pfs1_0_1 (
  ps_clk,
  pfs_axi_aresetn,
  ps_resetn,
  monitor_clk,
  cfg_monitor_resetn,
  emio_gpio_o,
  emio_gpio_t,
  local_owner_fault,
  udp_clk,
  rf_clk,
  udp_resetn,
  mac_rx_resetn,
  cfg_rf_resetn,
  udp_causes,
  rf_causes,
  ps_causes,
  owner_enqueued,
  owner_completed,
  gpio_outputs_enabled,
  owner_permit,
  watchdog_emergency,
  provider_fault_seen,
  watchdog_faults,
  run_udp_resetn,
  run_rf_resetn,
  first_causes,
  raw_reset_faults,
  pfs_local_faults,
  s02_fabric_ready_udp,
  raw_lifetime_valid,
  retained_lifetime_valid,
  snapshot_valid_ps,
  snapshot_ps,
  startup_status_ps,
  pfs_irq,
  pfs_awaddr,
  pfs_awprot,
  pfs_awvalid,
  pfs_awready,
  pfs_wdata,
  pfs_wstrb,
  pfs_wvalid,
  pfs_wready,
  pfs_bresp,
  pfs_bvalid,
  pfs_bready,
  pfs_araddr,
  pfs_arprot,
  pfs_arvalid,
  pfs_arready,
  pfs_rdata,
  pfs_rresp,
  pfs_rvalid,
  pfs_rready
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_RESET pfs_axi_aresetn, ASSOCIATED_BUSIF PFS_AXI, FREQ_HZ 99999001, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
input wire ps_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_AXI_RESET, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PFS_AXI_RESET RST" *)
input wire pfs_axi_aresetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME ps_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 ps_resetn RST" *)
input wire ps_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME monitor_clk, FREQ_HZ 124998749, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 monitor_clk CLK" *)
input wire monitor_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME cfg_monitor_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 cfg_monitor_resetn RST" *)
input wire cfg_monitor_resetn;
input wire [94 : 0] emio_gpio_o;
input wire [94 : 0] emio_gpio_t;
input wire local_owner_fault;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_clk, ASSOCIATED_RESET udp_resetn, FREQ_HZ 156250000, FREQ_TOLERANCE_HZ 0, PHASE 0.0, CLK_DOMAIN design_1_udp_stack_0_0_phy_tx_clk, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 udp_clk CLK" *)
input wire udp_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_clk, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 rf_clk CLK" *)
input wire rf_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 udp_resetn RST" *)
input wire udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME mac_rx_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 mac_rx_resetn RST" *)
input wire mac_rx_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME cfg_rf_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 cfg_rf_resetn RST" *)
input wire cfg_rf_resetn;
input wire [31 : 0] udp_causes;
input wire [31 : 0] rf_causes;
input wire [31 : 0] ps_causes;
input wire [191 : 0] owner_enqueued;
input wire [191 : 0] owner_completed;
output wire gpio_outputs_enabled;
output wire owner_permit;
output wire watchdog_emergency;
output wire provider_fault_seen;
output wire [31 : 0] watchdog_faults;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME run_udp_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 run_udp_resetn RST" *)
output wire run_udp_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME run_rf_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 run_rf_resetn RST" *)
output wire run_rf_resetn;
output wire [31 : 0] first_causes;
output wire [31 : 0] raw_reset_faults;
output wire [31 : 0] pfs_local_faults;
output wire s02_fabric_ready_udp;
output wire raw_lifetime_valid;
output wire retained_lifetime_valid;
output wire snapshot_valid_ps;
output wire [447 : 0] snapshot_ps;
output wire [4 : 0] startup_status_ps;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_IRQ, SENSITIVITY LEVEL_HIGH, PortWidth 1" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:interrupt:1.0 PFS_IRQ INTERRUPT" *)
output wire pfs_irq;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWADDR" *)
input wire [11 : 0] pfs_awaddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWPROT" *)
input wire [2 : 0] pfs_awprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWVALID" *)
input wire pfs_awvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWREADY" *)
output wire pfs_awready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WDATA" *)
input wire [31 : 0] pfs_wdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WSTRB" *)
input wire [3 : 0] pfs_wstrb;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WVALID" *)
input wire pfs_wvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WREADY" *)
output wire pfs_wready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BRESP" *)
output wire [1 : 0] pfs_bresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BVALID" *)
output wire pfs_bvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BREADY" *)
input wire pfs_bready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARADDR" *)
input wire [11 : 0] pfs_araddr;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARPROT" *)
input wire [2 : 0] pfs_arprot;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARVALID" *)
input wire pfs_arvalid;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARREADY" *)
output wire pfs_arready;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RDATA" *)
output wire [31 : 0] pfs_rdata;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RRESP" *)
output wire [1 : 0] pfs_rresp;
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RVALID" *)
output wire pfs_rvalid;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1, FREQ_HZ 99999001, ID_WIDTH 0, AWUSER_WIDTH 0, ARUSER_WIDTH 0, WUSER_WIDTH 0, RUSER_WIDTH 0, BUSER_WIDTH 0, READ_WRITE_MODE READ_WRITE, HAS_LOCK 0, HAS_PROT 1, HAS_CACHE 0, HAS_QOS 0, HAS_REGION 0, HAS_WSTRB 1, HAS_BRESP 1, HAS_RRESP 1, SUPPORTS_NARROW_BURST 0, MAX_BURST_LENGTH 1, PHASE 0.0, CLK_DOMAIN design_1_zynq_ultra_ps_e_0_0_pl_clk0, NUM_READ_THREADS 1, N\
UM_WRITE_THREADS 1, RUSER_BITS_PER_BYTE 0, WUSER_BITS_PER_BYTE 0, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RREADY" *)
input wire pfs_rready;

  ps_pfs1_bd_mount_shared_s02 #(
    .WATCHDOG_TIMEOUT_CYCLES(12500000)
  ) inst (
    .ps_clk(ps_clk),
    .pfs_axi_aresetn(pfs_axi_aresetn),
    .ps_resetn(ps_resetn),
    .monitor_clk(monitor_clk),
    .cfg_monitor_resetn(cfg_monitor_resetn),
    .emio_gpio_o(emio_gpio_o),
    .emio_gpio_t(emio_gpio_t),
    .local_owner_fault(local_owner_fault),
    .udp_clk(udp_clk),
    .rf_clk(rf_clk),
    .udp_resetn(udp_resetn),
    .mac_rx_resetn(mac_rx_resetn),
    .cfg_rf_resetn(cfg_rf_resetn),
    .udp_causes(udp_causes),
    .rf_causes(rf_causes),
    .ps_causes(ps_causes),
    .owner_enqueued(owner_enqueued),
    .owner_completed(owner_completed),
    .gpio_outputs_enabled(gpio_outputs_enabled),
    .owner_permit(owner_permit),
    .watchdog_emergency(watchdog_emergency),
    .provider_fault_seen(provider_fault_seen),
    .watchdog_faults(watchdog_faults),
    .run_udp_resetn(run_udp_resetn),
    .run_rf_resetn(run_rf_resetn),
    .first_causes(first_causes),
    .raw_reset_faults(raw_reset_faults),
    .pfs_local_faults(pfs_local_faults),
    .s02_fabric_ready_udp(s02_fabric_ready_udp),
    .raw_lifetime_valid(raw_lifetime_valid),
    .retained_lifetime_valid(retained_lifetime_valid),
    .snapshot_valid_ps(snapshot_valid_ps),
    .snapshot_ps(snapshot_ps),
    .startup_status_ps(startup_status_ps),
    .pfs_irq(pfs_irq),
    .pfs_awaddr(pfs_awaddr),
    .pfs_awprot(pfs_awprot),
    .pfs_awvalid(pfs_awvalid),
    .pfs_awready(pfs_awready),
    .pfs_wdata(pfs_wdata),
    .pfs_wstrb(pfs_wstrb),
    .pfs_wvalid(pfs_wvalid),
    .pfs_wready(pfs_wready),
    .pfs_bresp(pfs_bresp),
    .pfs_bvalid(pfs_bvalid),
    .pfs_bready(pfs_bready),
    .pfs_araddr(pfs_araddr),
    .pfs_arprot(pfs_arprot),
    .pfs_arvalid(pfs_arvalid),
    .pfs_arready(pfs_arready),
    .pfs_rdata(pfs_rdata),
    .pfs_rresp(pfs_rresp),
    .pfs_rvalid(pfs_rvalid),
    .pfs_rready(pfs_rready)
  );
endmodule
