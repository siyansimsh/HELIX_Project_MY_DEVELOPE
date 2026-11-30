`timescale 1ps/1ps
// Simulation stand-in for the eth_10g_0 GT PHY wrapper used inside udp_stack_64b_v1_0.
// The XGMII is driven/observed by the testbench (tb.*). The MAC, UDP stack and ISAC raw
// path above it are the real board RTL.
module eth_10g_0 (
    input  wire        xcvr_ctrl_clk, xcvr_ctrl_rst,
    output wire        xcvr_gtpowergood_out,
    input  wire        xcvr_gtrefclk00_in,
    output wire        xcvr_qpll0lock_out, xcvr_qpll0outclk_out, xcvr_qpll0outrefclk_out,
    input  wire        xcvr_qpll0lock_in,
    output wire        xcvr_qpll0reset_out,
    input  wire        xcvr_qpll0clk_in, xcvr_qpll0refclk_in,
    output wire        xcvr_txp, xcvr_txn,
    input  wire        xcvr_rxp, xcvr_rxn,
    output wire        phy_tx_clk, phy_tx_rst,
    input  wire [63:0] phy_xgmii_txd,
    input  wire [7:0]  phy_xgmii_txc,
    output wire        phy_rx_clk, phy_rx_rst,
    output wire [63:0] phy_xgmii_rxd,
    output wire [7:0]  phy_xgmii_rxc,
    output wire        phy_tx_bad_block,
    output wire [6:0]  phy_rx_error_count,
    output wire        phy_rx_bad_block, phy_rx_sequence_error, phy_rx_block_lock, phy_rx_high_ber,
    input  wire        phy_tx_prbs31_enable, phy_rx_prbs31_enable
);
    assign xcvr_gtpowergood_out = 1'b1;
    assign {xcvr_qpll0lock_out, xcvr_qpll0outclk_out, xcvr_qpll0outrefclk_out, xcvr_qpll0reset_out} = 4'b1000;
    assign {xcvr_txp, xcvr_txn} = 2'b10;
    assign phy_tx_clk = tb.udp_clk;
    assign phy_rx_clk = tb.udp_clk;
    assign phy_tx_rst = tb.phy_rst;
    assign phy_rx_rst = tb.phy_rst;
    assign phy_xgmii_rxd = tb.xgmii_rxd;
    assign phy_xgmii_rxc = tb.xgmii_rxc;
    assign phy_tx_bad_block = 1'b0;
    assign phy_rx_error_count = 7'd0;
    assign {phy_rx_bad_block, phy_rx_sequence_error, phy_rx_block_lock, phy_rx_high_ber} = 4'b0010;
endmodule
