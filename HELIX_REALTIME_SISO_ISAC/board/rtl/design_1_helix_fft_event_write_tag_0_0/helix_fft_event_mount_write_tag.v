`timescale 1ns/1ps
`default_nettype none
module helix_fft_event_mount_write_tag #(
    parameter [31:0] TICK_RATE_NUM = 32'd245760000,
    parameter [31:0] TICK_RATE_DEN = 32'd1
) (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
    input wire rf_clk,
    input wire rf_resetn,
    input wire config_ready,
    input wire [31:0] config_faults,
    input wire global_start,
    input wire core_resetn,
    input wire window_source,
    input wire input_active,
    input wire input_fault,
    input wire drain_ssb_router_resetn,
    input wire drain_fft_data_resetn,
    input wire drain_bridge_idle,
    input wire [1:0] drain_router_admitted,
    input wire drain_pair_retired,
    input wire drain_trigger_accepted,
    input wire [29:0] observed_bram_access,
    input wire [128:0] fft_input_write_tag,
    input wire input_write_tag_fault, adc_clock_qualified,
    output wire [128:0] ssb_write_tag,
    output wire drain_occupancy_known,
    output wire drain_pipeline_empty,
    input wire fft_marker,
    input wire fft_fifo_error,
    input wire [11:0] fft_sc,
    input wire [4:0] fft_symbol,
    input wire [63:0] axis_data,
    input wire [1:0] axis_valid,
    input wire [7:0] axis_keep,
    input wire [1:0] axis_last,
    input wire [1:0] axis_ready,
    output wire [63:0] event_data,
    output wire [7:0] event_keep,
    output wire event_fire,
    output wire event_sof,
    output wire event_last,
    output wire [511:0] event_context,
    output wire [31:0] source_faults,
    output wire source_admission_fault,
    output wire [63:0] source_token_ordinal,
    output wire window_pulse,
    output wire paired_source_sof
);
    wire [31:0] tap_faults, association_faults;
    wire tap_active, event_admission_fault;
    wire [31:0] upstream_faults = tap_faults |
        (input_fault ? 32'h08000000 : 32'd0) |
        (config_faults != 0 ? 32'h20000000 : 32'd0);

    rx72_grid_tap observe (
        .clk(rf_clk), .resetn(core_resetn), .enable(global_start), .profile_ok(config_ready),
        .re_data(axis_data[31:0]), .im_data(axis_data[63:32]),
        .re_valid(axis_valid[0]), .im_valid(axis_valid[1]),
        .re_ready(axis_ready[0]), .im_ready(axis_ready[1]),
        .re_last(axis_last[0]), .im_last(axis_last[1]),
        .re_keep(axis_keep[3:0]), .im_keep(axis_keep[7:4]),
        .count_sc(fft_sc), .count_symbol(fft_symbol), .marker(fft_marker), .fifo_error(fft_fifo_error),
        .event_fire(event_fire), .event_data(event_data), .event_keep(event_keep),
        .event_sof(event_sof), .event_last(event_last), .source_faults(tap_faults),
        .faults(), .observed_starts(), .observed_complete(), .active(tap_active)
    );

    // FPGA initialization creates the observer lifetime. Qualifying
    // it still requires common payload reset on two ADC clock edges.
    reg [1:0] drain_startup = 2'b00;
    always @(posedge rf_clk) drain_startup <= {drain_startup[0], 1'b1};
    rx_pipeline_drain_witness drain (
        .clk(rf_clk), .observer_resetn(drain_startup[1]),
        .ssb_router_resetn(drain_ssb_router_resetn),
        .fft_data_resetn(drain_fft_data_resetn && core_resetn), .fft_event_resetn(rf_resetn),
        .bridge_idle(drain_bridge_idle), .fft_input_active(input_active), .fft_output_active(tap_active),
        .path_fault(input_fault || tap_faults != 0),
        .router_lane_admitted(drain_router_admitted), .router_pair_retired(drain_pair_retired),
        .fft_trigger_accepted(drain_trigger_accepted), .fft_grid_retired(event_fire && event_last),
        .occupancy_known(drain_occupancy_known), .pipeline_drained(drain_pipeline_empty),
        .first_lane_pending(), .second_lane_pending(), .fft_pending()
    );

    wire write_tag_enabled;
    wire [63:0] local_clock_epoch;
    wire [511:0] window_context, held_window_context;
    rx_packet_sync_tag_mount packet_time (
        .adc_clk(rf_clk),.owner_resetn(drain_startup[1]),.ssb_resetn(drain_ssb_router_resetn),
        .fft_data_resetn(drain_fft_data_resetn && core_resetn),.fft_event_resetn(rf_resetn),
        .pipeline_drained(drain_pipeline_empty),.bram_access(observed_bram_access),
        .tag_enabled(write_tag_enabled),.clock_epoch(local_clock_epoch),.axis_write_tag(ssb_write_tag)
    );
    rx_write_tag_context publish (
        .adc_clk(rf_clk),.tag_enabled(write_tag_enabled),
        .clock_contract_valid(adc_clock_qualified),
        .transport_valid(drain_occupancy_known && !input_write_tag_fault),
        .clock_epoch(local_clock_epoch),.rate_num(TICK_RATE_NUM),.rate_den(TICK_RATE_DEN),
        .sample_write_tag(fft_input_write_tag),.window_enqueued(window_pulse),.window_retired(paired_source_sof),
        .held_context(held_window_context),.context_at_window(window_context),.context_at_retirement(event_context)
    );

    // The payload/FFT association is independent of metadata availability.
    wire offered_source_sof = global_start && core_resetn &&
                              (&axis_valid) && (&axis_ready) && event_sof;
    wire reject_current_window, other_association_error, association_error;
    reg ssb_asserted, window_asserted, local_reset_released, other_upstream_asserted;
    // Match the diagnostic's procedural-if treatment of unknown controls.
    always @* begin
        ssb_asserted = 0;
        window_asserted = 0;
        local_reset_released = 0;
        other_upstream_asserted = 0;
        if (input_fault) ssb_asserted = 1;
        if (window_source) window_asserted = 1;
        if (rf_resetn) local_reset_released = 1;
        if (tap_faults != 0 || config_faults != 0) other_upstream_asserted = 1;
    end
    // I5 || (I2 && (I0 || I4)) || (I1 && I3).
    (* DONT_TOUCH = "TRUE" *) LUT6 #(.INIT(64'hFFFFFFFFFCF0ECA0)) publish_window_and_input_fault (
        .I0(ssb_asserted), .I1(window_asserted), .I2(local_reset_released),
        .I3(reject_current_window), .I4(other_upstream_asserted),
        .I5(other_association_error), .O(association_error)
    );

    rx_window_context_admission association (
        .offered_source_sof(offered_source_sof), .reject_current_window(reject_current_window),
        .other_association_error(other_association_error),
        .clk(rf_clk), .resetn(rf_resetn), .rf_resetn(core_resetn), .global_start(global_start),
        .source_window(window_source), .source_active(input_active), .output_active(tap_active),
        .all_source_sof(event_fire && event_sof), .event_sof(event_sof),
        .event_admission_fault(event_admission_fault), .input_context(window_context),
        .upstream_faults(upstream_faults), .enqueue_accepted(window_pulse), .retire_accepted(paired_source_sof),
        .held_context(held_window_context), .source_token_ordinal(source_token_ordinal),
        .source_faults(association_faults), .faults(), .upstream_faults_latched(),
        .observed_windows(), .observed_source_starts(), .pending(), .pending_cycles()
    );
    assign source_faults = upstream_faults | (association_error ? 32'h10000000 : 32'd0);
    assign source_admission_fault = event_admission_fault || upstream_faults != 0;
endmodule
`default_nettype wire
