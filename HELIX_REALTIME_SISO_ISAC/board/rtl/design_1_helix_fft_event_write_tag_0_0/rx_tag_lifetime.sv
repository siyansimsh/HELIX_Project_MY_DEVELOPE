// One ADC-local write-tag epoch per observed clean receive lifetime.
// The owner reset starts a new binding. Short pulses on the individual data
// resets invalidate tags immediately and stretch that fence until clocked.
module rx_tag_lifetime #(
    parameter integer EPOCH_BITS = 64
) (
    input wire adc_clk, owner_resetn,
    input wire ssb_resetn, fft_data_resetn, fft_event_resetn,
    input wire pipeline_drained,
    output wire tag_enabled,
    output reg [EPOCH_BITS-1:0] epoch,
    output reg epoch_exhausted
);
    wire all_released = owner_resetn && ssb_resetn && fft_data_resetn && fft_event_resetn;
    (* ASYNC_REG = "TRUE" *) reg [1:0] release_pipe;
    reg armed;

    always @(posedge adc_clk or negedge all_released) begin
        if (!all_released)
            release_pipe <= 0;
        else
            release_pipe <= {release_pipe[0],1'b1};
    end

    always @(posedge adc_clk) begin
        if (!owner_resetn) begin
            epoch <= 0;
            epoch_exhausted <= 1'b0;
            armed <= 1'b0;
        end else if (!release_pipe[1]) begin
            armed <= 1'b0;
        end else if (!armed && pipeline_drained && !epoch_exhausted) begin
            if (&epoch)
                epoch_exhausted <= 1'b1;
            else begin
                epoch <= epoch + 1'b1;
                armed <= 1'b1;
            end
        end
    end

    assign tag_enabled = all_released && release_pipe[1] && armed;
endmodule
