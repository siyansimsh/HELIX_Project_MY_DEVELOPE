`timescale 1ps/1fs

// Each clock domain sees a source-reset pulse even when its clock was stopped.
// The UDP formatter session stays live while the affected source is fenced.
module side_info_source_lifetime #(parameter bit SOURCE_RESET_ASYNC = 0) (
    input wire clk,
    input wire session_resetn,
    input wire source_resetn,
    output wire live,
    output reg aborted = 0
);
    wire released;
    reg was_live = 0;
    if (SOURCE_RESET_ASYNC) begin : remote_source
        wire source_released;
        // The macro sees only the remote source. The local session release
        // retains its own timed path in the destination clock domain.
        xpm_cdc_async_rst #(.DEST_SYNC_FF(2), .RST_ACTIVE_HIGH(0)) remote_release (
            .src_arst(source_resetn), .dest_clk(clk), .dest_arst(source_released)
        );
        (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] session_release = 0;
        always @(posedge clk or negedge session_resetn) begin
            if (!session_resetn) session_release <= 0;
            else session_release <= {session_release[0], 1'b1};
        end
        assign released = source_released && session_release[1];
    end else begin : local_source
        wire local_resetn = session_resetn && source_resetn;
        (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] reset_release = 0;
        always @(posedge clk or negedge local_resetn) begin
            if (!local_resetn) reset_release <= 0;
            else reset_release <= {reset_release[0], 1'b1};
        end
        assign released = reset_release[1];
    end

    always @(posedge clk) begin
        if (!session_resetn) begin
            was_live <= 0;
            aborted <= 0;
        end else if (released) begin
            was_live <= 1;
        end else if (was_live) begin
            aborted <= 1;
        end
    end

    assign live = released && !aborted;
endmodule

module side_info_source_admission #(
    parameter int MAX_BEATS = 4,
    parameter int FIFO_BEATS = 16,
    parameter int GAP_CYCLES = 16
) (
    input wire source_clk,
    input wire udp_clk,
    // Session rearm must cover live edges in both domains for FIFO reset.
    input wire session_resetn,
    input wire source_resetn,
    input wire [63:0] s_data,
    input wire [7:0] s_keep,
    input wire [86:0] s_user,
    input wire s_valid, s_last,
    output wire s_ready,
    output wire [63:0] m_data,
    output wire [7:0] m_keep,
    output wire [86:0] m_user,
    output wire m_valid, m_last,
    input wire m_ready,
    output wire [4:0] faults,
    // These two observations refer to local-domain FIFO handshakes only.
    output wire cdc_read_valid, cdc_read_accepted
);
    wire source_live, udp_source_live;
    side_info_source_lifetime source_lifetime (
        .clk(source_clk), .session_resetn(session_resetn), .source_resetn(source_resetn),
        .live(source_live), .aborted()
    );
    side_info_source_lifetime udp_lifetime (
        .clk(udp_clk), .session_resetn(session_resetn), .source_resetn(source_resetn),
        .live(udp_source_live), .aborted(faults[4])
    );
    wire [159:0] dest;
    wire source_room, dest_room;
    assign s_ready = source_live && source_room;
    assign cdc_read_accepted = cdc_read_valid && udp_source_live && dest_room;

    side_info_cdc_fifo #(.WIDTH(160)) packet_bridge (
        .resetn(session_resetn), .source_clk(source_clk),
        .source_data({s_user, s_last, s_keep, s_data}),
        .source_valid(s_valid && source_live), .source_ready(source_room),
        .dest_clk(udp_clk), .dest_data(dest),
        .dest_valid(cdc_read_valid), .dest_ready(udp_source_live && dest_room)
    );

    side_info_frame_admission #(.MAX_BEATS(MAX_BEATS), .FIFO_BEATS(FIFO_BEATS),
                                .GAP_CYCLES(GAP_CYCLES)) committed_frames (
        .clk(udp_clk), .session_resetn(session_resetn), .source_resetn(udp_source_live),
        .s_data(dest[63:0]), .s_keep(dest[71:64]), .s_last(dest[72]), .s_user(dest[159:73]),
        .s_valid(cdc_read_valid && udp_source_live), .s_ready(dest_room),
        .m_data(m_data), .m_keep(m_keep), .m_user(m_user), .m_valid(m_valid),
        .m_last(m_last), .m_ready(m_ready), .faults(faults[3:0])
    );
endmodule
