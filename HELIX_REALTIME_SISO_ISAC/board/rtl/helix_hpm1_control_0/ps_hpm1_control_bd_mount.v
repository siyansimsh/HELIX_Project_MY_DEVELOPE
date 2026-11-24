`timescale 1ns/1ps
`default_nettype none

// HPM1 address decoding and AXI4-to-Lite conversion are in the BD interconnect.
// CTRL_AXI receives the lower 14 bits of the assigned 16 KiB segment.
module ps_hpm1_control_bd_mount(
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_BUSIF CTRL_AXI, ASSOCIATED_RESET ps_axi_aresetn" *)
    input wire ps_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PS_AXI_RESET RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_AXI_RESET, POLARITY ACTIVE_LOW" *)
    input wire ps_axi_aresetn,
    input wire ps_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF AXM_AXI:HWE_AXI:LWE_AXI, ASSOCIATED_RESET target_resetn" *)
    input wire ctrl_clk,
    input wire ctrl_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 TARGET_RESET RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME TARGET_RESET, POLARITY ACTIVE_LOW" *)
    output wire target_resetn,
    input wire event_irq_ctrl,
    output wire irq_ps,
    input wire [31:0] external_ps_causes,
    output wire [31:0] combined_ps_causes,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWADDR" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 14, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [13:0] ctrl_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWPROT" *)
    input wire [2:0] ctrl_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWVALID" *)
    input wire ctrl_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI AWREADY" *)
    output wire ctrl_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WDATA" *)
    input wire [31:0] ctrl_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WSTRB" *)
    input wire [3:0] ctrl_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WVALID" *)
    input wire ctrl_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI WREADY" *)
    output wire ctrl_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BRESP" *)
    output wire [1:0] ctrl_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BVALID" *)
    output wire ctrl_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI BREADY" *)
    input wire ctrl_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARADDR" *)
    input wire [13:0] ctrl_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARPROT" *)
    input wire [2:0] ctrl_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARVALID" *)
    input wire ctrl_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI ARREADY" *)
    output wire ctrl_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RDATA" *)
    output wire [31:0] ctrl_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RRESP" *)
    output wire [1:0] ctrl_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RVALID" *)
    output wire ctrl_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 CTRL_AXI RREADY" *)
    input wire ctrl_rready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWADDR" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME AXM_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] axm_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWPROT" *)
    output wire [2:0] axm_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWVALID" *)
    output wire axm_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI AWREADY" *)
    input wire axm_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WDATA" *)
    output wire [31:0] axm_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WSTRB" *)
    output wire [3:0] axm_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WVALID" *)
    output wire axm_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI WREADY" *)
    input wire axm_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BRESP" *)
    input wire [1:0] axm_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BVALID" *)
    input wire axm_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI BREADY" *)
    output wire axm_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARADDR" *)
    output wire [11:0] axm_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARPROT" *)
    output wire [2:0] axm_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARVALID" *)
    output wire axm_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI ARREADY" *)
    input wire axm_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RDATA" *)
    input wire [31:0] axm_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RRESP" *)
    input wire [1:0] axm_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RVALID" *)
    input wire axm_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 AXM_AXI RREADY" *)
    output wire axm_rready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWADDR" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME HWE_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] hwe_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWPROT" *)
    output wire [2:0] hwe_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWVALID" *)
    output wire hwe_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI AWREADY" *)
    input wire hwe_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WDATA" *)
    output wire [31:0] hwe_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WSTRB" *)
    output wire [3:0] hwe_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WVALID" *)
    output wire hwe_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI WREADY" *)
    input wire hwe_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BRESP" *)
    input wire [1:0] hwe_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BVALID" *)
    input wire hwe_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI BREADY" *)
    output wire hwe_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARADDR" *)
    output wire [11:0] hwe_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARPROT" *)
    output wire [2:0] hwe_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARVALID" *)
    output wire hwe_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI ARREADY" *)
    input wire hwe_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RDATA" *)
    input wire [31:0] hwe_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RRESP" *)
    input wire [1:0] hwe_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RVALID" *)
    input wire hwe_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 HWE_AXI RREADY" *)
    output wire hwe_rready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWADDR" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME LWE_AXI, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] lwe_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWPROT" *)
    output wire [2:0] lwe_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWVALID" *)
    output wire lwe_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI AWREADY" *)
    input wire lwe_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WDATA" *)
    output wire [31:0] lwe_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WSTRB" *)
    output wire [3:0] lwe_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WVALID" *)
    output wire lwe_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI WREADY" *)
    input wire lwe_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BRESP" *)
    input wire [1:0] lwe_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BVALID" *)
    input wire lwe_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI BREADY" *)
    output wire lwe_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARADDR" *)
    output wire [11:0] lwe_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARPROT" *)
    output wire [2:0] lwe_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARVALID" *)
    output wire lwe_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI ARREADY" *)
    input wire lwe_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RDATA" *)
    input wire [31:0] lwe_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RRESP" *)
    input wire [1:0] lwe_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RVALID" *)
    input wire lwe_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 LWE_AXI RREADY" *)
    output wire lwe_rready
);
    wire [31:0] bridge_faults;
    assign combined_ps_causes = external_ps_causes | (bridge_faults != 0 ? 32'h00000800 : 32'd0);
    // These internal CSRs do not consume AXI protection attributes.
    assign axm_awprot = 3'd0;
    assign axm_arprot = 3'd0;
    assign hwe_awprot = 3'd0;
    assign hwe_arprot = 3'd0;
    assign lwe_awprot = 3'd0;
    assign lwe_arprot = 3'd0;
    ps_control_fabric_three_pages bridge (
        .ps_clk(ps_clk),
        .ctrl_clk(ctrl_clk),
        .ps_resetn(ps_resetn && ps_axi_aresetn),
        .ctrl_resetn(ctrl_resetn),
        .target_resetn(target_resetn),
        .event_irq_ctrl(event_irq_ctrl),
        .irq_ps(irq_ps),
        .bridge_faults(bridge_faults),
        .s_awaddr({2'b00, ctrl_awaddr}),
        .m_awaddr({lwe_awaddr, hwe_awaddr, axm_awaddr}),
        .s_awvalid(ctrl_awvalid),
        .m_awvalid({lwe_awvalid, hwe_awvalid, axm_awvalid}),
        .s_awready(ctrl_awready),
        .m_awready({lwe_awready, hwe_awready, axm_awready}),
        .s_wdata(ctrl_wdata),
        .m_wdata({lwe_wdata, hwe_wdata, axm_wdata}),
        .s_wstrb(ctrl_wstrb),
        .m_wstrb({lwe_wstrb, hwe_wstrb, axm_wstrb}),
        .s_wvalid(ctrl_wvalid),
        .m_wvalid({lwe_wvalid, hwe_wvalid, axm_wvalid}),
        .s_wready(ctrl_wready),
        .m_wready({lwe_wready, hwe_wready, axm_wready}),
        .s_bresp(ctrl_bresp),
        .m_bresp({lwe_bresp, hwe_bresp, axm_bresp}),
        .s_bvalid(ctrl_bvalid),
        .m_bvalid({lwe_bvalid, hwe_bvalid, axm_bvalid}),
        .s_bready(ctrl_bready),
        .m_bready({lwe_bready, hwe_bready, axm_bready}),
        .s_araddr({2'b00, ctrl_araddr}),
        .m_araddr({lwe_araddr, hwe_araddr, axm_araddr}),
        .s_arvalid(ctrl_arvalid),
        .m_arvalid({lwe_arvalid, hwe_arvalid, axm_arvalid}),
        .s_arready(ctrl_arready),
        .m_arready({lwe_arready, hwe_arready, axm_arready}),
        .s_rdata(ctrl_rdata),
        .m_rdata({lwe_rdata, hwe_rdata, axm_rdata}),
        .s_rresp(ctrl_rresp),
        .m_rresp({lwe_rresp, hwe_rresp, axm_rresp}),
        .s_rvalid(ctrl_rvalid),
        .m_rvalid({lwe_rvalid, hwe_rvalid, axm_rvalid}),
        .s_rready(ctrl_rready),
        .m_rready({lwe_rready, hwe_rready, axm_rready})
    );
endmodule

`default_nettype wire
