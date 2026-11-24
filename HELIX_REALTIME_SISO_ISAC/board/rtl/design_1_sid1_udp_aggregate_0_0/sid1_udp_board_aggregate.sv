`timescale 1ps/1fs

module sid1_udp_board_aggregate (
    input wire udp_clk, adc_clk,
    input wire legacy_udp_resetn, mac_udp_resetn, adc_resetn,

    // Issue and consume use the UDP clock. The complete issue descriptor
    // crosses to the packetizer as a single FIFO entry.
    input wire issue_valid, cancel_window,
    input wire [63:0] issue_slot,
    input wire [19:0] issue_count,
    input wire [2:0] issue_profile,
    output wire issue_ready,
    input wire [63:0] consumer_slot,
    input wire consume,
    output wire completion_available, window_active,
    output wire [7:0] side_faults,
    output wire adc_issue_valid, adc_packetizer_resetn,
    input wire adc_issue_ready, adc_issue_fault,
    output wire [63:0] adc_issue_slot,
    output wire [19:0] adc_issue_count,
    output wire [2:0] adc_issue_profile,

    input wire [63:0] side_data,
    input wire [7:0] side_keep,
    input wire [86:0] side_user,
    input wire [9:0] side_expected_beats,
    input wire side_valid, side_last,
    output wire side_ready,

    // Preserve the existing three-way aggregate as one full 64-bit AXIS.
    input wire [63:0] s_legacy_axis_tdata,
    input wire [7:0] s_legacy_axis_tkeep,
    input wire [1:0] s_legacy_axis_tuser,
    input wire s_legacy_axis_tvalid, s_legacy_axis_tlast,
    output wire s_legacy_axis_tready,

    output wire [63:0] m_axis_tdata,
    output wire [7:0] m_axis_tkeep,
    output wire [1:0] m_axis_tuser,
    output wire m_axis_tvalid, m_axis_tlast,
    input wire m_axis_tready
);
    wire resetn = legacy_udp_resetn && mac_udp_resetn;
    wire udp_side_resetn, adc_side_resetn;
    side_info_session_reset side_session (
        .udp_clk(udp_clk), .adc_clk(adc_clk), .raw_resetn(resetn),
        .udp_resetn(udp_side_resetn), .adc_resetn(adc_side_resetn)
    );
    wire [4:0] frame_faults;
    wire protocol_fault;
    wire tagged_ready;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] issue_fault_udp = 0;
    reg aborted = 0;
    always @(posedge udp_clk) begin
        if (!udp_side_resetn) begin
            issue_fault_udp <= 0;
            aborted <= 0;
        end else begin
            issue_fault_udp <= {issue_fault_udp[0], adc_issue_fault};
            if (cancel_window || frame_faults != 0 || issue_fault_udp[1])
                aborted <= 1;
        end
    end
    // A cancelled window cannot be followed by a new owner until the
    // coordinated session reset also discards any outstanding FIFO entries.
    wire cancel = cancel_window || aborted || frame_faults != 0 ||
                  issue_fault_udp[1];
    assign side_faults = {aborted, issue_fault_udp[1], protocol_fault, frame_faults};

    wire issue_room;
    wire adc_issue_open;
    side_info_source_lifetime issue_receive_lifetime (
        .clk(adc_clk), .session_resetn(adc_side_resetn), .source_resetn(adc_resetn),
        .live(adc_issue_open), .aborted()
    );
    assign adc_packetizer_resetn = adc_issue_open;
    assign issue_ready = udp_side_resetn && !cancel && !protocol_fault && !window_active && issue_room;
    wire issue_fire = issue_valid && issue_ready;
    wire fifo_issue_valid;
    assign adc_issue_valid = fifo_issue_valid && adc_issue_open;
    side_info_session_fifo #(.WIDTH(87)) issues (
        .source_resetn(udp_side_resetn), .dest_resetn(adc_side_resetn), .source_clk(udp_clk), .source_data({issue_slot, issue_count, issue_profile}),
        .source_valid(issue_fire), .source_ready(issue_room),
        .dest_clk(adc_clk), .dest_data({adc_issue_slot, adc_issue_count, adc_issue_profile}),
        .dest_valid(fifo_issue_valid), .dest_ready(adc_issue_open && adc_issue_ready)
    );

    wire [63:0] buffered_data;
    wire [7:0] buffered_keep;
    wire [86:0] buffered_user, mux_user;
    wire buffered_valid, buffered_last;
    side_info_source_admission_coordinated frames (
        .source_clk(adc_clk), .udp_clk(udp_clk), .adc_session_resetn(adc_side_resetn),
        .udp_session_resetn(udp_side_resetn), .source_resetn(adc_resetn),
        .s_data(side_data), .s_keep(side_keep), .s_user(side_user), .s_expected_beats(side_expected_beats),
        .s_valid(side_valid), .s_last(side_last), .s_ready(side_ready),
        .m_data(buffered_data), .m_keep(buffered_keep), .m_user(buffered_user),
        .m_valid(buffered_valid), .m_last(buffered_last), .m_ready(tagged_ready),
        .faults(frame_faults), .cdc_read_valid(), .cdc_read_accepted()
    );
    reg in_packet = 0, packet_is_tagged = 0, prefer_tagged = 0;
    wire select_tagged = in_packet ? packet_is_tagged :
                         buffered_valid && (!s_legacy_axis_tvalid || prefer_tagged);
    assign m_axis_tvalid = resetn && (select_tagged ? buffered_valid : s_legacy_axis_tvalid);
    assign s_legacy_axis_tready = resetn && m_axis_tready && !select_tagged;
    assign tagged_ready = resetn && m_axis_tready && select_tagged;
    assign m_axis_tdata = select_tagged ? buffered_data : s_legacy_axis_tdata;
    assign m_axis_tkeep = select_tagged ? buffered_keep : s_legacy_axis_tkeep;
    assign m_axis_tlast = select_tagged ? buffered_last : s_legacy_axis_tlast;
    assign mux_user = select_tagged ? buffered_user : {85'd0, s_legacy_axis_tuser};
    assign m_axis_tuser = mux_user[1:0];
    always @(posedge udp_clk) begin
        if (!resetn) begin
            in_packet <= 0;
            packet_is_tagged <= 0;
            prefer_tagged <= 0;
        end else if (m_axis_tvalid) begin
            if (m_axis_tready && m_axis_tlast) begin
                in_packet <= 0;
                prefer_tagged <= !select_tagged;
            end else begin
                // Lock on offer to hold the first beat through backpressure.
                in_packet <= 1;
                packet_is_tagged <= select_tagged;
            end
        end
    end

    // The legacy aggregate can also emit TUSER=2. The tagged ingress
    // checks origin_valid before allowing any beat to reach this arbiter.
    side_info_completion_buffer #(.ISSUE_EXCLUDES_ACTIVE_WINDOW(1'b1)) complete (
        .udp_clk(udp_clk), .session_resetn(udp_side_resetn), .cancel_window(cancel),
        .issue_window(issue_fire), .issue_slot(issue_slot), .expected_packets(issue_count),
        .udp_tvalid(m_axis_tvalid && mux_user[86]), .udp_tready(m_axis_tready),
        .udp_tlast(m_axis_tlast), .udp_tuser(m_axis_tuser),
        .origin_valid(mux_user[86]), .origin_slot(mux_user[85:22]), .origin_ordinal(mux_user[21:2]),
        .consumer_slot(consumer_slot), .consume(consume),
        .completion_available(completion_available), .window_active(window_active), .protocol_fault(protocol_fault)
    );
endmodule
