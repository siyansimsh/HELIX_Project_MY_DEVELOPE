`timescale 1ps/1fs

module side_info_frame_admission_profile #(
    parameter int MAX_BEATS = 874,
    parameter int FIFO_BEATS = 1024,
    parameter int GAP_CYCLES = 64
) (
    input wire clk,
    input wire session_resetn,
    // The local source reset must already be synchronized to clk.
    input wire source_resetn,
    input wire [63:0] s_data,
    input wire [7:0] s_keep,
    input wire [86:0] s_user,
    input wire [9:0] s_expected_beats,
    input wire s_valid, s_last,
    output wire s_ready,
    output wire [63:0] m_data,
    output wire [7:0] m_keep,
    output wire [86:0] m_user,
    output wire m_valid, m_last,
    input wire m_ready,
    output reg [3:0] faults
);
    localparam int BEAT_BITS = MAX_BEATS > 1 ? $clog2(MAX_BEATS) : 1;
    localparam int GAP_BITS = GAP_CYCLES > 1 ? $clog2(GAP_CYCLES) : 1;
    reg [BEAT_BITS-1:0] beats;
    reg [GAP_BITS-1:0] gap;
    reg [86:0] active_user;
    reg [9:0] active_expected_beats;
    wire in_frame = beats != 0;
    wire admitting = session_resetn && source_resetn && faults == 0;
    wire [9:0] expected_beats = in_frame ? active_expected_beats : s_expected_beats;
    wire terminal_edge = 10'(beats) == (expected_beats - 10'd1);
    wire invalid_beat = s_user[1:0] != 2'b10 || !s_user[86] ||
        (in_frame && (s_user != active_user || s_expected_beats != active_expected_beats)) ||
        expected_beats < 2 || expected_beats > 10'(MAX_BEATS) ||
        s_keep != 8'hff || s_last != terminal_edge || (s_last && s_data != 64'd0);

    wire room, committed_valid, overflow, bad_frame;
    assign s_ready = admitting && (room || (s_valid && invalid_beat));
    assign m_valid = session_resetn && committed_valid;

    initial begin
        if (MAX_BEATS < 2 || MAX_BEATS > 1023 || FIFO_BEATS < MAX_BEATS || (FIFO_BEATS & (FIFO_BEATS-1)) != 0 || GAP_CYCLES < 2)
            $fatal(1, "Invalid side-info FIFO limits");
    end

    sid1_commit_axis_fifo #(
        .DEPTH(FIFO_BEATS * 8), .DATA_WIDTH(64), .KEEP_ENABLE(1), .KEEP_WIDTH(8),
        .LAST_ENABLE(1), .USER_ENABLE(1), .USER_WIDTH(87), .FRAME_FIFO(1), .PIPELINE_OUTPUT(2),
        .DROP_OVERSIZE_FRAME(1), .DROP_BAD_FRAME(0), .DROP_WHEN_FULL(0)
    ) frames (
        .clk(clk), .rst(!session_resetn), .s_axis_tdata(s_data), .s_axis_tkeep(s_keep),
        .s_axis_tvalid(s_valid && admitting && !invalid_beat), .s_axis_tready(room),
        .s_axis_tlast(s_last), .s_axis_tuser(s_user), .s_axis_tid(8'd0), .s_axis_tdest(8'd0),
        .m_axis_tdata(m_data), .m_axis_tkeep(m_keep), .m_axis_tvalid(committed_valid),
        .m_axis_tready(session_resetn && m_ready), .m_axis_tlast(m_last), .m_axis_tuser(m_user),
        .status_overflow(overflow), .status_bad_frame(bad_frame)
    );

    always @(posedge clk) begin
        if (!session_resetn) begin
            beats <= 0;
            gap <= 0;
            active_user <= 0;
            active_expected_beats <= 0;
            faults <= 0;
        end else begin
            if (overflow || bad_frame) faults[3] <= 1'b1;
            if (in_frame && !source_resetn) faults[2] <= 1'b1;
            if (s_valid && s_ready) begin
                if (invalid_beat) begin
                    faults[0] <= 1'b1;
                end else begin
                    if (!in_frame) begin
                        active_user <= s_user;
                        active_expected_beats <= s_expected_beats;
                    end
                    beats <= s_last ? '0 : beats + 1'b1;
                    gap <= 0;
                end
            end else if (admitting && in_frame && room && !s_valid) begin
                if (gap == GAP_BITS'(GAP_CYCLES - 1)) faults[1] <= 1'b1;
                else gap <= gap + 1'b1;
            end
        end
    end
endmodule
