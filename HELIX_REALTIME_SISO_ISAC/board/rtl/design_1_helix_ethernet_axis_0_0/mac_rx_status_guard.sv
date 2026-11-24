`timescale 1ns/1ps

// Board MAC event inputs are already in clk. The two lifetime losses can
// arrive with clk stopped. Their retained observations cross through three
// stages before driving sequential accounting. Raw faults still reach the
// platform's separate asynchronous fence.
module mac_rx_status_guard(
    input wire clk, resetn, valid_lifetime, retained_lifetime_valid,
    input wire bad_frame, bad_fcs, overflow, fifo_bad, fifo_good,
    output reg [63:0] bad_frame_count=0, bad_fcs_count=0, overflow_count=0,
    output reg [63:0] fifo_bad_count=0, good_count=0,
    output reg [31:0] faults=0,
    output wire source_fault
);
    localparam [63:0] MAX_COUNT = 64'hffffffffffffffff;
    localparam [31:0] F_BAD_FRAME=1, F_BAD_FCS=2, F_OVERFLOW=4, F_FIFO_BAD=8,
                      F_EXHAUST=16, F_RESET=32, F_LIFETIME=64;
    reg armed=0, reset_event=1;
    always @(posedge clk or negedge resetn)
        if (!resetn) reset_event<=1;
        else if (!armed) reset_event<=0;
    // The PFS latch already retains the loss while this clock is stopped.
    // Preserve the local cold-start sample before accepting a healthy lifetime.
    reg lifetime_started=0;
    always @(posedge clk)
        if (!armed) lifetime_started <= retained_lifetime_valid;
    wire lifetime_event = !retained_lifetime_valid || !lifetime_started;

    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [2:0] reset_observed=3'b111;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [2:0] lifetime_observed=3'b111;
    wire qualified = !reset_observed[2] && !lifetime_observed[2];
    always @(posedge clk) begin
        reset_observed <= {reset_observed[1:0], reset_event};
        lifetime_observed <= {lifetime_observed[1:0], lifetime_event};
        if (qualified) armed<=1;
    end

    // Give a retained reset a full synchronization interval to invalidate a
    // sample before commit. A fault can discard the pending tail. Committed
    // telemetry is kept, and events in a healthy lifetime retain their order.
    reg [4:0] captured=0, pending_1=0, pending_2=0, pending_3=0;
    always @(posedge clk) begin
        captured <= armed ? {fifo_good, fifo_bad, overflow, bad_fcs, bad_frame} : 5'b0;
        pending_1 <= captured;
        pending_2 <= pending_1;
        pending_3 <= pending_2;
    end
    wire commit = armed && qualified;
    wire [4:0] committed_events = commit ? pending_3 : 5'b0;
    reg [31:0] current_error;
    always @* begin
        current_error=0;
        if (armed && reset_observed[2]) current_error=current_error|F_RESET;
        if (armed && lifetime_observed[2]) current_error=current_error|F_LIFETIME;
        if (committed_events[0]) current_error=current_error|F_BAD_FRAME;
        if (committed_events[1]) current_error=current_error|F_BAD_FCS;
        if (committed_events[2]) current_error=current_error|F_OVERFLOW;
        if (committed_events[3]) current_error=current_error|F_FIFO_BAD;
        if ((committed_events[0] && bad_frame_count==MAX_COUNT) ||
            (committed_events[1] && bad_fcs_count==MAX_COUNT) ||
            (committed_events[2] && overflow_count==MAX_COUNT) ||
            (committed_events[3] && fifo_bad_count==MAX_COUNT) ||
            (committed_events[4] && good_count==MAX_COUNT)) current_error=current_error|F_EXHAUST;
    end
    assign source_fault = (faults|current_error)!=0 ||
        (armed && (!resetn || !valid_lifetime || reset_event || lifetime_event));
    always @(posedge clk) begin
        faults <= faults|current_error;
        if (committed_events[0] && bad_frame_count!=MAX_COUNT) bad_frame_count<=bad_frame_count+1'b1;
        if (committed_events[1] && bad_fcs_count!=MAX_COUNT) bad_fcs_count<=bad_fcs_count+1'b1;
        if (committed_events[2] && overflow_count!=MAX_COUNT) overflow_count<=overflow_count+1'b1;
        if (committed_events[3] && fifo_bad_count!=MAX_COUNT) fifo_bad_count<=fifo_bad_count+1'b1;
        if (committed_events[4] && good_count!=MAX_COUNT) good_count<=good_count+1'b1;
    end
endmodule
