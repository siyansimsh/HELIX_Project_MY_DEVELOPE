`timescale 1ns/1ps
`default_nettype none

// One staged descriptor and one immutable completion at Stream Manager word 7.
// Requests and UDP-boundary completion share the existing UDP clock.
module side_descriptor_completion_mailbox (
    input wire clk, resetn, write_enable,
    input wire [31:0] word_data,
    input wire [3:0] word_strb,
    output wire write_error,
    output reg [31:0] read_value,
    output wire descriptor_valid,
    input wire descriptor_ready,
    output reg [63:0] descriptor_slot,
    output reg [31:0] descriptor_words,
    output reg [19:0] descriptor_count,
    output reg [2:0] descriptor_profile,
    input wire descriptor_done,
    input wire [3:0] descriptor_fault,
    output reg completion_pending
);
    localparam [31:0] SUBMIT=32'h31444953, READ_STATUS=32'h53544154,
        READ_LOW=32'h4c4f5721, READ_HIGH=32'h48494748, ACK_SLOT=32'h41434b21;
    localparam [2:0] IDLE=0, SLOT_LOW=1, SLOT_HIGH=2, WORDS=3, MODE=4,
        ACK_LOW=5, ACK_HIGH=6;
    localparam [1:0] STATUS_VIEW=0, LOW_VIEW=1, HIGH_VIEW=2;

    reg [2:0] phase;
    reg [1:0] view_select;
    reg queued, active;
    reg [63:0] active_slot, completed_slot;
    reg [3:0] completed_fault;
    reg [31:0] ack_low;

    wire invalid_mode = word_data[31:23] != 0 || descriptor_slot == 0 ||
                        descriptor_words == 0 || ((word_data[22:20] == 0) != (word_data[19:0] == 0));
    wire different_slot = {word_data, ack_low} != completed_slot;
    reg invalid_word;

    always @* begin
        case (phase)
            IDLE: case (word_data)
                SUBMIT: invalid_word = queued || descriptor_fault != 0;
                READ_STATUS: invalid_word = 0;
                READ_LOW, READ_HIGH, ACK_SLOT: invalid_word = !completion_pending;
                default: invalid_word = 1;
            endcase
            MODE: invalid_word = invalid_mode;
            ACK_HIGH: invalid_word = different_slot;
            default: invalid_word = 0;
        endcase
    end
    assign write_error = write_enable && (word_strb != 4'hf || invalid_word);
    assign descriptor_valid = resetn && queued && !active && !completion_pending &&
                              descriptor_fault == 0;

    always @* begin
        case (view_select)
            LOW_VIEW: read_value = completed_slot[31:0];
            HIGH_VIEW: read_value = completed_slot[63:32];
            default: read_value = {16'h5349,6'd0,
                                   completion_pending ? completed_fault : descriptor_fault,
                                   completion_pending,active,queued,phase};
        endcase
    end

    always @(posedge clk) begin
        if (!resetn) begin
            phase <= IDLE;
            view_select <= STATUS_VIEW;
            queued <= 0;
            active <= 0;
            active_slot <= 0;
            completed_slot <= 0;
            completed_fault <= 0;
            completion_pending <= 0;
            ack_low <= 0;
            descriptor_slot <= 0;
            descriptor_words <= 0;
            descriptor_count <= 0;
            descriptor_profile <= 0;
        end else begin
            if (descriptor_valid && descriptor_ready) begin
                queued <= 0;
                active <= 1;
                active_slot <= descriptor_slot;
            end
            if (active && (descriptor_done || descriptor_fault != 0)) begin
                active <= 0;
                completed_slot <= active_slot;
                completed_fault <= descriptor_fault;
                completion_pending <= 1;
            end
            if (write_enable) begin
                if (write_error) begin
                    phase <= IDLE;
                    view_select <= STATUS_VIEW;
                end else case (phase)
                    IDLE: case (word_data)
                        SUBMIT: begin phase <= SLOT_LOW; view_select <= STATUS_VIEW; end
                        READ_STATUS: view_select <= STATUS_VIEW;
                        READ_LOW: view_select <= LOW_VIEW;
                        READ_HIGH: view_select <= HIGH_VIEW;
                        ACK_SLOT: begin phase <= ACK_LOW; view_select <= STATUS_VIEW; end
                    endcase
                    SLOT_LOW: begin descriptor_slot[31:0] <= word_data; phase <= SLOT_HIGH; end
                    SLOT_HIGH: begin descriptor_slot[63:32] <= word_data; phase <= WORDS; end
                    WORDS: begin descriptor_words <= word_data; phase <= MODE; end
                    MODE: begin
                        descriptor_count <= word_data[19:0];
                        descriptor_profile <= word_data[22:20];
                        queued <= 1;
                        phase <= IDLE;
                    end
                    ACK_LOW: begin ack_low <= word_data; phase <= ACK_HIGH; end
                    ACK_HIGH: begin
                        completion_pending <= 0;
                        completed_slot <= 0;
                        completed_fault <= 0;
                        phase <= IDLE;
                    end
                    default: phase <= IDLE;
                endcase
            end
        end
    end
endmodule
`default_nettype wire
