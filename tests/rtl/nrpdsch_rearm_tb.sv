`timescale 1ns/1ps

module nrpdsch_rearm_tb;
    logic clk = 1'b0;
    logic rst_n = 1'b0;
    always #2 clk = ~clk;

    logic [71:0] in_data = '0;
    logic in_valid = 1'b0;
    wire in_ready;
    logic [8:0] in_keep = 9'h1ff;
    logic [8:0] in_strb = 9'h1ff;
    logic [0:0] in_last = '0;

    wire [71:0] out_data;
    wire out_valid;
    logic out_ready = 1'b1;
    wire [8:0] out_keep;
    wire [8:0] out_strb;
    wire [0:0] out_last;

    logic awvalid = 1'b0;
    wire awready;
    logic [5:0] awaddr = '0;
    logic wvalid = 1'b0;
    wire wready;
    logic [31:0] wdata = '0;
    logic [3:0] wstrb = 4'hf;
    logic arvalid = 1'b0;
    wire arready;
    logic [5:0] araddr = '0;
    wire rvalid;
    logic rready = 1'b1;
    wire [31:0] rdata;
    wire [1:0] rresp;
    wire bvalid;
    logic bready = 1'b1;
    wire [1:0] bresp;

    integer beats = 329;
    integer left_bits = 62;
    integer frames = 3;
    integer accepted_inputs = 0;
    integer accepted_outputs = 0;
    integer output_triggers = 0;
    integer output_lasts = 0;
    integer cycles = 0;

    nrPDSCH dut (
        .ap_clk(clk), .ap_rst_n(rst_n),
        .bitsIn_TDATA(in_data), .bitsIn_TVALID(in_valid),
        .bitsIn_TREADY(in_ready), .bitsIn_TKEEP(in_keep),
        .bitsIn_TSTRB(in_strb), .bitsIn_TLAST(in_last),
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
        .s_axi_BUS_A_BVALID(bvalid), .s_axi_BUS_A_BREADY(bready),
        .s_axi_BUS_A_BRESP(bresp)
    );

    always @(posedge clk) begin
        cycles <= cycles + 1;
        if (rst_n && in_valid && in_ready)
            accepted_inputs <= accepted_inputs + 1;
        if (rst_n && out_valid && out_ready) begin
            accepted_outputs <= accepted_outputs + 1;
            if (out_data[64])
                output_triggers <= output_triggers + 1;
            if (out_last[0])
                output_lasts <= output_lasts + 1;
        end
        if (cycles > 100000) begin
            $display("TIMEOUT beats=%0d left=%0d in=%0d out=%0d trig=%0d last=%0d",
                     beats, left_bits, accepted_inputs, accepted_outputs,
                     output_triggers, output_lasts);
            $finish;
        end
    end

    task automatic send_frame(input integer frame_index);
        integer i;
        begin
            for (i = 0; i < beats; i = i + 1) begin
                @(negedge clk);
                in_valid = 1'b1;
                in_data = '0;
                in_data[63:32] = frame_index;
                in_data[31:0] = i;
                in_data[64] = (i == 0);
                in_last[0] = (i == beats - 1);
                do @(posedge clk); while (!in_ready);
            end
            @(negedge clk);
            in_valid = 1'b0;
            in_data = '0;
            in_last = '0;
            repeat (32) @(posedge clk);
        end
    endtask

    task automatic write_register(input logic [5:0] address,
                                  input logic [31:0] value);
        begin
            @(negedge clk);
            awaddr = address;
            awvalid = 1'b1;
            do @(posedge clk); while (!awready);
            @(negedge clk);
            awvalid = 1'b0;
            wdata = value;
            wvalid = 1'b1;
            do @(posedge clk); while (!wready);
            @(negedge clk);
            wvalid = 1'b0;
            do @(posedge clk); while (!bvalid);
        end
    endtask

    initial begin
        if (!$value$plusargs("BEATS=%d", beats)) beats = 329;
        if (!$value$plusargs("LEFT=%d", left_bits)) left_bits = 62;
        if (!$value$plusargs("FRAMES=%d", frames)) frames = 3;

        repeat (20) @(posedge clk);
        rst_n = 1'b1;
        repeat (10) @(posedge clk);

        // Program exactly the three mapper registers used by radio_control.
        write_register(6'h10, 32'd2);
        write_register(6'h18, beats);
        write_register(6'h20, left_bits);
        repeat (10) @(posedge clk);

        for (integer f = 0; f < frames; f = f + 1)
            send_frame(f);

        repeat (2000) @(posedge clk);
        $display("SUMMARY beats=%0d left=%0d frames=%0d in=%0d out=%0d trig=%0d last=%0d",
                 beats, left_bits, frames, accepted_inputs, accepted_outputs,
                 output_triggers, output_lasts);
        $finish;
    end
endmodule
