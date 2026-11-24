`default_nettype none
module helix_phy_raw_resetn (
    input wire observed_assertion,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 RAW_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RAW_RESETN, POLARITY ACTIVE_LOW" *)
    output wire raw_resetn
);
    assign raw_resetn = !observed_assertion;
endmodule
`default_nettype wire
