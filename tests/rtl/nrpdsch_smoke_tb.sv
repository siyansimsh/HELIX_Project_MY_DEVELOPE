`timescale 1ns/1ps

module nrpdsch_smoke_tb;
    logic clk = 0;
    logic rst_n = 0;
    always #2 clk = ~clk;
    logic [71:0] in_data = '0;
    logic in_valid = 0;
    wire in_ready;
    logic [8:0] in_keep = 9'h1ff;
    logic [8:0] in_strb = 9'h1ff;
    logic [0:0] in_last = '0;
    wire [71:0] out_data;
    wire out_valid;
    logic out_ready = 1;
    wire [8:0] out_keep;
    wire [8:0] out_strb;
    wire [0:0] out_last;
    logic awvalid = 0;
    wire awready;
    logic [5:0] awaddr = '0;
    logic wvalid = 0;
    wire wready;
    logic [31:0] wdata = '0;
    logic [3:0] wstrb = 4'hf;
    logic arvalid = 0;
    wire arready;
    logic [5:0] araddr = '0;
    wire rvalid;
    logic rready = 1;
    wire [31:0] rdata;
    wire [1:0] rresp;
    wire bvalid;
    logic bready = 1;
    wire [1:0] bresp;
    nrPDSCH dut (
      .ap_clk(clk), .ap_rst_n(rst_n), .bitsIn_TDATA(in_data),
      .bitsIn_TVALID(in_valid), .bitsIn_TREADY(in_ready),
      .bitsIn_TKEEP(in_keep), .bitsIn_TSTRB(in_strb), .bitsIn_TLAST(in_last),
      .symbolsOut_TDATA(out_data), .symbolsOut_TVALID(out_valid),
      .symbolsOut_TREADY(out_ready), .symbolsOut_TKEEP(out_keep),
      .symbolsOut_TSTRB(out_strb), .symbolsOut_TLAST(out_last),
      .s_axi_BUS_A_AWVALID(awvalid), .s_axi_BUS_A_AWREADY(awready),
      .s_axi_BUS_A_AWADDR(awaddr), .s_axi_BUS_A_WVALID(wvalid),
      .s_axi_BUS_A_WREADY(wready), .s_axi_BUS_A_WDATA(wdata),
      .s_axi_BUS_A_WSTRB(wstrb), .s_axi_BUS_A_ARVALID(arvalid),
      .s_axi_BUS_A_ARREADY(arready), .s_axi_BUS_A_ARADDR(araddr),
      .s_axi_BUS_A_RVALID(rvalid), .s_axi_BUS_A_RREADY(rready),
      .s_axi_BUS_A_RDATA(rdata), .s_axi_BUS_A_RRESP(rresp),
      .s_axi_BUS_A_BVALID(bvalid), .s_axi_BUS_A_BREADY(bready), .s_axi_BUS_A_BRESP(bresp));
    initial begin
      #40 rst_n = 1;
      #200 $display("NRPDSCH_SMOKE_PASS");
      $finish;
    end
endmodule
