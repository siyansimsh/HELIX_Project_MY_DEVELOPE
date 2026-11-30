`timescale 1ps/1fs
`default_nettype none

// Share the original RX fragmenter between legacy firmware and the descriptor
// mailbox, all at the existing Stream Manager UDP clock.
module stream_manager_rx_owner (
    input wire clk, udp_resetn, fragmenter_resetn,
    input wire legacy_trigger, legacy_wait_enabled,
    input wire [31:0] legacy_mss, legacy_ifg, legacy_words,
    output reg legacy_slot_recv = 1'b0,
    input wire descriptor_valid,
    output wire descriptor_ready,
    input wire [63:0] descriptor_slot,
    input wire [31:0] descriptor_words,
    input wire [19:0] descriptor_count,
    input wire [2:0] descriptor_profile,
    output reg descriptor_owned,
    output wire descriptor_done,
    output wire [3:0] descriptor_fault,
    output wire fragmenter_trigger, fragmenter_wait_enabled,
    output wire [31:0] fragmenter_mss, fragmenter_ifg, fragmenter_words,
    input wire fragmenter_active, fragmenter_done,
    output wire issue_valid,
    input wire issue_ready,
    output wire [63:0] slot,
    output wire [19:0] side_count,
    output wire [2:0] side_profile,
    input wire completion_available,
    input wire [7:0] side_faults,
    output wire consume, cancel_side_window
);
    reg [1:0] legacy_tail;
    reg suppress_legacy;
    reg [31:0] descriptor_mss, descriptor_ifg;
    wire legacy_start = legacy_trigger && !descriptor_owned && !suppress_legacy;
    wire legacy_idle = !legacy_trigger && legacy_tail == 0;
    wire descriptor_gate = fragmenter_resetn && legacy_idle &&
                           (!descriptor_owned || descriptor_done);
    wire controller_ready, controller_trigger;
    wire [31:0] controller_words;
    wire cfg_valid = legacy_mss != 0 && legacy_ifg != 0;
    wire admitted = descriptor_valid && descriptor_ready;

    assign descriptor_ready = descriptor_gate && controller_ready;
    assign fragmenter_trigger = descriptor_owned ? controller_trigger : legacy_start;
    assign fragmenter_wait_enabled = !descriptor_owned && legacy_wait_enabled;
    assign fragmenter_mss = descriptor_owned ? descriptor_mss : legacy_mss;
    assign fragmenter_ifg = descriptor_owned ? descriptor_ifg : legacy_ifg;
    assign fragmenter_words = descriptor_owned ? controller_words : legacy_words;
    always @(posedge clk) begin
        if (!udp_resetn) legacy_slot_recv <= 1'b0;
        else legacy_slot_recv <= fragmenter_done && !descriptor_owned;
    end

    always @(posedge clk) begin
        if (!udp_resetn) begin
            descriptor_owned <= 0;
            descriptor_mss <= 0;
            descriptor_ifg <= 0;
            legacy_tail <= 0;
            suppress_legacy <= 0;
        end else begin
            // The legacy fragmenter registers the trigger edge before it
            // reports transfer_init. Keep that interval assigned to legacy.
            legacy_tail <= {legacy_tail[0], legacy_start};
            if (!legacy_trigger)
                suppress_legacy <= 0;
            else if (descriptor_owned)
                suppress_legacy <= 1;

            if (admitted) begin
                descriptor_owned <= 1;
                descriptor_mss <= legacy_mss;
                descriptor_ifg <= legacy_ifg;
            end else if (descriptor_done || descriptor_fault != 0)
                descriptor_owned <= 0;
        end
    end

    side_info_transfer_issue issue (
        .clk(clk), .resetn(udp_resetn), .cancel(descriptor_owned && !fragmenter_resetn),
        .start_valid(descriptor_valid && descriptor_gate), .start_ready(controller_ready),
        .start_slot(descriptor_slot), .start_words(cfg_valid ? descriptor_words : 32'd0),
        .start_side_count(descriptor_count), .start_side_profile(descriptor_profile),
        .fragmenter_trigger(controller_trigger), .fragmenter_words(controller_words),
        .fragmenter_active(fragmenter_active), .fragmenter_done(fragmenter_done),
        .issue_valid(issue_valid), .issue_ready(issue_ready), .slot(slot),
        .side_count(side_count), .side_profile(side_profile), .completion_available(completion_available),
        .side_faults(side_faults), .consume(consume), .cancel_side_window(cancel_side_window),
        .data_completed(), .descriptor_completed(descriptor_done), .descriptor_fault(descriptor_fault)
    );
endmodule
`default_nettype wire
