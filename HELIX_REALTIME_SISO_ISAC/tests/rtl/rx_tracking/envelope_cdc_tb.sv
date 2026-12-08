`timescale 1ps/1ps
// Boundary-feasibility fixture only. Sweep relative clock phase with the same
// XPM source register and destination stages proposed for this observation net.
// The measured envelope has exactly N*T edges; a shorter pulse gives the
// identical CDC rise/fall latency without simulating an entire replay again.
module envelope_cdc_tb;
  localparam integer PERIOD = 4070;
  localparam integer PHASES = 8;
  reg source_clk = 0;
  reg level = 0;
  wire [PHASES-1:0] synced;
  time source_rise, source_fall;
  integer seen_rise = 0, seen_fall = 0;
  always #(PERIOD/2) source_clk = !source_clk;
  for (genvar p=0; p<PHASES; p=p+1) begin: domain
    reg dest_clk = 0;
    initial begin
      #(p * PERIOD / PHASES);
      forever #(PERIOD/2) dest_clk = !dest_clk;
    end
    xpm_cdc_single #(.SRC_INPUT_REG(1), .DEST_SYNC_FF(3),
                     .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1)) crossing
      (.src_clk(source_clk), .src_in(level), .dest_clk(dest_clk), .dest_out(synced[p]));
    always @(posedge synced[p]) begin
      if (source_rise != 0) begin
        seen_rise[p] = 1'b1;
        $display("EDGE %0d rise %0d", p, $time-source_rise);
      end
    end
    always @(negedge synced[p]) begin
      if (source_fall != 0) begin
        seen_fall[p] = 1'b1;
        $display("EDGE %0d fall %0d", p, $time-source_fall);
      end
    end
  end
  initial begin
    repeat(64) @(posedge source_clk);
    source_rise = $time; level <= 1;
    repeat(23) @(posedge source_clk);
    source_fall = $time; level <= 0;
    repeat(8) @(posedge source_clk);
    if (seen_rise != (1<<PHASES)-1 || seen_fall != (1<<PHASES)-1)
      $fatal(1, "incomplete XPM observation");
    $display("CDC_PHASE_PASS");
    $finish;
  end
endmodule
