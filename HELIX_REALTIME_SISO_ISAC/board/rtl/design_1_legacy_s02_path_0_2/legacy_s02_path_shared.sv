`timescale 1ps/1fs
`default_nettype none
module legacy_s02_path_shared #(
    parameter FRAME_BEATS = 1024
) (
    input  wire        clk,
    input  wire        resetn,
    input  wire        fabric_ready_udp,
    input  wire        feedback_resetn,
    input  wire        fragment_cancel,
    input  wire [63:0] s_axis_tdata,
    input  wire [7:0]  s_axis_tkeep,
    input  wire [1:0]  s_axis_tuser,
    input  wire        s_axis_tvalid,
    input  wire        s_axis_tlast,
    output wire        s_axis_tready,
    output wire [63:0] m_axis_tdata,
    output wire [7:0]  m_axis_tkeep,
    output wire [1:0]  m_axis_tuser,
    output wire        m_axis_tvalid,
    output wire        m_axis_tlast,
    input  wire        m_axis_tready,
    input  wire        m00_valid,
    input  wire        m00_ready,
    input  wire        m00_last,
    input  wire [1:0]  m00_user,
    input  wire        take,
    output wire        completion_available,
    output wire        fault,
    output wire        abort_frame,
    output wire        frame_committed,
    output wire        frame_overflow
);
    wire s02_m00_terminal = m00_valid && m00_ready && m00_last && (m00_user == 2'b10);
    legacy_side_reset_guard_shared source_lifetime (
        .clk(clk), .resetn(resetn), .fabric_release_udp(fabric_ready_udp),
        .feedback_resetn(feedback_resetn),
        .cancel(fragment_cancel), .abort_frame(abort_frame)
    );
    sid1_commit_axis_fifo_local_abort #(
        .DEPTH(FRAME_BEATS * 8), .DATA_WIDTH(64), .KEEP_WIDTH(8), .USER_WIDTH(2),
        .FRAME_FIFO(1), .DROP_OVERSIZE_FRAME(1), .PIPELINE_OUTPUT(2)
    ) frames (
        .clk(clk), .rst(!resetn), .abort_frame(abort_frame || fault),
        .s_axis_tdata(s_axis_tdata), .s_axis_tkeep(s_axis_tkeep), .s_axis_tuser(s_axis_tuser),
        .s_axis_tvalid(s_axis_tvalid), .s_axis_tlast(s_axis_tlast), .s_axis_tready(s_axis_tready),
        .s_axis_tid(8'd0), .s_axis_tdest(8'd0),
        .m_axis_tdata(m_axis_tdata), .m_axis_tkeep(m_axis_tkeep), .m_axis_tuser(m_axis_tuser),
        .m_axis_tvalid(m_axis_tvalid), .m_axis_tlast(m_axis_tlast), .m_axis_tready(m_axis_tready),
        .m_axis_tid(), .m_axis_tdest(), .status_bad_frame(),
        .status_good_frame(frame_committed), .status_overflow(frame_overflow)
    );
    legacy_side_epoch completion (
        .clk(clk), .resetn(resetn), .abort_frame(abort_frame),
        .frame_committed(frame_committed), .frame_overflow(frame_overflow),
        .terminal_accepted(s02_m00_terminal), .take(take),
        .available(completion_available), .fault(fault)
    );
endmodule
`default_nettype wire
