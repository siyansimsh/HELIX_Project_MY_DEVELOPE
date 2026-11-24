// Project a qualified local write tag into the RXM1 clock fields. The FFT
// association and payload travel even if the context is unavailable.
module rx_write_tag_context (
    input wire adc_clk, tag_enabled, clock_contract_valid, transport_valid,
    input wire [63:0] clock_epoch,
    input wire [31:0] rate_num, rate_den,
    input wire [128:0] sample_write_tag,
    input wire window_enqueued, window_retired,
    input wire [511:0] held_context,
    output wire [511:0] context_at_window,
    output wire [511:0] context_at_retirement
);
    wire contract_resetn = tag_enabled && clock_contract_valid;
    wire clock_valid = contract_resetn && transport_valid && clock_epoch!=0 && rate_num!=0 && rate_den!=0;
    wire offered_tag_valid = clock_valid && sample_write_tag[128] && sample_write_tag[127:64]==clock_epoch;
    wire held_matches_clock = clock_valid && held_context[31:0]==32'd1 &&
        held_context[415:352]==clock_epoch && held_context[447:416]==rate_num &&
        held_context[479:448]==rate_den && held_context[511:480]==32'd1;
    reg pending_qualified;

    // Bits 96..351 are reserved for separately qualified phase observations.
    assign context_at_window = offered_tag_valid ?
        {32'd1,rate_den,rate_num,clock_epoch,256'd0,sample_write_tag[63:0],32'd1} : 512'd0;
    assign context_at_retirement = pending_qualified && held_matches_clock ? held_context : 512'd0;

    // Queue status is sampled on the ADC edge. It is not a reset
    // source for a context that is waiting for its output SOF.
    always @(posedge adc_clk or negedge contract_resetn) begin
        if (!contract_resetn)
            pending_qualified <= 1'b0;
        else if (!transport_valid)
            pending_qualified <= 1'b0;
        else if (window_enqueued)
            pending_qualified <= offered_tag_valid;
        else if (window_retired || !held_matches_clock)
            pending_qualified <= 1'b0;
    end
endmodule
