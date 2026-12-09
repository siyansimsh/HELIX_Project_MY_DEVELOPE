// Observe the realized DAC-bound UPS output on its source clock. This uses the
// same XPM configuration and polarity as the measured finite-burst boundary.
module a2_tx_envelope (
    input wire tx_clk, tx_valid, rx_clk,
    output wire rx_tx_valid
);
    xpm_cdc_single #(.SRC_INPUT_REG(1), .DEST_SYNC_FF(3),
                     .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1)) envelope (
        .src_clk(tx_clk), .src_in(tx_valid),
        .dest_clk(rx_clk), .dest_out(rx_tx_valid)
    );
endmodule
