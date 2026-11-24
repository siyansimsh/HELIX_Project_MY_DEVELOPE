`timescale 1ps/1fs
`default_nettype none
module legacy_s02_bd_mount_shared (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 udp_clk CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_clk, ASSOCIATED_BUSIF S_AXIS:M_AXIS:S_OBSERVE:M_OBSERVE, ASSOCIATED_RESET udp_resetn" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 udp_resetn RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME udp_resetn, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,
    input wire fabric_ready_udp,
    input wire feedback_resetn,
    input wire fragment_resetn,
    input wire take,
    output wire completion_available,
    (* MARK_DEBUG = "TRUE", KEEP = "TRUE" *) output wire legacy_s02_fault,

    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TDATA" *)
    input wire [63:0] s_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TKEEP" *)
    input wire [7:0] s_axis_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TUSER" *)
    input wire [1:0] s_axis_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TVALID" *)
    input wire s_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TLAST" *)
    input wire s_axis_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_AXIS TREADY" *)
    output wire s_axis_tready,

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
    input wire m_axis_tready,

    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TDATA" *)
    input wire [63:0] s_observe_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TKEEP" *)
    input wire [7:0] s_observe_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TUSER" *)
    input wire [1:0] s_observe_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TVALID" *)
    input wire s_observe_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TLAST" *)
    input wire s_observe_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 S_OBSERVE TREADY" *)
    output wire s_observe_tready,

    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TDATA" *)
    output wire [63:0] m_observe_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TKEEP" *)
    output wire [7:0] m_observe_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TUSER" *)
    output wire [1:0] m_observe_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TVALID" *)
    output wire m_observe_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TLAST" *)
    output wire m_observe_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 M_OBSERVE TREADY" *)
    input wire m_observe_tready
);
    assign m_observe_tdata  = s_observe_tdata;
    assign m_observe_tkeep  = s_observe_tkeep;
    assign m_observe_tuser  = s_observe_tuser;
    assign m_observe_tvalid = s_observe_tvalid;
    assign m_observe_tlast  = s_observe_tlast;
    assign s_observe_tready = m_observe_tready;

    legacy_s02_path_shared packet_lifetime (
        .clk(udp_clk), .resetn(udp_resetn), .fabric_ready_udp(fabric_ready_udp),
        .feedback_resetn(feedback_resetn),
        .fragment_cancel(!fragment_resetn),
        .s_axis_tdata(s_axis_tdata), .s_axis_tkeep(s_axis_tkeep), .s_axis_tuser(s_axis_tuser),
        .s_axis_tvalid(s_axis_tvalid), .s_axis_tlast(s_axis_tlast), .s_axis_tready(s_axis_tready),
        .m_axis_tdata(m_axis_tdata), .m_axis_tkeep(m_axis_tkeep), .m_axis_tuser(m_axis_tuser),
        .m_axis_tvalid(m_axis_tvalid), .m_axis_tlast(m_axis_tlast), .m_axis_tready(m_axis_tready),
        .m00_valid(s_observe_tvalid), .m00_ready(s_observe_tready),
        .m00_last(s_observe_tlast), .m00_user(s_observe_tuser),
        .take(take), .completion_available(completion_available), .fault(legacy_s02_fault),
        .abort_frame(), .frame_committed(), .frame_overflow()
    );
endmodule
`default_nettype wire
