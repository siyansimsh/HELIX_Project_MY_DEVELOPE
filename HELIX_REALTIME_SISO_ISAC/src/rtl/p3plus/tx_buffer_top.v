`timescale 1 ns / 1 ps

// Isolated P3 fixed-grid candidate. The underlying vendor FIFO is unchanged.
// Contract: one 12180-word grid, with TLAST on exactly the last accepted word.
// No downstream read is possible until that whole grid has been committed.
module tx_buffer_top #(
    parameter integer AXIS_TDATA_WIDTH = 64,
    parameter integer FRAME_WORDS = 12180,
    // Total collection deadline after the first accepted word, not an idle gap.
    // 2^20 RF-domain clocks = 4.2666 ms at the E2 4069 ps period.
    parameter integer COLLECT_TIMEOUT_CYCLES = 1048576
)(
    input wire aclk,
    input wire p3_permit,
    input wire [31:0] copies_rf,
    output wire p3_collecting, p3_commit, p3_release, p3_frame_fault,
    output wire [2:0] p3_fault_code,
    input wire aresetn,
    output wire prog_empty,
    output wire s00_axis_tready,
    input wire [AXIS_TDATA_WIDTH-1:0] s00_axis_tdata,
    input wire s00_axis_tlast,
    input wire s00_axis_tvalid,
    output wire m00_axis_tvalid,
    output wire [AXIS_TDATA_WIDTH-1:0] m00_axis_tdata,
    output wire m00_axis_tlast,
    input wire m00_axis_tready
);
    localparam integer FIFO_WORDS = 16384;
    localparam integer COUNT_BITS = $clog2(FIFO_WORDS+1);
    localparam integer AGE_BITS = $clog2(COLLECT_TIMEOUT_CYCLES+1);
    reg [COUNT_BITS-1:0] collect_count;
    reg [COUNT_BITS-1:0] release_count;
    reg [AGE_BITS-1:0] collect_age;
    reg frame_committed;
    reg frame_fault;
    // Sticky until reset: 1=early TLAST, 2=missing TLAST, 3=collection timeout,
    // 4=output TLAST/count inconsistency. Never discard/retry silently.
    reg [2:0] frame_fault_code;
    reg wr_en;
    wire fifo_ready, fifo_valid, fifo_take;
    reg [31:0] remaining;
    wire rotate = frame_committed && remaining > 1;
    wire write_space = !rotate || fifo_ready;
    wire collecting = !frame_committed && !frame_fault && p3_permit;
    wire accept_word = s00_axis_tvalid && s00_axis_tready;
    wire release_word = m00_axis_tvalid && m00_axis_tready;
    assign s00_axis_tready = aresetn && collecting && fifo_ready;
    assign m00_axis_tvalid = aresetn && frame_committed && !frame_fault && wr_en && fifo_valid && write_space;
    assign fifo_take = aresetn && frame_committed && !frame_fault && wr_en && m00_axis_tready && write_space;

    assign p3_collecting = collect_count != 0 && !frame_committed;
    assign p3_commit = accept_word && collect_count == FRAME_WORDS-1 && s00_axis_tlast && collect_age < COLLECT_TIMEOUT_CYCLES-1;
    assign p3_release = release_word && release_count == 0;
    assign p3_frame_fault = frame_fault;
    assign p3_fault_code = frame_fault_code;
    axis_data_fifo_0 uut (
        .s_axis_aresetn(aresetn), .s_axis_aclk(aclk),
        .s_axis_tvalid(rotate ? (aresetn && !frame_fault && wr_en && fifo_valid && m00_axis_tready) : (aresetn && collecting && s00_axis_tvalid)),
        .s_axis_tready(fifo_ready), .s_axis_tdata(rotate ? m00_axis_tdata : s00_axis_tdata),
        .s_axis_tlast(rotate ? m00_axis_tlast : s00_axis_tlast),
        .m_axis_tvalid(fifo_valid), .m_axis_tready(fifo_take),
        .m_axis_tdata(m00_axis_tdata), .m_axis_tlast(m00_axis_tlast),
        .prog_empty(prog_empty)
    );

    always @(posedge aclk) begin
        if (!aresetn) begin
            collect_count <= 0;
            release_count <= 0;
            collect_age <= 0;
            frame_committed <= 0;
            frame_fault <= 0;
            frame_fault_code <= 0;
            remaining <= 1;
            wr_en <= 1;
        end else begin
            wr_en <= 1;
            if (collecting && collect_count != 0) begin
                if (collect_age < COLLECT_TIMEOUT_CYCLES-1)
                    collect_age <= collect_age + 1'b1;
                else begin
                    frame_fault <= 1;
                    frame_fault_code <= 3;
                end
            end
            if (accept_word) begin
                collect_count <= collect_count + 1'b1;
                if (s00_axis_tlast && collect_count != FRAME_WORDS-1) begin
                    frame_fault <= 1;
                    frame_fault_code <= 1;
                end else if (collect_count == FRAME_WORDS-1) begin
                    if (s00_axis_tlast) begin
                        // The final word must meet the same finite deadline.
                        if (collect_count == 0 || collect_age < COLLECT_TIMEOUT_CYCLES-1)
                            begin
                                frame_committed <= 1;
                                remaining <= copies_rf > 1 ? copies_rf : 1;
                            end
                    end else begin
                        frame_fault <= 1;
                        frame_fault_code <= 2;
                    end
                end
            end
            if (release_word) begin
                release_count <= release_count + 1'b1;
                if (m00_axis_tlast != (release_count == FRAME_WORDS-1)) begin
                    frame_fault <= 1;
                    frame_fault_code <= 4;
                end
                if (m00_axis_tlast && rotate) begin
                    release_count <= 0;
                    remaining <= remaining - 1'b1;
                end else if (m00_axis_tlast) begin
                    frame_committed <= 0;
                    collect_count <= 0;
                    release_count <= 0;
                    collect_age <= 0;
                    wr_en <= 0; // retain the original inter-frame idle cycle
                end
            end
        end
    end

    // synthesis translate_off
    initial begin
        if (AXIS_TDATA_WIDTH != 64 || FRAME_WORDS < 1 || FRAME_WORDS > FIFO_WORDS ||
            COLLECT_TIMEOUT_CYCLES < 2)
            $fatal(1, "P3_INVALID_PRELOAD_CAPACITY_OR_DEADLINE");
    end
    // synthesis translate_on
endmodule
