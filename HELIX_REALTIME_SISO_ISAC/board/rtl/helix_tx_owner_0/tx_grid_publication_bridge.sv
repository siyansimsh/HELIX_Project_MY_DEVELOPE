`timescale 1ns/1ps
`default_nettype none

// There is one queued transaction per physical bank and one CDC transaction
// in flight. Tokens come from the RF owner's actual first/last write edges.
module tx_grid_publication_bridge #(
    parameter integer WAIT_LIMIT = 1048576
)(
    input  wire        rf_clk, rf_resetn, rf_live, rf_publish_eligible,
    input  wire        seal_valid, seal_bank,
    input  wire [63:0] rf_nonce, rf_epoch, rf_sequence,
    output wire        publish_valid, publish_bank,
    input  wire        published,
    output reg         rf_publication_fault = 0,
    input  wire        ctrl_clk, ctrl_resetn, ctrl_cancel,
    input  wire        ctrl_bind,
    input  wire [63:0] ctrl_nonce, ctrl_epoch
);
    localparam integer TOKEN = 193;
    localparam integer WAIT_BITS = $clog2(WAIT_LIMIT+1);
    reg context_valid = 0;
    reg [63:0] context_nonce = 0, context_epoch = 0;
    reg context_fault = 0;
    always @(posedge ctrl_clk) begin
        if (ctrl_resetn && ctrl_bind && !context_valid) begin
            context_nonce <= ctrl_nonce;
            context_epoch <= ctrl_epoch;
            if (!ctrl_cancel) context_valid <= 1;
            else context_fault <= 1;
        end else if (ctrl_resetn && ctrl_bind) context_fault <= 1;
    end

    reg [1:0] pending = 0;
    reg next_bank = 0;
    reg [TOKEN-1:0] tokens [0:1];
    reg [TOKEN-1:0] rf_token = 0;
    reg rf_send = 0, inflight = 0;
    reg [WAIT_BITS-1:0] wait_cycles = 0;
    wire rf_received, ctrl_request;
    wire [TOKEN-1:0] ctrl_token;
    reg ctrl_ack = 0;
    wire request_ready;
    wire verdict_valid, verdict_granted;
    wire [TOKEN-1:0] verdict_token;
    wire ctrl_consume = ctrl_request && !ctrl_ack && request_ready;

    xpm_cdc_handshake #(.WIDTH(TOKEN), .DEST_EXT_HSK(1), .DEST_SYNC_FF(3),
        .SRC_SYNC_FF(3), .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1)) sealed_request (
        .src_clk(rf_clk), .src_in(rf_token), .src_send(rf_send), .src_rcv(rf_received),
        .dest_clk(ctrl_clk), .dest_out(ctrl_token), .dest_req(ctrl_request), .dest_ack(ctrl_ack)
    );
    always @(posedge ctrl_clk) begin
        if (!ctrl_request) ctrl_ack <= 0;
        else if (ctrl_consume) ctrl_ack <= 1;
    end

    wire ctrl_received, rf_reply;
    reg ctrl_send = 0;
    reg [TOKEN:0] reply_hold = 0;
    wire [TOKEN:0] reply;
    wire verdict_ready = !ctrl_send && !ctrl_received;
    tx_publication_verdict order_at_ctrl (
        .clk(ctrl_clk), .resetn(ctrl_resetn), .cancel(ctrl_cancel || context_fault),
        .context_valid(context_valid), .context_nonce(context_nonce), .context_epoch(context_epoch),
        .request_valid(ctrl_request && !ctrl_ack), .request_ready(request_ready), .request_token(ctrl_token),
        .verdict_valid(verdict_valid), .verdict_ready(verdict_ready), .verdict_token(verdict_token),
        .verdict_granted(verdict_granted), .stopped()
    );
    always @(posedge ctrl_clk) begin
        if (ctrl_send && ctrl_received) ctrl_send <= 0;
        if (verdict_ready && verdict_valid) begin
            reply_hold <= {verdict_granted,verdict_token};
            ctrl_send <= 1;
        end
    end
    xpm_cdc_handshake #(.WIDTH(TOKEN+1), .DEST_EXT_HSK(0), .DEST_SYNC_FF(3),
        .SRC_SYNC_FF(3), .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1)) ordered_reply (
        .src_clk(ctrl_clk), .src_in(reply_hold), .src_send(ctrl_send), .src_rcv(ctrl_received),
        .dest_clk(rf_clk), .dest_out(reply), .dest_req(rf_reply), .dest_ack(1'b0)
    );

    // A warm reset invalidates RF ownership while the transport drains.
    wire exact = inflight && pending[next_bank] && reply[TOKEN-1:0] == rf_token
        && rf_token[192:65] == {rf_nonce, rf_epoch} && rf_token[0] == next_bank;
    assign publish_valid = rf_reply && reply[TOKEN] && exact && rf_live && rf_publish_eligible;
    assign publish_bank = next_bank;
    always @(posedge rf_clk) begin
        if (rf_send && rf_received) rf_send <= 0;
        if (rf_reply) inflight <= 0;
        if (!rf_resetn) begin
            pending <= 0;
            next_bank <= 0;
            wait_cycles <= 0;
        end else if (rf_live && !rf_publication_fault) begin
            if (seal_valid) begin
                if (pending[seal_bank]) rf_publication_fault <= 1;
                else begin
                    pending[seal_bank] <= 1;
                    tokens[seal_bank] <= {rf_nonce, rf_epoch, rf_sequence, seal_bank};
                end
            end
            if (!inflight && !rf_send && !rf_received && pending[next_bank]) begin
                rf_token <= tokens[next_bank];
                rf_send <= 1;
                inflight <= 1;
            end
            if (rf_reply) begin
                if (!published) rf_publication_fault <= 1;
                else begin
                    pending[next_bank] <= 0;
                    next_bank <= !next_bank;
                end
            end
            // A reply either publishes now or raises the sticky fault above.
            // The wait counter is no longer observed in the latter case.
            if (rf_reply || pending == 0) wait_cycles <= 0;
            else if (wait_cycles == WAIT_LIMIT-1) rf_publication_fault <= 1;
            else wait_cycles <= wait_cycles+1'b1;
        end
    end
endmodule

`default_nettype wire
