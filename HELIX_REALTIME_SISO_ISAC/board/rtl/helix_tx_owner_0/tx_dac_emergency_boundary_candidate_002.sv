`timescale 1ns/1ps
`default_nettype none
// Candidate for a same-clock connection to the existing non-elastic DAC
// producer. Both interface participants must use axis_resetn. A READY hole
// while VALID is high invalidates this lifetime at the first sampled edge.
module tx_dac_emergency_boundary_candidate_002 (
    input wire dac_clk, raw_axis_resetn, raw_producer_resetn,
    input wire owner_permit, run_rf_resetn, emergency,
    input wire local_owner_fault, local_fault_on_edge,
    output reg rf_dac_clock_valid = 1'b0,
    input wire [63:0] producer_data,
    input wire [7:0] producer_keep,
    input wire producer_last, producer_valid,
    output wire producer_ready,
    output wire [63:0] dac_data,
    output wire [7:0] dac_keep,
    output wire dac_last, dac_valid, axis_resetn,
    input wire dac_ready,
    output reg ready_violation, reset_violation
);
    wire raw_resetn = raw_axis_resetn && raw_producer_resetn;
    reg previously_enabled = 1'b0;
    wire live_reset = previously_enabled && !raw_resetn;
    initial begin ready_violation = 1'b0; reset_violation = 1'b0; end
    always @(posedge dac_clk)
        if (axis_resetn) previously_enabled <= 1'b1;
    // The producer has its own legacy soft-reset branch. A pulse after
    // release closes this lifetime even if DAC and monitor clocks are held.
    always @(posedge dac_clk or posedge live_reset)
        if (live_reset) reset_violation <= 1'b1;

    // PFS can stop a clock-gated DAC. Synchronize only the remote release,
    // then let the original two-edge local guard qualify the interface.
    wire pfs_dac_permit;
    xpm_cdc_async_rst #(.DEST_SYNC_FF(2), .INIT_SYNC_FF(1), .RST_ACTIVE_HIGH(0))
        pfs_release_to_dac (.src_arst(owner_permit && !emergency),
                            .dest_clk(dac_clk), .dest_arst(pfs_dac_permit));

    wire remote_axis_resetn;
    // All data, handshake and reset consumers use the same registered release.
    // The existing shared FF qualifies this edge's fault and clears on remote stop.
    assign axis_resetn = rf_dac_clock_valid;
    legacy_domain_reset_release interface_reset (
        .clk(dac_clk),
        .permitn(raw_resetn && pfs_dac_permit && run_rf_resetn && !ready_violation && !reset_violation),
        .resetn(remote_axis_resetn)
    );

    // RFDC samples this status in its AXI management clock domain.
    // Keep the vendor synchronizer input on one source register. Use the same
    // sampled first-fault predicate as the retained register on this edge.
    always @(posedge dac_clk or negedge remote_axis_resetn)
        if (!remote_axis_resetn) rf_dac_clock_valid <= 1'b0;
        else rf_dac_clock_valid <= !local_owner_fault && !local_fault_on_edge;

    always @(posedge dac_clk)
        if (axis_resetn && producer_valid && !dac_ready)
            ready_violation <= 1'b1;

    assign producer_ready = axis_resetn && dac_ready;
    assign dac_valid = axis_resetn && producer_valid;
    // Qualifiers are meaningful only for accepted words. While in reset,
    // present defined values at the isolated boundary even if the FIR runs.
    assign dac_data = axis_resetn ? producer_data : 64'd0;
    assign dac_keep = axis_resetn ? producer_keep : 8'd0;
    assign dac_last = axis_resetn && producer_last;
endmodule
`default_nettype wire
