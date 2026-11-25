`timescale 1ps/1fs

// An accepted descriptor owns one real fragmenter transfer and the
// subsequent side-information window. All ports use the UDP clock.
module side_info_transfer_issue #(
    parameter integer MAX_START_CYCLES = 32
) (
    input wire clk, resetn, cancel,
    input wire start_valid,
    output wire start_ready,
    input wire [63:0] start_slot,
    input wire [31:0] start_words,
    input wire [19:0] start_side_count,
    input wire [2:0] start_side_profile,

    output reg fragmenter_trigger,
    output reg [31:0] fragmenter_words,
    input wire fragmenter_active, fragmenter_done,

    output wire issue_valid,
    input wire issue_ready,
    output reg [63:0] slot,
    output reg [19:0] side_count,
    output reg [2:0] side_profile,

    input wire completion_available,
    input wire [7:0] side_faults,
    output wire consume, cancel_side_window,
    output reg data_completed,
    output reg descriptor_completed,
    output reg [3:0] descriptor_fault
);
    localparam [2:0] IDLE = 0, WAIT_START = 1, DATA = 2, ISSUE = 3, SIDE = 4;
    localparam [3:0] BAD_DESCRIPTOR = 1, START_TIMEOUT = 2, DATA_ABORT = 4, SIDE_ABORT = 8;
    reg [2:0] state;
    reg [19:0] retired_side_count;
    reg [31:0] start_cycles;
    reg [63:0] last_slot;

    wire cancel_requested = cancel || side_faults != 0;
    assign start_ready = resetn && !cancel_requested && descriptor_fault == 0 &&
                         state == IDLE && !fragmenter_active;
    assign issue_valid = resetn && !cancel_requested && descriptor_fault == 0 && state == ISSUE;
    assign consume = resetn && !cancel_requested && descriptor_fault == 0 &&
                     state == SIDE && completion_available;
    assign cancel_side_window = cancel_requested || descriptor_fault != 0;

    always @(posedge clk) begin
        if (!resetn) begin
            state <= IDLE;
            fragmenter_trigger <= 0;
            fragmenter_words <= 0;
            slot <= 0;
            side_count <= 0;
            side_profile <= 0;
            last_slot <= 0;
            start_cycles <= 0;
            retired_side_count <= 0;
            data_completed <= 0;
            descriptor_completed <= 0;
            descriptor_fault <= 0;
        end else begin
            fragmenter_trigger <= 0;
            data_completed <= 0;
            descriptor_completed <= 0;
            if (cancel_requested && state != IDLE) begin
                state <= IDLE;
                descriptor_fault <= SIDE_ABORT;
            end else if (descriptor_fault == 0) begin
                case (state)
                    IDLE: if (start_valid && start_ready) begin
                        if (start_slot == 0 || start_slot <= last_slot || start_words == 0 ||
                            (start_side_profile == 0) != (start_side_count == 0)) begin
                            descriptor_fault <= BAD_DESCRIPTOR;
                        end else begin
                            slot <= start_slot;
                            last_slot <= start_slot;
                            fragmenter_words <= start_words;
                            side_profile <= start_side_profile;
                            side_count <= start_side_count;
                            retired_side_count <= 0;
                            start_cycles <= 0;
                            fragmenter_trigger <= 1;
                            state <= WAIT_START;
                        end
                    end
                    WAIT_START: if (fragmenter_active) begin
                        state <= DATA;
                    end else if (start_cycles == MAX_START_CYCLES - 1) begin
                        state <= IDLE;
                        descriptor_fault <= START_TIMEOUT;
                    end else begin
                        start_cycles <= start_cycles + 1;
                    end
                    DATA: if (fragmenter_done && !fragmenter_active) begin
                        data_completed <= 1;
                        if (side_count == 0) begin
                            state <= IDLE;
                            descriptor_completed <= 1;
                        end else begin
                            state <= ISSUE;
                        end
                    end else if (!fragmenter_active) begin
                        state <= IDLE;
                        descriptor_fault <= DATA_ABORT;
                    end
                    ISSUE: if (issue_ready) state <= SIDE;
                    SIDE: if (consume) begin
                        retired_side_count <= retired_side_count + 1;
                        if (retired_side_count == side_count - 1) begin
                            state <= IDLE;
                            descriptor_completed <= 1;
                        end
                    end
                    default: begin
                        state <= IDLE;
                        descriptor_fault <= DATA_ABORT;
                    end
                endcase
            end
        end
    end
endmodule
