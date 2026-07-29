`timescale 1ns/1ps

module nrpdsch_stream_tb;
    logic clk = 0;
    logic rst_n = 0;
    always #2 clk = ~clk;

    localparam integer BEATS = 329;
    localparam integer LEFT = 62;
    localparam integer FRAMES = 3;

    logic [71:0] in_data;
    logic in_valid;
    wire in_ready;
    logic [0:0] in_last;
    wire [71:0] out_data;
    wire out_valid;
    wire [0:0] out_last;
    integer beat_index = 0;
    integer frame_index = 0;
    integer gap_count = 0;
    integer accepted_inputs = 0;
    integer accepted_outputs = 0;
    integer output_triggers = 0;
    integer output_lasts = 0;
    integer cycle_count = 0;

    assign in_data = {7'd0, (in_valid && beat_index == 0), 32'd0, beat_index};
    assign in_last = (in_valid && beat_index == BEATS - 1);
    assign in_valid = (rst_n && frame_index < FRAMES && gap_count == 0);

    nrPDSCH dut (
      .ap_clk(clk), .ap_rst_n(rst_n), .bitsIn_TDATA(in_data),
      .bitsIn_TVALID(in_valid), .bitsIn_TREADY(in_ready),
      .bitsIn_TKEEP(9'h1ff), .bitsIn_TSTRB(9'h1ff), .bitsIn_TLAST(in_last),
      .symbolsOut_TDATA(out_data), .symbolsOut_TVALID(out_valid),
      .symbolsOut_TREADY(1'b1), .symbolsOut_TKEEP(), .symbolsOut_TSTRB(),
      .symbolsOut_TLAST(out_last),
      .s_axi_BUS_A_AWVALID(1'b0), .s_axi_BUS_A_AWREADY(), .s_axi_BUS_A_AWADDR(6'd0),
      .s_axi_BUS_A_WVALID(1'b0), .s_axi_BUS_A_WREADY(), .s_axi_BUS_A_WDATA(32'd0),
      .s_axi_BUS_A_WSTRB(4'hf), .s_axi_BUS_A_ARVALID(1'b0), .s_axi_BUS_A_ARREADY(),
      .s_axi_BUS_A_ARADDR(6'd0), .s_axi_BUS_A_RVALID(), .s_axi_BUS_A_RREADY(1'b1),
      .s_axi_BUS_A_RDATA(), .s_axi_BUS_A_RRESP(), .s_axi_BUS_A_BVALID(),
      .s_axi_BUS_A_BREADY(1'b1), .s_axi_BUS_A_BRESP());

    always @(posedge clk) begin
      cycle_count <= cycle_count + 1;
      if (!rst_n) begin
        beat_index <= 0;
        frame_index <= 0;
        gap_count <= 0;
      end else begin
        if (gap_count > 0)
          gap_count <= gap_count - 1;
        else if (in_valid && in_ready) begin
          accepted_inputs <= accepted_inputs + 1;
          if (beat_index == BEATS - 1) begin
            beat_index <= 0;
            frame_index <= frame_index + 1;
            gap_count <= 32;
          end else
            beat_index <= beat_index + 1;
        end
        if (out_valid) begin
          accepted_outputs <= accepted_outputs + 1;
          if (out_data[64]) output_triggers <= output_triggers + 1;
          if (out_last) output_lasts <= output_lasts + 1;
        end
      end
      if (cycle_count == 100000) begin
        $display("SUMMARY beats=%0d left=%0d in=%0d out=%0d trig=%0d last=%0d", BEATS, LEFT, accepted_inputs, accepted_outputs, output_triggers, output_lasts);
        begin : write_summary
          integer fd;
          fd = $fopen("/tmp/nrpdsch_stream_result.txt", "w");
          $fwrite(fd, "beats=%0d left=%0d in=%0d out=%0d trig=%0d last=%0d\n", BEATS, LEFT, accepted_inputs, accepted_outputs, output_triggers, output_lasts);
          $fclose(fd);
        end
        $finish;
      end
    end

    initial begin
      integer fd;
      fd = $fopen("/tmp/nrpdsch_stream_started.txt", "w");
      $fwrite(fd, "started\n");
      $fclose(fd);
      #40 rst_n = 1;
      #4;
      force dut.BUS_A_s_axi_U.int_modOrder = 4'd2;
      force dut.BUS_A_s_axi_U.int_nBitsdivSSRbits = BEATS;
      force dut.BUS_A_s_axi_U.int_leftBits = LEFT;
    end
endmodule
