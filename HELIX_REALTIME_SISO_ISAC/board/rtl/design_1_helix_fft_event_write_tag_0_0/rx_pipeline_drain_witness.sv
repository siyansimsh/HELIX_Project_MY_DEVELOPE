// Observe traffic without changing any data, READY, or reset signal.
// A common payload reset establishes an empty baseline. Credit tracking then
// spans the invisible router and FFT queues, including cycles with no VALID.
module rx_pipeline_drain_witness #(
    parameter integer COUNT_BITS = 6
) (
    input wire clk, observer_resetn,
    input wire ssb_router_resetn, fft_data_resetn, fft_event_resetn,
    input wire bridge_idle, fft_input_active, fft_output_active, path_fault,
    input wire [1:0] router_lane_admitted,
    input wire router_pair_retired, fft_trigger_accepted, fft_grid_retired,
    output reg occupancy_known,
    output wire pipeline_drained,
    output reg [COUNT_BITS-1:0] first_lane_pending, second_lane_pending, fft_pending
);
    wire payload_resetn = observer_resetn && ssb_router_resetn && fft_data_resetn;
    wire both_payload_resets_low = !ssb_router_resetn && !fft_data_resetn;
    reg reset_seen, previous_common_assertion, common_flush_observed;
    wire transfer = router_lane_admitted!=0 || router_pair_retired || fft_trigger_accepted || fft_grid_retired;
    wire accounting_invalid =
        // The mounted pair join and FFT have registered latency.
        (router_pair_retired && first_lane_pending==0) ||
        (router_pair_retired && second_lane_pending==0) ||
        (fft_grid_retired && fft_pending==0) ||
        (router_lane_admitted[0] && !router_pair_retired && (&first_lane_pending)) ||
        (router_lane_admitted[1] && !router_pair_retired && (&second_lane_pending)) ||
        (fft_trigger_accepted && !fft_grid_retired && (&fft_pending));

    always @(posedge clk or negedge payload_resetn) begin
        if (!payload_resetn)
            reset_seen <= 1'b1;
        else
            reset_seen <= 1'b0;
    end

    assign pipeline_drained = occupancy_known && payload_resetn && fft_event_resetn && !reset_seen &&
        bridge_idle && !fft_input_active && !fft_output_active && !transfer && !path_fault &&
        first_lane_pending==0 && second_lane_pending==0 && fft_pending==0;

    always @(posedge clk) begin
        if (!observer_resetn) begin
            occupancy_known <= 1'b0;
            previous_common_assertion <= 1'b0;
            common_flush_observed <= 1'b0;
            first_lane_pending <= 0;
            second_lane_pending <= 0;
            fft_pending <= 0;
        end else if (both_payload_resets_low) begin
            previous_common_assertion <= 1'b1;
            common_flush_observed <= previous_common_assertion;
            occupancy_known <= previous_common_assertion;
            first_lane_pending <= 0;
            second_lane_pending <= 0;
            fft_pending <= 0;
        end else begin
            previous_common_assertion <= 1'b0;
            if (reset_seen) begin
                if (!common_flush_observed || transfer || path_fault)
                    occupancy_known <= 1'b0;
                if (payload_resetn)
                    common_flush_observed <= 1'b0;
            end else if (path_fault || accounting_invalid) begin
                occupancy_known <= 1'b0;
            end else if (occupancy_known) begin
                case ({router_lane_admitted[0],router_pair_retired})
                    2'b10: first_lane_pending <= first_lane_pending + 1'b1;
                    2'b01: first_lane_pending <= first_lane_pending - 1'b1;
                    default: ;
                endcase
                case ({router_lane_admitted[1],router_pair_retired})
                    2'b10: second_lane_pending <= second_lane_pending + 1'b1;
                    2'b01: second_lane_pending <= second_lane_pending - 1'b1;
                    default: ;
                endcase
                case ({fft_trigger_accepted,fft_grid_retired})
                    2'b10: fft_pending <= fft_pending + 1'b1;
                    2'b01: fft_pending <= fft_pending - 1'b1;
                    default: ;
                endcase
            end
        end
    end
endmodule
