`timescale 1ns/1ps
`default_nettype none
module helix_fft_native_lifetime (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CFG_CLK CLK" *)
    input wire ps_cfg_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_RESET guard_cfg_resetn" *)
    input wire rf_clk,
    input wire ps_cfg_resetn, rf_cfg_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 GUARD_CFG_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME GUARD_CFG_RESETN, POLARITY ACTIVE_LOW" *)
    output wire guard_cfg_resetn
);
    wire ps_valid;
    // A native reset after the first valid lifetime invalidates all reads,
    // including any FCG seal in flight, even while the PS clock is stopped.
    legacy_reset_lifetime native_epoch (
        .clk(ps_cfg_clk),.udp_resetn(ps_cfg_resetn),.rx_resetn(1'b1),.rf_resetn(1'b1),
        .armed(),.faults(),.fatal(),.valid(ps_valid)
    );
    // Keep the RF input on the existing release path. Only the PS
    // permission crosses through this asynchronous assertion synchronizer.
    wire ps_valid_rf;
    xpm_cdc_async_rst #(.DEST_SYNC_FF(2),.INIT_SYNC_FF(1),.RST_ACTIVE_HIGH(0))
        ps_release_to_rf (.dest_clk(rf_clk),.src_arst(ps_valid),.dest_arst(ps_valid_rf));
    // The macro initializes deasserted. Keep the native guard closed through
    // two observed RF edges even if PS becomes valid before RF starts.
    // Keep the startup guard under the same global reset as its XPM.
    wire [1:0] rf_clock_seen;
    FDRE #(.INIT(1'b0)) rf_clock_seen_first
        (.C(rf_clk), .R(1'b0), .CE(1'b1), .D(1'b1), .Q(rf_clock_seen[0]));
    FDRE #(.INIT(1'b0)) rf_clock_seen_second
        (.C(rf_clk), .R(1'b0), .CE(1'b1), .D(rf_clock_seen[0]), .Q(rf_clock_seen[1]));
    legacy_domain_reset_release release_guard (
        .clk(rf_clk),.permitn(rf_cfg_resetn && ps_valid_rf && rf_clock_seen[1]),.resetn(guard_cfg_resetn)
    );
endmodule
`default_nettype wire
