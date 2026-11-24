`timescale 1ps/1fs

module side_info_source_admission_coordinated #(
    parameter int MAX_BEATS = 874,
    parameter int FIFO_BEATS = 1024,
    parameter int GAP_CYCLES = 64
) (
    input wire source_clk,
    input wire udp_clk,
    input wire adc_session_resetn, udp_session_resetn,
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
    output wire [4:0] faults,
    // These two observations refer to local-domain FIFO handshakes only.
    output wire cdc_read_valid, cdc_read_accepted
);
    wire source_live, udp_source_live;
    side_info_source_lifetime source_lifetime (
        .clk(source_clk), .session_resetn(adc_session_resetn), .source_resetn(source_resetn),
        .live(source_live), .aborted()
    );
    side_info_source_lifetime #(.SOURCE_RESET_ASYNC(1)) udp_lifetime (
        .clk(udp_clk), .session_resetn(udp_session_resetn), .source_resetn(source_resetn),
        .live(udp_source_live), .aborted(faults[4])
    );
    wire [169:0] dest;
    wire source_room, dest_room;
    assign s_ready = source_live && source_room;
    assign cdc_read_accepted = cdc_read_valid && udp_source_live && dest_room;

    side_info_session_fifo #(.WIDTH(170)) packet_bridge (
        .source_resetn(adc_session_resetn), .dest_resetn(udp_session_resetn), .source_clk(source_clk),
        .source_data({s_expected_beats, s_user, s_last, s_keep, s_data}),
        .source_valid(s_valid && source_live), .source_ready(source_room),
        .dest_clk(udp_clk), .dest_data(dest),
        .dest_valid(cdc_read_valid), .dest_ready(udp_source_live && dest_room)
    );

    side_info_frame_admission_profile #(.MAX_BEATS(MAX_BEATS), .FIFO_BEATS(FIFO_BEATS),
                                .GAP_CYCLES(GAP_CYCLES)) committed_frames (
        .clk(udp_clk), .session_resetn(udp_session_resetn), .source_resetn(udp_source_live),
        .s_data(dest[63:0]), .s_keep(dest[71:64]), .s_last(dest[72]), .s_user(dest[159:73]),
        .s_expected_beats(dest[169:160]),
        .s_valid(cdc_read_valid && udp_source_live), .s_ready(dest_room),
        .m_data(m_data), .m_keep(m_keep), .m_user(m_user), .m_valid(m_valid),
        .m_last(m_last), .m_ready(m_ready), .faults(faults[3:0])
    );
endmodule
