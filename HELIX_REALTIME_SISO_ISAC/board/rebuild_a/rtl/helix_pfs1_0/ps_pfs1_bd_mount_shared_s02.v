`timescale 1ns/1ps
`default_nettype none

// Verilog module reference for the existing GPIO watchdog, stop fence and PFS1 CSR.
module ps_pfs1_bd_mount_shared_s02 #(
    parameter [31:0] WATCHDOG_TIMEOUT_CYCLES = 0
)(
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_BUSIF PFS_AXI, ASSOCIATED_RESET pfs_axi_aresetn" *)
    input wire ps_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PFS_AXI_RESET RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_AXI_RESET, POLARITY ACTIVE_LOW" *)
    input wire pfs_axi_aresetn,
    input wire ps_resetn,
    input wire monitor_clk, cfg_monitor_resetn,
    input wire [94:0] emio_gpio_o, emio_gpio_t,
    input wire local_owner_fault,
    input wire udp_clk, rf_clk,
    input wire udp_resetn, mac_rx_resetn, cfg_rf_resetn,
    input wire [31:0] udp_causes, rf_causes, ps_causes,
    input wire [191:0] owner_enqueued, owner_completed,
    output wire gpio_outputs_enabled, owner_permit, watchdog_emergency, provider_fault_seen,
    output wire [31:0] watchdog_faults,
    output wire run_udp_resetn, run_rf_resetn,
    output wire [31:0] first_causes, raw_reset_faults, pfs_local_faults,
    output wire s02_fabric_ready_udp, raw_lifetime_valid, retained_lifetime_valid, snapshot_valid_ps,
    output wire [447:0] snapshot_ps,
    output wire [4:0] startup_status_ps,
    (* X_INTERFACE_INFO = "xilinx.com:signal:interrupt:1.0 PFS_IRQ INTERRUPT" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_IRQ, SENSITIVITY LEVEL_HIGH" *)
    output wire pfs_irq,

    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWADDR" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PFS_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] pfs_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWPROT" *)
    input wire [2:0] pfs_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWVALID" *)
    input wire pfs_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI AWREADY" *)
    output wire pfs_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WDATA" *)
    input wire [31:0] pfs_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WSTRB" *)
    input wire [3:0] pfs_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WVALID" *)
    input wire pfs_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI WREADY" *)
    output wire pfs_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BRESP" *)
    output wire [1:0] pfs_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BVALID" *)
    output wire pfs_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI BREADY" *)
    input wire pfs_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARADDR" *)
    input wire [11:0] pfs_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARPROT" *)
    input wire [2:0] pfs_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARVALID" *)
    input wire pfs_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI ARREADY" *)
    output wire pfs_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RDATA" *)
    output wire [31:0] pfs_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RRESP" *)
    output wire [1:0] pfs_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RVALID" *)
    output wire pfs_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 PFS_AXI RREADY" *)
    input wire pfs_rready
);
    wire fault_irq_ps;
    // F2: internal only; the module-reference ports and parameters are unchanged.
    wire pre_qual_reset_ps;
    // Category 15 follows the existing PS platform island's CSR-fault contract.
    wire [31:0] combined_ps_causes = ps_causes | (pfs_local_faults != 0 ? 32'h00008000 : 32'd0);
    ps_pl_emergency_route_shared_s02 #(
        .WATCHDOG_TIMEOUT_CYCLES(WATCHDOG_TIMEOUT_CYCLES),
        .ARM_EMIO(31), .HEARTBEAT_EMIO(32), .OWNER_FAULT_EMIO(63), .PROVIDER_EMIO(64)
    ) stop_boundary (
        .monitor_clk(monitor_clk), .cfg_monitor_resetn(cfg_monitor_resetn), .ps_resetn(ps_resetn),
        .emio_gpio_o(emio_gpio_o), .emio_gpio_t(emio_gpio_t), .local_owner_fault(local_owner_fault),
        .gpio_outputs_enabled(gpio_outputs_enabled), .udp_clk(udp_clk), .rf_clk(rf_clk), .ps_clk(ps_clk),
        .udp_resetn(udp_resetn), .mac_rx_resetn(mac_rx_resetn), .cfg_rf_resetn(cfg_rf_resetn),
        .udp_causes(udp_causes), .rf_causes(rf_causes), .ps_causes(combined_ps_causes),
        .owner_enqueued(owner_enqueued), .owner_completed(owner_completed), .owner_permit(owner_permit),
        .watchdog_emergency(watchdog_emergency), .watchdog_faults(watchdog_faults),
        .provider_fault_seen(provider_fault_seen), .run_udp_resetn(run_udp_resetn), .run_rf_resetn(run_rf_resetn),
        .fault_irq_ps(fault_irq_ps), .first_causes(first_causes), .snapshot_valid_ps(snapshot_valid_ps),
        .snapshot_ps(snapshot_ps), .s02_fabric_ready_udp(s02_fabric_ready_udp), .raw_lifetime_valid(raw_lifetime_valid), .retained_lifetime_valid(retained_lifetime_valid),
        .raw_reset_faults(raw_reset_faults),
        .startup_status_ps(startup_status_ps),
        .pre_qual_reset_ps(pre_qual_reset_ps)
    );

    platform_status_csr_emio_feedback_candidate_002 csr (
        .clk(ps_clk), .resetn(pfs_axi_aresetn), .fault_irq_ps(fault_irq_ps), .snapshot_valid_ps(snapshot_valid_ps),
        .snapshot_ps(snapshot_ps), .startup_status_ps(startup_status_ps), .pre_qual_reset_ps(pre_qual_reset_ps), .irq(pfs_irq), .local_faults(pfs_local_faults),
        .s_awaddr(pfs_awaddr), .s_awvalid(pfs_awvalid), .s_awready(pfs_awready),
        .s_wdata(pfs_wdata), .s_wstrb(pfs_wstrb), .s_wvalid(pfs_wvalid), .s_wready(pfs_wready),
        .s_bresp(pfs_bresp), .s_bvalid(pfs_bvalid), .s_bready(pfs_bready),
        .s_araddr(pfs_araddr), .s_arvalid(pfs_arvalid), .s_arready(pfs_arready),
        .s_rdata(pfs_rdata), .s_rresp(pfs_rresp), .s_rvalid(pfs_rvalid), .s_rready(pfs_rready)
    );
endmodule

`default_nettype wire
