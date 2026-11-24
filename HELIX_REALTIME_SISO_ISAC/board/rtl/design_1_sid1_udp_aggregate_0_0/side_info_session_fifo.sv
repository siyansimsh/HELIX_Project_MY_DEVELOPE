`timescale 1ps/1fs

module side_info_session_fifo #(
    parameter int WIDTH = 84
) (
    input wire             source_resetn, dest_resetn,
    input wire             source_clk,
    input wire [WIDTH-1:0] source_data,
    input wire             source_valid,
    output wire            source_ready,
    input wire             dest_clk,
    output wire [WIDTH-1:0] dest_data,
    output wire            dest_valid,
    input wire             dest_ready
);
    wire full, empty, write_busy, read_busy, overflow, underflow;
    // XPM reset is sampled in the write domain. The local session
    // reset stays low across a minimum number of write-domain edges.
    reg write_reset = 1'b1;
    always @(posedge source_clk) write_reset <= !source_resetn;
    assign source_ready = source_resetn && !write_reset && !write_busy && !full;
    assign dest_valid = dest_resetn && !read_busy && !empty;
    wire write_enable = source_valid && source_ready;
    wire read_enable = dest_valid && dest_ready;

    xpm_fifo_async #(
        .CDC_SYNC_STAGES(2),
        .FIFO_MEMORY_TYPE("auto"),
        .FIFO_WRITE_DEPTH(16),
        .WRITE_DATA_WIDTH(WIDTH),
        .READ_DATA_WIDTH(WIDTH),
        .READ_MODE("fwft"),
        .FIFO_READ_LATENCY(0),
        .DOUT_RESET_VALUE("0"),
        .PROG_FULL_THRESH(10),
        .PROG_EMPTY_THRESH(6),
        .SIM_ASSERT_CHK(0)
    ) fifo (
        .rst(write_reset),
        .wr_clk(source_clk), .rd_clk(dest_clk),
        .din(source_data), .dout(dest_data),
        .wr_en(write_enable), .rd_en(read_enable),
        .full(full), .empty(empty), .wr_rst_busy(write_busy), .rd_rst_busy(read_busy),
        .overflow(overflow), .underflow(underflow),
        .sleep(1'b0), .injectsbiterr(1'b0), .injectdbiterr(1'b0)
    );

`ifndef SYNTHESIS
    // Vivado 2022.2 S-4 requires a new EMPTY edge even when the FIFO is
    // already empty on reset. S-6/S-7 also fire on the constant sleep input
    // with zero wakeup cycles. Check the enabled, awake interface directly.
    reg check_empty_after_reset = 1'b1;
    always @(posedge source_clk) begin
        if ((!source_resetn || write_reset || write_busy || full) && write_enable !== 1'b0)
            $fatal(1, "Write attempted during reset, busy, or full");
        if (source_resetn && !write_reset && !write_busy && overflow !== 1'b0)
            $fatal(1, "Side-information FIFO overflow");
    end
    always @(posedge dest_clk) begin
        if ((!dest_resetn || read_busy || empty) && read_enable !== 1'b0)
            $fatal(1, "Read attempted during reset, busy, or empty");
        if (!dest_resetn || read_busy)
            check_empty_after_reset <= 1'b1;
        else begin
            if (underflow !== 1'b0) $fatal(1, "Side-information FIFO underflow");
            if (check_empty_after_reset && empty !== 1'b1)
                $fatal(1, "Expected the destination FIFO to flush at reset");
            check_empty_after_reset <= 1'b0;
        end
    end
`endif
endmodule
