`timescale 1ns/1ps
`default_nettype none

module ps_bulk_dma_bd_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF s_axi:s_ps:s_hre:m_s2mm:s_mm2s:m_reply:m_disabled, ASSOCIATED_RESET udp_resetn" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,

    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axi, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_axi_awaddr,
    input wire [2:0] s_axi_awprot,
    input wire s_axi_awvalid,
    output wire s_axi_awready,
    input wire [31:0] s_axi_wdata,
    input wire [3:0] s_axi_wstrb,
    input wire s_axi_wvalid,
    output wire s_axi_wready,
    output wire [1:0] s_axi_bresp,
    output wire s_axi_bvalid,
    input wire s_axi_bready,
    input wire [11:0] s_axi_araddr,
    input wire [2:0] s_axi_arprot,
    input wire s_axi_arvalid,
    output wire s_axi_arready,
    output wire [31:0] s_axi_rdata,
    output wire [1:0] s_axi_rresp,
    output wire s_axi_rvalid,
    input wire s_axi_rready,

    input wire ps_header_valid,
    input wire [15:0] ps_udp_length,
    input wire [63:0] s_ps_tdata,
    input wire [7:0] s_ps_tkeep,
    input wire s_ps_tvalid, s_ps_tlast, s_ps_tuser,
    output wire s_ps_tready,
    input wire [63:0] s_hre_tdata,
    input wire [7:0] s_hre_tkeep,
    input wire s_hre_tvalid, s_hre_tlast,
    output wire s_hre_tready,

    output wire [63:0] m_s2mm_tdata,
    output wire [7:0] m_s2mm_tkeep,
    output wire m_s2mm_tvalid, m_s2mm_tlast, m_s2mm_tuser,
    input wire m_s2mm_tready,
    input wire [63:0] s_mm2s_tdata,
    input wire [7:0] s_mm2s_tkeep,
    input wire s_mm2s_tvalid, s_mm2s_tlast, s_mm2s_tuser,
    output wire s_mm2s_tready,
    output wire [63:0] m_reply_tdata,
    output wire [7:0] m_reply_tkeep,
    output wire m_reply_tvalid, m_reply_tlast,
    input wire m_reply_tready,

    output wire [63:0] m_disabled_tdata,
    output wire [7:0] m_disabled_tkeep,
    output wire m_disabled_tvalid, m_disabled_tlast, m_disabled_tuser,
    input wire m_disabled_tready,
    output wire pbm_fatal
);
    assign m_s2mm_tuser = 1'b0;

    assign m_reply_tdata = s_mm2s_tdata;
    assign m_reply_tkeep = s_mm2s_tkeep;
    assign m_reply_tlast = s_mm2s_tlast;
    assign m_reply_tvalid = udp_resetn && s_mm2s_tvalid;
    assign s_mm2s_tready = udp_resetn && m_reply_tready;

    // The former DMA input of the original UDP-payload interconnect stays idle.
    assign m_disabled_tdata = 64'b0;
    assign m_disabled_tkeep = 8'b0;
    assign m_disabled_tvalid = 1'b0;
    assign m_disabled_tlast = 1'b0;
    assign m_disabled_tuser = 1'b0;

    ps_bulk_rx_path rx_path (
        .clk(udp_clk), .resetn(udp_resetn), .header_valid(ps_header_valid), .udp_length(ps_udp_length),
        .s_data(s_ps_tdata), .s_keep(s_ps_tkeep), .s_valid(s_ps_tvalid),
        .s_last(s_ps_tlast), .s_user(s_ps_tuser), .s_ready(s_ps_tready),
        .e_data(s_hre_tdata), .e_keep(s_hre_tkeep), .e_valid(s_hre_tvalid),
        .e_last(s_hre_tlast), .e_ready(s_hre_tready),
        .m_data(m_s2mm_tdata), .m_keep(m_s2mm_tkeep), .m_valid(m_s2mm_tvalid),
        .m_last(m_s2mm_tlast), .m_ready(m_s2mm_tready), .fatal(pbm_fatal),
        .bulk_active(), .bound(), .lifetime(), .upload(), .total(), .remaining_in(), .remaining_out(),
        .local_faults(), .path_faults(), .enter_ready(), .leave_ready(), .deferred_header(),
        .ps_admitted(), .ps_completed(), .ps_rejected(), .fifo_accepted(), .fifo_delivered(),
        .s_awaddr(s_axi_awaddr), .s_awvalid(s_axi_awvalid), .s_awready(s_axi_awready),
        .s_wdata(s_axi_wdata), .s_wstrb(s_axi_wstrb), .s_wvalid(s_axi_wvalid), .s_wready(s_axi_wready),
        .s_bresp(s_axi_bresp), .s_bvalid(s_axi_bvalid), .s_bready(s_axi_bready),
        .s_araddr(s_axi_araddr), .s_arvalid(s_axi_arvalid), .s_arready(s_axi_arready),
        .s_rdata(s_axi_rdata), .s_rresp(s_axi_rresp), .s_rvalid(s_axi_rvalid), .s_rready(s_axi_rready)
    );
endmodule

`default_nettype wire
