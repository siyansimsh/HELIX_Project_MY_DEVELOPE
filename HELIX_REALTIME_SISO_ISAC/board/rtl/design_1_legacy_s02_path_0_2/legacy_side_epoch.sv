`timescale 1ps/1fs
`default_nettype none
module legacy_side_epoch #(
    parameter IN_FLIGHT_WIDTH = 12,
    parameter CREDIT_WIDTH = 20
) (
    input  wire clk,
    input  wire resetn,
    input  wire abort_frame,
    input  wire frame_committed,
    input  wire frame_overflow,
    input  wire terminal_accepted,
    input  wire take,
    output wire available,
    output wire fault
);
    // The generated S02 lane retains packet order. Cancellation marks the
    // whole committed prefix stale, including a simultaneous FIFO commit.
    reg [IN_FLIGHT_WIDTH-1:0] in_flight, stale;
    reg [IN_FLIGHT_WIDTH-1:0] in_flight_next;
    reg tracking_fault;
    wire credit_overflow;
    wire retire = terminal_accepted && ((|in_flight) || frame_committed);
    wire overflow = frame_committed && !retire && (&in_flight);
    wire eligible_terminal = !abort_frame && retire && !(|stale);
    assign fault = tracking_fault || credit_overflow;

    always @* begin
        in_flight_next = in_flight;
        case ({frame_committed, retire})
            2'b10: if (!overflow) in_flight_next = in_flight + 1'b1;
            2'b01: in_flight_next = in_flight - 1'b1;
            default: ;
        endcase
    end

    always @(posedge clk) begin
        if (!resetn) begin
            in_flight <= 0;
            stale <= 0;
            tracking_fault <= 0;
        end else begin
            in_flight <= in_flight_next;
            if (abort_frame)
                stale <= in_flight_next;
            else if (retire && (|stale))
                stale <= stale - 1'b1;
            if (overflow || (terminal_accepted && !retire) || frame_overflow || credit_overflow)
                tracking_fault <= 1'b1;
        end
    end

    legacy_side_completion #(.COUNT_WIDTH(CREDIT_WIDTH)) credits (
        .clk(clk), .resetn(resetn && !abort_frame && !tracking_fault),
        .terminal_accepted(eligible_terminal), .take(take),
        .available(available), .overflow(credit_overflow)
    );
endmodule
`default_nettype wire
