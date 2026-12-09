`timescale 1ps/1ps
// Causal boundary monitor for two TX bursts. RX sees only gate and PSS.
// There is no local reset, enable pulse, or out-of-band role identifier at the handoff.
module compare_role_gap_tb;
  localparam integer T=123776, FIRST=256, END_SENSE=FIRST+2*T;
  reg tx=0, axi=0, epoch=0;
  always begin #2034 tx=1; #2035 tx=0; end
  always #3700 axi=~axi;
  integer source_tick=0;
  always @(posedge tx) begin
    source_tick=source_tick+1;
    if(source_tick==128) epoch<=1;
  end

  wire [5:0] finished;
  for(genvar k=0;k<6;k=k+1) begin: scenario
    localparam integer GAP=(k%3==0)?2:(k%3==1)?8:48;
    localparam integer COMM=END_SENSE+GAP;
    reg rf=0, tx_valid=0;
    initial begin
      #(k<3?460:1540);
      forever begin #2034 rf=1; #2035 rf=0; end
    end
    always @(negedge tx) tx_valid <= (source_tick>=FIRST && source_tick<END_SENSE)
                                 || (source_tick>=COMM && source_tick<COMM+2*T);
    wire gate;
    xpm_cdc_single #(.SRC_INPUT_REG(1),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1))
      sync_gate(.src_clk(tx),.src_in(tx_valid),.dest_clk(rf),.dest_out(gate));
    reg pulse=0, pop=0, previous_gate=0, confirmed=0, owned=0;
    wire [31:0] state,seqnum,lo,hi,lost;
    p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(epoch),.window_open(pulse),.pop(pop),
      .status(state),.seq(seqnum),.lo(lo),.hi(hi),.lost_axi(lost));

    integer tick=0, center=-1, next_acquire=0, missed=0;
    integer rises=0, falls=0, rise_comm=-1, fall_sense=-1, first_epoch_tick=-1;
    integer first_gate_tick=-1, matched=0, expected_center[4], published_at[4];
    reg pss,done=0;
    assign finished[k]=done;
    always @(negedge rf) begin
      tick=source_tick;
      // Only these observations are supplied to the monitor. In particular, the
      // deliberately late C for the SENSE tail can arrive after the COMM rise.
      pss=(tick==FIRST+T-16 || tick==END_SENSE-16+32 || tick==COMM+96 || tick==COMM+96+T);
      pulse=0;
      if(epoch && first_epoch_tick==-1) first_epoch_tick=tick;
      if(gate && !previous_gate) begin
        rises=rises+1;
        if(rises==1) first_gate_tick=tick;
        if(rises==2) rise_comm=tick;
        center=-1; owned=0; confirmed=0; missed=0; next_acquire=tick+32;
      end
      if(!gate && previous_gate) begin
        falls=falls+1;
        if(falls==1) fall_sense=tick;
        if(center<0 || tick<=center+5 || tick>center+32) begin
          center=-1; owned=0; confirmed=0;
        end
      end
      previous_gate=gate;
      if(center<0 && gate && tick>=next_acquire && pss) center=tick;
      if(center>=0) begin
        if(tick>=center-32 && tick<=center+32 && pss) confirmed=1;
        if(tick==center+5) owned=gate;
        if(tick==center+32) begin
          if(confirmed && owned) begin
            pulse=1;
            if(matched==4) $fatal(1,"excess window");
            published_at[matched]=tick; matched=matched+1;
            next_acquire=center+T;
          end
          if(confirmed) missed=0; else missed=missed+1;
          if(gate && missed<2) center=center+T; else center=-1;
          owned=0; confirmed=0;
        end
      end
    end
    integer expected_count, ordinal, stamp_to_tx;
    initial begin
      wait(source_tick>=COMM+2*T+100);
      repeat(16) @(negedge axi);
      if(rises!=2 || falls!=2 || !(first_gate_tick>=FIRST+2 && first_gate_tick<=FIRST+5)
         || !(fall_sense>=END_SENSE+2 && fall_sense<=END_SENSE+5)
         || rise_comm<=fall_sense) $fatal(1,"role envelope visibility");
      expected_count=0;
      expected_center[expected_count]=FIRST+T-16; expected_count++;
      if(rise_comm>END_SENSE+16) begin expected_center[expected_count]=END_SENSE-16; expected_count++; end
      expected_center[expected_count]=COMM+96; expected_count++;
      expected_center[expected_count]=COMM+96+T; expected_count++;
      if(expected_count!=matched) $fatal(1,"handoff slot count");
      for(integer j=0;j<expected_count;j=j+1) begin
        if(j==0) stamp_to_tx=published_at[0]-int'(lo);
        if(!state[0] || seqnum!=j+1 || hi!=0 || int'(lo)+stamp_to_tx!=expected_center[j]+32
           || published_at[j]!=expected_center[j]+32) $fatal(1,"per-POP source or stamp");
        ordinal=expected_center[j]<END_SENSE ? (expected_center[j]-FIRST)/T : (expected_center[j]-COMM)/T;
        $display("HANDOFF_POP id=%0d gap=%0d role=%0d ordinal=%0d seq=%0d tick=%0d center=%0d close=%0d",
          k,GAP,expected_center[j]>=COMM,ordinal,seqnum,lo,expected_center[j],published_at[j]);
        pop=1; @(negedge axi); pop=0; @(negedge axi);
      end
      if(state[0] || lost!==0) $fatal(1,"extra or dropped");
      $display("HANDOFF id=%0d gap=%0d rise1=%0d fall1=%0d rise2=%0d count=%0d lost=%0d",
        k,GAP,first_gate_tick,fall_sense,rise_comm,matched,lost);
      done=1;
    end
  end
  initial begin wait(&finished); $display("CONTINUOUS_HANDOFF_DONE"); $finish; end
  initial begin wait(source_tick>FIRST+5*T); $fatal(1,"handoff timeout"); end
endmodule
