`timescale 1ns/1ps
`default_nettype none
module design_1_board (
    output wire [1:0] GPIO_0_tri_o,
    input wire adc2_clk_0_clk_n,
    input wire adc2_clk_0_clk_p,
    input wire dac0_clk_0_clk_n,
    input wire dac0_clk_0_clk_p,
    input wire pl_clk_clk_n,
    input wire pl_clk_clk_p,
    input wire pl_sysref_clk_n,
    input wire pl_sysref_clk_p,
    input wire sysref_in_0_diff_n,
    input wire sysref_in_0_diff_p,
    input wire user_mgt_si570_sysclk_clk_n,
    input wire user_mgt_si570_sysclk_clk_p,
    input wire vin2_01_0_v_n,
    input wire vin2_01_0_v_p,
    output wire vout00_0_v_n,
    output wire vout00_0_v_p,
    input wire xcvr_rxn_0,
    input wire xcvr_rxp_0,
    output wire xcvr_txn_0,
    output wire xcvr_txp_0
);
    wire [11:0] HELIX_ISQ1_AXI_araddr;
    wire [2:0] HELIX_ISQ1_AXI_arprot;
    wire HELIX_ISQ1_AXI_arready;
    wire HELIX_ISQ1_AXI_arvalid;
    wire [11:0] HELIX_ISQ1_AXI_awaddr;
    wire [2:0] HELIX_ISQ1_AXI_awprot;
    wire HELIX_ISQ1_AXI_awready;
    wire HELIX_ISQ1_AXI_awvalid;
    wire HELIX_ISQ1_AXI_bready;
    wire [1:0] HELIX_ISQ1_AXI_bresp;
    wire HELIX_ISQ1_AXI_bvalid;
    wire [31:0] HELIX_ISQ1_AXI_rdata;
    wire HELIX_ISQ1_AXI_rready;
    wire [1:0] HELIX_ISQ1_AXI_rresp;
    wire HELIX_ISQ1_AXI_rvalid;
    wire [31:0] HELIX_ISQ1_AXI_wdata;
    wire HELIX_ISQ1_AXI_wready;
    wire [3:0] HELIX_ISQ1_AXI_wstrb;
    wire HELIX_ISQ1_AXI_wvalid;
    wire helix_control_target_resetn;
    wire helix_control_udp_clk;
    design_1 design_1_i (
        .GPIO_0_tri_o(GPIO_0_tri_o),
        .adc2_clk_0_clk_n(adc2_clk_0_clk_n),
        .adc2_clk_0_clk_p(adc2_clk_0_clk_p),
        .dac0_clk_0_clk_n(dac0_clk_0_clk_n),
        .dac0_clk_0_clk_p(dac0_clk_0_clk_p),
        .pl_clk_clk_n(pl_clk_clk_n),
        .pl_clk_clk_p(pl_clk_clk_p),
        .pl_sysref_clk_n(pl_sysref_clk_n),
        .pl_sysref_clk_p(pl_sysref_clk_p),
        .sysref_in_0_diff_n(sysref_in_0_diff_n),
        .sysref_in_0_diff_p(sysref_in_0_diff_p),
        .user_mgt_si570_sysclk_clk_n(user_mgt_si570_sysclk_clk_n),
        .user_mgt_si570_sysclk_clk_p(user_mgt_si570_sysclk_clk_p),
        .vin2_01_0_v_n(vin2_01_0_v_n),
        .vin2_01_0_v_p(vin2_01_0_v_p),
        .vout00_0_v_n(vout00_0_v_n),
        .vout00_0_v_p(vout00_0_v_p),
        .xcvr_rxn_0(xcvr_rxn_0),
        .xcvr_rxp_0(xcvr_rxp_0),
        .xcvr_txn_0(xcvr_txn_0),
        .xcvr_txp_0(xcvr_txp_0),
        .HELIX_ISQ1_AXI_araddr(HELIX_ISQ1_AXI_araddr),
        .HELIX_ISQ1_AXI_arprot(HELIX_ISQ1_AXI_arprot),
        .HELIX_ISQ1_AXI_arready(HELIX_ISQ1_AXI_arready),
        .HELIX_ISQ1_AXI_arvalid(HELIX_ISQ1_AXI_arvalid),
        .HELIX_ISQ1_AXI_awaddr(HELIX_ISQ1_AXI_awaddr),
        .HELIX_ISQ1_AXI_awprot(HELIX_ISQ1_AXI_awprot),
        .HELIX_ISQ1_AXI_awready(HELIX_ISQ1_AXI_awready),
        .HELIX_ISQ1_AXI_awvalid(HELIX_ISQ1_AXI_awvalid),
        .HELIX_ISQ1_AXI_bready(HELIX_ISQ1_AXI_bready),
        .HELIX_ISQ1_AXI_bresp(HELIX_ISQ1_AXI_bresp),
        .HELIX_ISQ1_AXI_bvalid(HELIX_ISQ1_AXI_bvalid),
        .HELIX_ISQ1_AXI_rdata(HELIX_ISQ1_AXI_rdata),
        .HELIX_ISQ1_AXI_rready(HELIX_ISQ1_AXI_rready),
        .HELIX_ISQ1_AXI_rresp(HELIX_ISQ1_AXI_rresp),
        .HELIX_ISQ1_AXI_rvalid(HELIX_ISQ1_AXI_rvalid),
        .HELIX_ISQ1_AXI_wdata(HELIX_ISQ1_AXI_wdata),
        .HELIX_ISQ1_AXI_wready(HELIX_ISQ1_AXI_wready),
        .HELIX_ISQ1_AXI_wstrb(HELIX_ISQ1_AXI_wstrb),
        .HELIX_ISQ1_AXI_wvalid(HELIX_ISQ1_AXI_wvalid),
        .fcg_data_resetn(),
        .fcg_faults(),
        .fcg_ready(),
        .helix_control_irq_ps(),
        .helix_control_target_resetn(helix_control_target_resetn),
        .helix_control_udp_clk(helix_control_udp_clk),
        .helix_ethernet_live_local_ip(),
        .helix_ethernet_mac_faults(),
        .helix_ethernet_owner_completed(),
        .helix_ethernet_owner_enqueued(),
        .helix_ethernet_owner_idle(),
        .helix_ethernet_ps_completed(),
        .helix_ethernet_ps_completed_ticket(),
        .helix_ethernet_ps_enqueued(),
        .helix_ethernet_runtime_cancel(1'b0),
        .helix_network_profile_ready(),
        .helix_pbm1_fatal(),
        .isac_rx_bad_fcs(),
        .isac_rx_bad_frame(),
        .isac_rx_fifo_bad(),
        .isac_rx_fifo_good(),
        .isac_rx_overflow(),
        .isac_tx_fifo_bad(),
        .isac_tx_overflow(),
        .isac_tx_underflow(),
        .isac_xgmii_txc(),
        .isac_xgmii_txd(),
        .pfs_attachment_owner_permit(),
        .pfs_attachment_ps_causes(32'd0),
        .pfs_attachment_rf_causes(32'd0),
        .pfs_attachment_run_rf_resetn(),
        .pfs_attachment_run_udp_resetn(),
        .pfs_attachment_udp_causes(32'd0),
        .pfs_attachment_watchdog_emergency(),
        .rxr_capture_in_grid(),
        .rxr_capture_ready_rf(),
        .rxr_capture_running(),
        .rxr_rx_commit_last_rf(),
        .rxr_session_faults()
    );
    helix_reserved_isq_window reserved_isq (
        .s_awaddr(HELIX_ISQ1_AXI_awaddr),
        .s_awprot(HELIX_ISQ1_AXI_awprot),
        .s_awvalid(HELIX_ISQ1_AXI_awvalid),
        .s_awready(HELIX_ISQ1_AXI_awready),
        .s_wdata(HELIX_ISQ1_AXI_wdata),
        .s_wstrb(HELIX_ISQ1_AXI_wstrb),
        .s_wvalid(HELIX_ISQ1_AXI_wvalid),
        .s_wready(HELIX_ISQ1_AXI_wready),
        .s_bresp(HELIX_ISQ1_AXI_bresp),
        .s_bvalid(HELIX_ISQ1_AXI_bvalid),
        .s_bready(HELIX_ISQ1_AXI_bready),
        .s_araddr(HELIX_ISQ1_AXI_araddr),
        .s_arprot(HELIX_ISQ1_AXI_arprot),
        .s_arvalid(HELIX_ISQ1_AXI_arvalid),
        .s_arready(HELIX_ISQ1_AXI_arready),
        .s_rdata(HELIX_ISQ1_AXI_rdata),
        .s_rresp(HELIX_ISQ1_AXI_rresp),
        .s_rvalid(HELIX_ISQ1_AXI_rvalid),
        .s_rready(HELIX_ISQ1_AXI_rready),
        .clk(helix_control_udp_clk),
        .resetn(helix_control_target_resetn)
    );
endmodule
`default_nettype wire
