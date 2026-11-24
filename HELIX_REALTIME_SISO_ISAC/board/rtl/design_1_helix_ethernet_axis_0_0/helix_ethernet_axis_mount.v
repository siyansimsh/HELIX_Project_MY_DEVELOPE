`timescale 1ns/1ps
`default_nettype none
module helix_ethernet_axis_mount_retained_lifetime (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF s_mac_rx:m_mac_tx:m_udp_rx:s_udp_tx:m_hrc:s_hrt:s_legacy_ps:s_rxr:s_rf_payload:m_rf_payload, ASSOCIATED_RESET udp_resetn" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,
    input wire [63:0] s_mac_rx_tdata,
    input wire [7:0] s_mac_rx_tkeep,
    input wire s_mac_rx_tvalid,
    output wire s_mac_rx_tready,
    input wire s_mac_rx_tlast,
    input wire s_mac_rx_tuser,
    output wire [63:0] m_mac_tx_tdata,
    output wire [7:0] m_mac_tx_tkeep,
    output wire m_mac_tx_tvalid,
    input wire m_mac_tx_tready,
    output wire m_mac_tx_tlast,
    output wire m_mac_tx_tuser,
    output wire [63:0] m_udp_rx_tdata,
    output wire [7:0] m_udp_rx_tkeep,
    output wire m_udp_rx_tvalid,
    input wire m_udp_rx_tready,
    output wire m_udp_rx_tlast,
    output wire m_udp_rx_tuser,
    input wire [63:0] s_udp_tx_tdata,
    input wire [7:0] s_udp_tx_tkeep,
    input wire s_udp_tx_tvalid,
    output wire s_udp_tx_tready,
    input wire s_udp_tx_tlast,
    input wire s_udp_tx_tuser,
    output wire [63:0] m_hrc_tdata,
    output wire [7:0] m_hrc_tkeep,
    output wire m_hrc_tvalid,
    input wire m_hrc_tready,
    output wire m_hrc_tlast,
    output wire m_hrc_tuser,
    input wire [63:0] s_hrt_tdata,
    input wire [7:0] s_hrt_tkeep,
    input wire s_hrt_tvalid,
    output wire s_hrt_tready,
    input wire s_hrt_tlast,
    input wire s_hrt_tuser,
    input wire [63:0] s_legacy_ps_tdata,
    input wire [7:0] s_legacy_ps_tkeep,
    input wire s_legacy_ps_tvalid,
    output wire s_legacy_ps_tready,
    input wire s_legacy_ps_tlast,
    input wire s_legacy_ps_tuser,
    input wire [63:0] s_rxr_tdata,
    input wire [7:0] s_rxr_tkeep,
    input wire s_rxr_tvalid,
    output wire s_rxr_tready,
    input wire s_rxr_tlast,
    input wire s_rxr_tuser,
    input wire [63:0] s_rf_payload_tdata,
    input wire [7:0] s_rf_payload_tkeep,
    input wire s_rf_payload_tvalid,
    output wire s_rf_payload_tready,
    input wire s_rf_payload_tlast,
    input wire s_rf_payload_tuser,
    output wire [63:0] m_rf_payload_tdata,
    output wire m_rf_payload_tvalid,
    input wire m_rf_payload_tready,
    output wire m_rf_payload_tlast,
    input wire runtime_cancel,
    input wire profile_ready,
    input wire raw_lifetime_valid, retained_lifetime_valid,
    input wire pbm_fatal,
    input wire [31:0] external_udp_causes,
    input wire [63:0] xgmii_data,
    input wire [7:0] xgmii_ctrl,
    input wire tx_fifo_bad,
    input wire tx_overflow,
    input wire tx_underflow,
    input wire rx_bad_frame,
    input wire rx_bad_fcs,
    input wire rx_overflow,
    input wire rx_fifo_bad,
    input wire rx_fifo_good,
    input wire [63:0] ps_ticket,
    input wire ps_tapped,
    input wire rf_header,
    input wire [15:0] udp_length,
    output wire [191:0] owner_enqueued,
    output wire [191:0] owner_completed,
    output wire [2:0] owner_idle,
    output wire [63:0] ps_enqueued,
    output wire [63:0] ps_completed,
    output wire [63:0] ps_completed_ticket,
    output wire [31:0] mac_faults,
    output wire [31:0] udp_causes
);
    wire route_fault, ingress_fault, counter_exhausted;
    sealed_control_frame_router receive_router (
        .profile_ready(profile_ready),
        .clk(udp_clk), .resetn(udp_resetn), .control_cancel(runtime_cancel),
        .s_data(s_mac_rx_tdata), .s_keep(s_mac_rx_tkeep), .s_valid(s_mac_rx_tvalid),
        .s_last(s_mac_rx_tlast), .s_user(s_mac_rx_tuser), .s_ready(s_mac_rx_tready),
        .l_data(m_udp_rx_tdata), .l_keep(m_udp_rx_tkeep), .l_valid(m_udp_rx_tvalid),
        .l_last(m_udp_rx_tlast), .l_user(m_udp_rx_tuser), .l_ready(m_udp_rx_tready),
        .c_data(m_hrc_tdata), .c_keep(m_hrc_tkeep), .c_valid(m_hrc_tvalid),
        .c_last(m_hrc_tlast), .c_user(m_hrc_tuser), .c_ready(m_hrc_tready),
        .control_fault(route_fault), .ingress_fault(ingress_fault), .counter_exhausted(counter_exhausted),
        .control_enqueued(), .control_completed(), .control_dropped(), .legacy_completed(), .queued()
    );

    wire legacy_rf_fatal;
    axis_frame_admission #(.MAX_BYTES(8192), .ALLOW_PARTIAL_LAST(0), .FATAL_ON_REJECT(1)) rf_admission (
        .clk(udp_clk), .resetn(udp_resetn), .header_valid(rf_header), .udp_length(udp_length),
        .s_data(s_rf_payload_tdata), .s_keep(s_rf_payload_tkeep), .s_valid(s_rf_payload_tvalid),
        .s_last(s_rf_payload_tlast), .s_user(s_rf_payload_tuser), .s_ready(s_rf_payload_tready),
        .m_data(m_rf_payload_tdata), .m_keep(), .m_valid(m_rf_payload_tvalid), .m_last(m_rf_payload_tlast),
        .m_length(), .m_ready(m_rf_payload_tready), .admitted(), .completed(), .rejected(),
        .packet_errors(), .fatal_faults(), .fatal(legacy_rf_fatal), .queued(), .collecting()
    );

    wire [63:0] legacy_data;
    wire [7:0] legacy_keep;
    wire legacy_valid, legacy_last, legacy_user, legacy_ready, legacy_origin_ps;
    control_legacy_arbiter original_or_ps (
        .clk(udp_clk), .resetn(udp_resetn),
        .legacy_data(s_udp_tx_tdata), .legacy_keep(s_udp_tx_tkeep), .legacy_valid(s_udp_tx_tvalid),
        .legacy_last(s_udp_tx_tlast), .legacy_user(s_udp_tx_tuser), .legacy_ready(s_udp_tx_tready),
        .control_data(s_legacy_ps_tdata), .control_keep(s_legacy_ps_tkeep), .control_valid(s_legacy_ps_tvalid),
        .control_last(s_legacy_ps_tlast), .control_user(s_legacy_ps_tuser), .control_ready(s_legacy_ps_tready),
        .m_data(legacy_data), .m_keep(legacy_keep), .m_valid(legacy_valid), .m_last(legacy_last),
        .m_user(legacy_user), .m_ready(legacy_ready), .selected_control(legacy_origin_ps), .idle()
    );

    three_stream_mac_owner transmit_owner (
        .clk(udp_clk), .resetn(udp_resetn),
        .s_data({s_rxr_tdata, legacy_data, s_hrt_tdata}), .s_keep({s_rxr_tkeep, legacy_keep, s_hrt_tkeep}),
        .s_valid({s_rxr_tvalid, legacy_valid, s_hrt_tvalid}), .s_last({s_rxr_tlast, legacy_last, s_hrt_tlast}),
        .s_user({s_rxr_tuser, legacy_user, s_hrt_tuser}), .s_ready({s_rxr_tready, legacy_ready, s_hrt_tready}),
        .m_data(m_mac_tx_tdata), .m_keep(m_mac_tx_tkeep), .m_valid(m_mac_tx_tvalid), .m_last(m_mac_tx_tlast),
        .m_user(m_mac_tx_tuser), .m_ready(m_mac_tx_tready),
        .xgmii_data(xgmii_data), .xgmii_ctrl(xgmii_ctrl), .mac_bad_frame(tx_fifo_bad),
        .mac_overflow(tx_overflow), .mac_underflow(tx_underflow),
        .enqueued(owner_enqueued), .completed(owner_completed), .idle(owner_idle),
        .faults(mac_faults), .fatal_level(), .selected_owner(), .pending_frames()
    );

    wire [31:0] legacy_tracker_faults, rx_status_faults;
    legacy_frame_tracker legacy_tickets (
        .clk(udp_clk), .resetn(udp_resetn), .valid(legacy_valid), .ready(legacy_ready),
        .last(legacy_last), .user(legacy_user), .origin_ps(legacy_origin_ps),
        .ps_ticket(ps_ticket), .ps_tapped(ps_tapped),
        .lane_enqueued(owner_enqueued[64+:64]), .lane_completed(owner_completed[64+:64]),
        .ps_enqueued(ps_enqueued), .ps_completed(ps_completed), .completed_ticket(ps_completed_ticket),
        .faults(legacy_tracker_faults), .pending()
    );
    mac_rx_status_guard receive_status (
        .clk(udp_clk), .resetn(udp_resetn), .valid_lifetime(raw_lifetime_valid), .retained_lifetime_valid(retained_lifetime_valid),
        .bad_frame(rx_bad_frame), .bad_fcs(rx_bad_fcs), .overflow(rx_overflow),
        .fifo_bad(rx_fifo_bad), .fifo_good(rx_fifo_good),
        .bad_frame_count(), .bad_fcs_count(), .overflow_count(), .fifo_bad_count(), .good_count(),
        .faults(rx_status_faults), .source_fault()
    );
    // Match the existing PFS category bits and supply its actual TERM counters.
    assign udp_causes = external_udp_causes |
        (legacy_rf_fatal ? 32'h00000008 : 32'd0) |
        (mac_faults != 0 ? 32'h00000020 : 32'd0) |
        (rx_status_faults != 0 ? 32'h00000040 : 32'd0) |
        (route_fault || ingress_fault || counter_exhausted ? 32'h00000080 : 32'd0) |
        (pbm_fatal ? 32'h00001000 : 32'd0) |
        (legacy_tracker_faults != 0 ? 32'h00004000 : 32'd0);
endmodule
`default_nettype wire
