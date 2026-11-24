`timescale 1ps/1fs
`default_nettype none
module legacy_side_reset_guard_shared (
    input  wire clk,
    input  wire resetn,
    input  wire fabric_release_udp,
    input  wire feedback_resetn,
    input  wire cancel,
    output wire abort_frame
);
    // Capture a remote reset even if it is shorter than a UDP clock period.
    // Only the synchronous observation below controls ready and completion.
    wire fabric_release, feedback_release;
    assign fabric_release = fabric_release_udp;
    xpm_cdc_async_rst #(.DEST_SYNC_FF(2), .RST_ACTIVE_HIGH(0)) feedback_observer (
        .src_arst(feedback_resetn), .dest_clk(clk), .dest_arst(feedback_release)
    );
    wire source_release_async = fabric_release && feedback_release;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] source_release;
    reg cancel_d;
    localparam [1:0] WAIT_RELEASE = 0, WAIT_ASSERT = 1, RUN = 2;
    reg [1:0] state;

    assign abort_frame = !resetn || cancel || !source_release[1] || state != RUN;

    always @(posedge clk) begin
        if (!resetn) begin
            source_release <= 0;
            cancel_d <= 0;
            state <= WAIT_RELEASE;
        end else begin
            source_release <= {source_release[0], source_release_async};
            cancel_d <= cancel;
            if (!source_release[1])
                state <= WAIT_RELEASE;
            else if (cancel && !cancel_d)
                state <= WAIT_ASSERT;
            else if (state == WAIT_RELEASE && !cancel)
                state <= RUN;
        end
    end
endmodule
`default_nettype wire
