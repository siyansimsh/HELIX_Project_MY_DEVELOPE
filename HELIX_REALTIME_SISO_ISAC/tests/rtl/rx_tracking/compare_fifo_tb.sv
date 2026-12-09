`timescale 1ps/1ps
// Two causal specification monitors in a testbench. The stimulus supplies RX
// inputs and clock wakeups, never expected markers or physical TX ordinals.
module compare_fifo_tb;
  localparam integer T=123776;
  reg rf=0, axi=0, epoch=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  reg [1:0] marker=0, pop=0;
  wire [31:0] status[2], seqnum[2], lo[2], hi[2], lost[2];
  for(genvar j=0;j<2;j=j+1) begin: output_fifo
    p1_rx_records records(.rf(rf),.axi(axi),.resetn(epoch),.window_open(marker[j]),.pop(pop[j]),
        .status(status[j]),.seq(seqnum[j]),.lo(lo[j]),.hi(hi[j]),.lost_axi(lost[j]));
  end
  reg [63:0] tick=64'hffffffffffffffff, origin;
  always @(posedge rf) if(!epoch) tick<=64'hffffffffffffffff; else tick<=tick+1;
  integer file_in, num_cases, id, end_gate, arrival, copies, token, previous_token;
  integer event_count, t, current_t, candidate, aligned, en, resetn, prev_resetn, qualify;
  integer center[2], last_open[2], streak[2], last_ordinal, reads[2];
  bit hit[2], center_ok[2];

  function automatic integer slot_at(input integer time_now);
    integer earliest,latest,low,high;
    // Times relative to sampled gate rise; below zero is outside burst.
    earliest=(arrival-10 > -5) ? arrival-10 : -5;
    latest=(arrival-3 < -2) ? arrival-3 : -2;
    if(earliest>latest || time_now<arrival || time_now<latest ||
        copies<=0 || previous_token==token) return -1;
    low=(time_now-latest)/T; high=(time_now-earliest)/T;
    return low==high && low<copies ? low : -1;
  endfunction

  task automatic at_event;
    integer ord;
    bit gate, ok;
    gate=t<end_gate;
    if(resetn && !prev_resetn) qualify=t+32;
    prev_resetn=resetn;
    for(integer j=0;j<2;j=j+1) begin
      if(!en || !resetn) begin
        center[j]=-1; hit[j]=0; center_ok[j]=0; streak[j]=0;
      end else begin
        if(t==end_gate) begin
          if(!(center[j]>=0 && center[j]<t && t<=center[j]+32)) center[j]=-1;
          if(j==1) center_ok[j]=0;
        end
        ord=(j==0) ? slot_at(t) : -1;
        ok=gate && t>=qualify && t-last_open[j]>=T && (j==1 || ord>last_ordinal);
        if(center[j]<0 && candidate && aligned && ok) begin
          center[j]=t; hit[j]=0; streak[j]=0;
        end
        if(center[j]>=0) begin
          if(candidate && aligned && t>=center[j]-32 && t<=center[j]+32) hit[j]=1;
          if(t==center[j]) begin
            center_ok[j]=ok && aligned;
            if(j==0 && center_ok[j]) begin
              marker[j]=1; last_open[j]=t; last_ordinal=ord;
            end
          end
          if(t==center[j]+32) begin
            if(j==1 && center_ok[j] && hit[j] && gate) begin
              marker[j]=1; last_open[j]=center[j];
            end
            if(hit[j]) streak[j]=0; else streak[j]=streak[j]+1;
            if(!gate || streak[j]>=2) center[j]=-1; else center[j]=center[j]+T;
            hit[j]=0; center_ok[j]=0;
          end
        end
      end
    end
  endtask

  initial begin
    file_in=$fopen("cases.txt","r");
    if(!file_in || $fscanf(file_in,"%d",num_cases)!=1) $fatal(1,"stimulus header");
    repeat(100) @(negedge rf); epoch=1; repeat(100) @(negedge rf);
    for(id=0;id<num_cases;id=id+1) begin
      if($fscanf(file_in,"%d %d %d %d %d %d",end_gate,arrival,copies,token,previous_token,event_count)!=6)
        $fatal(1,"case header");
      for(integer j=0;j<2;j=j+1) begin
        if(status[j][0]) $fatal(1,"previous FIFO not drained");
        center[j]=-1; last_open[j]=-10*T; streak[j]=0; hit[j]=0; center_ok[j]=0;
      end
      last_ordinal=-1; qualify=32; prev_resetn=1; marker=0;
      @(negedge rf); origin=tick; current_t=0;
      for(integer i=0;i<event_count;i=i+1) begin
        if($fscanf(file_in,"%d %d %d %d %d",t,candidate,aligned,en,resetn)!=5 || t<current_t)
          $fatal(1,"invalid input tick");
        repeat(t-current_t) @(negedge rf);
        at_event();
        @(negedge rf); marker=0; current_t=t+1;
      end
      repeat(16) @(negedge axi);
      for(integer j=0;j<2;j=j+1) begin
        reads[j]=0;
        while(status[j][0]) begin
          $display("POP id=%0d mode=%0d seq=%0d tick=%0d",id,j,seqnum[j],{hi[j],lo[j]});
          pop[j]=1; @(negedge axi); pop[j]=0; @(negedge axi); reads[j]=reads[j]+1;
        end
        if(lost[j]!==0) $fatal(1,"lost stamp");
      end
      $display("CLOSED id=%0d origin=%0d n1=%0d n2=%0d lost=0",id,origin,reads[0],reads[1]);
    end
    $display("COMPARISON_FIFO_END"); $finish;
  end
endmodule
