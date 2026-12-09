`timescale 1ps/1ps
module a2_edges_tb;
  reg rf=0, axi=0, epoch=0, rst=0, en=0, gate=0, raw_c=0, iv=0,qv=0,pop=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  wire marker,pv,pl;
  wire [31:0] pi,pq,seq,lo,hi,status,lost;
  reg [31:0] di=0,dq=0;
  a2_packet_sync dut(.aclk(rf),.aresetn(rst),.epoch_resetn(epoch),.rx_enable(en),.tx_valid(gate),
    .tracking_enable(1'b1),.tracking_k(2'd1),.syncIn(raw_c),.delayIn(14'd10392),.slotLength(16'd15472),
    .syncOut(marker),.s00_axis_tdata(di),.s01_axis_tdata(dq),.s00_axis_tvalid(iv),.s01_axis_tvalid(qv),
    .s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
    .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi),.m01_axis_tdata(pq),
    .m00_axis_tvalid(pv),.m00_axis_tlast(pl));
  p1_rx_records records(.rf(rf),.axi(axi),.resetn(epoch),.window_open(marker),.pop(pop),
    .status(status),.seq(seq),.lo(lo),.hi(hi),.lost_axi(lost));
  reg [63:0] tick=64'hffffffffffffffff,origin;
  always @(posedge rf) if(!epoch) tick<=64'hffffffffffffffff; else tick<=tick+1;
  integer fd,num,id,fall,phase_,rise2,nc,nt,nb,c[256],ts[256],es[256],rs[256],bad[256];
  integer t,cp,tp,bp,hits,reads;
  initial begin
    fd=$fopen("cases.txt","r"); if(!fd || $fscanf(fd,"%d",num)!=1) $fatal(1,"cases");
    repeat(100) @(negedge rf);epoch=1; repeat(100) @(negedge rf);
    for(id=0;id<num;id=id+1) begin
      if($fscanf(fd,"%d %d %d %d %d %d",fall,phase_,rise2,nc,nt,nb)!=6) $fatal(1,"header");
      for(integer j=0;j<nc;j++) if($fscanf(fd,"%d",c[j])!=1) $fatal(1,"C");
      for(integer j=0;j<nt;j++) if($fscanf(fd,"%d %d %d",ts[j],es[j],rs[j])!=3) $fatal(1,"control");
      for(integer j=0;j<nb;j++) if($fscanf(fd,"%d",bad[j])!=1) $fatal(1,"bad IQ");
      cp=0;tp=0;bp=0;hits=0;reads=0;rst=0;en=0;gate=0;raw_c=0;iv=0;qv=0;
      repeat(8) @(negedge rf); en=1;rst=1;
      for(t=-1;t<fall+123776+65;t++) begin
        if(t==0) origin=tick;
        if(tp<nt && ts[tp]==t) begin en=es[tp];rst=rs[tp];tp=tp+1;end
        gate=t>=0 && (t<fall || (rise2>=0 && t>=rise2));
        // Candidate and I/Q registers in the unchanged RAM front end are
        // sampled one edge before their values reach the scheduler.
        raw_c=(cp<nc && c[cp]==t+1); if(raw_c) cp=cp+1;
        iv=((t+1)%8)==phase_; qv=iv;
        if(bp<nb && bad[bp]==t+1) begin qv=0;bp=bp+1;end
        di=t;dq=~di;
        @(posedge rf);
        if(marker) begin
          if(!pv || pi[0]!==1 || pi[16]!==1) $fatal(1,"marker without first IQ");
          hits=hits+1;
        end
        @(negedge rf);
      end
      gate=0;raw_c=0;repeat(12) @(negedge axi);
      while(status[0]) begin
        $display("POP id=%0d seq=%0d tick=%0d",id,seq,{hi,lo}); reads=reads+1;
        pop=1;@(negedge axi);pop=0;@(negedge axi);
      end
      if(lost!==0 || reads!=hits) $fatal(1,"FIFO accounting");
      $display("CLOSED id=%0d origin=%0d n=%0d",id,origin,reads);$fflush();
    end
    $display("A2_EDGES_END");$finish;
  end
endmodule
