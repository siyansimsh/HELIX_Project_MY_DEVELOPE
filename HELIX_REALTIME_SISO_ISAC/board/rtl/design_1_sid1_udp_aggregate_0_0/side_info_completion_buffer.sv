`timescale 1ns/1ps

module side_info_completion_buffer #(
    // Use only when the connected issue logic excludes an active window.
    parameter bit ISSUE_EXCLUDES_ACTIVE_WINDOW = 1'b0
) (
    input  wire        udp_clk,
    input  wire        session_resetn,
    input  wire        cancel_window,
    input  wire        issue_window,
    input  wire [63:0] issue_slot,
    input  wire [19:0] expected_packets,

    // The slot and ordinal must come from the packetizer request and travel
    // with the packet. TUSER identifies the packet type at the UDP boundary.
    input  wire        udp_tvalid,
    input  wire        udp_tready,
    input  wire        udp_tlast,
    input  wire [1:0]  udp_tuser,
    input  wire        origin_valid,
    input  wire [63:0] origin_slot,
    input  wire [19:0] origin_ordinal,

    input  wire [63:0] consumer_slot,
    input  wire        consume,
    output wire        completion_available,
    output reg         window_active,
    output reg         protocol_fault
);
    reg [63:0] slot, last_issued_slot;
    reg [19:0] expected, accepted, consumed;

    wire side_packet_end = udp_tvalid && udp_tready && udp_tlast && udp_tuser == 2'b10;
    wire unexpected_issue = issue_window && (window_active || issue_slot == 0 ||
        issue_slot <= last_issued_slot || expected_packets == 0 || side_packet_end);
    wire unexpected_end = window_active && side_packet_end && (!origin_valid ||
        origin_slot != slot || origin_ordinal != accepted || accepted == expected);

    assign completion_available = session_resetn && !cancel_window && !protocol_fault &&
        (ISSUE_EXCLUDES_ACTIVE_WINDOW || !unexpected_issue) && !unexpected_end &&
        window_active && consumer_slot == slot && consumed < accepted;

    always @(posedge udp_clk) begin
        if (!session_resetn) begin
            window_active <= 1'b0;
            protocol_fault <= 1'b0;
            slot <= 0;
            last_issued_slot <= 0;
            expected <= 0;
            accepted <= 0;
            consumed <= 0;
        end else if (cancel_window) begin
            window_active <= 1'b0;
        end else if (unexpected_issue || unexpected_end || (consume && !completion_available)) begin
            window_active <= 1'b0;
            protocol_fault <= 1'b1;
        end else if (!protocol_fault) begin
            if (issue_window) begin
                // Issuance precedes release of the producer's first packet.
                window_active <= 1'b1;
                slot <= issue_slot;
                last_issued_slot <= issue_slot;
                expected <= expected_packets;
                accepted <= 0;
                consumed <= 0;
            end else if (window_active) begin
                if (side_packet_end)
                    accepted <= accepted + 1'b1;
                if (consume) begin
                    consumed <= consumed + 1'b1;
                    if (consumed == expected - 1'b1)
                        window_active <= 1'b0;
                end
            end
        end
    end
endmodule
