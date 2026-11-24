// The source holds the asynchronous stop until RF has inhibited the lone
// release by asserting its local guard. All handshake stages run from fabric INIT
// through warm reset so an old high ACK cannot complete a later request.
module helix_stream_stop_protocol (
    input wire rf_clk, udp_clk, permitn, write_ready_seen,
    output wire rf_stopped, udp_quarantined, local_inhibit
);
    reg stop_request=0, drain_ack=0;
    reg rf_ack=0;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] ack_sync=0;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] request_sync=0;
    wire source_hold;
    wire release_source = stop_request && ack_sync[1] && !write_ready_seen;
    FDPE #(.INIT(1'b1)) source_hold_ff (
        .C(udp_clk), .CE(release_source), .D(1'b0), .PRE(!permitn), .Q(source_hold)
    );
    always @(posedge udp_clk) begin
        ack_sync <= {ack_sync[0],rf_ack};
        if (stop_request && !source_hold) begin
            stop_request <= 0;
            drain_ack <= 1;
        end else if (drain_ack && !ack_sync[1]) begin
            drain_ack <= 0;
        end else if (!stop_request && !drain_ack && source_hold && !ack_sync[1]) begin
            stop_request <= 1;
        end
    end
    reg local_guard=1;
    reg mask_pre=0;
    reg release_local=0;
    wire stop_pre = source_hold && !mask_pre;
    always @(posedge rf_clk) begin
        local_guard <= request_sync[1] || rf_stopped || mask_pre || release_local;
        request_sync <= {request_sync[0],stop_request};
        if (request_sync[1]) begin
            release_local <= 0;
            if (rf_stopped && local_guard) begin
                mask_pre <= 1;
                if (mask_pre) rf_ack <= 1;
            end
        end else if (rf_stopped && rf_ack) begin
            release_local <= 1;
        end else if (!rf_stopped) begin
            release_local <= 0;
            mask_pre <= 0;
            rf_ack <= 0;
        end
    end
    // ACK is registered after the RF mask is already high. UDP cannot
    // withdraw source_hold while its fall could propagate to this PRE.
    FDPE #(.INIT(1'b1)) rf_stop_latch (
        .C(rf_clk), .CE(release_local), .D(1'b0), .PRE(stop_pre), .Q(rf_stopped)
    );
    assign local_inhibit = local_guard;
    assign udp_quarantined = source_hold || stop_request;
endmodule

module helix_stream_fifo_restart (
    input wire rf_clk, udp_clk, permitn, fifo_ready,
    output reg fifo_resetn=0, output reg write_epoch_ready=0, output wire read_epoch_ready
);
    wire rf_stopped, udp_quarantined, local_inhibit;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] ready_sync=0;
    helix_stream_stop_protocol stop (
        .rf_clk(rf_clk), .udp_clk(udp_clk), .permitn(permitn), .write_ready_seen(ready_sync[1]),
        .rf_stopped(rf_stopped), .udp_quarantined(udp_quarantined), .local_inhibit(local_inhibit)
    );
    always @(posedge udp_clk) ready_sync <= {ready_sync[0],write_epoch_ready};
    reg [2:0] assertion_edges=0;
    always @(posedge rf_clk or posedge rf_stopped) begin
        if (rf_stopped) begin
            assertion_edges <= 0;
            fifo_resetn <= 0;
            write_epoch_ready <= 0;
        end else if (local_inhibit) begin
            assertion_edges <= 0;
            fifo_resetn <= 0;
            write_epoch_ready <= 0;
        end else if (!fifo_resetn) begin
            if (assertion_edges!=7) assertion_edges <= assertion_edges+1'b1;
            else if (!fifo_ready) fifo_resetn <= 1;
        end else if (fifo_ready) write_epoch_ready <= 1;
    end
    assign read_epoch_ready = !udp_quarantined && ready_sync[1];
endmodule

