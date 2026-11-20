`timescale 1ns/1ps
// The AXI CSR holds the waiting word. frozen_word owns the transfer until ACK
// returns low, even if the destination clock stops or AXI is reset.
module isac_udp_address_word_cdc (
    input  wire        src_clk,
    input  wire        src_resetn,
    input  wire [31:0] src_word,
    input  wire        src_write,
    output wire        src_space,
    input  wire        dst_clk,
    output wire [31:0] dst_word
);
    localparam IDLE = 2'd0, ARM = 2'd1, WAIT_ACK = 2'd2, WAIT_RELEASE = 2'd3;
    reg [1:0] state = IDLE;
    reg [31:0] frozen_word = 32'd0;
    reg pending = 1'b0;
    reg was_reset = 1'b1;
    wire launch = (state == IDLE) && pending;
    wire received;
    assign src_space = !pending;

    always @(posedge src_clk) begin
        was_reset <= !src_resetn;
        // A warm AXI reset replaces the waiting CSR value with its reset value.
        // An already submitted transfer completes first. Queue zero once, even
        // when AXI reset is released before the destination clock restarts.
        if (!src_resetn && !was_reset)
            pending <= !launch;
        else if (src_resetn && src_write)
            pending <= 1'b1;
        else if (launch)
            pending <= 1'b0;

        case (state)
            IDLE: if (launch) begin
                frozen_word <= src_resetn ? src_word : 32'd0;
                state <= ARM;
            end
            ARM: state <= WAIT_ACK;
            WAIT_ACK: if (received) state <= WAIT_RELEASE;
            WAIT_RELEASE: if (!received) state <= IDLE;
        endcase
    end

    xpm_cdc_handshake #(
        .WIDTH(32), .DEST_EXT_HSK(0), .DEST_SYNC_FF(3), .SRC_SYNC_FF(3),
        .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1)
    ) transfer (
        .src_clk(src_clk), .src_in(frozen_word), .src_send(state == WAIT_ACK),
        .src_rcv(received), .dest_clk(dst_clk), .dest_out(dst_word),
        .dest_req(), .dest_ack(1'b0)
    );
endmodule
