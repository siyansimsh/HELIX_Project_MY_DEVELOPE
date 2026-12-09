`timescale 1ps/1ps
// Offline oracle and baseline timestamp FIFO. The scheduler only sees the
// sampled level, C, aligned IQ, previous-packet timing and RX controls.
module guard32_tb;
  localparam integer T=123776, PERIOD=4069;
  reg txclk=0, rxclk=0, axi=0, move_fall=0, level=0;
  reg epoch_resetn=0, pop=0, marker=0;
  wire gate;
  wire [31:0] status, seqnum, lo, hi, lost;
  always begin #2034 txclk=1; #2035 txclk=0; end
  always #3700 axi=~axi;
  longint rx_edge=0, target_ps, offset;
  initial forever begin
    offset=move_fall ? -1 : 1;
    target_ps=2034+rx_edge*PERIOD+offset;
    #(target_ps-$time) rxclk=1; #2034 rxclk=0; rx_edge=rx_edge+1;
  end
  xpm_cdc_single #(.SRC_INPUT_REG(1),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1))
    aperture(.src_clk(txclk),.src_in(level),.dest_clk(rxclk),.dest_out(gate));
  p1_rx_records records(.rf(rxclk),.axi(axi),.resetn(epoch_resetn),.window_open(marker),
    .pop(pop),.status(status),.seq(seqnum),.lo(lo),.hi(hi),.lost_axi(lost));
  reg [63:0] tick=64'hffffffffffffffff;
  always @(posedge rxclk)
    if(!epoch_resetn) tick<=64'hffffffffffffffff; else tick<=tick+1;

  integer id, n, stretch, iq_phase, nc, nx, cidx, xidx, width, t=-1;
  integer candidates[0:127], ct[0:15], ce[0:15], cr[0:15];
  integer prior_high=0, center=-1, last_marker=-T, misses=0, openings;
  reg enabled=1, soft_resetn=1, tracking=0, hit=0;
  reg active=0, started=0;
  reg [63:0] origin;

  task automatic step(input bit candidate,input bit aligned);
    bit packet_finished;
    begin
      marker=0;
      if(!gate || !soft_resetn) prior_high=0;
      packet_finished=t-last_marker>=T-8;
      if(!gate || !enabled || !soft_resetn) begin
        tracking=0; hit=0; misses=0; center=-1; last_marker=-T;
      end else if(!tracking) begin
        if(candidate && aligned && prior_high>=32 && packet_finished && t-last_marker>=T) begin
          marker=1; tracking=1; center=t+T; misses=0; hit=0;
          $display("ACQUIRE id=%0d t=%0d age=%0d",id,t,prior_high);
        end
      end else begin
        if(candidate && t>=center-32 && t<=center+32) hit=1;
        if(t==center) begin
          if(aligned && packet_finished) marker=1;
          else begin tracking=0; hit=0; misses=0; end
        end
        if(tracking && t==center+32) begin
          $display("CONFIRM id=%0d center=%0d t=%0d hit=%0d",id,center,t,hit);
          if(hit) misses=0; else misses=misses+1;
          if(misses==2) tracking=0;
          hit=0; center=center+T;
        end
      end
      if(marker) begin openings=openings+1; last_marker=t; end
      if(gate && soft_resetn && prior_high<32) prior_high=prior_high+1;
    end
  endtask

  always @(negedge rxclk) begin: driver
    bit c;
    if(active && !started && gate===1'b1) begin
      started=1; origin=tick; t=-1;
    end
    c=0;
    if(active && started) begin
      t=t+1;
      if(gate) width=width+1;
      if(xidx<nx && t==ct[xidx]) begin
        enabled=ce[xidx]; soft_resetn=cr[xidx]; xidx=xidx+1;
        $display("CONTROL id=%0d t=%0d en=%0d srn=%0d",id,t,enabled,soft_resetn);
      end
      if(cidx<nc && t==candidates[cidx]) begin
        c=1; cidx=cidx+1;
        $display("SAMPLE_C id=%0d t=%0d",id,t);
      end
    end
    step(c,active && started && t%8==iq_phase);
  end

  task automatic drive_tx(input integer copies,input bit stretch_end);
    @(posedge txclk); level<=1;
    repeat(copies*T-8) @(posedge txclk);
    move_fall<=stretch_end;
    repeat(8) @(posedge txclk); level<=0;
  endtask

  integer f, num_cases, reads;
  initial begin
    f=$fopen("cases.txt","r");
    if(!f || $fscanf(f,"%d",num_cases)!=1) $fatal(1,"missing cases");
    repeat(100) @(negedge txclk); epoch_resetn=1; repeat(100) @(negedge txclk);
    for(id=0;id<num_cases;id=id+1) begin
      if($fscanf(f,"%d %d %d %d %d",n,stretch,iq_phase,nc,nx)!=5) $fatal(1,"missing header");
      if(nc>128 || nx>16) $fatal(1,"fixture capacity");
      for(integer j=0;j<nc;j=j+1)
        if($fscanf(f,"%d",candidates[j])!=1) $fatal(1,"C input");
      for(integer j=0;j<nx;j=j+1)
        if($fscanf(f,"%d %d %d",ct[j],ce[j],cr[j])!=3) $fatal(1,"control input");
      if(gate || tracking || prior_high || status[0]) $fatal(1,"prior burst not drained");
      enabled=1; soft_resetn=1; cidx=0; xidx=0; width=0; openings=0;
      started=0; t=-1; active=1;
      drive_tx(n,stretch);
      // Leave the RX epoch live through the first quiet slot and its aperture.
      repeat(T+64) @(posedge rxclk);
      if(cidx!=nc || xidx!=nx) $fatal(1,"unconsumed input");
      active=0; reads=0; repeat(16) @(negedge axi);
      while(status[0]) begin
        $display("POP id=%0d seq=%0d tick=%0d",id,seqnum,{hi,lo});
        pop=1; @(negedge axi); pop=0; @(negedge axi);
        reads=reads+1;
      end
      if(reads!=openings || lost!==0 || width!=n*T+stretch) $fatal(1,"inconsistent readout");
      $display("OBS id=%0d width=%0d origin=%0d opens=%0d lost=%0d",id,width,origin,openings,lost);
      move_fall=0; repeat(16) @(posedge txclk);
    end
    $fclose(f); $display("GUARD32_OBSERVATION_END"); $finish;
  end
endmodule
