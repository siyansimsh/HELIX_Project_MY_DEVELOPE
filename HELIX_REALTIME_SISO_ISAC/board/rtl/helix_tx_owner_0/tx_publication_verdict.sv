`timescale 1ns/1ps
`default_nettype none

// CTRL side of an experimental publication fence. The transport must hold
// each request until accepted and preserve its identity across the crossing.
module tx_publication_verdict (
    input  wire         clk,
    input  wire         resetn,
    input  wire         cancel,
    input  wire         context_valid,
    input  wire [63:0]  context_nonce,
    input  wire [63:0]  context_epoch,
    input  wire         request_valid,
    output wire         request_ready,
    input  wire [192:0] request_token,
    output reg          verdict_valid = 1'b0,
    input  wire         verdict_ready,
    output reg  [192:0] verdict_token = '0,
    output reg          verdict_granted = 1'b0,
    output reg          stopped = 1'b0
);
    reg ever_ready = 1'b0;
    reg reset_seen = 1'b0;
    reg sequence_advance = 0;
    reg [63:0] sequence_stored = 64'd1;
    reg [63:0] sequence_following = 64'd2;
    wire [63:0] next_sequence = sequence_advance ? sequence_following : sequence_stored;
    reg exhausted = 1'b0;
    wire [63:0] nonce = request_token[192:129];
    wire [63:0] epoch = request_token[128:65];
    wire [63:0] seq = request_token[64:1];
    wire bank = request_token[0];

    // Warm reset must poison future publications even if it occurred between
    // CTRL edges. The first configured lifetime has one cold release.
    always @(posedge clk or negedge resetn) begin
        if (!resetn) reset_seen <= 1'b1;
        else if (!ever_ready) reset_seen <= 1'b0;
    end

    wire warm_reset = ever_ready && (!resetn || reset_seen);
    wire publication_blocked = stopped || warm_reset || cancel;
    wire context_matches = context_valid && nonce != 0 && epoch != 0 &&
                   nonce == context_nonce && epoch == context_epoch;
    wire grant = !publication_blocked && context_matches && !exhausted &&
                 seq == next_sequence && bank == !next_sequence[0];
    assign request_ready = resetn && (!verdict_valid || verdict_ready);

    always @(posedge clk) begin
        // Apply the previous accepted grant to the wide state. A consecutive
        // request sees the already advanced value on this same edge.
        sequence_advance <= request_valid && request_ready && grant;
        if (sequence_advance) begin
            sequence_stored <= sequence_following;
            sequence_following <= sequence_following + 1'b1;
        end
        if (resetn) ever_ready <= 1'b1;
        if (cancel || warm_reset) stopped <= 1'b1;
        // Keep a frozen reply stable under backpressure, including when a
        // later cancellation arrives. Its order is the earlier CTRL edge.
        if (verdict_ready) verdict_valid <= 1'b0;
        if (request_valid && request_ready) begin
            verdict_valid <= 1'b1;
            verdict_token <= request_token;
            verdict_granted <= grant;
            if (grant) begin
                exhausted <= &next_sequence;
            end
        end
    end
endmodule

`default_nettype wire
