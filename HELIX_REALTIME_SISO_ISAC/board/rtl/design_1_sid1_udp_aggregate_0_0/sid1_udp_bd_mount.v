`timescale 1ps/1fs
module sid1_udp_bd_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 udp_clk CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_clk, ASSOCIATED_BUSIF S_LEGACY_AXIS:M_AXIS, ASSOCIATED_RESET legacy_udp_resetn" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 adc_clk CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME adc_clk, ASSOCIATED_RESET adc_resetn" *)
    input wire adc_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 legacy_udp_resetn RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME legacy_udp_resetn, POLARITY ACTIVE_LOW" *)
    input wire legacy_udp_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 mac_udp_resetn RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME mac_udp_resetn, POLARITY ACTIVE_LOW" *)
    input wire mac_udp_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 adc_resetn RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME adc_resetn, POLARITY ACTIVE_LOW" *)
    input wire adc_resetn,
    input wire issue_valid,
    input wire cancel_window,
    input wire [63:0] issue_slot,
    input wire [19:0] issue_count,
    input wire [2:0] issue_profile,
    output wire issue_ready,
    input wire [63:0] consumer_slot,
    input wire consume,
    output wire completion_available,
    output wire window_active,
    output wire [7:0] side_faults,
    output wire adc_issue_valid,
    output wire adc_packetizer_resetn,
    input wire adc_issue_ready,
    input wire adc_issue_fault,
    output wire [63:0] adc_issue_slot,
    output wire [19:0] adc_issue_count,
    output wire [2:0] adc_issue_profile,
    input wire [63:0] side_data,
    input wire [7:0] side_keep,
    input wire [86:0] side_user,
    input wire [9:0] side_expected_beats,
    input wire side_valid,
    input wire side_last,
    output wire side_ready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TDATA" *)
    input wire [63:0] s_legacy_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TKEEP" *)
    input wire [7:0] s_legacy_axis_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TUSER" *)
    input wire [1:0] s_legacy_axis_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TVALID" *)
    input wire s_legacy_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TLAST" *)
    input wire s_legacy_axis_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_LEGACY_AXIS TREADY" *)
    output wire s_legacy_axis_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TDATA" *)
    output wire [63:0] m_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TKEEP" *)
    output wire [7:0] m_axis_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TUSER" *)
    output wire [1:0] m_axis_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TVALID" *)
    output wire m_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TLAST" *)
    output wire m_axis_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_AXIS TREADY" *)
    input wire m_axis_tready
);
    sid1_udp_board_aggregate aggregate (
        .udp_clk(udp_clk),
        .adc_clk(adc_clk),
        .legacy_udp_resetn(legacy_udp_resetn),
        .mac_udp_resetn(mac_udp_resetn),
        .adc_resetn(adc_resetn),
        .issue_valid(issue_valid),
        .cancel_window(cancel_window),
        .issue_slot(issue_slot),
        .issue_count(issue_count),
        .issue_profile(issue_profile),
        .issue_ready(issue_ready),
        .consumer_slot(consumer_slot),
        .consume(consume),
        .completion_available(completion_available),
        .window_active(window_active),
        .side_faults(side_faults),
        .adc_issue_valid(adc_issue_valid),
        .adc_packetizer_resetn(adc_packetizer_resetn),
        .adc_issue_ready(adc_issue_ready),
        .adc_issue_fault(adc_issue_fault),
        .adc_issue_slot(adc_issue_slot),
        .adc_issue_count(adc_issue_count),
        .adc_issue_profile(adc_issue_profile),
        .side_data(side_data),
        .side_keep(side_keep),
        .side_user(side_user),
        .side_expected_beats(side_expected_beats),
        .side_valid(side_valid),
        .side_last(side_last),
        .side_ready(side_ready),
        .s_legacy_axis_tdata(s_legacy_axis_tdata),
        .s_legacy_axis_tkeep(s_legacy_axis_tkeep),
        .s_legacy_axis_tuser(s_legacy_axis_tuser),
        .s_legacy_axis_tvalid(s_legacy_axis_tvalid),
        .s_legacy_axis_tlast(s_legacy_axis_tlast),
        .s_legacy_axis_tready(s_legacy_axis_tready),
        .m_axis_tdata(m_axis_tdata),
        .m_axis_tkeep(m_axis_tkeep),
        .m_axis_tuser(m_axis_tuser),
        .m_axis_tvalid(m_axis_tvalid),
        .m_axis_tlast(m_axis_tlast),
        .m_axis_tready(m_axis_tready)
    );
endmodule
