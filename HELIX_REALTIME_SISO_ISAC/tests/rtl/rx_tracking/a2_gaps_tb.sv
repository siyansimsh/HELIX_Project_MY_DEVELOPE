`timescale 1ps/1ps
// Two different failures on identical matched baseband IQ. A missing C in
// tracking and an actual early legacy marker exercise different counting paths.
module a2_gaps_tb;
  reg rf=0,axi=0,rst=0,gate=0,v=0,first_c=0,legacy_c=0;
  always begin #2034 rf=1;#2035 rf=0;end
  always #5000 axi=~axi;
  reg [31:0] di=0,dq=0;
  wire [1:0] marker,pvalid,plast,gv,gl;
  reg [1:0] pop=0;
  wire [31:0] pi[2],pq[2],seq[2],status[2],lo[2],hi[2],lost[2];
  for(genvar j=0;j<2;j++) begin: lane
    a2_packet_sync dut(.aclk(rf),.aresetn(rst),.epoch_resetn(rst),.rx_enable(1'b1),.tx_valid(gate),
      .tracking_enable(j==0),.tracking_k(2'd1),.syncIn(j==0?first_c:legacy_c),.delayIn(14'd10392),
      .slotLength(16'd15472),.syncOut(marker[j]),.s00_axis_tdata(di),.s01_axis_tdata(dq),
      .s00_axis_tvalid(v),.s01_axis_tvalid(v),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
      .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
      .m00_axis_tdata(pi[j]),.m01_axis_tdata(pq[j]),.m00_axis_tvalid(pvalid[j]),.m00_axis_tlast(plast[j]));
    OFDM_demod_TOP_v3 demod(.clk(rf),.rstn(rst),.GlobalStart(1'b1),.dataIn_re(pi[j]),.dataIn_im(pq[j]),
      .validIn(pvalid[j]),.triggerIn(pi[j][0]),.triggerIn_TEMP(pi[j][0]),.cpLengths({9'd144,9'd400}),
      .numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),.validOut(gv[j]),.lastOut(gl[j]));
    p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(rst),.window_open(marker[j]),.pop(pop[j]),.status(status[j]),
      .seq(seq[j]),.lo(lo[j]),.hi(hi[j]),.lost_axi(lost[j]));
  end
  integer file_in,scan,total,rise,fall,cycle,first=-1,next_t,next_v,next_raw,next_old;
  integer frames[2],words[2],hits[2],reads[2];
  reg [31:0] next_i,next_q;
  task advance;
    scan=$fscanf(file_in,"%d %d %h %h %d %d",next_t,next_v,next_i,next_q,next_raw,next_old);
    if(scan!=6) begin if(!$feof(file_in)) $fatal(1,"malformed trace");next_t=-1;end
  endtask
  initial begin
    if(!$value$plusargs("CYCLES=%d",total)||!$value$plusargs("RISE=%d",rise)||!$value$plusargs("FALL=%d",fall)) $fatal(1,"args");
    file_in=$fopen("front.tsv","r");if(!file_in) $fatal(1,"missing trace");advance();
    for(integer j=0;j<2;j++) begin frames[j]=0;words[j]=0;hits[j]=0;reads[j]=0;end
    repeat(32) @(negedge rf);rst=1;
    for(cycle=0;cycle<total;cycle++) begin
      v=0;di=0;dq=0;first_c=0;gate=cycle>=rise && cycle<fall;
      if(next_t==cycle) begin
        v=next_v;di=next_i;dq=next_q;
        if(first<0 && next_raw) begin first=cycle;first_c=1;end
        advance();
      end
      legacy_c=first_c || (first>=0 && cycle==first+123776-32);
      @(posedge rf);
      for(integer j=0;j<2;j++) begin
        if(marker[j]) hits[j]++;
        if(gv[j]) begin words[j]++;if(gl[j]) begin if(words[j]!=12180)$fatal(1,"short raw");frames[j]++;words[j]=0;end end
      end
      @(negedge rf);
    end
    for(integer j=0;j<2;j++) begin
      repeat(16) @(negedge axi);
      while(status[j][0]) begin
        reads[j]++;if(seq[j]!=reads[j])$fatal(1,"order");
        $display("POP lane=%0d seq=%0d tick=%0d",j,seq[j],{hi[j],lo[j]});
        pop[j]=1;@(negedge axi);pop[j]=0;@(negedge axi);
      end
      if(lost[j]!==0||words[j]||hits[j]!=reads[j])$fatal(1,"census");
      $display("CENSUS lane=%0d requested=2 stamp=%0d raw=%0d missing_window=%0d missing_iq=%0d degraded=%0d",
               j,hits[j],frames[j],2-hits[j],hits[j]-frames[j],hits[j]>frames[j]);
    end
    $display("A2_GAPS_END");$finish;
  end
endmodule
