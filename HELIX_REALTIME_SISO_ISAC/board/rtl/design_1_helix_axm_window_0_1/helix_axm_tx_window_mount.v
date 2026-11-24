`timescale 1ns/1ps
`default_nettype none
module helix_axm_tx_window_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_RESET udp_resetn, ASSOCIATED_BUSIF s_axm:m_fcg:m_rxs:m_isq:m_tgp:m_tcc" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,
    input wire cfg_resetn,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_axm, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_axm_awaddr,
    input wire [2:0] s_axm_awprot,
    input wire s_axm_awvalid,
    output wire s_axm_awready,
    input wire [31:0] s_axm_wdata,
    input wire [3:0] s_axm_wstrb,
    input wire s_axm_wvalid,
    output wire s_axm_wready,
    output wire [1:0] s_axm_bresp,
    output wire s_axm_bvalid,
    input wire s_axm_bready,
    input wire [11:0] s_axm_araddr,
    input wire [2:0] s_axm_arprot,
    input wire s_axm_arvalid,
    output wire s_axm_arready,
    output wire [31:0] s_axm_rdata,
    output wire [1:0] s_axm_rresp,
    output wire s_axm_rvalid,
    input wire s_axm_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_fcg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_fcg_awaddr,
    output wire [2:0] m_fcg_awprot,
    output wire m_fcg_awvalid,
    input wire m_fcg_awready,
    output wire [31:0] m_fcg_wdata,
    output wire [3:0] m_fcg_wstrb,
    output wire m_fcg_wvalid,
    input wire m_fcg_wready,
    input wire [1:0] m_fcg_bresp,
    input wire m_fcg_bvalid,
    output wire m_fcg_bready,
    output wire [11:0] m_fcg_araddr,
    output wire [2:0] m_fcg_arprot,
    output wire m_fcg_arvalid,
    input wire m_fcg_arready,
    input wire [31:0] m_fcg_rdata,
    input wire [1:0] m_fcg_rresp,
    input wire m_fcg_rvalid,
    output wire m_fcg_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_rxs, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_rxs_awaddr,
    output wire [2:0] m_rxs_awprot,
    output wire m_rxs_awvalid,
    input wire m_rxs_awready,
    output wire [31:0] m_rxs_wdata,
    output wire [3:0] m_rxs_wstrb,
    output wire m_rxs_wvalid,
    input wire m_rxs_wready,
    input wire [1:0] m_rxs_bresp,
    input wire m_rxs_bvalid,
    output wire m_rxs_bready,
    output wire [11:0] m_rxs_araddr,
    output wire [2:0] m_rxs_arprot,
    output wire m_rxs_arvalid,
    input wire m_rxs_arready,
    input wire [31:0] m_rxs_rdata,
    input wire [1:0] m_rxs_rresp,
    input wire m_rxs_rvalid,
    output wire m_rxs_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_isq, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_isq_awaddr,
    output wire [2:0] m_isq_awprot,
    output wire m_isq_awvalid,
    input wire m_isq_awready,
    output wire [31:0] m_isq_wdata,
    output wire [3:0] m_isq_wstrb,
    output wire m_isq_wvalid,
    input wire m_isq_wready,
    input wire [1:0] m_isq_bresp,
    input wire m_isq_bvalid,
    output wire m_isq_bready,
    output wire [11:0] m_isq_araddr,
    output wire [2:0] m_isq_arprot,
    output wire m_isq_arvalid,
    input wire m_isq_arready,
    input wire [31:0] m_isq_rdata,
    input wire [1:0] m_isq_rresp,
    input wire m_isq_rvalid,
    output wire m_isq_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_tgp, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_tgp_awaddr,
    output wire [2:0] m_tgp_awprot,
    output wire m_tgp_awvalid,
    input wire m_tgp_awready,
    output wire [31:0] m_tgp_wdata,
    output wire [3:0] m_tgp_wstrb,
    output wire m_tgp_wvalid,
    input wire m_tgp_wready,
    input wire [1:0] m_tgp_bresp,
    input wire m_tgp_bvalid,
    output wire m_tgp_bready,
    output wire [11:0] m_tgp_araddr,
    output wire [2:0] m_tgp_arprot,
    output wire m_tgp_arvalid,
    input wire m_tgp_arready,
    input wire [31:0] m_tgp_rdata,
    input wire [1:0] m_tgp_rresp,
    input wire m_tgp_rvalid,
    output wire m_tgp_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_tcc, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_tcc_awaddr,
    output wire [2:0] m_tcc_awprot,
    output wire m_tcc_awvalid,
    input wire m_tcc_awready,
    output wire [31:0] m_tcc_wdata,
    output wire [3:0] m_tcc_wstrb,
    output wire m_tcc_wvalid,
    input wire m_tcc_wready,
    input wire [1:0] m_tcc_bresp,
    input wire m_tcc_bvalid,
    output wire m_tcc_bready,
    output wire [11:0] m_tcc_araddr,
    output wire [2:0] m_tcc_arprot,
    output wire m_tcc_arvalid,
    input wire m_tcc_arready,
    input wire [31:0] m_tcc_rdata,
    input wire [1:0] m_tcc_rresp,
    input wire m_tcc_rvalid,
    output wire m_tcc_rready
);
 wire [31:0] m_window,m_wdata,m_rdata;wire [11:0] m_awaddr,m_araddr;wire [3:0] m_wstrb;
 wire m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [1:0] m_bresp,m_rresp;
    axi_transaction_mailbox_tx #(.WINDOW_COUNT(5)) mailbox (
        .clk(udp_clk),
        .cfg_resetn(cfg_resetn),
        .s_resetn(udp_resetn),
        .s_awaddr(s_axm_awaddr),
        .s_awvalid(s_axm_awvalid),
        .s_awready(s_axm_awready),
        .s_wdata(s_axm_wdata),
        .s_wstrb(s_axm_wstrb),
        .s_wvalid(s_axm_wvalid),
        .s_wready(s_axm_wready),
        .s_bresp(s_axm_bresp),
        .s_bvalid(s_axm_bvalid),
        .s_bready(s_axm_bready),
        .s_araddr(s_axm_araddr),
        .s_arvalid(s_axm_arvalid),
        .s_arready(s_axm_arready),
        .s_rdata(s_axm_rdata),
        .s_rresp(s_axm_rresp),
        .s_rvalid(s_axm_rvalid),
        .s_rready(s_axm_rready),
        .m_window(m_window),
        .m_wdata(m_wdata),
        .m_rdata(m_rdata),
        .m_awaddr(m_awaddr),
        .m_araddr(m_araddr),
        .m_wstrb(m_wstrb),
        .m_awvalid(m_awvalid),
        .m_awready(m_awready),
        .m_wvalid(m_wvalid),
        .m_wready(m_wready),
        .m_bvalid(m_bvalid),
        .m_bready(m_bready),
        .m_arvalid(m_arvalid),
        .m_arready(m_arready),
        .m_rvalid(m_rvalid),
        .m_rready(m_rready),
        .m_bresp(m_bresp),
        .m_rresp(m_rresp)
    );
 wire [4:0] selected={m_window==5,m_window==4,m_window==3,m_window==2,m_window==1};
 wire [4:0] t_awready,t_wready,t_bvalid,t_arready,t_rvalid;
 wire [9:0] t_bresp,t_rresp;wire [159:0] t_rdata;
 assign m_awready=|(selected&t_awready);assign m_wready=|(selected&t_wready);
 assign m_bvalid=|(selected&t_bvalid);assign m_arready=|(selected&t_arready);assign m_rvalid=|(selected&t_rvalid);
 assign m_bresp=({2{selected[0]}} & t_bresp[0+:2]) | ({2{selected[1]}} & t_bresp[2+:2]) | ({2{selected[2]}} & t_bresp[4+:2]) | ({2{selected[3]}} & t_bresp[6+:2]) | ({2{selected[4]}} & t_bresp[8+:2]);
 assign m_rresp=({2{selected[0]}} & t_rresp[0+:2]) | ({2{selected[1]}} & t_rresp[2+:2]) | ({2{selected[2]}} & t_rresp[4+:2]) | ({2{selected[3]}} & t_rresp[6+:2]) | ({2{selected[4]}} & t_rresp[8+:2]);
 assign m_rdata=({32{selected[0]}} & t_rdata[0+:32]) | ({32{selected[1]}} & t_rdata[32+:32]) | ({32{selected[2]}} & t_rdata[64+:32]) | ({32{selected[3]}} & t_rdata[96+:32]) | ({32{selected[4]}} & t_rdata[128+:32]);
    assign {m_tcc_awaddr,m_tgp_awaddr,m_isq_awaddr,m_rxs_awaddr,m_fcg_awaddr} = {5{m_awaddr}};
    assign {m_tcc_awvalid,m_tgp_awvalid,m_isq_awvalid,m_rxs_awvalid,m_fcg_awvalid} = selected & {5{m_awvalid}};
    assign t_awready = {m_tcc_awready,m_tgp_awready,m_isq_awready,m_rxs_awready,m_fcg_awready};
    assign {m_tcc_wdata,m_tgp_wdata,m_isq_wdata,m_rxs_wdata,m_fcg_wdata} = {5{m_wdata}};
    assign {m_tcc_wstrb,m_tgp_wstrb,m_isq_wstrb,m_rxs_wstrb,m_fcg_wstrb} = {5{m_wstrb}};
    assign {m_tcc_wvalid,m_tgp_wvalid,m_isq_wvalid,m_rxs_wvalid,m_fcg_wvalid} = selected & {5{m_wvalid}};
    assign t_wready = {m_tcc_wready,m_tgp_wready,m_isq_wready,m_rxs_wready,m_fcg_wready};
    assign t_bresp = {m_tcc_bresp,m_tgp_bresp,m_isq_bresp,m_rxs_bresp,m_fcg_bresp};
    assign t_bvalid = {m_tcc_bvalid,m_tgp_bvalid,m_isq_bvalid,m_rxs_bvalid,m_fcg_bvalid};
    assign {m_tcc_bready,m_tgp_bready,m_isq_bready,m_rxs_bready,m_fcg_bready} = selected & {5{m_bready}};
    assign {m_tcc_araddr,m_tgp_araddr,m_isq_araddr,m_rxs_araddr,m_fcg_araddr} = {5{m_araddr}};
    assign {m_tcc_arvalid,m_tgp_arvalid,m_isq_arvalid,m_rxs_arvalid,m_fcg_arvalid} = selected & {5{m_arvalid}};
    assign t_arready = {m_tcc_arready,m_tgp_arready,m_isq_arready,m_rxs_arready,m_fcg_arready};
    assign t_rdata = {m_tcc_rdata,m_tgp_rdata,m_isq_rdata,m_rxs_rdata,m_fcg_rdata};
    assign t_rresp = {m_tcc_rresp,m_tgp_rresp,m_isq_rresp,m_rxs_rresp,m_fcg_rresp};
    assign t_rvalid = {m_tcc_rvalid,m_tgp_rvalid,m_isq_rvalid,m_rxs_rvalid,m_fcg_rvalid};
    assign {m_tcc_rready,m_tgp_rready,m_isq_rready,m_rxs_rready,m_fcg_rready} = selected & {5{m_rready}};
    assign m_fcg_awprot = 0;
    assign m_fcg_arprot = 0;
    assign m_rxs_awprot = 0;
    assign m_rxs_arprot = 0;
    assign m_isq_awprot = 0;
    assign m_isq_arprot = 0;
    assign m_tgp_awprot = 0;
    assign m_tgp_arprot = 0;
    assign m_tcc_awprot = 0;
    assign m_tcc_arprot = 0;

endmodule
`default_nettype wire
