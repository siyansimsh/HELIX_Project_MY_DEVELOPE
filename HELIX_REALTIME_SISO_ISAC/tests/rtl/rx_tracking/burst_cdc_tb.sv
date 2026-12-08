`timescale 1ps/1ps
// Two same-frequency BUFG outputs. The last two cases move the receiving
// sampling edge by two picoseconds between the leading and trailing edges.
module burst_cdc_tb;
  localparam integer PERIOD = 4069;
  localparam integer SLOT = 123776;
  reg source_clk = 0, level = 0, near_fall = 0;
  integer active_copies = 0;
  integer counts [0:3];
  integer observed [0:9];
  always begin #2034 source_clk=1; #2035 source_clk=0; end

  for (genvar p=0; p<10; p=p+1) begin: domain
    reg dest_clk=0, prior=0;
    wire seen;
    integer cycles=0, first=0;
    longint next_rise, step=0, offset;
    initial forever begin
      if (p<8) offset=p*PERIOD/8;
      else if (p==8) offset=near_fall ? -1 : 1;
      else offset=near_fall ? 1 : -1;
      next_rise=2034+step*PERIOD+offset;
      #(next_rise-$time) dest_clk=1;
      #2034 dest_clk=0;
      step=step+1;
    end
    xpm_cdc_single #(.SRC_INPUT_REG(1),.DEST_SYNC_FF(3),
                     .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) crossing
      (.src_clk(source_clk),.src_in(level),.dest_clk(dest_clk),.dest_out(seen));
    always @(posedge dest_clk) begin
      cycles=cycles+1;
      #2;
      if (seen && !prior) first=cycles;
      if (!seen && prior) begin
        observed[p]=cycles-first;
        $display("WINDOW n=%0d phase=%0d dest_edges=%0d",active_copies,p,observed[p]);
      end
      prior=seen;
    end
  end

  initial begin
    counts[0]=1; counts[1]=2; counts[2]=16; counts[3]=64;
    repeat(32) @(posedge source_clk);
    for (integer i=0; i<4; i=i+1) begin
      active_copies=counts[i];
      for(integer p=0;p<10;p=p+1) observed[p]=0;
      level<=1;
      repeat(active_copies*SLOT-8) @(posedge source_clk);
      near_fall<=1;
      repeat(8) @(posedge source_clk);
      level<=0;
      repeat(12) @(posedge source_clk);
      for(integer p=0;p<10;p=p+1) begin
        if(observed[p] != active_copies*SLOT+(p==8 ? 1 : p==9 ? -1 : 0))
          $fatal(1,"unexpected CDC pulse width n=%0d phase=%0d actual=%0d",active_copies,p,observed[p]);
      end
      near_fall<=0;
      repeat(12) @(posedge source_clk);
    end
    $display("BURST_CDC_PASS");
    $finish;
  end
endmodule
