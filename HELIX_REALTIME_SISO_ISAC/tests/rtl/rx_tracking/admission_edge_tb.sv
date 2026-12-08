`timescale 1ps/1ps
// Contract-level experiment, not a tracking implementation. Stimulus is at
// the aligned C interface in the approved design. It does not assert that
// these boundary candidates were generated in a recorded physical burst.
module admission_edge_tb;
  localparam integer T = 123776;
  localparam integer PERIOD = 4069;
  reg txclk=0, rxclk=0, axi=0, level=0, move_fall=0, resetn=0, pop=0;
  wire gate;
  reg mark=0;
  wire [31:0] status, seqnum, lo, hi, lost;
  always begin #2034 txclk=1; #2035 txclk=0; end
  always #3700 axi=~axi;
  longint rx_edge=0, at_ps, offset;
  initial forever begin
    offset=move_fall ? -1 : 1;
    at_ps=2034+rx_edge*PERIOD+offset;
    #(at_ps-$time) rxclk=1;
    #2034 rxclk=0;
    rx_edge=rx_edge+1;
  end
  xpm_cdc_single #(.SRC_INPUT_REG(1),.DEST_SYNC_FF(3),
    .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) aperture(
    .src_clk(txclk),.src_in(level),.dest_clk(rxclk),.dest_out(gate));
  p1_rx_records records(.rf(rxclk),.axi(axi),.resetn(resetn),
    .window_open(mark),.pop(pop),.status(status),.seq(seqnum),.lo(lo),.hi(hi),.lost_axi(lost));

  // Unchanged finite source-level contract. The last two stimulus types
  // use the 2 ps sampling excursion from the separately measured XPM test.
  task automatic source(input integer n, input bit stretch);
    @(posedge txclk); level<=1;
    repeat(n*T-8) @(posedge txclk);
    move_fall<=stretch;
    repeat(8) @(posedge txclk);
    level<=0;
  endtask

  // Use only a C pulse or a predicted center to open. N belongs to the
  // input stimulus and scoreboard, never to the admission decision.
  task automatic observe(input integer n, input integer scenario, input integer anchor,
                         output integer width, output integer openings);
    integer phase, t, center, misses, previous_marker;
    bit tracking, candidate, aligned, confirmed, expected_hit, data_complete;
    width=0; openings=0; t=-1; center=-1; misses=0;
    tracking=0; confirmed=0; previous_marker=-T;
    @(negedge rxclk);
    while (gate!==1'b1) @(negedge rxclk);
    while (gate===1'b1) begin
      t=t+1;
      phase=t-anchor;
      aligned=(phase%8==0);
      // In case 1 only the first edge candidate is injected. The nominal
      // within-slot candidates continue alongside it for a two-copy TX.
      expected_hit=phase>=0 && phase%T==0 && phase/T<n;
      candidate=(scenario==1) ? (t==0 || t==83272 || t==83272+T) : expected_hit;
      if(candidate && !aligned) $fatal(1,"stimulus misaligned");
      // Calibrated nominal previous packet TLAST at center minus 8.
      data_complete=t>=previous_marker+T-8;
      mark=0;
      if(!tracking && candidate && aligned && data_complete && t>=previous_marker+T) begin
        mark=1; tracking=1; center=t+T; misses=0; confirmed=0;
      end else if(tracking) begin
        if(t>=center-32 && t<=center+32 && candidate) confirmed=1;
        if(t==center && aligned && data_complete) mark=1;
        if(t==center+32) begin
          if(confirmed) misses=0; else misses=misses+1;
          if(misses==2) tracking=0;
          confirmed=0; center=center+T;
        end
      end
      if(mark) begin openings=openings+1; previous_marker=t; end
      width=width+1;
      @(negedge rxclk);
    end
    mark=0;
  endtask

  integer prior_total=0;
  task automatic exercise(input integer n,input integer scenario,input integer anchor,input bit stretch);
    integer width,opens,expected,reads;
    reg [63:0] stamp,previous_stamp;
    fork
      source(n,stretch);
      observe(n,scenario,anchor,width,opens);
    join
    repeat(16) @(negedge axi);
    reads=0; previous_stamp=0;
    while(status[0]) begin
      stamp={hi,lo};
      if(seqnum!==prior_total+reads+1) $fatal(1,"FIFO seq mismatch");
      if(reads && stamp-previous_stamp!=T) $fatal(1,"FIFO interval mismatch");
      if(reads==0 || reads>=n-1)
        $display("STAMP n=%0d scenario=%0d stretch=%0d ordinal=%0d seq=%0d tick=%0d",n,scenario,stretch,reads+1,seqnum,stamp);
      previous_stamp=stamp; reads=reads+1;
      pop=1; @(negedge axi); pop=0; @(negedge axi);
    end
    expected=n+((stretch && anchor==0) ? 1 : 0);
    if(width!=n*T+stretch || opens!=expected || reads!=expected || lost!==0)
      $fatal(1,"n=%0d scenario=%0d width=%0d openings=%0d FIFO=%0d lost=%0d",n,scenario,width,opens,reads,lost);
    $display("ADMISSION n=%0d scenario=%0d anchor=%0d stretch=%0d width=%0d opens=%0d fifo=%0d lost=%0d",n,scenario,anchor,stretch,width,opens,reads,lost);
    prior_total=prior_total+reads;
    move_fall=0;
    repeat(16) @(posedge txclk);
  endtask

  initial begin
    repeat(100) @(negedge txclk); resetn=1;
    repeat(100) @(negedge txclk);
    exercise(2,0,83271,1);
    exercise(2,1,0,0);
    exercise(2,1,0,1);
    exercise(16,2,0,1);
    exercise(64,2,0,1);
    $display("ADMISSION_EXPERIMENT_END"); $finish;
  end
endmodule
